"""
Read-only audit, idempotent reversible canonicalization migration, and rollback utility
for KHARIZENT AI assessment-supported ProofVault records.

Usage:
  python scripts/audit_and_migrate_assessments.py            # Dry-run read-only report
  python scripts/audit_and_migrate_assessments.py --apply    # Reversible, non-destructive migration
  python scripts/audit_and_migrate_assessments.py --revert   # Restore pre-migration fields from migration_backup
"""

import argparse
from datetime import datetime, timezone
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

from pymongo.database import Database

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.algorithms.twin_engine import compute_assessment_calibration, compute_live_twin  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.database.mongodb import MongoDBManager  # noqa: E402
from app.repositories.evidence_repository import EvidenceRepository  # noqa: E402
from app.repositories.profile_repository import ProfileRepository  # noqa: E402
from app.services.assessment_bank import QUESTION_BANK  # noqa: E402
from app.services.catalog_data import SKILL_BY_ID, canonicalize_skill_reference  # noqa: E402
from app.services.history_service import record_competency_snapshot  # noqa: E402

MIGRATION_VERSION = "assessment-pipeline-v0.3"
_FRAC_RE = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")

_TECH_QUESTIONS_BY_SKILL: Dict[str, List[Dict[str, Any]]] = {}
for _q in QUESTION_BANK:
    if _q["track"] == "technical" and _q.get("skill_id"):
        _TECH_QUESTIONS_BY_SKILL.setdefault(str(_q["skill_id"]), []).append(dict(_q))


def _is_apticore_evidence(doc: Dict[str, Any]) -> bool:
    artifact = str(doc.get("artifact_title") or "")
    meta = doc.get("source_metadata") or {}
    return meta.get("track") == "apticore" or artifact.startswith("AptiCore Diagnostic")


