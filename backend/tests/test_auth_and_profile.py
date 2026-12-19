from typing import Any, Dict, List, Optional

from fastapi.testclient import TestClient

from app.main import create_app
from app.security.dependencies import get_db
from app.security.passwords import hash_password, verify_password


class InMemoryCollection:
    """Lightweight Mongo-compatible in-memory collection for fast isolated auth tests."""

    def __init__(self, unique_fields: Optional[List[str]] = None) -> None:
        self._docs: List[Dict[str, Any]] = []
        self._unique_fields = unique_fields or []

    def _matches(self, doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
        for key, value in query.items():
            if isinstance(value, dict) and "$in" in value:
                if doc.get(key) not in value["$in"]:
                    return False
            elif doc.get(key) != value:
                return False
        return True

    def find_one(
        self,
        query: Dict[str, Any],
        projection: Optional[Dict[str, int]] = None,
        sort: Optional[List[tuple]] = None,
    ):
        matches = [doc for doc in self._docs if self._matches(doc, query)]
        if sort and matches:
            field, direction = sort[0]
            matches.sort(key=lambda d: d.get(field, ""), reverse=(direction == -1))
        for doc in matches:
            copy = dict(doc)
            if projection and projection.get("_id") == 0:
                copy.pop("_id", None)
            return copy
        return None

    def insert_one(self, doc: Dict[str, Any]):
        for field in self._unique_fields:
            if any(existing.get(field) == doc.get(field) for existing in self._docs):
                from pymongo.errors import DuplicateKeyError

                raise DuplicateKeyError(f"Duplicate {field}")
        self._docs.append(dict(doc))

    def update_one(self, query: Dict[str, Any], update: Dict[str, Any]):
        modified = 0
        for doc in self._docs:
            if self._matches(doc, query):
                for k, v in update.get("$set", {}).items():
                    doc[k] = v
                modified = 1
                break

        class _Result:
            modified_count = modified

        return _Result()

    def update_many(self, query: Dict[str, Any], update: Dict[str, Any]):
        for doc in self._docs:
            if self._matches(doc, query):
                for k, v in update.get("$set", {}).items():
                    doc[k] = v

    def find(self, query: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, int]] = None):
        query = query or {}
        results = [
            {k: v for k, v in d.items() if not (projection and projection.get("_id") == 0 and k == "_id")}
            for d in self._docs
            if self._matches(d, query)
        ]

        class _Cursor(list):
            def sort(self, field, direction=1):
                rev = direction == -1
                return _Cursor(sorted(self, key=lambda x: x.get(field, ""), reverse=rev))

            def limit(self, n):
                return _Cursor(self[:n])

        return _Cursor(results)

    def delete_one(self, query: Dict[str, Any]):
        for idx, d in enumerate(self._docs):
            if self._matches(d, query):
                self._docs.pop(idx)
                return type("DelRes", (), {"deleted_count": 1})()
        return type("DelRes", (), {"deleted_count": 0})()

    def count_documents(self, query: Dict[str, Any]) -> int:
        return sum(1 for doc in self._docs if self._matches(doc, query))


class InMemoryDB:
    def __init__(self) -> None:
        self.users = InMemoryCollection(unique_fields=["email"])
        self.refresh_sessions = InMemoryCollection(unique_fields=["token_hash"])
        self.student_profiles = InMemoryCollection(unique_fields=["user_id"])
        self.skill_evidence = InMemoryCollection()
        self.resumes = InMemoryCollection()
        self.assessment_attempts = InMemoryCollection()
        self.interview_sessions = InMemoryCollection()
        self.competency_snapshots = InMemoryCollection()


