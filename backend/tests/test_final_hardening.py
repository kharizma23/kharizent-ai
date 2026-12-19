"""
Comprehensive regression tests for Final Product Completion & Quality Hardening:
- CodeArena (102 original problems, 17 topics, search/filter/sort/paginate, progress, strict status integrity, import validation)
- Career Copilot (exact counts top-3/top-5, learning-plan intent, multi-intent, structured headings)
- InterviewLab (evasive, keyboard-mash, irrelevant, repeated-word, copied-question, substantive, historical audit)
- GrowthPulse (anti-inflation for repeated projects, no fake resume baseline, unavailable coding execution != 0)
- PathForge (topological prerequisite ordering, weekly hours recalc, CodeArena links, honest mastery rules)
- Health / Gemini live verification status separation
"""

from fastapi.testclient import TestClient

from app.algorithms.pathforge import generate_adaptive_roadmap
from app.api.v1 import health as health_api
from app.core.config import get_settings
from app.main import create_app
from app.security.dependencies import get_db
from app.services.codearena_data import BUILTIN_CODEARENA_PROBLEMS, CODEARENA_TOPICS, validate_builtin_catalog
from scripts.audit_and_correct_interviews import audit_interviews
from tests.test_full_pipeline import FullPipelineDB


def _setup_app(monkeypatch, *, gemini_key: str = "") -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("GEMINI_API_KEY", gemini_key)
    get_settings.cache_clear()
    health_api._LAST_AI_CHECK.update(
        {
            "connectivity_verified": None,
            "last_verified_at": None,
            "verification_message": None,
        }
    )
    fake_db = FullPipelineDB()
    fake_db._setup()
    # Support update_many for audit script testing
    for col in (fake_db.skill_evidence,):
        def _update_many(query, update, _col=col):
            cnt = 0
            for doc in _col._docs:
                matched = True
                for k, v in query.items():
                    if "." in k:
                        parts = k.split(".")
                        cur = doc
                        for p in parts:
                            cur = cur.get(p) if isinstance(cur, dict) else None
                        if cur != v:
                            matched = False
                            break
                    elif doc.get(k) != v:
                        matched = False
                        break
                if matched:
                    for uk, uv in update.get("$set", {}).items():
                        doc[uk] = uv
                    cnt += 1
            return type("UpdRes", (), {"modified_count": cnt})()
        col.update_many = _update_many
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def _register_and_onboard(client: TestClient, email: str, *, weekly_hours: int = 8) -> tuple[str, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "Hardening QA"},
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
            "target_role_slug": "python-developer",
            "career_interests": ["Backend Systems"],
            "self_reported_skills": ["Python", "Data Structures & Algorithms", "SQL & Relational Databases"],
            "weekly_learning_hours": weekly_hours,
            "learning_preference": "hands_on",
            "ai_processing_consent": False,
        },
    )
    assert onb.status_code == 200
    return uid, headers


