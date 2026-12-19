"""Repository managing deduplicated RoleSync job comparisons and evaluation version history."""

from typing import Any, Dict, List, Optional
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.services.resume_service import (
    compute_comparison_key,
    compute_jd_fingerprint,
    normalize_job_description,
    normalize_job_title,
)


def _version_from_doc(
    doc: Dict[str, Any],
    *,
    version_number: int,
    prev_score: Optional[float],
    is_legacy_record: bool = False,
) -> Dict[str, Any]:
    """Build an immutable evaluation version snapshot from an analysis document."""
    score = doc.get("overall_compatibility_score")
    score_num = float(score) if isinstance(score, (int, float)) else None
    delta = (
        round(score_num - float(prev_score), 1)
        if (score_num is not None and isinstance(prev_score, (int, float)))
        else None
    )
    version_id = doc.get("version_id") or doc.get("id") or str(uuid4())
    return {
        "version_id": version_id,
        "id": doc.get("id") or version_id,
        "source_record_id": doc.get("source_record_id") or doc.get("id"),
        "version_number": version_number,
        "created_at": doc.get("created_at"),
        "overall_compatibility_score": doc.get("overall_compatibility_score"),
        "skill_coverage_pct": doc.get("skill_coverage_pct"),
        "tfidf_text_similarity_pct": doc.get("tfidf_text_similarity_pct"),
        "score_delta_from_previous": delta,
        "algorithm_version": doc.get("algorithm_version"),
        "extraction_algorithm_version": doc.get("extraction_algorithm_version"),
        "scoring_algorithm_version": doc.get("scoring_algorithm_version"),
        "evaluation_input_fingerprint": doc.get("evaluation_input_fingerprint"),
        "competency_snapshot_id": doc.get("competency_snapshot_id"),
        "is_legacy_record": is_legacy_record or bool(doc.get("is_legacy_record")),
        "extracted_jd_skills": list(doc.get("extracted_jd_skills") or []),
        "matched_verified_skills": list(doc.get("matched_verified_skills") or []),
        "matched_claimed_only_skills": list(doc.get("matched_claimed_only_skills") or []),
        "missing_skills": list(doc.get("missing_skills") or []),
        "required_skills": doc.get("required_skills"),
        "preferred_skills": doc.get("preferred_skills"),
        "unspecified_skills": doc.get("unspecified_skills"),
        "outside_catalog_skills": doc.get("outside_catalog_skills"),
        "alternative_requirements": doc.get("alternative_requirements"),
        "requirement_traceability": doc.get("requirement_traceability"),
        "score_breakdown": doc.get("score_breakdown"),
        "disclaimer": doc.get("disclaimer") or "",
        "preparation_recommendations": list(doc.get("preparation_recommendations") or []),
    }