def _build_test_client(monkeypatch) -> tuple[TestClient, InMemoryDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    from app.core.config import get_settings

    get_settings.cache_clear()
    fake_db = InMemoryDB()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def test_argon2id_hashing_and_verification() -> None:
    hashed = hash_password("SecurePass#2026")
    assert hashed.startswith("$argon2id$")
    assert verify_password("SecurePass#2026", hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_register_login_refresh_logout_and_isolation(monkeypatch) -> None:
    client, _ = _build_test_client(monkeypatch)

    # 1. Register user A
    reg_a = client.post(
        "/api/v1/auth/register",
        json={
            "email": "studentA@kharizent.edu",
            "password": "Password123!",
            "full_name": "Aarav Sharma",
        },
    )
    assert reg_a.status_code == 201
    tokens_a = reg_a.json()
    assert tokens_a["user"]["role"] == "student"
    assert tokens_a["user"]["onboarding_completed"] is False

    # 2. Duplicate registration rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "studentA@kharizent.edu",
            "password": "Password123!",
            "full_name": "Duplicate",
        },
    )
    assert dup.status_code == 409

    # 3. Invalid login rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "studentA@kharizent.edu", "password": "Incorrect!"},
    )
    assert bad_login.status_code == 401

    # 4. Unauthorized access rejected
    assert client.get("/api/v1/profile/me").status_code == 401

    # 5. Complete onboarding for User A
    headers_a = {"Authorization": f"Bearer {tokens_a['access_token']}"}
    onboard = client.put(
        "/api/v1/profile/onboarding",
        headers=headers_a,
        json={
            "institution": "National Institute of Technology",
            "degree": "B.Tech",
            "branch_or_major": "Computer Science",
            "graduation_year": 2027,
            "target_role_slug": "backend-engineer",
            "career_interests": ["Backend Systems", "AI Engineering"],
            "self_reported_skills": ["Python", "FastAPI", "SQL"],
            "weekly_learning_hours": 12,
            "learning_preference": "hands_on",
            "ai_processing_consent": True,
        },
    )
    assert onboard.status_code == 200
    assert onboard.json()["onboarding_completed"] is True
    assert onboard.json()["target_role_slug"] == "backend-engineer"

    # 6. Dashboard empty state reflects real zero evidence
    dash_a = client.get("/api/v1/profile/dashboard-state", headers=headers_a)
    assert dash_a.status_code == 200
    dash_payload = dash_a.json()
    assert dash_payload["claimed_skills_count"] == 3
    assert dash_payload["verified_skills_count"] == 0
    assert dash_payload["has_sufficient_evidence"] is False
    assert len(dash_payload["empty_state_guidance"]) >= 2

    # 7. Register User B and verify complete profile isolation
    reg_b = client.post(
        "/api/v1/auth/register",
        json={
            "email": "studentB@kharizent.edu",
            "password": "Password456!",
            "full_name": "Diya Nair",
        },
    )
    assert reg_b.status_code == 201
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
    prof_b = client.get("/api/v1/profile/me", headers=headers_b).json()
    assert prof_b["email"] == "studentb@kharizent.edu"
    assert prof_b["onboarding_completed"] is False
    assert prof_b["self_reported_skills"] == []

    # 8. Refresh rotation & logout revocation
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_a["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    new_refresh = refresh_resp.json()["refresh_token"]
    assert new_refresh != tokens_a["refresh_token"]

    # Old refresh token must now be invalid
    reuse_old = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_a["refresh_token"]},
    )
    assert reuse_old.status_code == 401

    # Logout revokes new refresh token
    logout_resp = client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert logout_resp.status_code == 200
    assert logout_resp.json()["revoked"] is True
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code
        == 401
    )


def test_seeded_demo_credentials_pass_login_validation_and_authenticate(monkeypatch) -> None:
    import pytest
    from pydantic import ValidationError
    from app.schemas.auth import LoginRequest
    from scripts.seed_local_demo import (
        DEMO_EMAIL,
        DEMO_NAME,
        DEMO_PASSWORD_HINT,
        validate_demo_credentials_with_api_schema,
    )

    assert DEMO_EMAIL == "demo.student@kharizent-demo.com"
    validated = validate_demo_credentials_with_api_schema()
    assert validated.email == DEMO_EMAIL

    # Strict EmailStr validation must still reject reserved .local domains
    with pytest.raises(ValidationError):
        LoginRequest(email="demo.student@kharizent.local", password=DEMO_PASSWORD_HINT)

    client, fake_db = _build_test_client(monkeypatch)
    fake_db.users.insert_one(
        {
            "id": "demo-u-1",
            "email": DEMO_EMAIL,
            "full_name": DEMO_NAME,
            "password_hash": hash_password(DEMO_PASSWORD_HINT),
            "role": "student",
            "is_active": True,
            "onboarding_completed": True,
            "created_at": "2026-12-18T12:00:00+00:00",
            "updated_at": "2026-12-18T12:00:00+00:00",
        }
    )
    fake_db.student_profiles.insert_one(
        {
            "user_id": "demo-u-1",
            "email": DEMO_EMAIL,
            "full_name": DEMO_NAME,
            "onboarding_completed": True,
            "target_role_slug": "python-developer",
            "self_reported_skills": ["Python"],
            "created_at": "2026-12-18T12:00:00+00:00",
            "updated_at": "2026-12-18T12:00:00+00:00",
        }
    )

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD_HINT},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["user"]["email"] == DEMO_EMAIL
    assert body["user"]["onboarding_completed"] is True
    assert body["access_token"]

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    assert client.get("/api/v1/profile/me", headers=headers).status_code == 200
    assert client.get("/api/v1/profile/dashboard-state", headers=headers).status_code == 200
