from fastapi.testclient import TestClient

from app.algorithms.twin_engine import build_competency_map
from app.core.config import get_settings
from app.main import create_app
from app.security.dependencies import get_db
from app.services.catalog_data import canonicalize_skill_reference
from scripts.audit_and_migrate_assessments import (
    apply_assessment_migration,
    build_assessment_migration_plan,
    revert_assessment_migration,
)
from tests.test_full_pipeline import FullPipelineDB


def _build_client(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def _register_and_onboard(client: TestClient, email: str) -> tuple[str, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "Pipeline QA"},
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
            "self_reported_skills": ["Python", "SQL & Relational Databases", "Data Structures & Algorithms"],
            "weekly_learning_hours": 10,
            "learning_preference": "balanced",
            "ai_processing_consent": False,
        },
    )
    assert onb.status_code == 200
    return uid, headers


def test_canonical_aliases_and_unknown_skill_quarantine() -> None:
    assert canonicalize_skill_reference("SQL & Databases") == ("sql", "SQL & Relational Databases", True)
    assert canonicalize_skill_reference("sql-&-databases") == ("sql", "SQL & Relational Databases", True)
    assert canonicalize_skill_reference("Automated Testing") == ("testing", "Automated Software Testing", True)
    assert canonicalize_skill_reference("automated-testing") == ("testing", "Automated Software Testing", True)
    assert canonicalize_skill_reference("rest-apis-&-fastapi") == ("rest-apis", "REST API Design", True)
    assert canonicalize_skill_reference("FastAPI") == ("fastapi", "FastAPI", True)
    assert canonicalize_skill_reference("MadeUpMysterySkill") == ("madeupmysteryskill", "MadeUpMysterySkill", False)

    quarantined: list[str] = []
    comp_map = build_competency_map(
        ["Python", "UnmappedCustomFramework"],
        [
            {
                "skill_id": "sql-&-databases",
                "skill_name": "SQL & Databases",
                "proficiency_score": 100,
                "evidence_source": "Assessment-supported",
                "is_verified_source": True,
                "artifact_title": "Technical Assessment (SQL & Databases: 1/1)",
            },
            {
                "skill_id": "bogus-skill-xyz",
                "skill_name": "Bogus Skill XYZ",
                "proficiency_score": 90,
                "evidence_source": "Self-reported",
                "is_verified_source": False,
            },
        ],
        quarantined_out=quarantined,
    )
    assert "sql" in comp_map
    assert comp_map["sql"].skill_name == "SQL & Relational Databases"
    assert "bogus-skill-xyz" not in comp_map
    assert "unmappedcustomframework" not in comp_map
    assert "UnmappedCustomFramework" in quarantined
    assert "Bogus Skill XYZ" in quarantined


