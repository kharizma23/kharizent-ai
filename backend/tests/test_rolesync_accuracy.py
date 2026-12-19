from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.repositories.evidence_repository import EvidenceRepository
from app.security.dependencies import get_db
from tests.test_full_pipeline import FullPipelineDB


def _build_client(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("GEMINI_API_KEY", "")  # Confirm deterministic operation with Gemini disabled
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def _register_and_onboard(client: TestClient, email: str) -> tuple[str, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "RoleSync QA"},
    )
    assert reg.status_code == 201
    uid = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    onb = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "NIT RoleSync",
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
    return uid, headers


def test_rolesync_rejects_whitespace_and_persists_full_jd_with_legacy_compatibility(
    monkeypatch,
) -> None:
    client, fake_db = _build_client(monkeypatch)
    uid, headers_a = _register_and_onboard(client, "rolesync_a@kharizent.edu")
    _, headers_b = _register_and_onboard(client, "rolesync_b@kharizent.edu")

    # 1. Whitespace-only JD must fail validation
    blank = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers_a,
        json={"job_title": "Backend Engineer", "job_description": " " * 60},
    )
    assert blank.status_code == 422

    jd_text = (
        "Required Qualifications:\n"
        "Strong Python and FastAPI or Flask backend development.\n"
        "Preferred Qualifications:\n"
        "Experience with Docker, Terraform, and Kubernetes.\n"
    )
    res = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers_a,
        json={"job_title": "Junior Python Developer", "job_description": jd_text},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["job_title"] == "Junior Python Developer"
    assert body["job_description"] == jd_text.strip()
    assert body["has_saved_job_description"] is True

    # Seed legacy document lacking job_description -> must surface has_saved_job_description=False cleanly
    fake_db.job_match_results.insert_one(
        {
            "id": "legacy-rs-1",
            "user_id": uid,
            "job_title": "Legacy Platform Role",
            "extracted_jd_skills": ["Python"],
            "matched_verified_skills": [],
            "matched_claimed_only_skills": ["Python"],
            "missing_skills": [],
            "skill_coverage_pct": 40.0,
            "tfidf_text_similarity_pct": 20.0,
            "overall_compatibility_score": 35.0,
            "disclaimer": "Legacy score.",
            "preparation_recommendations": ["Verify Python via assessments."],
            "created_at": "2026-12-01T00:00:00Z",
        }
    )

    hist_a = client.get("/api/v1/rolesync/history", headers=headers_a).json()
    assert len(hist_a) == 2
    new_item = next(h for h in hist_a if h["id"] == body["id"])
    legacy_item = next(h for h in hist_a if h["id"] == "legacy-rs-1")
    assert new_item["has_saved_job_description"] is True
    assert new_item["job_description"] == jd_text.strip()
    assert legacy_item["has_saved_job_description"] is False
    assert legacy_item["job_description"] is None

    # User B isolation
    assert client.get("/api/v1/rolesync/history", headers=headers_b).json() == []


