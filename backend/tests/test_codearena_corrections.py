"""
Targeted regression tests for CodeArena functional corrections:
1. Accurate problem-to-skill recommendation mapping.
2. No unrelated REST API / SQL / FastAPI / Testing recommendations on coding puzzles.
3. Self-completed status persistence & atomic field-level updates.
4. Revision logging after self-completion preserves status.
5. Draft saving & explicit attempted requests after self-completion never downgrade status.
6. Bookmark, hint reveal ($max), and solution view updates never downgrade status.
7. User-isolated progress records and counters.
8. Zero false verified ProofVault evidence.
9. Accurate attempted vs self-completed vs system-verified counters.
10. 102 unique problems with 34/34/34 difficulty split preserved & 404 on invalid ID.
11. PathForge omits CodeArena practice problems for non-coding skill gaps.
"""

from collections import Counter

from fastapi.testclient import TestClient

from app.algorithms.pathforge import generate_adaptive_roadmap
from app.core.config import get_settings
from app.main import create_app
from app.security.dependencies import get_db
from app.services.codearena_data import BUILTIN_CODEARENA_PROBLEMS, CODEARENA_TOPICS
from tests.test_full_pipeline import FullPipelineDB


def _setup(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def _create_user(client: TestClient, email: str, role_slug: str = "python-developer") -> tuple[str, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "CA Regression User"},
    )
    assert reg.status_code == 201
    uid = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    onb = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "NIT QA",
            "degree": "B.Tech",
            "branch_or_major": "Computer Science",
            "graduation_year": 2027,
            "target_role_slug": role_slug,
            "career_interests": ["Backend Systems"],
            "self_reported_skills": ["Python", "Data Structures & Algorithms", "REST API Design"],
            "weekly_learning_hours": 8,
            "learning_preference": "hands_on",
            "ai_processing_consent": False,
        },
    )
    assert onb.status_code == 200
    return uid, headers


def test_recommendation_mapping_excludes_unrelated_rest_api_gaps(monkeypatch) -> None:
    client, _ = _setup(monkeypatch)
    uid, headers = _create_user(client, "rec_map@kharizent.edu", role_slug="python-developer")

    # Seed REST API 0% (huge gap!) and DSA 0% + Python 50%
    sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers,
        json={
            "track": "technical",
            "answers": {"tech-5": 0, "tech-7": 0, "tech-1": 2},
            "duration_seconds": 60,
        },
    )
    assert sub.status_code == 200

    res = client.get("/api/v1/codearena/recommendations", headers=headers, params={"limit": 20})
    assert res.status_code == 200
    body = res.json()
    recs = body["recommendations"]
    non_coding = body["non_coding_gap_suggestions"]

    assert len(recs) == 20
    # NONE of the coding recommendations may falsely cite REST API Design, SQL, FastAPI, or Testing
    for rec in recs:
        reason = rec["reason"]
        assert "REST API Design" not in reason, f"Bad mapping on {rec}"
        assert "SQL & Relational" not in reason, f"Bad mapping on {rec}"
        assert "FastAPI" not in reason, f"Bad mapping on {rec}"
        assert "Automated Software Testing" not in reason, f"Bad mapping on {rec}"
        assert reason.startswith("Supports practice for "), f"Must not claim 'Closes gap': {reason}"
        assert rec["matched_skill_id"] in {"dsa", "python", "oop", "ml"}

    # Non-coding REST API gap is cleanly redirected to PathForge / Technical Assessments
    non_coding_ids = {item["skill_id"] for item in non_coding}
    assert "rest-apis" in non_coding_ids

    # PathForge must also never attach string/hash puzzles to non-coding skills
    rm = generate_adaptive_roadmap(
        user_id=uid,
        target_role_slug="backend-engineer",
        career_interests=["Backend"],
        self_reported_skills=["Python", "REST API Design", "SQL & Relational Databases", "FastAPI"],
        evidence_docs=[],
        weekly_learning_hours=8,
        learning_preference="hands_on",
    )
    by_sid = {m["skill_id"]: m for m in rm["milestones"]}
    assert by_sid["rest-apis"]["practice_problems"] == []
    assert by_sid["sql"]["practice_problems"] == []
    assert by_sid["fastapi"]["practice_problems"] == []
    assert len(by_sid["python"]["practice_problems"]) >= 1
    assert len(by_sid["dsa"]["practice_problems"]) >= 1