def test_assessment_calibration_zero_floor_removal_duplicates_and_claimed_preservation(
    monkeypatch,
) -> None:
    client, _ = _build_client(monkeypatch)
    _, headers = _register_and_onboard(client, "assess_calib@kharizent.edu")

    # Unknown skill rejected on POST /twin/evidence
    bad_ev = client.post(
        "/api/v1/twin/evidence",
        headers=headers,
        json={
            "skill_name": "Unknown Imaginary Tool",
            "evidence_source": "Self-reported",
            "proficiency_score": 80,
            "artifact_title": "Test unknown",
        },
    )
    assert bad_ev.status_code == 422

    # Submit Technical Assessment:
    # tech-3 (sql, Intermediate): correct -> idx 1 (1/1 = 100% raw)
    # tech-5 (rest-apis, Beginner): wrong -> idx 0 (0/1 = 0% raw, NO 35% floor!)
    # tech-7 (dsa, Intermediate): wrong -> idx 0 (0/1 = 0% raw, NO 35% floor!)
    # tech-8 (testing, Intermediate): correct -> idx 1 (1/1 = 100% raw)
    # tech-9 (oop, Intermediate): correct -> idx 1 (1/1 = 100% raw)
    # tech-10 (git, Beginner): correct -> idx 1 (1/1 = 100% raw)
    # tech-13 (ml, Intermediate, NEVER claimed!): correct -> idx 1 (1/1 = 100% raw)
    answers = {
        "tech-1": 2,  # Python Beginner correct
        "tech-2": 0,  # Python Intermediate wrong (1/2 = 50% raw)
        "tech-3": 1,  # SQL 1/1
        "tech-5": 0,  # REST API 0/1
        "tech-6": 1,  # FastAPI 1/1
        "tech-7": 0,  # DSA 0/1
        "tech-8": 1,  # Automated Software Testing 1/1
        "tech-9": 1,  # OOP 1/1
        "tech-10": 1,  # Git 1/1
        "tech-13": 1,  # ML 1/1
    }
    sub1 = client.post(
        "/api/v1/assessments/submit",
        headers=headers,
        json={"track": "technical", "answers": answers, "duration_seconds": 95},
    )
    assert sub1.status_code == 200

    twin1 = client.get("/api/v1/twin/me", headers=headers).json()
    comps1 = {c["skill_id"]: c for c in twin1["competencies"]}

    # 1. Single-question 1/1 is calibrated (~51% Interm, ~46% Beginner), NEVER 100%!
    assert comps1["sql"]["raw_assessment_accuracy"] == 100.0
    assert comps1["sql"]["verified_level"] == 51
    assert comps1["sql"]["evidence_confidence"] == 0.25
    assert comps1["sql"]["confidence_label"] == "Limited Coverage"

    assert comps1["testing"]["verified_level"] == 51
    assert comps1["git"]["verified_level"] == 46

    # 2. Zero-correct answers stay 0% (NO 35% floor!) and remain flagged as Assessed
    assert comps1["dsa"]["verified_level"] == 0
    assert comps1["dsa"]["is_assessed"] is True
    assert comps1["dsa"]["verification_status"] == "Assessed — Needs Practice"
    assert comps1["dsa"]["raw_assessment_accuracy"] == 0.0
    assert comps1["rest-apis"]["verified_level"] == 0
    assert comps1["rest-apis"]["is_assessed"] is True

    # 3. Assessment NEVER overwrites claimed_level! ML was never claimed -> claimed_level stays 0!
    assert comps1["ml"]["verified_level"] == 51
    assert comps1["ml"]["claimed_level"] == 0
    assert comps1["python"]["claimed_level"] == 55
    assert comps1["python"]["raw_assessment_accuracy"] == 50.0
    assert comps1["python"]["verified_level"] == 32

    # 4. Duplicate identical submission MUST NOT increase distinct_questions_count or confidence!
    sub2 = client.post(
        "/api/v1/assessments/submit",
        headers=headers,
        json={"track": "technical", "answers": answers, "duration_seconds": 60},
    )
    assert sub2.status_code == 200
    twin2 = client.get("/api/v1/twin/me", headers=headers).json()
    comps2 = {c["skill_id"]: c for c in twin2["competencies"]}
    assert comps2["sql"]["distinct_questions_count"] == 1
    assert comps2["sql"]["evidence_confidence"] == 0.25
    assert comps2["sql"]["verified_level"] == 51

    # 5. Potential DNA / Role Benchmarks stay stable for Python Developer (7 canonical dims; OOP & Git stay!)
    bench_ids = [b["skill_id"] for b in twin2["role_benchmarks"]]
    assert bench_ids == ["python", "oop", "rest-apis", "testing", "dsa", "sql", "git"]
    extra_ids = {c["skill_id"] for c in twin2["additional_assessed_skills"]}
    assert "ml" in extra_ids
    assert "fastapi" in extra_ids

    # Opportunity Radar wording never tells users manual ProofVault projects unlock verified compatibility
    for rec in twin2["role_recommendations"]:
        assert "add ProofVault projects to unlock verified" not in rec["explanation"]


def test_apticore_separation_growthpulse_rolesync_and_evidence_deletion_isolation(
    monkeypatch,
) -> None:
    client, _ = _build_client(monkeypatch)
    _, headers_a = _register_and_onboard(client, "apt_a@kharizent.edu")
    _, headers_b = _register_and_onboard(client, "apt_b@kharizent.edu")

    # Submit AptiCore: 4/8 (3/6 quant, 1/1 logical, 0/1 verbal)
    apt_answers = {
        "apt-1": 1,  # correct quant
        "apt-2": 1,  # correct quant
        "apt-3": 1,  # correct quant
        "apt-4": 0,  # wrong quant
        "apt-5": 1,  # wrong quant
        "apt-7": 0,  # wrong quant
        "apt-6": 2,  # correct logical
        "apt-8": 0,  # wrong verbal
    }
    apt_sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers_a,
        json={"track": "apticore", "answers": apt_answers, "duration_seconds": 120},
    )
    assert apt_sub.status_code == 200
    apt_body = apt_sub.json()
    assert apt_body["attempt"]["accuracy_pct"] == 50.0
    assert apt_body["attempt"]["domain_breakdown"]["quantitative"]["accuracy_pct"] == 50.0
    assert apt_body["attempt"]["domain_breakdown"]["logical"]["accuracy_pct"] == 100.0
    assert apt_body["attempt"]["domain_breakdown"]["verbal"]["accuracy_pct"] == 0.0

    # Technical Communication & Analysis MUST NOT receive verified competency from AptiCore!
    twin_after_apt = client.get("/api/v1/twin/me", headers=headers_a).json()
    comps = {c["skill_id"]: c for c in twin_after_apt["competencies"]}
    assert "communication" not in comps

    # Add a verified Technical assessment + check GrowthPulse + RoleSync consistency
    tech_sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers_a,
        json={"track": "technical", "answers": {"tech-3": 1, "tech-7": 0}, "duration_seconds": 50},
    )
    assert tech_sub.status_code == 200

    gp = client.get("/api/v1/intelligence/growthpulse", headers=headers_a).json()
    gp_comps = {c["key"]: c["score"] for c in gp["components"]}
    assert gp_comps["aptitude"] == 50.0
    assert gp_comps["problem_solving_coding"] == 0.0  # DSA was 0/1, NOT 35%!
    assert gp["apticore_domains"]["logical"]["accuracy_pct"] == 100.0

    # RoleSync uses canonical verified SQL (51%) and zeroed DSA (0%)
    rs = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers_a,
        json={
            "job_title": "Python Data Engineer",
            "job_description": "Required Qualifications: Experience with SQL, Python, and Data Structures & Algorithms.",
        },
    )
    assert rs.status_code == 200
    assert "SQL & Relational Databases" in rs.json()["matched_verified_skills"]
    assert "Data Structures & Algorithms" in rs.json()["matched_claimed_only_skills"]

    # Evidence deletion respects ownership and triggers Twin recalculation
    evs = client.get("/api/v1/twin/evidence", headers=headers_a).json()
    sql_ev = next(e for e in evs if e["skill_id"] == "sql")
    assert client.delete(f"/api/v1/twin/evidence/{sql_ev['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/twin/evidence/{sql_ev['id']}", headers=headers_a).status_code == 200

    twin_after_del = client.get("/api/v1/twin/me", headers=headers_a).json()
    assert "sql" in twin_after_del["role_recommendations"][0]["missing_skills"] or next(
        b for b in twin_after_del["role_benchmarks"] if b["skill_id"] == "sql"
    )["current_verified"] == 0


