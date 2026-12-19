from app.algorithms.twin_engine import (
    build_competency_map,
    compute_live_twin,
    simulate_futurelab_scenario,
)


def test_resume_claims_do_not_inflate_verified_proficiency() -> None:
    comp_map = build_competency_map(
        self_reported_skills=["Python", "SQL"],
        evidence_docs=[
            {
                "skill_name": "SQL",
                "proficiency_score": 85,
                "evidence_source": "Resume-mentioned",
            }
        ],
    )
    assert comp_map["python"].claimed_level == 55
    assert comp_map["python"].verified_level == 0
    assert comp_map["python"].verification_status == "Unverified Claim"
    assert comp_map["sql"].claimed_level == 85
    assert comp_map["sql"].verified_level == 0


def test_assessment_and_project_evidence_raise_verified_score_reproducibly() -> None:
    evidence = [
        {
            "skill_name": "Python3",
            "proficiency_score": 88,
            "evidence_source": "Assessment-supported",
        },
        {
            "skill_name": "FastAPI",
            "proficiency_score": 80,
            "evidence_source": "Project-supported",
        },
    ]
    twin_1 = compute_live_twin(
        user_id="user-1",
        target_role_slug="backend-engineer",
        career_interests=["Backend Systems"],
        self_reported_skills=["Python", "SQL"],
        evidence_docs=evidence,
    )
    twin_2 = compute_live_twin(
        user_id="user-1",
        target_role_slug="backend-engineer",
        career_interests=["Backend Systems"],
        self_reported_skills=["Python", "SQL"],
        evidence_docs=evidence,
    )
    assert twin_1.readiness_index == twin_2.readiness_index
    assert twin_1.has_verified_evidence is True
    assert twin_1.readiness_index is not None
    assert twin_1.role_recommendations[0].compatibility_score >= 0.0
    assert len(twin_1.skill_genome_nodes) >= 5
    assert len(twin_1.next_moves) > 0


def test_futurelab_simulation_improves_projected_score_without_mutation() -> None:
    baseline_evidence = [
        {
            "skill_name": "Python",
            "proficiency_score": 80,
            "evidence_source": "Assessment-supported",
        }
    ]
    sim = simulate_futurelab_scenario(
        target_role_slug="backend-engineer",
        career_interests=["Backend"],
        self_reported_skills=["Python"],
        evidence_docs=baseline_evidence,
        hypothetical_skills={"fastapi": 85, "sql": 80, "rest-apis": 85},
    )
    assert sim.is_hypothetical is True
    assert sim.simulated_compatibility > sim.baseline_compatibility
    assert sim.improvement_delta > 0
    assert sim.estimated_learning_hours > 0
    assert len(baseline_evidence) == 1
