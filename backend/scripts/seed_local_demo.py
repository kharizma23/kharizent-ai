r"""
Optional, idempotent LOCAL demonstration seed script for KHARIZENT AI.

SAFETY GUARANTEES:
- Refuses to run unless resolved DB points strictly to localhost / 127.0.0.1.
- Never modifies or overwrites real local user accounts.
- Uses dedicated fictional account: demo.student@kharizent-demo.com / DemoPass#2026
- Supports `--remove` to delete ONLY the demo account and its owned records.

Usage (from backend/):
  $env:DATABASE_MODE="local"; .\.venv\Scripts\python.exe scripts\seed_local_demo.py
  $env:DATABASE_MODE="local"; .\.venv\Scripts\python.exe scripts\seed_local_demo.py --remove
"""

import argparse
from datetime import datetime, timedelta, timezone
import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.database.mongodb import MongoDBManager  # noqa: E402
from app.repositories.evidence_repository import EvidenceRepository  # noqa: E402
from app.repositories.rolesync_repository import RolesyncRepository  # noqa: E402
from app.schemas.auth import LoginRequest  # noqa: E402
from app.security.passwords import hash_password, verify_password  # noqa: E402
from app.services.assessment_bank import QUESTION_BANK  # noqa: E402
from app.services.history_service import record_competency_snapshot  # noqa: E402
from app.algorithms.pathforge import generate_adaptive_roadmap  # noqa: E402
from app.services.resume_service import (  # noqa: E402
    analyze_job_description_match,
    compute_deterministic_resume_analysis,
)

DEMO_EMAIL = "demo.student@kharizent-demo.com"
LEGACY_DEMO_EMAIL = "demo.student@kharizent.local"
DEMO_PASSWORD_HINT = "DemoPass#2026"
DEMO_NAME = "Aarav Kulkarni (Demo Student)"


def _assert_local_only(settings) -> None:
    uri = settings.resolved_mongodb_uri
    mode = settings.resolved_database_mode
    if mode != "local" or not (
        uri.startswith("mongodb://127.0.0.1") or uri.startswith("mongodb://localhost")
    ):
        raise RuntimeError(
            "SAFETY ABORT: seed_local_demo.py can ONLY run against local MongoDB "
            "(set DATABASE_MODE=local with mongodb://127.0.0.1:27017). Refusing to run."
        )


def _remove_demo_account(db) -> int:
    candidates = list(
        db.users.find({"email": {"$in": [DEMO_EMAIL, LEGACY_DEMO_EMAIL]}}, {"_id": 0, "id": 1, "email": 1})
    )
    if not candidates:
        print(f"[DEMO CLEANUP] Demo account '{DEMO_EMAIL}' does not exist; nothing removed.")
        return 0
    collections = [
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
    ]
    total = 0
    for existing in candidates:
        uid = existing["id"]
        for col_name in collections:
            res = db[col_name].delete_many({"$or": [{"user_id": uid}, {"id": uid}]})
            total += int(getattr(res, "deleted_count", 0))
        print(f"[DEMO CLEANUP] Removed synthetic demo account '{existing['email']}' (id={uid}).")
    print(f"[DEMO CLEANUP] Total synthetic demo documents deleted: {total}.")
    return total


