import fitz
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.repositories.evidence_repository import EvidenceRepository
from app.security.dependencies import get_db
from app.services.claim_audit_service import build_resume_claim_audit, execute_selective_retraction
from tests.test_full_pipeline import FullPipelineDB


def _build_pdf(text: str) -> bytes:
    doc = fitz.open()
    doc.new_page().insert_text((50, 50), text)
    return doc.tobytes()


def _build_client(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def test_audit_distinguishes_valid_vs_unsupported_and_missing_source_claims(monkeypatch) -> None:
    client, fake_db = _build_client(monkeypatch)

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "audit_user@kharizent.edu", "password": "StrongPassword#2026", "full_name": "Audit Student"},
    )
    assert reg.status_code == 201
    uid = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Upload a PDF where AWS and Git ARE genuinely evidenced, while ECE degree & http links should NOT support communication/networks
    pdf_bytes = _build_pdf(
        "https://github.com/student\n"
        "Education\nB.Tech Electronics and Communication Engineering\n"
        "Skills\nPython, C++, Git, Fast API\n"
        "Certifications\nAWS Certified Cloud Practitioner\n"
    )
    up = client.post(
        "/api/v1/resumelens/upload",
        headers=headers,
        files={"file": ("audit_cv.pdf", pdf_bytes, "application/pdf")},
        data={"use_ai_suggestions": "false", "sync_claims_to_proofvault": "false"},
    )
    assert up.status_code == 200
    resume_id = up.json()["resume_id"]

    # Seed ProofVault with:
    # 1. Two unsupported legacy Resume-mentioned claims (communication, networks)
    # 2. Two valid Resume-mentioned claims present in the resume (cloud from AWS cert, python)
    # 3. One Resume-mentioned claim from an orphaned/missing source document -> must require manual review!
    # 4. One verified Assessment-supported claim (python) -> must never be touched!
    ev_repo = EvidenceRepository(fake_db)
    bad_comm = ev_repo.add_evidence(
        user_id=uid,
        skill_name="Technical Communication & Analysis",
        proficiency_score=60,
        evidence_source="Resume-mentioned",
        artifact_title="Resume upload: audit_cv.pdf",
    )
    bad_net = ev_repo.add_evidence(
        user_id=uid,
        skill_name="Computer Networks & Security",
        proficiency_score=60,
        evidence_source="Resume-mentioned",
        artifact_title="Resume upload: audit_cv.pdf",
    )
    valid_aws = ev_repo.add_evidence(
        user_id=uid,
        skill_name="Cloud Fundamentals",
        proficiency_score=60,
        evidence_source="Resume-mentioned",
        artifact_title="Resume upload: audit_cv.pdf",
    )
    orphan_claim = ev_repo.add_evidence(
        user_id=uid,
        skill_name="Docker & Containers",
        proficiency_score=60,
        evidence_source="Resume-mentioned",
        artifact_title="Resume upload: deleted_old_cv.pdf",
    )
    verified_assess = ev_repo.add_evidence(
        user_id=uid,
        skill_name="Python",
        proficiency_score=88,
        evidence_source="Assessment-supported",
        artifact_title="Technical Assessment",
        verified_by_system=True,
    )

    # Dry-run preview must NOT mutate database
    before_ev_count = len(fake_db.skill_evidence._docs)
    preview = client.get("/api/v1/resumelens/retract-preview", headers=headers)
    assert preview.status_code == 200
    data = preview.json()
    assert len(fake_db.skill_evidence._docs) == before_ev_count

    assert data["summary"]["total_resume_claims_inspected"] == 4
    assert data["summary"]["proposed_retraction_count"] == 2
    assert data["summary"]["preserved_valid_count"] == 1
    assert data["summary"]["manual_review_count"] == 1
    assert data["unaffected_records"]["verified_assessment_project_interview_count"] == 1

    by_ev_id = {c["evidence_id"]: c for c in data["claims"]}
    assert by_ev_id[bad_comm["id"]]["status"] == "proposed_retraction"
    assert by_ev_id[bad_comm["id"]]["recommended_selected"] is True
    assert by_ev_id[bad_net["id"]]["status"] == "proposed_retraction"
    assert by_ev_id[valid_aws["id"]]["status"] == "preserved_valid"
    assert by_ev_id[valid_aws["id"]]["recommended_selected"] is False
    assert by_ev_id[orphan_claim["id"]]["status"] == "manual_review_required"
    assert by_ev_id[orphan_claim["id"]]["recommended_selected"] is False

    # Approved selective retraction removes only bad_comm & bad_net, preserves AWS, orphan, & assessment
    snapshots_before = len(fake_db.competency_snapshots._docs)
    retract = client.post(
        "/api/v1/resumelens/retract-claims",
        headers=headers,
        json={"resume_id": resume_id, "evidence_ids": [bad_comm["id"], bad_net["id"]]},
    )
    assert retract.status_code == 200
    r_json = retract.json()
    assert r_json["retracted_count"] == 2
    assert r_json["retracted_skill_ids"] == ["communication", "networks"]
    assert r_json["preserved_verified_count"] == 1
    assert r_json["preserved_resume_count"] == 2  # valid_aws + orphan_claim preserved!
    assert len(fake_db.competency_snapshots._docs) == snapshots_before + 1

    # Verified assessment evidence remains intact
    remaining_ids = {d["id"] for d in ev_repo.list_for_user(uid)}
    assert verified_assess["id"] in remaining_ids
    assert valid_aws["id"] in remaining_ids
    assert orphan_claim["id"] in remaining_ids
    assert bad_comm["id"] not in remaining_ids

    # Repeated retraction is idempotent (0 additional changes)
    retract_repeat = execute_selective_retraction(fake_db, user_id=uid, resume_id=resume_id)
    assert retract_repeat["retracted_count"] == 0