def _identity_for_legacy_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Derive canonical grouping key from a raw job_match_results document without altering scores."""
    raw_jd = doc.get("job_description")
    has_jd = bool(isinstance(raw_jd, str) and raw_jd.strip())
    raw_title = str(doc.get("job_title") or "Untitled Role")
    clean_title = " ".join(raw_title.strip().split())
    norm_title = normalize_job_title(clean_title)

    if has_jd:
        norm_jd = normalize_job_description(raw_jd)  # type: ignore[arg-type]
        jd_fp = compute_jd_fingerprint(norm_jd)
        comp_key = compute_comparison_key(norm_title, jd_fp)
        return {
            "comparison_key": comp_key,
            "job_title": clean_title,
            "normalized_job_title": norm_title,
            "job_description": raw_jd.strip(),  # type: ignore[union-attr]
            "normalized_job_description": norm_jd,
            "job_description_fingerprint": jd_fp,
            "has_saved_job_description": True,
            "is_legacy": False,
        }

    # Never merge legacy summaries lacking complete JD text by job title alone.
    doc_id = str(doc.get("id") or uuid4())
    return {
        "comparison_key": f"legacy::{doc_id}",
        "job_title": clean_title,
        "normalized_job_title": norm_title,
        "job_description": None,
        "normalized_job_description": None,
        "job_description_fingerprint": None,
        "has_saved_job_description": False,
        "is_legacy": True,
    }


class RolesyncRepository:
    """Concurrency-safe, user-isolated repository for grouped RoleSync job comparisons."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.collection = db.rolesync_comparisons
        self.legacy_collection = db.job_match_results

    def sync_legacy_records_for_user(self, user_id: str) -> Dict[str, int]:
        """
        Non-destructively materialize any prior `job_match_results` rows for `user_id` into
        grouped `rolesync_comparisons` documents. Never mutates or deletes `job_match_results`.
        """
        legacy_docs = list(self.legacy_collection.find({"user_id": user_id}, {"_id": 0}))
        if not legacy_docs:
            return {"groups_created": 0, "versions_backfilled": 0}

        grouped: Dict[str, List[tuple[Dict[str, Any], Dict[str, Any]]]] = {}
        for doc in legacy_docs:
            ident = _identity_for_legacy_doc(doc)
            grouped.setdefault(ident["comparison_key"], []).append((ident, doc))

        groups_created = 0
        versions_backfilled = 0

        for comp_key, entries in grouped.items():
            entries.sort(key=lambda pair: str(pair[1].get("created_at") or ""))
            ident = entries[-1][0]
            existing = self.collection.find_one(
                {"user_id": user_id, "comparison_key": comp_key}, {"_id": 0}
            )

            if not existing:
                versions: List[Dict[str, Any]] = []
                prev_score: Optional[float] = None
                source_ids: List[str] = []
                for idx, (_, raw_doc) in enumerate(entries, start=1):
                    v = _version_from_doc(
                        raw_doc,
                        version_number=idx,
                        prev_score=prev_score,
                        is_legacy_record=not bool(raw_doc.get("algorithm_version")),
                    )
                    versions.append(v)
                    if v.get("source_record_id"):
                        source_ids.append(str(v["source_record_id"]))
                    if isinstance(v.get("overall_compatibility_score"), (int, float)):
                        prev_score = float(v["overall_compatibility_score"])

                latest = versions[-1]
                prev_compat = (
                    float(versions[-2]["overall_compatibility_score"])
                    if len(versions) >= 2
                    and isinstance(versions[-2].get("overall_compatibility_score"), (int, float))
                    else None
                )
                doc_to_insert = {
                    "id": str(versions[0].get("source_record_id") or uuid4()),
                    "user_id": user_id,
                    "comparison_key": comp_key,
                    "job_title": ident["job_title"],
                    "normalized_job_title": ident["normalized_job_title"],
                    "job_description": ident["job_description"],
                    "normalized_job_description": ident["normalized_job_description"],
                    "job_description_fingerprint": ident["job_description_fingerprint"],
                    "has_saved_job_description": ident["has_saved_job_description"],
                    "is_legacy": ident["is_legacy"],
                    "version_count": len(versions),
                    "latest_version_id": latest["version_id"],
                    "latest_version_number": latest["version_number"],
                    "latest_compatibility_score": latest["overall_compatibility_score"],
                    "previous_compatibility_score": prev_compat,
                    "score_delta": latest["score_delta_from_previous"],
                    "latest_evaluation_input_fingerprint": latest.get(
                        "evaluation_input_fingerprint"
                    ),
                    "latest_algorithm_version": latest.get("algorithm_version"),
                    "first_evaluated_at": versions[0]["created_at"],
                    "last_evaluated_at": latest["created_at"],
                    "source_record_ids": source_ids,
                    "versions": versions,
                }
                try:
                    self.collection.insert_one(doc_to_insert)
                    groups_created += 1
                    versions_backfilled += len(versions)
                except DuplicateKeyError:
                    pass
                continue

            # Add any remaining ungrouped legacy docs belonging to this exact comparison_key
            existing_versions = list(existing.get("versions") or [])
            seen_sources = {
                str(v.get("source_record_id"))
                for v in existing_versions
                if v.get("source_record_id")
            }
            missing_entries = [
                raw_doc
                for _, raw_doc in entries
                if str(raw_doc.get("id") or "") not in seen_sources
            ]
            if not missing_entries:
                continue

            # Merge non-destructively preserving original timestamps & score order
            combined_raw = list(existing_versions) + [
                _version_from_doc(
                    raw_doc,
                    version_number=1,
                    prev_score=None,
                    is_legacy_record=not bool(raw_doc.get("algorithm_version")),
                )
                for raw_doc in missing_entries
            ]
            combined_raw.sort(key=lambda v: str(v.get("created_at") or ""))
            renumbered: List[Dict[str, Any]] = []
            prev_score = None
            source_ids = []
            for idx, v in enumerate(combined_raw, start=1):
                rebuilt = _version_from_doc(
                    v,
                    version_number=idx,
                    prev_score=prev_score,
                    is_legacy_record=bool(v.get("is_legacy_record")),
                )
                renumbered.append(rebuilt)
                if rebuilt.get("source_record_id"):
                    source_ids.append(str(rebuilt["source_record_id"]))
                if isinstance(rebuilt.get("overall_compatibility_score"), (int, float)):
                    prev_score = float(rebuilt["overall_compatibility_score"])

            latest = renumbered[-1]
            prev_compat = (
                float(renumbered[-2]["overall_compatibility_score"])
                if len(renumbered) >= 2
                and isinstance(renumbered[-2].get("overall_compatibility_score"), (int, float))
                else None
            )
            self.collection.update_one(
                {"user_id": user_id, "comparison_key": comp_key},
                {
                    "$set": {
                        "version_count": len(renumbered),
                        "latest_version_id": latest["version_id"],
                        "latest_version_number": latest["version_number"],
                        "latest_compatibility_score": latest["overall_compatibility_score"],
                        "previous_compatibility_score": prev_compat,
                        "score_delta": latest["score_delta_from_previous"],
                        "latest_evaluation_input_fingerprint": latest.get(
                            "evaluation_input_fingerprint"
                        ),
                        "latest_algorithm_version": latest.get("algorithm_version"),
                        "first_evaluated_at": renumbered[0]["created_at"],
                        "last_evaluated_at": latest["created_at"],
                        "source_record_ids": source_ids,
                        "versions": renumbered,
                    }
                },
            )
            versions_backfilled += len(missing_entries)

        return {
            "groups_created": groups_created,
            "versions_backfilled": versions_backfilled,
        }

    def serialize_version_response(
        self,
        parent: Dict[str, Any],
        version: Dict[str, Any],
        *,
        deduplicated: bool = False,
        version_action: str = "reused_existing",
    ) -> Dict[str, Any]:
        """Serialize one evaluation version together with its parent comparison metadata."""
        return {
            "id": version["version_id"],
            "comparison_id": parent["id"],
            "version_id": version["version_id"],
            "version_number": version["version_number"],
            "version_count": parent["version_count"],
            "job_title": parent["job_title"],
            "job_description": parent.get("job_description"),
            "job_description_fingerprint": parent.get("job_description_fingerprint"),
            "has_saved_job_description": bool(parent.get("has_saved_job_description")),
            "is_legacy": bool(parent.get("is_legacy")),
            "extracted_jd_skills": list(version.get("extracted_jd_skills") or []),
            "matched_verified_skills": list(version.get("matched_verified_skills") or []),
            "matched_claimed_only_skills": list(version.get("matched_claimed_only_skills") or []),
            "missing_skills": list(version.get("missing_skills") or []),
            "required_skills": version.get("required_skills"),
            "preferred_skills": version.get("preferred_skills"),
            "unspecified_skills": version.get("unspecified_skills"),
            "outside_catalog_skills": version.get("outside_catalog_skills"),
            "alternative_requirements": version.get("alternative_requirements"),
            "requirement_traceability": version.get("requirement_traceability"),
            "skill_coverage_pct": version.get("skill_coverage_pct"),
            "tfidf_text_similarity_pct": version.get("tfidf_text_similarity_pct"),
            "overall_compatibility_score": version.get("overall_compatibility_score"),
            "score_delta": version.get("score_delta_from_previous"),
            "score_breakdown": version.get("score_breakdown"),
            "disclaimer": version.get("disclaimer") or "",
            "preparation_recommendations": list(version.get("preparation_recommendations") or []),
            "algorithm_version": version.get("algorithm_version"),
            "extraction_algorithm_version": version.get("extraction_algorithm_version"),
            "scoring_algorithm_version": version.get("scoring_algorithm_version"),
            "evaluation_input_fingerprint": version.get("evaluation_input_fingerprint"),
            "competency_snapshot_id": version.get("competency_snapshot_id"),
            "created_at": version.get("created_at"),
            "deduplicated": deduplicated,
            "version_action": version_action,
        }

    def upsert_evaluation(
        self, user_id: str, eval_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Idempotently persist an evaluation:
        - Reuses existing evaluation without adding a version when inputs & algorithm match.
        - Appends a new version atomically when competency evidence, resume, or algorithm changed.
        - Creates a separate grouped comparison for a different JD fingerprint or different user.
        """
        self.sync_legacy_records_for_user(user_id)

        comp_key = str(eval_result["comparison_key"])
        eval_fp = str(eval_result["evaluation_input_fingerprint"])
        algo_ver = str(eval_result["algorithm_version"])

        existing = self.collection.find_one(
            {"user_id": user_id, "comparison_key": comp_key}, {"_id": 0}
        )

        # Case 1: Identical job + identical inputs -> return existing latest version idempotently
        if existing and existing.get("latest_evaluation_input_fingerprint") == eval_fp:
            latest = existing["versions"][-1]
            return self.serialize_version_response(
                existing, latest, deduplicated=True, version_action="reused_existing"
            )

        # Case 2: New unique job comparison -> concurrency-safe insert
        if not existing:
            v1 = _version_from_doc(eval_result, version_number=1, prev_score=None)
            parent_doc = {
                "id": str(uuid4()),
                "user_id": user_id,
                "comparison_key": comp_key,
                "job_title": eval_result["job_title"],
                "normalized_job_title": eval_result["normalized_job_title"],
                "job_description": eval_result["job_description"],
                "normalized_job_description": eval_result["normalized_job_description"],
                "job_description_fingerprint": eval_result["job_description_fingerprint"],
                "has_saved_job_description": True,
                "is_legacy": False,
                "version_count": 1,
                "latest_version_id": v1["version_id"],
                "latest_version_number": 1,
                "latest_compatibility_score": v1["overall_compatibility_score"],
                "previous_compatibility_score": None,
                "score_delta": None,
                "latest_evaluation_input_fingerprint": eval_fp,
                "latest_algorithm_version": algo_ver,
                "first_evaluated_at": v1["created_at"],
                "last_evaluated_at": v1["created_at"],
                "source_record_ids": [],
                "versions": [v1],
            }
            try:
                self.collection.insert_one(parent_doc)
                return self.serialize_version_response(
                    parent_doc, v1, deduplicated=False, version_action="created_comparison"
                )
            except DuplicateKeyError:
                existing = self.collection.find_one(
                    {"user_id": user_id, "comparison_key": comp_key}, {"_id": 0}
                )
                if existing and existing.get("latest_evaluation_input_fingerprint") == eval_fp:
                    latest = existing["versions"][-1]
                    return self.serialize_version_response(
                        existing, latest, deduplicated=True, version_action="reused_existing"
                    )

        # Case 3: Existing comparison with changed evidence, resume, or algorithm version
        assert existing is not None
        prev_versions = list(existing.get("versions") or [])
        prev_latest = prev_versions[-1] if prev_versions else None
        prev_score = (
            float(prev_latest["overall_compatibility_score"])
            if prev_latest
            and isinstance(prev_latest.get("overall_compatibility_score"), (int, float))
            else None
        )
        next_num = len(prev_versions) + 1
        v_next = _version_from_doc(eval_result, version_number=next_num, prev_score=prev_score)

        res = self.collection.update_one(
            {
                "user_id": user_id,
                "comparison_key": comp_key,
                "latest_evaluation_input_fingerprint": {"$ne": eval_fp},
            },
            {
                "$set": {
                    "job_title": eval_result["job_title"],
                    "version_count": next_num,
                    "latest_version_id": v_next["version_id"],
                    "latest_version_number": next_num,
                    "latest_compatibility_score": v_next["overall_compatibility_score"],
                    "previous_compatibility_score": prev_score,
                    "score_delta": v_next["score_delta_from_previous"],
                    "latest_evaluation_input_fingerprint": eval_fp,
                    "latest_algorithm_version": algo_ver,
                    "last_evaluated_at": v_next["created_at"],
                },
                "$push": {"versions": v_next},
            },
        )

        refreshed = self.collection.find_one(
            {"user_id": user_id, "comparison_key": comp_key}, {"_id": 0}
        )
        assert refreshed is not None
        latest_doc = refreshed["versions"][-1]
        was_reused = getattr(res, "modified_count", 0) == 0
        return self.serialize_version_response(
            refreshed,
            latest_doc,
            deduplicated=was_reused,
            version_action="reused_existing" if was_reused else "appended_version",
        )

    def list_grouped_history(self, user_id: str) -> List[Dict[str, Any]]:
        """List all grouped RoleSync job comparisons for `user_id`, newest evaluated first."""
        self.sync_legacy_records_for_user(user_id)
        parents = list(
            self.collection.find({"user_id": user_id}, {"_id": 0}).sort(
                "last_evaluated_at", DESCENDING
            )
        )
        out: List[Dict[str, Any]] = []
        for parent in parents:
            versions_asc = list(parent.get("versions") or [])
            if not versions_asc:
                continue
            latest = versions_asc[-1]
            top = self.serialize_version_response(
                parent, latest, deduplicated=False, version_action="historical_view"
            )
            versions_desc = [
                self.serialize_version_response(
                    parent, v, deduplicated=False, version_action="historical_version"
                )
                for v in reversed(versions_asc)
            ]
            top.update(
                {
                    "first_evaluated_at": parent.get("first_evaluated_at"),
                    "last_evaluated_at": parent.get("last_evaluated_at"),
                    "previous_compatibility_score": parent.get("previous_compatibility_score"),
                    "score_delta": parent.get("score_delta"),
                    "version_count": parent.get("version_count", len(versions_desc)),
                    "versions": versions_desc,
                }
            )
            out.append(top)
        return out

    def delete_comparison(self, user_id: str, comparison_id: str) -> Dict[str, Any]:
        """Delete a user-owned grouped comparison and any linked legacy raw rows."""
        self.sync_legacy_records_for_user(user_id)
        target = self.collection.find_one({"user_id": user_id, "id": comparison_id}, {"_id": 0})
        if not target:
            return {"deleted": False, "deleted_versions_count": 0}

        source_ids = [str(s) for s in (target.get("source_record_ids") or []) if s]
        res = self.collection.delete_one({"user_id": user_id, "id": comparison_id})
        if res.deleted_count == 0:
            return {"deleted": False, "deleted_versions_count": 0}

        if source_ids and hasattr(self.legacy_collection, "delete_many"):
            self.legacy_collection.delete_many({"user_id": user_id, "id": {"$in": source_ids}})
        else:
            for sid in source_ids:
                self.legacy_collection.delete_one({"user_id": user_id, "id": sid})

        return {
            "deleted": True,
            "comparison_id": comparison_id,
            "deleted_versions_count": int(target.get("version_count") or len(target.get("versions") or [])),
        }

    def dry_run_migration_audit(self) -> Dict[str, Any]:
        """
        Read-only audit across all `job_match_results` documents reporting exact grouping outcome
        without modifying or deleting any existing live documents.
        """
        raw_docs = list(self.legacy_collection.find({}, {"_id": 0}))
        by_user_key: Dict[tuple[str, str], List[tuple[Dict[str, Any], Dict[str, Any]]]] = {}
        for doc in raw_docs:
            uid = str(doc.get("user_id") or "")
            ident = _identity_for_legacy_doc(doc)
            by_user_key.setdefault((uid, ident["comparison_key"]), []).append((ident, doc))

        proposed_groups: List[Dict[str, Any]] = []
        duplicate_groups: List[Dict[str, Any]] = []
        legacy_preserved: List[Dict[str, Any]] = []

        for (uid, comp_key), entries in by_user_key.items():
            entries.sort(key=lambda pair: str(pair[1].get("created_at") or ""))
            ident = entries[-1][0]
            versions_summary = [
                {
                    "id": d.get("id"),
                    "score": d.get("overall_compatibility_score"),
                    "created_at": d.get("created_at"),
                }
                for _, d in entries
            ]
            group_info = {
                "user_id": uid,
                "comparison_key": comp_key,
                "job_title": ident["job_title"],
                "job_description_fingerprint": ident["job_description_fingerprint"],
                "has_saved_job_description": ident["has_saved_job_description"],
                "is_legacy": ident["is_legacy"],
                "version_count": len(entries),
                "preserved_evaluations": versions_summary,
            }
            proposed_groups.append(group_info)
            if len(entries) > 1:
                duplicate_groups.append(group_info)
            if ident["is_legacy"]:
                legacy_preserved.append(group_info)

        return {
            "mode": "dry_run_read_only",
            "raw_records_count": len(raw_docs),
            "grouped_comparisons_count": len(proposed_groups),
            "duplicate_groups_merged_count": len(duplicate_groups),
            "legacy_unmerged_count": len(legacy_preserved),
            "records_deleted": 0,
            "scores_modified": 0,
            "duplicate_groups": duplicate_groups,
            "legacy_preserved": legacy_preserved,
            "all_proposed_groups": proposed_groups,
        }