def test_jd_priority_alternatives_outside_catalog_and_false_positive_prevention(
    monkeypatch,
) -> None:
    client, fake_db = _build_client(monkeypatch)
    uid, headers = _register_and_onboard(client, "rolesync_acc@kharizent.edu")

    # Add manual unverified Project-supported FastAPI claim & verified Assessment Python score
    client.post(
        "/api/v1/twin/evidence",
        headers=headers,
        json={
            "skill_name": "FastAPI",
            "evidence_source": "Project-supported",
            "artifact_title": "Async API",
            "description": "Built FastAPI endpoints.",
        },
    )
    EvidenceRepository(fake_db).add_evidence(
        user_id=uid,
        skill_name="Python",
        proficiency_score=85,
        evidence_source="Assessment-supported",
        artifact_title="Python Quiz",
        verified_by_system=True,
    )

    jd = (
        "About Us: https://github.com/company | http://careers.example.com\n"
        "Responsibilities:\n"
        "Collaborate across network teams with strong communication for cloud migration security.\n"
        "Note we use JavaScript (not C#) and handle the rest of deployment scripts.\n"
        "Required Qualifications:\n"
        "- Production Python and FastAPI or Flask\n"
        "- Database tuning with PostgreSQL or MySQL\n"
        "- Experience with C# and .NET and GitHub\n"
        "Preferred Qualifications:\n"
        "- Docker or Podman containerization\n"
        "- Terraform, Ansible, Jenkins, and AWS Lambda deployments\n"
        "Working familiarity with NoSQL stores\n"
    )
    resp = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers,
        json={"job_title": "Cloud Backend Developer", "job_description": jd},
    )
    assert resp.status_code == 200
    data = resp.json()

    req_names = {r["explicit_skill"] for r in data["required_skills"]}
    pref_names = {r["explicit_skill"] for r in data["preferred_skills"]}
    outside_names = {o["skill_name"] for o in data["outside_catalog_skills"]}

    # Section prioritization works
    assert "Python" in req_names
    assert "C#" in req_names
    assert "Docker" in pref_names
    assert "Terraform" in pref_names

    # Outside-catalog skills preserved cleanly
    for ext in {"Flask", "PostgreSQL", "MySQL", "C#", ".NET", "GitHub", "Podman", "Terraform", "Ansible", "Jenkins", "AWS Services (EC2 / S3 / Lambda / EKS)"}:
        assert ext in outside_names

    # False positives prevented
    mapped = set(data["extracted_jd_skills"])
    assert "Cloud Fundamentals" not in mapped
    assert "Computer Networks & Security" not in mapped
    assert "Technical Communication & Analysis" not in mapped
    assert "REST API Design" not in mapped
    assert "Git & Version Control" not in mapped
    assert "C / C++" not in mapped
    assert "SQL & Relational Databases" not in mapped
    assert "Java" not in outside_names  # Only JavaScript appeared

    # Alternative groups detected cleanly and evaluation limitations stated
    alt_labels = {a["label"]: a for a in data["alternative_requirements"]}
    assert "FastAPI or Flask" in alt_labels
    assert alt_labels["FastAPI or Flask"]["status"] == "claimed_only"
    assert alt_labels["FastAPI or Flask"]["evaluation_limitation"] is not None
    assert "Docker or Podman" in alt_labels
    assert "PostgreSQL or MySQL" in alt_labels
    assert alt_labels["PostgreSQL or MySQL"]["status"] == "outside_catalog"

    # Manual Project-supported FastAPI stays Claimed Only (NEVER Verified!), Python is Verified
    assert "Python" in data["matched_verified_skills"]
    assert "FastAPI" in data["matched_claimed_only_skills"]
    assert "FastAPI" not in data["matched_verified_skills"]

    # Recommendations never say manual ProofVault projects verify skills
    rec_text = " ".join(data["preparation_recommendations"])
    assert "AptiCore/Technical Assessments or InterviewLab" in rec_text
    assert "through assessments or ProofVault projects" not in rec_text

    # Deterministic score math matches breakdown
    bd = data["score_breakdown"]
    assert bd["verified_units_count"] == 1
    assert bd["claimed_only_units_count"] == 1
    assert data["overall_compatibility_score"] == round(
        0.75 * data["skill_coverage_pct"] + 0.25 * data["tfidf_text_similarity_pct"], 1
    )


