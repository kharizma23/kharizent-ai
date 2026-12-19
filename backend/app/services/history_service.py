from datetime import datetime, timezone
from typing import Any, Dict, List
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.algorithms.twin_engine import compute_live_twin
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.profile_repository import ProfileRepository


def record_competency_snapshot(
    db: Database,
    user_id: str,
    trigger_event: str,
) -> Dict[str, Any]:
    """Compute and persist a chronological Kharizent Twin competency snapshot."""
    profile = ProfileRepository(db).get_by_user_id(user_id) or {}
    evidence_docs = EvidenceRepository(db).list_for_user(user_id)
    role_slug = profile.get("target_role_slug") or "backend-engineer"

    twin = compute_live_twin(
        user_id=user_id,
        target_role_slug=role_slug,
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
    )

    target_rec = next(
        (r for r in twin.role_recommendations if r.role_slug == twin.target_role_slug),
        twin.role_recommendations[0],
    )
    verified_comps = [c for c in twin.competencies if c.verified_level > 0]
    avg_verified = (
        round(sum(c.verified_level for c in verified_comps) / len(verified_comps), 1)
        if verified_comps
        else 0.0
    )

    snapshot: Dict[str, Any] = {
        "id": str(uuid4()),
        "user_id": user_id,
        "trigger_event": trigger_event,
        "algorithm_version": twin.algorithm_version,
        "target_role_slug": twin.target_role_slug,
        "target_role_title": twin.target_role_title,
        "compatibility_score": target_rec.compatibility_score,
        "verified_coverage_pct": target_rec.verified_coverage_pct,
        "verified_skills_count": len(verified_comps),
        "claimed_skills_count": len(twin.competencies),
        "avg_verified_level": avg_verified,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    db.competency_snapshots.insert_one(dict(snapshot))
    return snapshot


def _describe_trigger_event(trigger_event: str) -> str:
    """Turn internal snapshot trigger tokens into human-readable evolution labels."""
    if trigger_event == "onboarding":
        return "Completed guided student onboarding baseline"
    if trigger_event.startswith("resumelens:"):
        return f"Analyzed resume ({trigger_event.split(':', 1)[1]})"
    if trigger_event == "assessment:technical":
        return "Completed Technical Assessment (updated ProofVault)"
    if trigger_event == "assessment:apticore":
        return "Completed AptiCore Aptitude Diagnostic"
    if trigger_event.startswith("interview:"):
        return "Completed InterviewLab rubric evaluation"
    if trigger_event.startswith("proofvault:delete"):
        return "Removed a ProofVault evidence record"
    if trigger_event.startswith("proofvault:"):
        return f"Recorded ProofVault evidence ({trigger_event.split(':', 1)[1]})"
    if trigger_event.startswith("retraction:"):
        return "Retracted unsupported resume claim(s)"
    if trigger_event.startswith("migration:"):
        return "Recalculated with canonical calibrated Twin engine"
    return f"Twin recalculation ({trigger_event})"


def list_competency_history(
    db: Database,
    user_id: str,
    limit: int = 25,
) -> List[Dict[str, Any]]:
    docs = list(
        db.competency_snapshots.find({"user_id": user_id}, {"_id": 0})
        .sort("created_at", DESCENDING)
        .limit(limit)
    )
    ordered = list(reversed(docs))
    enriched: List[Dict[str, Any]] = []
    prev_snap: Dict[str, Any] | None = None
    for snap in ordered:
        item = dict(snap)
        item["event_summary"] = item.get("event_summary") or _describe_trigger_event(
            str(item.get("trigger_event") or "")
        )
        if prev_snap is not None:
            same_role = prev_snap.get("target_role_slug") == item.get("target_role_slug")
            item["role_changed_from_previous"] = not same_role
            item["previous_compatibility_score"] = prev_snap.get("compatibility_score")
            item["previous_verified_skills_count"] = prev_snap.get("verified_skills_count")
            if same_role and isinstance(item.get("compatibility_score"), (int, float)) and isinstance(
                prev_snap.get("compatibility_score"), (int, float)
            ):
                item["compatibility_delta"] = round(
                    float(item["compatibility_score"]) - float(prev_snap["compatibility_score"]),
                    1,
                )
            else:
                item["compatibility_delta"] = None
            if isinstance(item.get("verified_skills_count"), int) and isinstance(
                prev_snap.get("verified_skills_count"), int
            ):
                item["verified_count_delta"] = (
                    item["verified_skills_count"] - prev_snap["verified_skills_count"]
                )
        else:
            item["role_changed_from_previous"] = False
            item["previous_compatibility_score"] = None
            item["previous_verified_skills_count"] = None
            item["compatibility_delta"] = None
            item["verified_count_delta"] = None
        enriched.append(item)
        prev_snap = item
    return enriched
