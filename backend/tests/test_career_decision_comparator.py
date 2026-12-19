"""
Focused regression tests for FutureLab Career Decision Comparator:
- Deterministic calculations matching existing FutureLab engine
- Ranking by compatibility gain per user-estimated learning hour
- Zero-hour, no-improvement, invalid proficiency/hours, and unknown skill handling
- Tied scenarios share rank #1 with explicit tie explanation
- Target role changes alter calculated compatibility gains
- Strict non-mutation of ProofVault, readiness, and competency snapshots
"""

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.security.dependencies import get_db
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


def _register_and_onboard(client: TestClient, email: str) -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "Comparator QA"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert (
        client.put(
            "/api/v1/profile/onboarding",
            headers=headers,
            json={
                "country": "India",
                "institution": "NIT QA",
                "degree": "B.Tech",
                "branch_or_major": "CS",
                "graduation_year": 2027,
                "target_role_slug": "backend-engineer",
                "career_interests": ["Backend Systems"],
                "self_reported_skills": ["Python", "SQL & Relational Databases"],
                "weekly_learning_hours": 10,
                "learning_preference": "hands_on",
                "ai_processing_consent": False,
            },
        ).status_code
        == 200
    )
    return headers


def test_comparator_matches_futurelab_ranks_gain_per_hour_and_is_non_mutating(monkeypatch) -> None:
    client, _ = _setup(monkeypatch)
    headers = _register_and_onboard(client, "comp_qa@kharizent.edu")

    before_ev = client.get("/api/v1/twin/evidence", headers=headers).json()
    before_hist = client.get("/api/v1/twin/history", headers=headers).json()
    before_twin = client.get("/api/v1/twin/me", headers=headers, params={"target_role": "backend-engineer"}).json()

    # Cross-check single-scenario compatibility against existing /twin/futurelab/simulate
    sim_py = client.post(
        "/api/v1/twin/futurelab/simulate",
        headers=headers,
        json={"target_role_slug": "backend-engineer", "hypothetical_skills": {"python": 90}},
    ).json()

    comp_res = client.post(
        "/api/v1/twin/futurelab/compare",
        headers=headers,
        json={
            "target_role_slug": "backend-engineer",
            "scenarios": [
                {"scenario_label": "Scenario A", "skill_id": "python", "target_proficiency": 90, "estimated_learning_hours": 40},
                {"scenario_label": "Scenario B", "skill_id": "rest-apis", "target_proficiency": 85, "estimated_learning_hours": 5},
                {"scenario_label": "Scenario C", "skill_id": "react", "target_proficiency": 90, "estimated_learning_hours": 10},
            ],
        },
    )
    assert comp_res.status_code == 200
    data = comp_res.json()
    assert data["is_hypothetical"] is True
    assert data["mutated_records"] is False
    assert data["is_tie"] is False

    by_label = {s["scenario_label"]: s for s in data["scenarios"]}
    assert by_label["Scenario A"]["simulated_role_compatibility"] == sim_py["simulated_compatibility"]
    assert by_label["Scenario A"]["current_role_compatibility"] == sim_py["baseline_compatibility"]
    # Scenario B (rest-apis in 5h) should have much higher gain/hour than Scenario A (40h)
    assert data["scenarios"][0]["scenario_label"] == "Scenario B"
    assert data["scenarios"][0]["rank"] == 1
    # Scenario C (react) is not a weighted backend-engineer benchmark -> 0 gain
    assert by_label["Scenario C"]["compatibility_gain_pts"] == 0.0
    assert by_label["Scenario C"]["is_role_requirement"] is False

    # Verify explainable reasoning fields populated
    exp = data["explainable_reasoning"]
    assert "Scenario B" in exp["why_ranked_first"]
    assert "REST API Design" in exp["requirements_addressed"]
    assert "ProofVault" in exp["validation_plan"]

    # Target role change alters gains (react becomes relevant on full-stack-developer!)
    fs = client.post(
        "/api/v1/twin/futurelab/compare",
        headers=headers,
        json={
            "target_role_slug": "full-stack-developer",
            "scenarios": [
                {"scenario_label": "Scenario C", "skill_id": "react", "target_proficiency": 90, "estimated_learning_hours": 10},
            ],
        },
    ).json()
    assert fs["scenarios"][0]["compatibility_gain_pts"] > 0.0

    # Strict non-mutation checks
    after_ev = client.get("/api/v1/twin/evidence", headers=headers).json()
    after_hist = client.get("/api/v1/twin/history", headers=headers).json()
    after_twin = client.get("/api/v1/twin/me", headers=headers, params={"target_role": "backend-engineer"}).json()
    assert after_ev == before_ev
    assert after_hist == before_hist
    assert after_twin["readiness_index"] == before_twin["readiness_index"]
    assert after_twin["competencies"] == before_twin["competencies"]


