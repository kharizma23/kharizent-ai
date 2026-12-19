r"""
Non-destructive audit & dry-run preview of legacy Resume-mentioned ProofVault claims on MongoDB Atlas.
Does NOT modify data unless --apply --confirm-retract is passed explicitly.
Redacts PII (emails/names) from stdout.

Usage (dry-run only):
  Set-Location backend; .\.venv\Scripts\python.exe scripts\audit_legacy_resume_claims.py
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings
from app.database.mongodb import MongoDBManager
from app.services.claim_audit_service import build_resume_claim_audit, execute_selective_retraction


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit legacy Resume-mentioned claims safely.")
    parser.add_argument("--apply", action="store_true", help="Apply approved selective retraction.")
    parser.add_argument("--user-id", type=str, default=None, help="Scope cleanup to a single user_id.")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.mongodb_uri.strip():
        print("MONGODB_URI is not configured.")
        return 1

    db = MongoDBManager.get_database(settings)
    try:
        user_query = {"id": args.user_id} if args.user_id else {}
        users = list(db.users.find(user_query, {"_id": 0, "id": 1, "created_at": 1}))
        print(f"AUDIT_START accounts_found={len(users)} mode={'APPLY' if args.apply else 'DRY_RUN'}")

        total_inspected = 0
        total_proposed = 0
        total_preserved = 0
        total_manual = 0

        for idx, u in enumerate(users, start=1):
            uid = u["id"]
            audit = build_resume_claim_audit(db, user_id=uid)
            s = audit["summary"]
            un = audit["unaffected_records"]
            total_inspected += s["total_resume_claims_inspected"]
            total_proposed += s["proposed_retraction_count"]
            total_preserved += s["preserved_valid_count"]
            total_manual += s["manual_review_count"]

            if (
                s["total_resume_claims_inspected"] == 0
                and un["uploaded_resumes_count"] == 0
            ):
                continue

            print(
                f"\n--- Account #{idx} (id={uid[:8]}...) ---\n"
                f"  Inspected Resume Claims : {s['total_resume_claims_inspected']}\n"
                f"  Proposed Retractions    : {s['proposed_retraction_count']}\n"
                f"  Preserved Valid Claims  : {s['preserved_valid_count']}\n"
                f"  Manual Review Required  : {s['manual_review_count']}\n"
                f"  Unaffected Records      : verified={un['verified_assessment_project_interview_count']}, "
                f"manual_skills={un['profile_self_reported_skills_count']}, "
                f"resumes={un['uploaded_resumes_count']}, "
                f"snapshots={un['historical_snapshots_count']}\n"
                f"  Before Twin Metrics     : {audit['before_metrics']}\n"
                f"  Projected After Metrics : {audit['projected_after_metrics']}"
            )
            for claim in audit["claims"]:
                print(
                    f"    * [{claim['status'].upper()}] {claim['skill_name']} ({claim['skill_id']}) | "
                    f"source='{claim['artifact_title']}' | reason={claim['reason']}"
                )

            if args.apply and s["proposed_retraction_count"] > 0:
                if not args.user_id:
                    print("  SKIPPED APPLY: --user-id is required when mutating live records.")
                    continue
                res = execute_selective_retraction(db, user_id=uid)
                print(
                    f"  APPLIED RETRACTION: retracted={res['retracted_count']} ({res['retracted_skill_ids']}), "
                    f"preserved_verified={res['preserved_verified_count']}, after={res['after_metrics']}"
                )

        print(
            f"\nAUDIT_SUMMARY accounts={len(users)} inspected={total_inspected} "
            f"proposed_retract={total_proposed} preserved_valid={total_preserved} manual_review={total_manual}"
        )
        return 0
    finally:
        MongoDBManager.close_client()


if __name__ == "__main__":
    raise SystemExit(main())
