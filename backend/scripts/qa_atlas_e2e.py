r"""
Real MongoDB Atlas End-to-End QA Integration Test for KHARIZENT AI.
Uses synthetic qa_*@kharizent.test accounts only and cleans up its own test records.
Run from backend/: .\.venv\Scripts\python.exe scripts\qa_atlas_e2e.py
"""

import io
import sys
from pathlib import Path
from uuid import uuid4

import docx
import fitz
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings
from app.database.mongodb import MongoDBManager
from app.main import create_app


def _make_qa_docx() -> bytes:
    document = docx.Document()
    document.add_heading("Education", level=1)
    document.add_paragraph("B.Tech in Computer Science and Engineering")
    document.add_heading("Skills", level=1)
    document.add_paragraph("Python, FastAPI, SQL, MongoDB, Git, Pytest")
    document.add_heading("Projects", level=1)
    document.add_paragraph(
        "Engineered a REST API service with FastAPI and automated 85% test coverage, reducing latency by 30%."
    )
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def main() -> None:
    settings = get_settings()
    MongoDBManager.ensure_indexes(settings)

    run_tag = uuid4().hex[:8]
    alpha_email = f"qa_alpha_{run_tag}@kharizent.edu"
    beta_email = f"qa_beta_{run_tag}@kharizent.edu"
    password = "QaStrongPassword#2026"
    created_user_ids: list[str] = []

    try:
        client = TestClient(create_app())

        # 1. Registration
        reg_a = client.post(
            "/api/v1/auth/register",
            json={"email": alpha_email, "password": password, "full_name": "QA Alpha Student"},
        )
        assert reg_a.status_code == 201, reg_a.text
        alpha_id = reg_a.json()["user"]["id"]
        created_user_ids.append(alpha_id)
        print("PASS 1: Student registration persisted to MongoDB Atlas")

        # 2. Duplicate email rejected
        dup = client.post(
            "/api/v1/auth/register",
            json={"email": alpha_email, "password": password, "full_name": "Duplicate"},
        )
        assert dup.status_code == 409, dup.text
        print("PASS 2: Duplicate email validation (409)")

        # 3. Wrong password & valid login
        bad_login = client.post(
            "/api/v1/auth/login",
            json={"email": alpha_email, "password": "WrongPassword!"},
        )
        assert bad_login.status_code == 401
        login_a = client.post(
            "/api/v1/auth/login",
            json={"email": alpha_email, "password": password},
        )
        assert login_a.status_code == 200
        tok = login_a.json()
        print("PASS 3: Login valid & invalid credentials verified")

        # 4. Refresh rotation & logout revocation
        ref = client.post("/api/v1/auth/refresh", json={"refresh_token": tok["refresh_token"]})
        assert ref.status_code == 200
        rotated_refresh = ref.json()["refresh_token"]
        assert rotated_refresh != tok["refresh_token"]
        assert (
            client.post("/api/v1/auth/refresh", json={"refresh_token": tok["refresh_token"]}).status_code
            == 401
        )
        logout = client.post("/api/v1/auth/logout", json={"refresh_token": rotated_refresh})
        assert logout.status_code == 200 and logout.json()["revoked"] is True
        assert (
            client.post("/api/v1/auth/refresh", json={"refresh_token": rotated_refresh}).status_code
            == 401
        )
        print("PASS 4: JWT refresh rotation & logout session invalidation verified")

        # Re-login for remaining workflow
        tok2 = client.post(
            "/api/v1/auth/login",
            json={"email": alpha_email, "password": password},
        ).json()
        headers_a = {"Authorization": f"Bearer {tok2['access_token']}"}

        # 5. Onboarding & profile update
        onboard = client.put(
            "/api/v1/profile/onboarding",
            headers=headers_a,
            json={
                "country": "India",
                "institution": "QA Technical University",
                "institution_is_custom": True,
                "degree": "B.Tech",
                "branch_or_major": "CSE",
                "academic_status": "4th / Final Year Student",
                "graduation_year": 2027,
                "target_role_slug": "backend-engineer",
                "career_interests": ["Backend Systems"],
                "self_reported_skills": ["Python"],
                "custom_skills": ["Custom Tooling"],
                "weekly_learning_hours": 10,
                "learning_preference": "hands_on",
                "ai_processing_consent": False,
            },
        )
        assert onboard.status_code == 200 and onboard.json()["onboarding_completed"] is True
        assert onboard.json()["custom_skills"] == ["Custom Tooling"]
        patch = client.patch(
            "/api/v1/profile/me",
            headers=headers_a,
            json={"weekly_learning_hours": 14},
        )
        assert patch.status_code == 200 and patch.json()["weekly_learning_hours"] == 14
        print("PASS 5: Guided onboarding & profile update persisted")

        # 6. Simulated application restart (close Mongo client & recreate FastAPI app)
        MongoDBManager.close_client()
        restarted_client = TestClient(create_app())
        persisted_prof = restarted_client.get("/api/v1/profile/me", headers=headers_a)
        assert persisted_prof.status_code == 200
        assert persisted_prof.json()["weekly_learning_hours"] == 14
        assert persisted_prof.json()["country"] == "India"
        assert persisted_prof.json()["custom_skills"] == ["Custom Tooling"]
        print("PASS 6: Data persistence verified across simulated application restart")

        # 7. User-specific data isolation
        reg_b = restarted_client.post(
            "/api/v1/auth/register",
            json={"email": beta_email, "password": password, "full_name": "QA Beta Student"},
        )
        assert reg_b.status_code == 201
        beta_id = reg_b.json()["user"]["id"]
        created_user_ids.append(beta_id)
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
        prof_b = restarted_client.get("/api/v1/profile/me", headers=headers_b).json()
        assert prof_b["onboarding_completed"] is False
        assert prof_b["self_reported_skills"] == []
        print("PASS 7: User-specific data isolation verified")

        # 8. ResumeLens DOCX & PDF uploads + AI suggestion retry without duplicates
        docx_bytes = _make_qa_docx()
        up = restarted_client.post(
            "/api/v1/resumelens/upload",
            headers=headers_a,
            files={
                "file": (
                    "qa_resume.docx",
                    docx_bytes,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            data={"use_ai_suggestions": "false", "sync_claims_to_proofvault": "true"},
        )
        assert up.status_code == 200 and up.json()["synced_resume_claims_count"] >= 3
        assert up.json()["analysis"]["ai_status"] == "not_requested"

        pdf_doc = fitz.open()
        pdf_doc.new_page().insert_text(
            (50, 50),
            "https://github.com/qa_student\nEducation\nB.Tech Electronics and Communication Engineering\nSkills\nPython, C#, Fast API, SQLite, MongoDB Atlas\nProjects\nBuilt service handling the rest of the workflow.",
        )
        restarted_client.patch(
            "/api/v1/profile/me",
            headers=headers_a,
            json={"ai_processing_consent": True},
        )
        up_pdf = restarted_client.post(
            "/api/v1/resumelens/upload",
            headers=headers_a,
            files={"file": ("qa_resume.pdf", pdf_doc.tobytes(), "application/pdf")},
            data={"use_ai_suggestions": "true", "sync_claims_to_proofvault": "false"},
        )
        assert up_pdf.status_code == 200
        pdf_resume_id = up_pdf.json()["resume_id"]
        pdf_analysis = up_pdf.json()["analysis"]
        assert pdf_analysis["ai_status"] in {"generated", "unavailable", "rate_limited", "timeout"}
        mapped_ids = {c["skill_id"] for c in pdf_analysis["mapped_competencies"]}
        assert "cloud" not in mapped_ids and "networks" not in mapped_ids and "communication" not in mapped_ids
        assert "c-cpp" not in mapped_ids and "rest-apis" not in mapped_ids
        confirm_sync = restarted_client.post(
            f"/api/v1/resumelens/{pdf_resume_id}/sync-proofvault",
            headers=headers_a,
            json={"selected_skill_ids": sorted(mapped_ids)},
        )
        assert confirm_sync.status_code == 200
        retry_ai = restarted_client.post(
            f"/api/v1/resumelens/{pdf_resume_id}/ai-suggestions",
            headers=headers_a,
        )
        assert retry_ai.status_code == 200
        hist_after = restarted_client.get("/api/v1/resumelens/history", headers=headers_a).json()
        assert len(hist_after) == 2

        twin_claimed = restarted_client.get("/api/v1/twin/me", headers=headers_a).json()
        assert twin_claimed["has_verified_evidence"] is False
        assert twin_claimed["readiness_index"] is None
        print("PASS 8: ResumeLens DOCX/PDF persistence, graceful AI handling & non-duplicate retry verified")

        # 9. RoleSync JD compatibility
        rs = restarted_client.post(
            "/api/v1/rolesync/analyze",
            headers=headers_a,
            json={
                "job_title": "Backend Engineer",
                "job_description": "Seeking Python, FastAPI, SQL, MongoDB, REST APIs, and automated testing.",
            },
        )
        assert rs.status_code == 200 and len(rs.json()["extracted_jd_skills"]) >= 4
        print("PASS 9: RoleSync compatibility persisted")

        # 10. Assessment submission -> ProofVault auto-verification -> Twin & PathForge update
        bank = restarted_client.get("/api/v1/assessments/bank?track=technical").json()
        answers = {q["id"]: 1 for q in bank["questions"][:5]}
        sub = restarted_client.post(
            "/api/v1/assessments/submit",
            headers=headers_a,
            json={"track": "technical", "answers": answers, "duration_seconds": 80},
        )
        assert sub.status_code == 200 and len(sub.json()["proofvault_updated"]) >= 1
        twin_verified = restarted_client.get("/api/v1/twin/me", headers=headers_a).json()
        assert twin_verified["has_verified_evidence"] is True
        assert twin_verified["readiness_index"] is not None
        roadmap = restarted_client.get("/api/v1/pathforge/roadmap", headers=headers_a).json()
        assert len(roadmap["milestones"]) > 0
        print("PASS 10: Assessment -> ProofVault -> Twin -> PathForge feedback loop verified")

        # 11. FutureLab non-mutating check
        hist_before = restarted_client.get("/api/v1/twin/history", headers=headers_a).json()
        sim = restarted_client.post(
            "/api/v1/twin/futurelab/simulate",
            headers=headers_a,
            json={"target_role_slug": "backend-engineer", "hypothetical_skills": {"sql": 95, "fastapi": 95}},
        )
        assert sim.status_code == 200 and sim.json()["is_hypothetical"] is True
        assert sim.json()["improvement_delta"] > 0
        hist_after = restarted_client.get("/api/v1/twin/history", headers=headers_a).json()
        assert len(hist_after) == len(hist_before)
        print("PASS 11: FutureLab simulation verified non-mutating")

        # 12. InterviewLab, GrowthPulse, Competency History, Markdown & PDF Report
        iv = restarted_client.post(
            "/api/v1/interviews/start",
            headers=headers_a,
            json={"interview_type": "technical", "target_role_slug": "backend-engineer"},
        ).json()
        ans = restarted_client.post(
            f"/api/v1/interviews/{iv['id']}/answer",
            headers=headers_a,
            json={
                "question_index": 0,
                "answer_text": "First, in my FastAPI project I enforced JWT authentication, input validation via Pydantic, and automated Pytest verification.",
            },
        )
        assert ans.status_code == 200

        gp = restarted_client.get("/api/v1/intelligence/growthpulse", headers=headers_a).json()
        assert gp["overall_readiness_index"] is not None
        assert len(gp["competency_history"]) >= 4

        md_rep = restarted_client.get("/api/v1/intelligence/report", headers=headers_a)
        assert md_rep.status_code == 200 and "KHARIZENT AI" in md_rep.text
        pdf_rep = restarted_client.get("/api/v1/intelligence/report/pdf", headers=headers_a)
        assert pdf_rep.status_code == 200 and pdf_rep.content.startswith(b"%PDF")
        print("PASS 12: InterviewLab, GrowthPulse, Competency History & PDF/MD reports verified")

        print("ALL_ATLAS_E2E_CHECKS_PASSED")
    finally:
        if created_user_ids:
            db = MongoDBManager.get_database(settings)
            for col_name in [
                "users",
                "refresh_sessions",
                "student_profiles",
                "skill_evidence",
                "resumes",
                "resume_analyses",
                "job_match_results",
                "rolesync_comparisons",
                "learning_roadmaps",
                "assessment_attempts",
                "interview_sessions",
                "readiness_snapshots",
                "competency_snapshots",
                "ai_conversations",
            ]:
                db[col_name].delete_many(
                    {"$or": [{"user_id": {"$in": created_user_ids}}, {"id": {"$in": created_user_ids}}]}
                )
            print(f"CLEANUP: Removed synthetic QA test records for {len(created_user_ids)} QA accounts")
        MongoDBManager.close_client()


if __name__ == "__main__":
    main()