def test_claim_audit_user_isolation(monkeypatch) -> None:
    client, fake_db = _build_client(monkeypatch)

    reg_a = client.post(
        "/api/v1/auth/register",
        json={"email": "iso_a@kharizent.edu", "password": "StrongPassword#2026", "full_name": "Iso A"},
    )
    reg_b = client.post(
        "/api/v1/auth/register",
        json={"email": "iso_b@kharizent.edu", "password": "StrongPassword#2026", "full_name": "Iso B"},
    )
    uid_a = reg_a.json()["user"]["id"]
    uid_b = reg_b.json()["user"]["id"]
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    ev_repo = EvidenceRepository(fake_db)
    ev_a = ev_repo.add_evidence(
        user_id=uid_a,
        skill_name="Cloud Fundamentals",
        proficiency_score=60,
        evidence_source="Resume-mentioned",
        artifact_title="Resume upload: cv_a.pdf",
    )

    # User B cannot retract User A's evidence ID
    resp = client.post(
        "/api/v1/resumelens/retract-claims",
        headers=headers_b,
        json={"evidence_ids": [ev_a["id"]]},
    )
    assert resp.status_code == 200
    assert resp.json()["retracted_count"] == 0
    assert len(ev_repo.list_for_user(uid_a)) == 1
    assert build_resume_claim_audit(fake_db, uid_b)["summary"]["total_resume_claims_inspected"] == 0


def test_truncated_4000_char_preview_flags_manual_review_required(monkeypatch) -> None:
    client, fake_db = _build_client(monkeypatch)
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "trunc_qa@kharizent.edu", "password": "StrongPassword#2026", "full_name": "Truncated Student"},
    )
    uid = reg.json()["user"]["id"]

    # Seed resume truncated at exactly 4000 chars while analysis reports higher word count
    filler = " ".join(["python"] * 600)
    fake_db.resumes.insert_one(
        {
            "id": "res-trunc-1",
            "user_id": uid,
            "filename": "long_cv.pdf",
            "extracted_text_preview": filler[:4000],
            "analysis": {"word_count": 720, "mapped_competencies": []},
            "created_at": "2026-12-16T10:00:00Z",
        }
    )
    ev_repo = EvidenceRepository(fake_db)
    ev = ev_repo.add_evidence(
        user_id=uid,
        skill_name="Computer Networks & Security",
        proficiency_score=60,
        evidence_source="Resume-mentioned",
        artifact_title="Resume upload: long_cv.pdf",
    )

    audit = build_resume_claim_audit(fake_db, uid)
    assert audit["summary"]["proposed_retraction_count"] == 0
    assert audit["summary"]["manual_review_count"] == 1
    item = audit["claims"][0]
    assert item["evidence_id"] == ev["id"]
    assert item["status"] == "manual_review_required"
    assert item["recommended_selected"] is False
    assert "truncated at 4000 characters" in item["reason"]