def build_assessment_migration_plan(db: Database) -> Dict[str, Any]:
    """Compute a read-only dry-run plan describing every record that would be canonicalized."""
    docs = list(db.skill_evidence.find({"evidence_source": "Assessment-supported"}, {"_id": 0}))
    actions: List[Dict[str, Any]] = []

    for doc in docs:
        artifact = str(doc.get("artifact_title") or "")
        orig_sid = str(doc.get("skill_id") or "")
        orig_name = str(doc.get("skill_name") or "")
        orig_score = int(doc.get("proficiency_score") or 0)
        is_already_migrated = (doc.get("migration_version") == MIGRATION_VERSION)

        if _is_apticore_evidence(doc):
            if orig_sid != "apticore-aggregate" or doc.get("applies_to_technical_competency", True):
                frac = _FRAC_RE.search(artifact)
                c_cnt = int(frac.group(1)) if frac else None
                t_cnt = int(frac.group(2)) if frac else None
                raw_acc = round((c_cnt / max(1, t_cnt)) * 100.0, 1) if (c_cnt is not None and t_cnt) else float(orig_score)
                actions.append(
                    {
                        "evidence_id": doc["id"],
                        "user_id": doc["user_id"],
                        "action": "reclassify_apticore_out_of_technical_communication",
                        "already_migrated": is_already_migrated,
                        "before": {
                            "skill_id": orig_sid,
                            "skill_name": orig_name,
                            "proficiency_score": orig_score,
                            "applies_to_technical_competency": doc.get("applies_to_technical_competency", True),
                        },
                        "after": {
                            "skill_id": "apticore-aggregate",
                            "skill_name": "AptiCore General Aptitude (Aggregate)",
                            "category": "Aptitude",
                            "proficiency_score": round(raw_acc),
                            "applies_to_technical_competency": False,
                            "source_metadata": {
                                **(doc.get("source_metadata") or {}),
                                "track": "apticore",
                                "correct_count": c_cnt,
                                "total_questions": t_cnt,
                                "raw_accuracy_pct": raw_acc,
                            },
                        },
                    }
                )
            continue

        canon_sid, canon_name, is_known = canonicalize_skill_reference(orig_sid or orig_name)
        if not is_known:
            canon_sid, canon_name, is_known = canonicalize_skill_reference(orig_name)
        if not is_known or canon_sid not in SKILL_BY_ID:
            continue

        frac = _FRAC_RE.search(artifact)
        meta = dict(doc.get("source_metadata") or {})
        c_cnt = meta.get("correct_count") if meta.get("correct_count") is not None else (int(frac.group(1)) if frac else None)
        t_cnt = meta.get("total_questions") if meta.get("total_questions") is not None else (int(frac.group(2)) if frac else None)
        bank_qs = _TECH_QUESTIONS_BY_SKILL.get(canon_sid, [])
        diffs = meta.get("difficulties") or [str(q["difficulty"]) for q in bank_qs[: int(t_cnt or 1)]] or ["Intermediate"]
        if c_cnt is not None and t_cnt:
            raw_acc = round((int(c_cnt) / max(1, int(t_cnt))) * 100.0, 1)
            cal = compute_assessment_calibration(
                raw_accuracy_pct=raw_acc,
                distinct_questions_count=int(t_cnt),
                difficulties=list(diffs),
            )
            new_score = cal["calibrated_proficiency"]
            q_outcomes = meta.get("question_outcomes")
            if not q_outcomes and len(bank_qs) == int(t_cnt):
                q_outcomes = {
                    q["id"]: {
                        "is_correct": (idx < int(c_cnt)),
                        "difficulty": str(q["difficulty"]),
                    }
                    for idx, q in enumerate(bank_qs)
                }
            new_meta = {
                **meta,
                "track": "technical",
                "correct_count": int(c_cnt),
                "total_questions": int(t_cnt),
                "raw_accuracy_pct": cal["raw_accuracy_pct"],
                "calibrated_proficiency": new_score,
                "evidence_confidence": cal["evidence_confidence"],
                "confidence_label": cal["confidence_label"],
                "difficulties": list(diffs),
            }
            if q_outcomes:
                new_meta["question_outcomes"] = q_outcomes
                new_meta["question_ids"] = list(q_outcomes.keys())
        else:
            new_score = orig_score
            new_meta = meta

        needs_update = (
            orig_sid != canon_sid
            or orig_name != canon_name
            or orig_score != new_score
            or not is_already_migrated
        )
        if needs_update:
            actions.append(
                {
                    "evidence_id": doc["id"],
                    "user_id": doc["user_id"],
                    "action": "canonicalize_and_calibrate_technical_assessment",
                    "already_migrated": is_already_migrated,
                    "before": {
                        "skill_id": orig_sid,
                        "skill_name": orig_name,
                        "category": doc.get("category"),
                        "proficiency_score": orig_score,
                        "source_metadata": doc.get("source_metadata"),
                    },
                    "after": {
                        "skill_id": canon_sid,
                        "skill_name": canon_name,
                        "category": SKILL_BY_ID[canon_sid]["category"],
                        "proficiency_score": new_score,
                        "applies_to_technical_competency": True,
                        "is_canonical_skill": True,
                        "source_metadata": new_meta,
                    },
                }
            )

    return {
        "mode": "dry_run_read_only",
        "migration_version": MIGRATION_VERSION,
        "total_assessment_evidence_inspected": len(docs),
        "records_requiring_update": len(actions),
        "records_deleted": 0,
        "actions": actions,
    }