def validate_demo_credentials_with_api_schema() -> LoginRequest:
    """Validate seeded demo credentials against the exact FastAPI LoginRequest schema."""
    return LoginRequest(email=DEMO_EMAIL, password=DEMO_PASSWORD_HINT)


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed or remove KHARIZENT AI local demo account.")
    parser.add_argument("--remove", action="store_true", help="Remove only the demo account.")
    args = parser.parse_args()

    get_settings.cache_clear()
    settings = get_settings()
    settings.database_mode = "local"
    _assert_local_only(settings)

    MongoDBManager.ensure_indexes(settings)
    db = MongoDBManager.get_database(settings)

    try:
        validate_demo_credentials_with_api_schema()
        if args.remove:
            _remove_demo_account(db)
            return 0

        now = datetime.now(timezone.utc)
        existing = db.users.find_one({"email": DEMO_EMAIL}, {"_id": 0})
        if existing:
            updates: dict = {}
            if not verify_password(DEMO_PASSWORD_HINT, existing.get("password_hash", "")):
                updates["password_hash"] = hash_password(DEMO_PASSWORD_HINT)
            if existing.get("is_active") is not True:
                updates["is_active"] = True
            if existing.get("onboarding_completed") is not True:
                updates["onboarding_completed"] = True
            if updates:
                updates["updated_at"] = now.isoformat()
                db.users.update_one({"id": existing["id"]}, {"$set": updates})
            print(
                f"[DEMO SEED] Demo account '{DEMO_EMAIL}' already exists (id={existing['id']}). "
                "Preserving existing data (pass --remove first to recreate cleanly)."
            )
            return 0

        legacy = db.users.find_one({"email": LEGACY_DEMO_EMAIL}, {"_id": 0})
        if legacy:
            if db.users.find_one({"email": DEMO_EMAIL}, {"_id": 0, "id": 1}):
                print(
                    f"[DEMO MIGRATION] Conflict: target '{DEMO_EMAIL}' already exists alongside legacy '{LEGACY_DEMO_EMAIL}'. Aborting migration safely."
                )
                return 1
            user_updates: dict = {
                "email": DEMO_EMAIL,
                "is_active": True,
                "onboarding_completed": True,
                "updated_at": now.isoformat(),
            }
            if not verify_password(DEMO_PASSWORD_HINT, legacy.get("password_hash", "")):
                user_updates["password_hash"] = hash_password(DEMO_PASSWORD_HINT)
            db.users.update_one({"id": legacy["id"]}, {"$set": user_updates})
            db.student_profiles.update_one(
                {"user_id": legacy["id"]},
                {"$set": {"email": DEMO_EMAIL, "updated_at": now.isoformat()}},
            )
            print(
                f"[DEMO MIGRATION] Migrated local demo account '{LEGACY_DEMO_EMAIL}' -> '{DEMO_EMAIL}' "
                f"(id={legacy['id']}); preserved assessments, evidence, roadmaps, and snapshots."
            )
            return 0

        uid = str(uuid4())

        # 1. Demo User & Onboarded Student Profile
        db.users.insert_one(
            {
                "id": uid,
                "email": DEMO_EMAIL,
                "full_name": DEMO_NAME,
                "password_hash": hash_password(DEMO_PASSWORD_HINT),
                "role": "student",
                "is_active": True,
                "onboarding_completed": True,
                "is_demo_account": True,
                "created_at": (now - timedelta(days=5)).isoformat(),
                "updated_at": now.isoformat(),
            }
        )
        db.student_profiles.insert_one(
            {
                "user_id": uid,
                "email": DEMO_EMAIL,
                "full_name": DEMO_NAME,
                "is_demo_account": True,
                "country": "India",
                "institution": "National Institute of Technology",
                "degree": "B.Tech",
                "branch_or_major": "Computer Science & Engineering",
                "academic_status": "Final Year Student",
                "graduation_year": 2027,
                "target_role_slug": "python-developer",
                "career_interests": ["Backend Systems", "API Engineering"],
                "self_reported_skills": ["Python", "SQL & Relational Databases", "Git & Version Control"],
                "custom_skills": [],
                "weekly_learning_hours": 12,
                "learning_preference": "hands_on",
                "ai_processing_consent": False,
                "onboarding_completed": True,
                "created_at": (now - timedelta(days=5)).isoformat(),
                "updated_at": now.isoformat(),
            }
        )
        record_competency_snapshot(db, uid, "onboarding")

        # 2. Sample Resume Analysis + Reviewed Claims
        sample_resume_text = (
            "Aarav Kulkarni\nEducation\nB.Tech in Computer Science and Engineering (2023-2027)\n"
            "Skills\nPython, FastAPI, SQL, PostgreSQL, MongoDB, Git, Pytest, Docker\n"
            "Projects\nBuilt an explainable REST API document analyzer achieving 88% unit test coverage "
            "and 35% faster query latency using indexed MongoDB collections.\n"
        )
        res_analysis = compute_deterministic_resume_analysis(
            filename="demo_aarav_resume.pdf",
            text=sample_resume_text,
        )
        res_analysis["ai_status"] = "not_requested"
        res_analysis["synced_to_proofvault"] = True
        res_analysis["synced_skill_ids"] = ["python", "fastapi", "sql", "mongodb", "git"]
        db.resumes.insert_one(
            {
                "id": res_analysis["id"],
                "user_id": uid,
                "filename": "demo_aarav_resume.pdf",
                "extracted_text_preview": sample_resume_text,
                "analysis": res_analysis,
                "created_at": (now - timedelta(days=3)).isoformat(),
            }
        )

        ev_repo = EvidenceRepository(db)
        for sk in ["Python", "FastAPI", "SQL & Relational Databases", "MongoDB & NoSQL", "Git & Version Control"]:
            ev_repo.add_evidence(
                user_id=uid,
                skill_name=sk,
                proficiency_score=60,
                evidence_source="Resume-mentioned",
                artifact_title="Resume upload: demo_aarav_resume.pdf (Demo)",
                notes="Extracted from fictional demo resume (unverified claim).",
                verified_by_system=False,
            )
        ev_repo.add_evidence(
            user_id=uid,
            skill_name="FastAPI",
            proficiency_score=55,
            evidence_source="Project-supported",
            artifact_title="Demo Inventory REST API",
            artifact_url="https://github.com/demo-student/inventory-api",
            notes="Self-submitted demo project artifact (unverified claim).",
            verified_by_system=False,
        )
        record_competency_snapshot(db, uid, "resumelens:demo_aarav_resume.pdf")

        # 3. Assessment Attempts (Technical + AptiCore) + Calibrated Evidence
        tech_meta = {
            "python": ("Python", 2, 2, ["tech-1", "tech-2"], {"tech-1": {"is_correct": True, "difficulty": "Beginner"}, "tech-2": {"is_correct": True, "difficulty": "Intermediate"}}, 64, 100.0, ["Beginner", "Intermediate"]),
            "sql": ("SQL & Relational Databases", 1, 1, ["tech-3"], {"tech-3": {"is_correct": True, "difficulty": "Intermediate"}}, 51, 100.0, ["Intermediate"]),
            "oop": ("Object-Oriented Programming", 1, 1, ["tech-9"], {"tech-9": {"is_correct": True, "difficulty": "Intermediate"}}, 51, 100.0, ["Intermediate"]),
            "testing": ("Automated Software Testing", 1, 1, ["tech-8"], {"tech-8": {"is_correct": True, "difficulty": "Intermediate"}}, 51, 100.0, ["Intermediate"]),
            "dsa": ("Data Structures & Algorithms", 0, 1, ["tech-7"], {"tech-7": {"is_correct": False, "difficulty": "Intermediate"}}, 0, 0.0, ["Intermediate"]),
        }
        tech_attempt_id = str(uuid4())
        db.assessment_attempts.insert_one(
            {
                "id": tech_attempt_id,
                "user_id": uid,
                "track": "technical",
                "total_questions": 6,
                "correct_count": 5,
                "accuracy_pct": 83.3,
                "duration_seconds": 185,
                "weak_topics": ["Data Structures & Algorithms"],
                "created_at": (now - timedelta(days=1)).isoformat(),
            }
        )
        for _, (name, corr, tot, qids, outcomes, cal_prof, raw_acc, diffs) in tech_meta.items():
            ev_repo.add_evidence(
                user_id=uid,
                skill_name=name,
                proficiency_score=cal_prof,
                evidence_source="Assessment-supported",
                artifact_title=f"Technical Assessment ({name}: {corr}/{tot})",
                notes=f"Demo assessment evidence ({corr}/{tot}, {raw_acc}% raw, {cal_prof}% calibrated).",
                verified_by_system=True,
                require_canonical=True,
                source_metadata={
                    "attempt_id": tech_attempt_id,
                    "track": "technical",
                    "question_ids": qids,
                    "question_outcomes": outcomes,
                    "correct_count": corr,
                    "total_questions": tot,
                    "raw_accuracy_pct": raw_acc,
                    "calibrated_proficiency": cal_prof,
                    "difficulties": diffs,
                },
            )

        apt_qs = [q for q in QUESTION_BANK if q["track"] == "apticore"]
        db.assessment_attempts.insert_one(
            {
                "id": str(uuid4()),
                "user_id": uid,
                "track": "apticore",
                "total_questions": len(apt_qs),
                "correct_count": 6,
                "accuracy_pct": 75.0,
                "duration_seconds": 210,
                "weak_topics": ["Probability"],
                "domain_breakdown": {
                    "quantitative": {"correct": 4, "total": 6, "accuracy_pct": 66.7},
                    "logical": {"correct": 1, "total": 1, "accuracy_pct": 100.0},
                    "verbal": {"correct": 1, "total": 1, "accuracy_pct": 100.0},
                },
                "created_at": (now - timedelta(hours=12)).isoformat(),
            }
        )

        # 4. RoleSync Comparisons (Grouped) + PathForge Roadmap + Interview Session
        evs = ev_repo.list_for_user(uid)
        rs_repo = RolesyncRepository(db)
        rs1 = analyze_job_description_match(
            job_title="Python Backend Developer Intern",
            jd_text=(
                "Required Qualifications:\n"
                "- Knowledge of Python programming and Object-Oriented Programming.\n"
                "- Experience with FastAPI or Flask.\n"
                "- Knowledge of SQL and MongoDB.\n"
                "- Understanding of automated software testing using Pytest.\n"
                "Preferred Qualifications:\n"
                "- Experience with Docker and Kubernetes.\n"
            ),
            self_reported_skills=["Python", "SQL & Relational Databases", "Git & Version Control"],
            evidence_docs=evs,
            latest_resume_text=sample_resume_text,
        )
        rs_repo.upsert_evaluation(uid, rs1)

        roadmap = generate_adaptive_roadmap(
            user_id=uid,
            target_role_slug="python-developer",
            career_interests=["python-developer", "backend-engineer", "ai-ml-engineer"],
            self_reported_skills=["Python", "SQL & Relational Databases", "Git & Version Control"],
            evidence_docs=evs,
            weekly_learning_hours=12,
            learning_preference="hands-on",
        )
        db.learning_roadmaps.update_one(
            {"user_id": uid, "target_role_slug": roadmap["target_role_slug"]},
            {"$set": roadmap},
            upsert=True,
        )

        db.interview_sessions.insert_one(
            {
                "id": str(uuid4()),
                "user_id": uid,
                "interview_type": "technical",
                "target_role_slug": "python-developer",
                "target_role_title": "Python Developer",
                "questions": [
                    {
                        "prompt": "Explain why FastAPI uses Pydantic models for request validation.",
                        "skill_id": "fastapi",
                        "skill_name": "FastAPI",
                    }
                ],
                "responses": [
                    {
                        "question_index": 0,
                        "question_prompt": "Explain why FastAPI uses Pydantic models for request validation.",
                        "answer_text": "Pydantic enforces runtime type validation, generates OpenAPI schemas automatically, and prevents leaking internal database fields via response_model.",
                        "evaluation": {
                            "evaluation_mode": "deterministic_rubric",
                            "overall_score": 78,
                            "rubric": {"technical_correctness": 80, "relevance": 85, "clarity": 75, "completeness": 72, "structure": 78, "examples": 78},
                            "strengths": ["Clear explanation of response_model safety and schema contracts."],
                            "gaps": ["Mention ValidationError HTTP 422 payload behavior explicitly."],
                            "improved_answer_tip": "Cite an explicit example such as rejecting invalid manual ProofVault evidence sources with 422.",
                            "adaptive_followup_question": "How would you keep domain scoring deterministic alongside Gemini feedback?",
                        },
                    }
                ],
                "overall_score": 78,
                "status": "completed",
                "created_at": (now - timedelta(hours=6)).isoformat(),
            }
        )

        record_competency_snapshot(db, uid, "assessment:technical")
        print("[DEMO SEED] Seeded local demo account cleanly:")
        print(f"  Email    : {DEMO_EMAIL}")
        print(f"  Password : {DEMO_PASSWORD_HINT}")
        print("  Target   : python-developer (100% isolated from your personal account)")
        return 0
    finally:
        MongoDBManager.close_client()


if __name__ == "__main__":
    raise SystemExit(main())