def test_self_completed_atomic_persistence_no_downgrade_isolation_and_counters(monkeypatch) -> None:
    client, _ = _setup(monkeypatch)
    _, h_a = _create_user(client, "ca_user_a@kharizent.edu")
    _, h_b = _create_user(client, "ca_user_b@kharizent.edu")

    # 1. Catalog invariants preserved
    assert len(BUILTIN_CODEARENA_PROBLEMS) == 102
    assert len(CODEARENA_TOPICS) == 17
    assert len({p["id"] for p in BUILTIN_CODEARENA_PROBLEMS}) == 102
    assert dict(Counter(p["difficulty"] for p in BUILTIN_CODEARENA_PROBLEMS)) == {
        "Easy": 34,
        "Medium": 34,
        "Hard": 34,
    }

    # 2. Invalid problem ID returns 404 cleanly
    assert client.get("/api/v1/codearena/problems/does-not-exist", headers=h_a).status_code == 404

    # 3. Initial draft save moves unattempted -> attempted
    r1 = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"draft_code": "def is_clean_palindrome(s):\n    return True\n"},
    )
    assert r1.status_code == 200
    assert r1.json()["progress"]["status"] == "attempted"

    # 4. Mark Self-Completed persists cleanly
    r2 = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"status": "self_completed", "notes": "Two-pointer O(1) space"},
    )
    assert r2.status_code == 200
    assert r2.json()["progress"]["status"] == "self_completed"
    assert r2.json()["grants_verified_competency"] is False

    # 5. Follow-up Revision, Draft Save, Explicit 'attempted', Bookmark, Hint, Solution must NOT downgrade status!
    r_rev = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"increment_revision": True},
    )
    assert r_rev.json()["progress"]["status"] == "self_completed"
    assert r_rev.json()["progress"]["revision_count"] == 1

    r_draft = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"draft_code": "def is_clean_palindrome(s):\n    c=''.join(x.lower() for x in s if x.isalnum()); return c==c[::-1]\n"},
    )
    assert r_draft.json()["progress"]["status"] == "self_completed"

    r_downgrade = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"status": "attempted"},
    )
    assert r_downgrade.json()["status_preserved"] is True
    assert r_downgrade.json()["progress"]["status"] == "self_completed"

    r_bm = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"bookmarked": True},
    )
    assert r_bm.json()["progress"]["status"] == "self_completed"
    assert r_bm.json()["progress"]["bookmarked"] is True

    r_hint = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"hints_revealed": 2},
    )
    assert r_hint.json()["progress"]["status"] == "self_completed"
    assert r_hint.json()["progress"]["hints_revealed"] == 2

    # Hint reveal with smaller number must NOT shrink revealed hints ($max semantics)
    r_hint_lower = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"hints_revealed": 1},
    )
    assert r_hint_lower.json()["progress"]["hints_revealed"] == 2

    r_sol = client.put(
        "/api/v1/codearena/problems/str-01/progress",
        headers=h_a,
        json={"viewed_solution": True},
    )
    assert r_sol.json()["progress"]["status"] == "self_completed"
    assert r_sol.json()["progress"]["viewed_solution"] is True

    # Add a second attempted-only problem to verify counters distinctly
    assert (
        client.put(
            "/api/v1/codearena/problems/arr-01/progress",
            headers=h_a,
            json={"draft_code": "def pair_sum_indices(nums, target): return []\n", "status": "attempted"},
        ).status_code
        == 200
    )

    # 6. Verify detail endpoint & counters for User A
    det = client.get("/api/v1/codearena/problems/str-01", headers=h_a).json()["problem"]["user_progress"]
    assert det["status"] == "self_completed"
    assert det["bookmarked"] is True
    assert det["revision_count"] == 1
    assert det["hints_revealed"] == 2
    assert det["viewed_solution"] is True
    assert det["notes"] == "Two-pointer O(1) space"

    prog_a = client.get("/api/v1/codearena/progress", headers=h_a).json()
    assert prog_a["self_completed_count"] == 1
    assert prog_a["attempted_count"] == 1
    assert prog_a["system_verified_count"] == 0
    assert prog_a["bookmarked_count"] == 1
    assert prog_a["total_revisions"] == 1

    # 7. Verify strict user isolation for User B
    prog_b = client.get("/api/v1/codearena/progress", headers=h_b).json()
    assert prog_b["self_completed_count"] == 0
    assert prog_b["attempted_count"] == 0
    assert prog_b["bookmarked_count"] == 0
    det_b = client.get("/api/v1/codearena/problems/str-01", headers=h_b).json()["problem"]["user_progress"]
    assert det_b["status"] == "unattempted"
    assert det_b["draft_code"] is None

    # 8. Zero false verified ProofVault competency!
    dash_a = client.get("/api/v1/profile/dashboard-state", headers=h_a).json()
    assert dash_a["verified_skills_count"] == 0
    assert client.get("/api/v1/twin/evidence", headers=h_a).json() == []