def test_rolesync_multi_skill_sentence_periods_priority_promotion_and_15_requirements(
    monkeypatch,
) -> None:
    """
    Regression test for multi-skill bullets ending with periods, REST APIs appearing in both
    Required and Responsibilities, FastAPI or Flask alternative grouping, C# detection,
    Pytest automated testing traceability, and outside-catalog exclusion from Twin scoring.
    """
    client, _ = _build_client(monkeypatch)
    _, headers = _register_and_onboard(client, "rolesync_15reqs@kharizent.edu")

    supplied_jd = (
        "Required Qualifications:\n"
        "- Knowledge of Python programming and Object-Oriented Programming.\n"
        "- Experience with FastAPI or Flask.\n"
        "- Knowledge of SQL and MongoDB.\n"
        "- Familiarity with Git and REST APIs.\n"
        "- Understanding of automated software testing using Pytest.\n\n"
        "Preferred Qualifications:\n"
        "- Experience with Docker and Kubernetes.\n"
        "- Familiarity with Terraform and PostgreSQL.\n"
        "- Basic knowledge of Java and C#.\n\n"
        "Responsibilities:\n"
        "- Develop and maintain Python backend applications.\n"
        "- Build REST APIs and integrate databases.\n"
        "- Write unit tests and debug application issues.\n"
        "- Collaborate with software development teams.\n"
    )
    resp = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers,
        json={"job_title": "Python Backend Developer", "job_description": supplied_jd},
    )
    assert resp.status_code == 200
    data = resp.json()

    req_by_explicit = {r["explicit_skill"]: r for r in data["required_skills"]}
    pref_by_explicit = {r["explicit_skill"]: r for r in data["preferred_skills"]}
    unspec = data["unspecified_skills"]
    outside_by_name = {o["skill_name"]: o for o in data["outside_catalog_skills"]}

    # All 15 distinct requirements extracted: 9 Required + 6 Preferred, 0 Unspecified
    assert len(data["required_skills"]) == 9
    assert len(data["preferred_skills"]) == 6
    assert len(unspec) == 0

    expected_required = {
        "Python",
        "Object-Oriented Programming",
        "FastAPI",
        "Flask",
        "SQL",
        "MongoDB",
        "Git",
        "REST API",
        "Automated Software Testing",
    }
    assert set(req_by_explicit.keys()) == expected_required
    assert "Pytest" in req_by_explicit["Automated Software Testing"]["matched_text"]
    assert req_by_explicit["REST API"]["source_section"] == "Required Qualifications"

    expected_preferred = {
        "Docker",
        "Kubernetes",
        "Terraform",
        "PostgreSQL",
        "Java",
        "C#",
    }
    assert set(pref_by_explicit.keys()) == expected_preferred

    # Outside-catalog skills preserved cleanly with accurate priorities and excluded from Twin scoring
    expected_outside = {"Flask", "Kubernetes", "Terraform", "PostgreSQL", "Java", "C#"}
    assert set(outside_by_name.keys()) == expected_outside
    assert outside_by_name["Flask"]["priority"] == "required"
    assert outside_by_name["C#"]["priority"] == "preferred"

    # Only the 9 Twin-mapped skills count toward compatibility (8 standalone + 1 alternative unit)
    bd = data["score_breakdown"]
    assert bd["outside_catalog_count"] == 6
    assert bd["evaluated_units_count"] == 9

    # Alternative requirement: FastAPI or Flask preserved as 1 alternative unit; Docker & Kubernetes NOT merged as OR
    alt_labels = {a["label"]: a for a in data["alternative_requirements"]}
    assert list(alt_labels.keys()) == ["FastAPI or Flask"]
    assert alt_labels["FastAPI or Flask"]["priority"] == "required"
    assert alt_labels["FastAPI or Flask"]["has_unmapped_option"] is True