def test_codearena_catalog_filters_progress_integrity_and_import(monkeypatch) -> None:
    meta = validate_builtin_catalog()
    assert meta["count"] == 102
    assert len(CODEARENA_TOPICS) == 17
    assert len({p["id"] for p in BUILTIN_CODEARENA_PROBLEMS}) == 102

    client, _ = _setup_app(monkeypatch)
    _, headers = _register_and_onboard(client, "codearena_qa@kharizent.edu")

    # Search, filter, paginate
    res = client.get(
        "/api/v1/codearena/problems",
        headers=headers,
        params={"topic": "Graphs", "difficulty": "Hard", "page": 1, "page_size": 10},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["execution_enabled"] is False
    assert body["total_catalog_count"] == 102
    assert body["filtered_count"] == 2
    assert all(p["topic"] == "Graphs" and p["difficulty"] == "Hard" for p in body["problems"])

    # Draft save, bookmark, revision, self_completed — must NOT award verified ProofVault competency
    upd = client.put(
        "/api/v1/codearena/problems/arr-01/progress",
        headers=headers,
        json={
            "draft_code": "def pair_sum_indices(nums, target):\n    return []\n",
            "bookmarked": True,
            "status": "self_completed",
            "increment_revision": True,
            "viewed_solution": True,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["grants_verified_competency"] is False
    assert upd.json()["progress"]["status"] == "self_completed"
    assert upd.json()["progress"]["revision_count"] == 1

    # Client cannot self-award system_verified
    bad_status = client.put(
        "/api/v1/codearena/problems/arr-01/progress",
        headers=headers,
        json={"status": "system_verified"},
    )
    assert bad_status.status_code == 422

    # Opening/completing CodeArena must leave ProofVault verified count at 0
    dash = client.get("/api/v1/profile/dashboard-state", headers=headers).json()
    assert dash["verified_skills_count"] == 0

    # Recommendations + progress summary
    recs = client.get("/api/v1/codearena/recommendations", headers=headers, params={"limit": 5})
    assert recs.status_code == 200
    assert len(recs.json()["recommendations"]) == 5

    prog = client.get("/api/v1/codearena/progress", headers=headers).json()
    assert prog["self_completed_count"] == 1
    assert prog["system_verified_count"] == 0
    assert prog["bookmarked_count"] == 1
    assert prog["total_revisions"] == 1

    # Import pack validation rejects duplicates and invalid Python syntax
    val = client.post(
        "/api/v1/codearena/import/validate",
        headers=headers,
        json={
            "problems": [
                BUILTIN_CODEARENA_PROBLEMS[0],  # duplicate
                {
                    "id": "bad-syn-1",
                    "slug": "bad-syn-1",
                    "title": "Bad Syntax Problem Sample",
                    "topic": "Arrays",
                    "skill_id": "dsa",
                    "difficulty": "Easy",
                    "problem_statement": "A valid length problem statement for syntax rejection test.",
                    "constraints": ["1 <= n <= 10"],
                    "examples": [{"input": "x=1", "output": "1"}],
                    "hints": ["Fix syntax"],
                    "entry_function": "solve",
                    "starter_code": "def solve(x):\n    return x\n",
                    "reference_solution": "def solve(x)\n    return x",
                    "solution_explanation": "Broken syntax solution should be rejected safely.",
                    "time_complexity": "O(1)",
                    "space_complexity": "O(1)",
                },
            ]
        },
    )
    assert val.status_code == 200
    assert val.json()["valid_count"] == 0
    assert val.json()["rejected_count"] == 2


def test_copilot_exact_counts_learning_plan_and_multi_intent(monkeypatch) -> None:
    client, _ = _setup_app(monkeypatch)
    _, headers = _register_and_onboard(client, "copilot_counts@kharizent.edu", weekly_hours=10)

    r_top3 = client.post(
        "/api/v1/intelligence/copilot",
        headers=headers,
        json={"question": "What are my top three skill gaps?"},
    ).json()
    assert r_top3["requested_count"] == 3
    assert "### Priority Skill Gaps" in r_top3["answer"]
    assert "1. **" in r_top3["answer"] and "3. **" in r_top3["answer"]
    assert "4. **" not in r_top3["answer"]

    r_top5 = client.post(
        "/api/v1/intelligence/copilot",
        headers=headers,
        json={"question": "Show top 5 career roles matching my profile"},
    ).json()
    assert r_top5["requested_count"] == 5
    assert "### Top 5 Career Roles" in r_top5["answer"]
    assert "5. **" in r_top5["answer"]
    assert "6. **" not in r_top5["answer"]

    r_plan = client.post(
        "/api/v1/intelligence/copilot",
        headers=headers,
        json={"question": "Give me a weekly learning plan and check my readiness and skill gaps"},
    ).json()
    assert "learning_plan" in r_plan["detected_intents"]
    assert "readiness" in r_plan["detected_intents"]
    assert "skill_gaps" in r_plan["detected_intents"]
    assert "### Personalized Learning Plan" in r_plan["answer"]
    assert "Prerequisites:" in r_plan["answer"]
    assert "Verification Checkpoint:" in r_plan["answer"]
    assert "10h/week" in r_plan["answer"]


def test_interview_guard_all_non_substantive_cases_and_historical_audit(monkeypatch) -> None:
    client, fake_db = _setup_app(monkeypatch)
    uid, headers = _register_and_onboard(client, "iv_audit@kharizent.edu")

    sess = client.post(
        "/api/v1/interviews/start",
        headers=headers,
        json={"interview_type": "technical", "target_role_slug": "python-developer"},
    ).json()
    q0 = sess["questions"][0]["prompt"]

    bad_answers = [
        ("evasive", "I don't know, please skip this question right now."),
        ("keyboard_mash", "asdfghjkl zxcvbnm qwertyuiop aaaaaaaaa"),
        ("irrelevant", "Yesterday I cooked delicious tomato pasta with fresh basil and watched a football match."),
        ("repeated_words", "python python python api api api test test test sql sql sql"),
        ("copied_question", q0),
    ]
    for label, text in bad_answers:
        res = client.post(
            f"/api/v1/interviews/{sess['id']}/answer",
            headers=headers,
            json={"question_index": 0, "answer_text": text},
        )
        assert res.status_code == 200, label
        ev = res.json()["evaluation"]
        assert ev["overall_score"] == 0.0, f"{label} should score 0.0, got {ev['overall_score']}"
        assert ev["evaluation_mode"] == "non_responsive_guard", label
        assert ev["contributes_verified_evidence"] is False, label

    # Substantive answer scores positively with criterion-wise feedback
    good = client.post(
        f"/api/v1/interviews/{sess['id']}/answer",
        headers=headers,
        json={
            "question_index": 0,
            "answer_text": (
                "First, in my FastAPI project I separated authentication middleware, Pydantic schema "
                "validation, and database repository layers. For example, invalid payloads return "
                "structured HTTP 422 responses while JWT verification runs inside dependencies, and "
                "I verified error handling with automated Pytest tests."
            ),
        },
    ).json()["evaluation"]
    assert good["overall_score"] > 50.0
    assert good["is_substantive"] is True
    assert "criterion_feedback" in good and len(good["criterion_feedback"]) == 6

    # Simulate a legacy flawed historical session & evidence doc, then audit non-destructively
    legacy_sid = "legacy-iv-session-1"
    fake_db.interview_sessions.insert_one(
        {
            "id": legacy_sid,
            "user_id": uid,
            "interview_type": "technical",
            "target_role_slug": "python-developer",
            "target_role_title": "Python Developer",
            "overall_score": 46.7,
            "responses": [
                {
                    "question_index": 0,
                    "question_prompt": q0,
                    "answer_text": "I don't know, skip this question please.",
                    "evaluation": {"overall_score": 46.7, "evaluation_mode": "deterministic_rubric"},
                }
            ],
        }
    )
    fake_db.skill_evidence.insert_one(
        {
            "id": "legacy-iv-ev-1",
            "user_id": uid,
            "skill_id": "rest-apis",
            "skill_name": "REST API Design",
            "evidence_source": "Interview-supported",
            "proficiency_score": 47,
            "is_verified_source": True,
            "applies_to_technical_competency": True,
            "artifact_title": "Legacy InterviewLab REST API",
            "source_metadata": {"session_id": legacy_sid, "question_index": 0},
        }
    )

    dry = audit_interviews(fake_db, apply_changes=False)
    assert dry["invalid_responses_found"] == 1
    assert dry["sessions_updated"] == 0

    applied = audit_interviews(fake_db, apply_changes=True)
    assert applied["invalid_responses_found"] == 1
    assert applied["sessions_updated"] == 1
    assert applied["evidence_records_flagged"] == 1

    # Original record preserved with audit trail (never deleted)
    saved_sess = fake_db.interview_sessions.find_one({"id": legacy_sid})
    assert saved_sess["original_overall_score"] == 46.7
    assert saved_sess["overall_score"] == 0.0
    assert saved_sess["responses"][0]["original_evaluation"]["overall_score"] == 46.7
    assert len(saved_sess["responses"][0]["audit_corrections"]) == 1

    saved_ev = fake_db.skill_evidence.find_one({"id": "legacy-iv-ev-1"})
    assert saved_ev is not None
    assert saved_ev["applies_to_technical_competency"] is False
    assert saved_ev["is_verified_source"] is False
    assert saved_ev["audit_status"] == "invalidated_by_interview_guard"


def test_growthpulse_anti_inflation_pathforge_and_ai_diagnostics(monkeypatch) -> None:
    client, _ = _setup_app(monkeypatch, gemini_key="fake-key-for-test-only")
    uid, headers = _register_and_onboard(client, "gp_pf@kharizent.edu", weekly_hours=5)

    # Add identical unverified project TWICE -> must NOT inflate resume_and_projects score!
    for _ in range(2):
        res = client.post(
            "/api/v1/twin/evidence",
            headers=headers,
            json={
                "skill_name": "Python",
                "evidence_source": "Project-supported",
                "proficiency_score": 55,
                "artifact_title": "Duplicate Portfolio Project",
                "description": "Same project submitted repeatedly to test deduplication.",
            },
        )
        assert res.status_code == 201

    gp = client.get("/api/v1/intelligence/growthpulse", headers=headers).json()
    comps = {c["key"]: c["score"] for c in gp["components"]}
    assert comps["resume_and_projects"] == 8.0  # 1 unique project = 8 pts (NOT 40 + 30 fake resume!)
    assert comps["problem_solving_coding"] is None  # missing coding != 0%
    assert gp["unique_project_claims_count"] == 1
    assert gp["raw_project_claims_count"] == 2

    # PathForge prerequisite order & weekly availability recalculation
    rm_5h = generate_adaptive_roadmap(
        user_id=uid,
        target_role_slug="backend-engineer",
        career_interests=["Backend"],
        self_reported_skills=["Python", "FastAPI"],
        evidence_docs=[],
        weekly_learning_hours=5,
        learning_preference="hands_on",
    )
    rm_10h = generate_adaptive_roadmap(
        user_id=uid,
        target_role_slug="backend-engineer",
        career_interests=["Backend"],
        self_reported_skills=["Python", "FastAPI"],
        evidence_docs=[],
        weekly_learning_hours=10,
        learning_preference="hands_on",
    )
    order_ids = [m["skill_id"] for m in rm_5h["milestones"]]
    assert order_ids.index("python") < order_ids.index("fastapi")
    assert order_ids.index("python") < order_ids.index("rest-apis")
    assert rm_5h["estimated_weeks_to_target"] > rm_10h["estimated_weeks_to_target"]
    assert all("practice_problems" in m for m in rm_5h["milestones"])
    assert "ProofVault project artifact" not in rm_5h["milestones"][0]["verification_checkpoint"]

    # Health diagnostics differentiate configured vs verified_live
    h1 = client.get("/api/v1/health").json()
    assert h1["ai"]["configured"] is True
    assert h1["ai"]["status"] == "configured"
    assert h1["ai"]["connectivity_verified"] is None

    monkeypatch.setattr(
        "app.ai.gemini_client.GeminiProvider.verify_connectivity",
        lambda self: {"connected": True, "status": "connected", "message": "Gemini live ping succeeded."},
    )
    v = client.post("/api/v1/health/ai/verify").json()
    assert v["status"] == "verified_live"
    assert v["connectivity_verified"] is True
    assert v["last_verified_at"] is not None
