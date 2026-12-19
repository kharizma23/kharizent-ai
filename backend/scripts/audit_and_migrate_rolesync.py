"""
Read-only audit and non-destructive grouping migration script for RoleSync `job_match_results`.

Usage:
  python scripts/audit_and_migrate_rolesync.py          # Dry-run read-only report
  python scripts/audit_and_migrate_rolesync.py --apply  # Apply non-destructive grouping into rolesync_comparisons
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.database.mongodb import MongoDBManager  # noqa: E402
from app.repositories.rolesync_repository import RolesyncRepository  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and non-destructively group RoleSync records.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Materialize grouped comparisons into `rolesync_comparisons` without modifying or deleting `job_match_results`.",
    )
    args = parser.parse_args()

    settings = get_settings()
    db = MongoDBManager.get_database(settings)
    repo = RolesyncRepository(db)

    try:
        report = repo.dry_run_migration_audit()
        print("=== ROLESYNC DRY-RUN AUDIT ===")
        print(json.dumps(report, indent=2, default=str))

        if args.apply:
            MongoDBManager.ensure_indexes(settings)
            user_ids = sorted(
                {str(g["user_id"]) for g in report["all_proposed_groups"] if g.get("user_id")}
            )
            totals = {"groups_created": 0, "versions_backfilled": 0}
            for uid in user_ids:
                res = repo.sync_legacy_records_for_user(uid)
                totals["groups_created"] += res["groups_created"]
                totals["versions_backfilled"] += res["versions_backfilled"]

            after_raw = db.job_match_results.count_documents({})
            after_grouped = db.rolesync_comparisons.count_documents({})
            print("\n=== NON-DESTRUCTIVE MIGRATION APPLIED ===")
            print(
                json.dumps(
                    {
                        "raw_job_match_results_after": after_raw,
                        "grouped_rolesync_comparisons_after": after_grouped,
                        "backfill_summary": totals,
                    },
                    indent=2,
                )
            )
        return 0
    finally:
        MongoDBManager.close_client()


if __name__ == "__main__":
    raise SystemExit(main())
