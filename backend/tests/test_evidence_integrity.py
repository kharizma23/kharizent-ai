from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.security.dependencies import get_db
from tests.test_full_pipeline import FullPipelineDB


def _build_client(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def _register(client: TestClient, email: str) -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "Integrity Tester"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    onb = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "NIT Integrity",
            "degree": "B.Tech",
            "branch_or_major": "Computer Science",
            "graduation_year": 2027,
            "target_role_slug": "backend-engineer",
            "career_interests": [],
            "self_reported_skills": ["Python"],
            "weekly_learning_hours": 10,
            "learning_preference": "balanced",
            "ai_processing_consent": False,
        },
    )
    assert onb.status_code == 200
    return headers


def test_manual_api_cannot_fabricate_system_evaluated_evidence(monkeypatch) -> None:
    client, _ = _build_client(monkeypatch)
    headers = _register(client, "integrity1@kharizent.edu")

    for forbidden_source in ("Assessment-supported", "Interview-supported", "Resume-mentioned"):
        resp = client.post(
            "/api/v1/twin/evidence",
            headers=headers,
            json={
                "skill_name": "Python",
                "proficiency_score": 95,
                "evidence_source": forbidden_source,
                "artifact_title": f"Attempted fake {forbidden_source}",
            },
        )
        assert resp.status_code == 422, f"Expected 422 for {forbidden_source}, got {resp.status_code}"

    # Verify Twin still has zero verified competencies
    twin = client.get("/api/v1/twin/me", headers=headers).json()
    assert twin["has_verified_evidence"] is False
    assert twin["readiness_index"] is None


def test_manual_project_certification_and_self_reported_remain_unverified(monkeypatch) -> None:
    client, _ = _build_client(monkeypatch)
    headers = _register(client, "integrity2@kharizent.edu")

    proj = client.post(
        "/api/v1/twin/evidence",
        headers=headers,
        json={
            "skill_name": "FastAPI",
            "proficiency_score": 90,
            "evidence_source": "Project-supported",
            "artifact_title": "Inventory REST Service",
            "description": "Built FastAPI CRUD API with unit tests.",
            "artifact_url": "https://github.com/student/inventory-api",
        },
    )
    assert proj.status_code == 201
    proj_data = proj.json()
    assert proj_data["is_verified_source"] is False
    assert proj_data["proficiency_is_measured"] is False
    assert proj_data["verification_status"] == "Unverified Claim"

    cert = client.post(
        "/api/v1/twin/evidence",
        headers=headers,
        json={
            "skill_name": "SQL",
            "evidence_source": "Certification",
            "artifact_title": "Database Foundations",
            "issuing_organization": "Coursera",
        },
    )
    assert cert.status_code == 201
    assert cert.json()["is_verified_source"] is False
    assert cert.json()["verification_status"] == "Unverified Claim"

    self_rep = client.post(
        "/api/v1/twin/evidence",
        headers=headers,
        json={
            "skill_name": "Docker",
            "proficiency_score": 85,
            "evidence_source": "Self-reported",
            "artifact_title": "Self-study containers",
        },
    )
    assert self_rep.status_code == 201
    assert self_rep.json()["is_verified_source"] is False
    assert self_rep.json()["score_label"] == "Self-reported proficiency — Unverified"

    # Manual project, certification, and self-reported entries MUST NOT count as verified competencies
    twin = client.get("/api/v1/twin/me", headers=headers).json()
    assert twin["has_verified_evidence"] is False
    assert twin["readiness_index"] is None
    for comp in twin["competencies"]:
        assert comp["verified_level"] == 0


def test_genuine_assessment_and_interview_create_verified_evidence_and_isolation(
    monkeypatch,
) -> None:
    client, _ = _build_client(monkeypatch)
    headers_a = _register(client, "integrity_a@kharizent.edu")
    headers_b = _register(client, "integrity_b@kharizent.edu")

    # 1. Real Technical Assessment creates verified Assessment-supported evidence
    bank = client.get("/api/v1/assessments/bank?track=technical").json()
    answers = {q["id"]: 1 for q in bank["questions"][:3]}
    sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers_a,
        json={"track": "technical", "answers": answers, "duration_seconds": 60},
    )
    assert sub.status_code == 200

    # 2. Real InterviewLab creates verified Interview-supported evidence
    sess = client.post(
        "/api/v1/interviews/start",
        headers=headers_a,
        json={"interview_type": "technical", "target_role_slug": "backend-engineer"},
    )
    assert sess.status_code == 201
    sid = sess.json()["id"]
    ans = client.post(
        f"/api/v1/interviews/{sid}/answer",
        headers=headers_a,
        json={
            "question_index": 0,
            "answer_text": "I design relational schemas with foreign-key indexes and automated tests in Pytest.",
        },
    )
    assert ans.status_code == 200

    evidence_a = client.get("/api/v1/twin/evidence", headers=headers_a).json()
    sources = {e["evidence_source"] for e in evidence_a}
    assert "Assessment-supported" in sources
    assert "Interview-supported" in sources
    for ev in evidence_a:
        assert ev["is_verified_source"] is True
        assert ev["proficiency_is_measured"] is True

    # User B cannot view or delete User A's evidence
    assert client.get("/api/v1/twin/evidence", headers=headers_b).json() == []
    del_attempt = client.delete(f"/api/v1/twin/evidence/{evidence_a[0]['id']}", headers=headers_b)
    assert del_attempt.status_code == 404