def test_comparator_ties_zero_hours_no_improvement_and_validation_errors(monkeypatch) -> None:
    client, _ = _setup(monkeypatch)
    headers = _register_and_onboard(client, "comp_edge@kharizent.edu")

    # Tied identical scenarios share rank #1
    tie_res = client.post(
        "/api/v1/twin/futurelab/compare",
        headers=headers,
        json={
            "target_role_slug": "backend-engineer",
            "scenarios": [
                {"scenario_label": "S1", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 10},
                {"scenario_label": "S2", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 10},
            ],
        },
    )
    assert tie_res.status_code == 200
    tie = tie_res.json()
    assert tie["is_tie"] is True
    assert set(tie["recommended_scenario_labels"]) == {"S1", "S2"}
    assert all(s["rank"] == 1 and s["is_tied_top"] is True for s in tie["scenarios"])

    # Zero learning hours must never divide by zero and must be excluded from ranking
    zero_res = client.post(
        "/api/v1/twin/futurelab/compare",
        headers=headers,
        json={
            "target_role_slug": "backend-engineer",
            "scenarios": [
                {"scenario_label": "ZeroH", "skill_id": "python", "target_proficiency": 90, "estimated_learning_hours": 0},
            ],
        },
    )
    assert zero_res.status_code == 200
    assert "Infinity" not in zero_res.text and "NaN" not in zero_res.text
    zero_data = zero_res.json()
    assert zero_data["scenarios"][0]["gain_per_hour"] is None
    assert zero_data["scenarios"][0]["rank"] is None
    assert zero_data["scenarios"][0]["is_tied_top"] is False
    assert zero_data["scenarios"][0]["compatibility_gain_pts"] > 0.0
    assert zero_data["recommended_scenario_labels"] == []
    assert "Positive study-hour estimates are required" in zero_data["decision_summary"]

    # Invalid proficiency (>100), negative hours, unknown skill rejected with 422
    assert (
        client.post(
            "/api/v1/twin/futurelab/compare",
            headers=headers,
            json={
                "target_role_slug": "backend-engineer",
                "scenarios": [{"skill_id": "python", "target_proficiency": 120, "estimated_learning_hours": 10}],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/twin/futurelab/compare",
            headers=headers,
            json={
                "target_role_slug": "backend-engineer",
                "scenarios": [{"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": -5}],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/twin/futurelab/compare",
            headers=headers,
            json={
                "target_role_slug": "backend-engineer",
                "scenarios": [{"skill_id": "totally-fake-skill", "target_proficiency": 80, "estimated_learning_hours": 10}],
            },
        ).status_code
        == 422
    )


def test_comparator_bug30_zero_hour_exclusion_ties_and_non_finite_rejection(monkeypatch) -> None:
    import math
    import pytest
    from app.algorithms.twin_engine import compare_career_decisions

    client, _ = _setup(monkeypatch)
    headers = _register_and_onboard(client, "comp_bug30@kharizent.edu")

    before_ev = client.get("/api/v1/twin/evidence", headers=headers).json()
    before_hist = client.get("/api/v1/twin/history", headers=headers).json()

    # 1. Preserved tie ranking: #1, #1, #3 for positive-hour scenarios
    tie3 = client.post(
        "/api/v1/twin/futurelab/compare",
        headers=headers,
        json={
            "target_role_slug": "backend-engineer",
            "scenarios": [
                {"scenario_label": "S1", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 10},
                {"scenario_label": "S2", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 10},
                {"scenario_label": "S3", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 40},
            ],
        },
    )
    assert tie3.status_code == 200
    t3_by_label = {s["scenario_label"]: s for s in tie3.json()["scenarios"]}
    assert t3_by_label["S1"]["rank"] == 1
    assert t3_by_label["S2"]["rank"] == 1
    assert t3_by_label["S3"]["rank"] == 3
    assert tie3.json()["is_tie"] is True

    # 2. Mixed tied positive-hour + zero-hour: 0h gets valid compatibility gain, gain_per_hour=None, rank=None
    mixed = client.post(
        "/api/v1/twin/futurelab/compare",
        headers=headers,
        json={
            "target_role_slug": "backend-engineer",
            "scenarios": [
                {"scenario_label": "PosA", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 10},
                {"scenario_label": "PosB", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 10},
                {"scenario_label": "ZeroC", "skill_id": "rest-apis", "target_proficiency": 90, "estimated_learning_hours": 0},
            ],
        },
    )
    assert mixed.status_code == 200
    assert "Infinity" not in mixed.text and "NaN" not in mixed.text
    mixed_data = mixed.json()
    m_by_label = {s["scenario_label"]: s for s in mixed_data["scenarios"]}
    assert m_by_label["PosA"]["rank"] == 1
    assert m_by_label["PosB"]["rank"] == 1
    assert m_by_label["ZeroC"]["rank"] is None
    assert m_by_label["ZeroC"]["gain_per_hour"] is None
    assert m_by_label["ZeroC"]["is_tied_top"] is False
    assert m_by_label["ZeroC"]["compatibility_gain_pts"] > 0.0
    assert m_by_label["ZeroC"]["simulated_role_compatibility"] > m_by_label["ZeroC"]["current_role_compatibility"]
    assert "Excluded from gain-per-hour ranking" in m_by_label["ZeroC"]["ranking_note"]
    assert set(mixed_data["recommended_scenario_labels"]) == {"PosA", "PosB"}

    # 3. All-zero-hour scenarios (mixed gain and zero gain): all rank=None, clear explanation
    all_zero = client.post(
        "/api/v1/twin/futurelab/compare",
        headers=headers,
        json={
            "target_role_slug": "backend-engineer",
            "scenarios": [
                {"scenario_label": "Z1", "skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 0},
                {"scenario_label": "Z2", "skill_id": "rest-apis", "target_proficiency": 85, "estimated_learning_hours": 0},
                {"scenario_label": "Z3", "skill_id": "react", "target_proficiency": 90, "estimated_learning_hours": 0},
            ],
        },
    )
    assert all_zero.status_code == 200
    assert "Infinity" not in all_zero.text and "NaN" not in all_zero.text
    az_data = all_zero.json()
    assert az_data["recommended_scenario_labels"] == []
    assert az_data["is_tie"] is False
    assert "Positive study-hour estimates are required" in az_data["decision_summary"]
    assert all(s["rank"] is None and s["gain_per_hour"] is None and not s["is_tied_top"] for s in az_data["scenarios"])

    # 4. Reject missing, null, non-numeric, negative, over-limit, and non-finite inputs with 422
    bad_payloads = [
        {"skill_id": "python", "target_proficiency": 80},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": None},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": "abc"},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": ""},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": -0.5},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": 500.5},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": "NaN"},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": "Infinity"},
        {"skill_id": "python", "target_proficiency": 80, "estimated_learning_hours": "-Infinity"},
    ]
    for bad in bad_payloads:
        res = client.post(
            "/api/v1/twin/futurelab/compare",
            headers=headers,
            json={"target_role_slug": "backend-engineer", "scenarios": [bad]},
        )
        assert res.status_code == 422, f"Expected 422 for {bad}, got {res.status_code}"

    # Raw JSON non-finite literals (NaN / Infinity) must also be rejected
    for raw_lit in ("NaN", "Infinity", "-Infinity"):
        raw_body = (
            '{"target_role_slug":"backend-engineer","scenarios":'
            f'[{{"skill_id":"python","target_proficiency":80,"estimated_learning_hours":{raw_lit}}}]}}'
        )
        res = client.post(
            "/api/v1/twin/futurelab/compare",
            headers={**headers, "Content-Type": "application/json"},
            content=raw_body,
        )
        assert res.status_code == 422, f"Expected 422 for raw {raw_lit}, got {res.status_code}"

    # 5. Direct engine validation rejects bad values as well
    for direct_bad in (None, True, False, "", "bad", -1.0, 501.0, math.nan, math.inf, -math.inf):
        with pytest.raises(ValueError):
            compare_career_decisions(
                target_role_slug="backend-engineer",
                career_interests=["Backend Systems"],
                self_reported_skills=["Python"],
                evidence_docs=[],
                scenarios=[
                    {
                        "scenario_label": "Bad",
                        "skill_id": "python",
                        "target_proficiency": 80,
                        "estimated_learning_hours": direct_bad,
                    }
                ],
            )

    # 6. Zero database mutation confirmed
    assert client.get("/api/v1/twin/evidence", headers=headers).json() == before_ev
    assert client.get("/api/v1/twin/history", headers=headers).json() == before_hist