def test_rolesync_deduplication_version_history_concurrency_migration_and_deletion(
    monkeypatch,
) -> None:
    """
    Verify:
    1. Identical repeated submissions (including CRLF/whitespace variations) reuse existing evaluation.
    2. Concurrent identical submissions do not create duplicate comparisons or extra versions.
    3. Changed competency evidence adds v2 with positive score_delta under the same comparison.
    4. Changed algorithm_version preserves v1/v2 and creates v3.
    5. Same job title with different JD creates a separate comparison.
    6. Legacy records lacking JD remain unmerged, and matching duplicates migrate non-destructively.
    7. Ownership checks isolate deletion between User A and User B.
    """
    from concurrent.futures import ThreadPoolExecutor

    from app.repositories.rolesync_repository import RolesyncRepository
    from app.services.resume_service import analyze_job_description_match

    client, fake_db = _build_client(monkeypatch)
    uid_a, headers_a = _register_and_onboard(client, "rolesync_ver_a@kharizent.edu")
    _, headers_b = _register_and_onboard(client, "rolesync_ver_b@kharizent.edu")

    jd_lf = (
        "Required Qualifications:\n"
        "- Strong Python programming and SQL databases.\n"
        "- Experience with FastAPI or Flask.\n"
        "Preferred Qualifications:\n"
        "- Docker and Kubernetes.\n"
    )
    jd_crlf = jd_lf.replace("\n", "\r\n") + "\r\n  "

    # 1. Identical repeated submission (+ harmless CRLF/whitespace variation) -> reused cleanly
    first = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers_a,
        json={"job_title": "Python Backend Developer Intern", "job_description": jd_lf},
    )
    assert first.status_code == 200
    b1 = first.json()
    assert b1["version_number"] == 1
    assert b1["version_count"] == 1
    assert b1["deduplicated"] is False

    second = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers_a,
        json={"job_title": "  python backend   developer intern  ", "job_description": jd_crlf},
    )
    assert second.status_code == 200
    b2 = second.json()
    assert b2["comparison_id"] == b1["comparison_id"]
    assert b2["version_id"] == b1["version_id"]
    assert b2["deduplicated"] is True
    assert b2["version_count"] == 1

    # 2. Concurrent identical submissions remain idempotent (unique constraint + conditional update)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(
                client.post,
                "/api/v1/rolesync/analyze",
                headers=headers_a,
                json={"job_title": "Python Backend Developer Intern", "job_description": jd_lf},
            )
            for _ in range(4)
        ]
        results = [f.result() for f in futures]
    assert all(r.status_code == 200 for r in results)
    assert all(r.json()["version_count"] == 1 for r in results)

    # 3. Changed competency evidence -> new version v2 under SAME comparison
    EvidenceRepository(fake_db).add_evidence(
        user_id=uid_a,
        skill_name="SQL & Relational Databases",
        proficiency_score=90,
        evidence_source="Assessment-supported",
        artifact_title="SQL Verified Quiz",
        verified_by_system=True,
    )
    third = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers_a,
        json={"job_title": "Python Backend Developer Intern", "job_description": jd_lf},
    )
    assert third.status_code == 200
    b3 = third.json()
    assert b3["comparison_id"] == b1["comparison_id"]
    assert b3["version_number"] == 2
    assert b3["version_count"] == 2
    assert b3["deduplicated"] is False
    assert b3["overall_compatibility_score"] > b1["overall_compatibility_score"]
    assert b3["score_delta"] > 0

    # 4. Changed algorithm_version -> preserves v1 & v2 and adds v3
    algo_eval = analyze_job_description_match(
        job_title="Python Backend Developer Intern",
        jd_text=jd_lf,
        self_reported_skills=["Python"],
        evidence_docs=EvidenceRepository(fake_db).list_for_user(uid_a),
        latest_resume_text="",
        algorithm_version="rolesync-jd-extractor-v3.0+rolesync-weighted-coverage-v1.0",
    )
    b4 = RolesyncRepository(fake_db).upsert_evaluation(uid_a, algo_eval)
    assert b4["comparison_id"] == b1["comparison_id"]
    assert b4["version_number"] == 3
    assert b4["version_count"] == 3

    # 5. Same title with DIFFERENT job description -> separate top-level comparison
    diff_jd = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers_a,
        json={
            "job_title": "Python Backend Developer Intern",
            "job_description": "Required Qualifications:\n- Experience with Django, Celery, Redis, and AWS EC2 microservices.",
        },
    )
    assert diff_jd.status_code == 200
    assert diff_jd.json()["comparison_id"] != b1["comparison_id"]

    # 6. Legacy & pre-migration raw records in job_match_results:
    # Two matching raw rows group cleanly, while two legacy JD-less rows stay separate
    shared_raw_jd = "Required Qualifications: Experience with Terraform, Docker, Jenkins, and PostgreSQL."
    fake_db.job_match_results.insert_one(
        {
            "id": "raw-dup-1",
            "user_id": uid_a,
            "job_title": "Platform Intern",
            "job_description": shared_raw_jd,
            "extracted_jd_skills": ["Docker & Containers"],
            "matched_verified_skills": [],
            "matched_claimed_only_skills": [],
            "missing_skills": ["Docker & Containers"],
            "skill_coverage_pct": 10.0,
            "tfidf_text_similarity_pct": 10.0,
            "overall_compatibility_score": 24.7,
            "disclaimer": "Historical.",
            "preparation_recommendations": [],
            "created_at": "2026-12-16T18:43:00Z",
        }
    )
    fake_db.job_match_results.insert_one(
        {
            "id": "raw-dup-2",
            "user_id": uid_a,
            "job_title": "Platform Intern",
            "job_description": shared_raw_jd,
            "extracted_jd_skills": ["Docker & Containers"],
            "matched_verified_skills": [],
            "matched_claimed_only_skills": ["Docker & Containers"],
            "missing_skills": [],
            "skill_coverage_pct": 40.0,
            "tfidf_text_similarity_pct": 12.0,
            "overall_compatibility_score": 26.6,
            "disclaimer": "Historical.",
            "preparation_recommendations": [],
            "created_at": "2026-12-16T18:53:00Z",
        }
    )
    fake_db.job_match_results.insert_one(
        {
            "id": "raw-leg-1",
            "user_id": uid_a,
            "job_title": "Legacy Same Title",
            "extracted_jd_skills": ["Python"],
            "matched_verified_skills": [],
            "matched_claimed_only_skills": ["Python"],
            "missing_skills": [],
            "skill_coverage_pct": 40.0,
            "tfidf_text_similarity_pct": 20.0,
            "overall_compatibility_score": 35.0,
            "disclaimer": "Legacy.",
            "preparation_recommendations": [],
            "created_at": "2026-12-10T10:00:00Z",
        }
    )
    fake_db.job_match_results.insert_one(
        {
            "id": "raw-leg-2",
            "user_id": uid_a,
            "job_title": "Legacy Same Title",
            "extracted_jd_skills": ["SQL"],
            "matched_verified_skills": [],
            "matched_claimed_only_skills": [],
            "missing_skills": ["SQL"],
            "skill_coverage_pct": 0.0,
            "tfidf_text_similarity_pct": 5.0,
            "overall_compatibility_score": 1.3,
            "disclaimer": "Legacy.",
            "preparation_recommendations": [],
            "created_at": "2026-12-11T10:00:00Z",
        }
    )

    hist_a = client.get("/api/v1/rolesync/history", headers=headers_a).json()
    # 5 grouped comparisons total: (jd_lf v1..v3), (diff_jd), (raw-dup 2 versions), (raw-leg-1), (raw-leg-2)
    assert len(hist_a) == 5
    plat = next(h for h in hist_a if h["job_title"] == "Platform Intern")
    assert plat["version_count"] == 2
    assert plat["overall_compatibility_score"] == 26.6
    assert plat["score_delta"] == 1.9
    # Raw job_match_results documents were preserved non-destructively!
    assert len(fake_db.job_match_results._docs) == 4
    # Two JD-less records with the SAME title remained separate!
    assert len([h for h in hist_a if h["job_title"] == "Legacy Same Title"]) == 2

    # 7. User B cannot see or delete User A's comparison; User A can delete its own
    assert client.get("/api/v1/rolesync/history", headers=headers_b).json() == []
    unauth_del = client.delete(f"/api/v1/rolesync/comparisons/{b1['comparison_id']}", headers=headers_b)
    assert unauth_del.status_code == 404

    ok_del = client.delete(f"/api/v1/rolesync/comparisons/{plat['comparison_id']}", headers=headers_a)
    assert ok_del.status_code == 200
    assert ok_del.json()["deleted"] is True
    assert ok_del.json()["deleted_versions_count"] == 2
    hist_after_del = client.get("/api/v1/rolesync/history", headers=headers_a).json()
    assert len(hist_after_del) == 4