def test_legacy_assessment_migration_idempotency_and_reversibility(monkeypatch) -> None:
    _, fake_db = _build_client(monkeypatch)
    uid = "legacy-user-1"
    fake_db.student_profiles.insert_one(
        {
            "user_id": uid,
            "target_role_slug": "python-developer",
            "career_interests": [],
            "self_reported_skills": ["Python"],
        }
    )
    fake_db.skill_evidence.insert_one(
        {
            "id": "ev-sql-leg",
            "user_id": uid,
            "skill_id": "sql-&-databases",
            "skill_name": "SQL & Databases",
            "category": "General",
            "proficiency_score": 100,
            "evidence_source": "Assessment-supported",
            "is_verified_source": True,
            "artifact_title": "Technical Assessment (SQL & Databases: 1/1)",
        }
    )
    fake_db.skill_evidence.insert_one(
        {
            "id": "ev-dsa-leg",
            "user_id": uid,
            "skill_id": "dsa",
            "skill_name": "Data Structures & Algorithms",
            "category": "Core CS",
            "proficiency_score": 35,
            "evidence_source": "Assessment-supported",
            "is_verified_source": True,
            "artifact_title": "Technical Assessment (Data Structures & Algorithms: 0/1)",
        }
    )
    fake_db.skill_evidence.insert_one(
        {
            "id": "ev-apt-leg",
            "user_id": uid,
            "skill_id": "communication",
            "skill_name": "Technical Communication & Analysis",
            "category": "Professional",
            "proficiency_score": 50,
            "evidence_source": "Assessment-supported",
            "is_verified_source": True,
            "artifact_title": "AptiCore Diagnostic (4/8)",
        }
    )

    plan = build_assessment_migration_plan(fake_db)
    assert plan["records_requiring_update"] == 3
    assert plan["records_deleted"] == 0

    apply1 = apply_assessment_migration(fake_db, record_snapshots=False)
    assert apply1["updated_count"] == 3
    assert apply1["records_deleted"] == 0

    # Idempotent repeat -> 0 changes
    plan2 = build_assessment_migration_plan(fake_db)
    assert plan2["records_requiring_update"] == 0

    sql_after = fake_db.skill_evidence.find_one({"id": "ev-sql-leg"}, {"_id": 0})
    dsa_after = fake_db.skill_evidence.find_one({"id": "ev-dsa-leg"}, {"_id": 0})
    apt_after = fake_db.skill_evidence.find_one({"id": "ev-apt-leg"}, {"_id": 0})
    assert sql_after["skill_id"] == "sql"
    assert sql_after["proficiency_score"] == 51
    assert dsa_after["proficiency_score"] == 0
    assert apt_after["applies_to_technical_competency"] is False

    # Reversible rollback restores original legacy fields cleanly
    rev = revert_assessment_migration(fake_db)
    assert rev["reverted_count"] == 3
    sql_reverted = fake_db.skill_evidence.find_one({"id": "ev-sql-leg"}, {"_id": 0})
    dsa_reverted = fake_db.skill_evidence.find_one({"id": "ev-dsa-leg"}, {"_id": 0})
    assert sql_reverted["skill_id"] == "sql-&-databases"
    assert sql_reverted["proficiency_score"] == 100
    assert dsa_reverted["proficiency_score"] == 35
