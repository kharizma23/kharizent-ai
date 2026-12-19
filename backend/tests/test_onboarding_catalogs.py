from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.security.dependencies import get_db
from tests.test_auth_and_profile import InMemoryDB


def _build_client(monkeypatch) -> tuple[TestClient, InMemoryDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    get_settings.cache_clear()
    fake_db = InMemoryDB()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def test_institution_directory_search_pagination_and_provenance(monkeypatch) -> None:
    client, _ = _build_client(monkeypatch)

    resp = client.get("/api/v1/twin/catalog/institutions", params={"limit": 10, "offset": 0})
    assert resp.status_code == 200
    payload = resp.json()
    assert len(payload["items"]) == 10
    assert payload["total"] >= 40
    assert payload["has_more"] is True
    assert "provenance" in payload
    assert payload["provenance"]["source"]
    assert payload["provenance"]["coverage"]

    # Ensure unique institution names across page
    names = [item["name"] for item in payload["items"]]
    assert len(names) == len(set(names))

    # Search by abbreviation and city
    nit_resp = client.get("/api/v1/twin/catalog/institutions", params={"q": "NIT"})
    assert nit_resp.status_code == 200
    assert any("NIT" in item["abbreviation"] for item in nit_resp.json()["items"])

    chennai_resp = client.get("/api/v1/twin/catalog/institutions", params={"q": "Chennai"})
    assert chennai_resp.status_code == 200
    assert any(item["city"] == "Chennai" for item in chennai_resp.json()["items"])


def test_qualifications_catalog_supports_multiple_disciplines(monkeypatch) -> None:
    client, _ = _build_client(monkeypatch)

    resp = client.get("/api/v1/twin/catalog/qualifications")
    assert resp.status_code == 200
    data = resp.json()
    assert "India" in data["countries"]
    assert len(data["academic_statuses"]) >= 5

    categories = {d["category"] for d in data["degrees"]}
    for expected in {
        "Engineering & Technology",
        "Science",
        "Commerce & Finance",
        "Management",
        "Arts & Humanities",
        "Diploma",
        "Postgraduate Engineering",
        "Postgraduate Management",
    }:
        assert expected in categories

    bcom = next(d for d in data["degrees"] if d["id"] == "bcom")
    btech = next(d for d in data["degrees"] if d["id"] == "btech-be")
    assert "Accounting & Finance" in bcom["specializations"]
    assert "Computer Science & Engineering" in btech["specializations"]
    assert bcom["specializations"] != btech["specializations"]


def test_intelligent_onboarding_custom_entries_and_backward_compatibility(monkeypatch) -> None:
    client, fake_db = _build_client(monkeypatch)

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "onboarding_qa@kharizent.edu",
            "password": "StrongPassword#2026",
            "full_name": "Meera Nair",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {token}"}

    # Reject zero skills across both normalized & custom
    invalid = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "Custom Arts College",
            "institution_is_custom": True,
            "degree": "B.Com",
            "branch_or_major": "Accounting & Finance",
            "academic_status": "3rd Year Student",
            "graduation_year": 2027,
            "target_role_slug": "business-analyst",
            "career_interests": [],
            "self_reported_skills": [],
            "custom_skills": [],
            "weekly_learning_hours": 8,
            "learning_preference": "structured_theory",
            "ai_processing_consent": False,
        },
    )
    assert invalid.status_code == 422

    # Accept optional empty career_interests and custom_skills without AI consent
    ok = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "Custom Arts & Commerce College",
            "institution_is_custom": True,
            "degree": "B.Com",
            "branch_or_major": "Accounting & Finance",
            "academic_status": "3rd Year Student",
            "graduation_year": 2027,
            "target_role_slug": "business-analyst",
            "career_interests": [],
            "self_reported_skills": ["SQL"],
            "custom_skills": ["Tally Prime"],
            "weekly_learning_hours": 8,
            "learning_preference": "structured_theory",
            "ai_processing_consent": False,
        },
    )
    assert ok.status_code == 200
    profile = ok.json()
    assert profile["country"] == "India"
    assert profile["institution_is_custom"] is True
    assert profile["academic_status"] == "3rd Year Student"
    assert profile["career_interests"] == []
    assert profile["self_reported_skills"] == ["SQL"]
    assert profile["custom_skills"] == ["Tally Prime"]
    assert profile["ai_processing_consent"] is False

    dash = client.get("/api/v1/profile/dashboard-state", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["claimed_skills_count"] == 2

    # Backward compatibility: simulate legacy profile doc without additive fields
    fake_db.student_profiles.update_one(
        {"user_id": user_id},
        {
            "$set": {
                "institution": "Legacy College",
            }
        },
    )
    for legacy_doc in fake_db.student_profiles._docs:
        if legacy_doc["user_id"] == user_id:
            legacy_doc.pop("country", None)
            legacy_doc.pop("institution_is_custom", None)
            legacy_doc.pop("academic_status", None)
            legacy_doc.pop("custom_skills", None)

    legacy_read = client.get("/api/v1/profile/me", headers=headers)
    assert legacy_read.status_code == 200
    legacy_payload = legacy_read.json()
    assert legacy_payload["country"] == "India"
    assert legacy_payload["institution_is_custom"] is False
    assert legacy_payload["custom_skills"] == []