def apply_assessment_migration(db: Database, *, record_snapshots: bool = True) -> Dict[str, Any]:
    """Apply the idempotent, reversible migration without deleting any user document."""
    plan = build_assessment_migration_plan(db)
    now_iso = datetime.now(timezone.utc).isoformat()
    updated_count = 0
    touched_users = set()

    for act in plan["actions"]:
        eid = act["evidence_id"]
        uid = act["user_id"]
        current = db.skill_evidence.find_one({"id": eid, "user_id": uid}, {"_id": 0})
        if not current:
            continue
        # Preserve original pre-migration values permanently unless already backed up
        backup = current.get("migration_backup") or dict(act["before"])
        after = dict(act["after"])
        after["migration_version"] = MIGRATION_VERSION
        after["migrated_at"] = now_iso
        after["migration_backup"] = backup
        if "calibrated_proficiency" in (after.get("source_metadata") or {}):
            after["proficiency_score"] = int(after["source_metadata"]["calibrated_proficiency"])
        db.skill_evidence.update_one({"id": eid, "user_id": uid}, {"$set": after})
        updated_count += 1
        touched_users.add(uid)

    if record_snapshots:
        for uid in sorted(touched_users):
            record_competency_snapshot(db, uid, "migration:canonical_assessment_calibration")

    return {
        "mode": "applied_reversible",
        "migration_version": MIGRATION_VERSION,
        "updated_count": updated_count,
        "records_deleted": 0,
        "users_recalculated": sorted(touched_users),
    }


def revert_assessment_migration(db: Database) -> Dict[str, Any]:
    """Restore original fields from `migration_backup` for 100% reversibility."""
    docs = list(db.skill_evidence.find({"migration_version": MIGRATION_VERSION}, {"_id": 0}))
    reverted = 0
    for doc in docs:
        backup = doc.get("migration_backup")
        if not isinstance(backup, dict):
            continue
        restore_set = {
            "skill_id": backup.get("skill_id"),
            "skill_name": backup.get("skill_name"),
            "proficiency_score": backup.get("proficiency_score"),
            "applies_to_technical_competency": backup.get("applies_to_technical_competency", True),
            "source_metadata": backup.get("source_metadata"),
            "migration_version": None,
        }
        if "category" in backup and backup["category"] is not None:
            restore_set["category"] = backup["category"]
        db.skill_evidence.update_one(
            {"id": doc["id"], "user_id": doc["user_id"]},
            {"$set": restore_set},
        )
        reverted += 1
    return {"mode": "reverted", "reverted_count": reverted}


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and safely migrate assessment ProofVault evidence.")
    parser.add_argument("--apply", action="store_true", help="Apply reversible canonicalization + calibration.")
    parser.add_argument("--revert", action="store_true", help="Revert migrated fields using migration_backup.")
    args = parser.parse_args()

    settings = get_settings()
    db = MongoDBManager.get_database(settings)
    try:
        if args.revert:
            print(json.dumps(revert_assessment_migration(db), indent=2, default=str))
            return 0

        plan = build_assessment_migration_plan(db)
        print("=== ASSESSMENT EVIDENCE DRY-RUN AUDIT ===")
        print(json.dumps(plan, indent=2, default=str))

        if args.apply:
            res = apply_assessment_migration(db, record_snapshots=True)
            print("\n=== MIGRATION APPLIED (REVERSIBLE) ===")
            print(json.dumps(res, indent=2, default=str))
            for uid in res["users_recalculated"]:
                prof = ProfileRepository(db).get_by_user_id(uid) or {}
                evs = EvidenceRepository(db).list_for_user(uid)
                twin = compute_live_twin(
                    user_id=uid,
                    target_role_slug=prof.get("target_role_slug") or "python-developer",
                    career_interests=prof.get("career_interests") or [],
                    self_reported_skills=prof.get("self_reported_skills") or [],
                    evidence_docs=evs,
                )
                py_rec = next((r for r in twin.role_recommendations if r.role_slug == twin.target_role_slug), None)
                print(
                    f"\nPOST-MIGRATION LIVE TWIN ({twin.target_role_title}): "
                    f"compatibility={py_rec.compatibility_score if py_rec else None}% | "
                    f"verified_cov={py_rec.verified_coverage_pct if py_rec else None}% | "
                    f"benchmarks={[f'{b.skill_name}:{b.current_verified}/{b.required_level}' for b in twin.role_benchmarks]}"
                )
        return 0
    finally:
        MongoDBManager.close_client()


if __name__ == "__main__":
    raise SystemExit(main())
