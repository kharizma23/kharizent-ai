"""
Evidence-based audit and selective retraction service for legacy Resume-mentioned claims.

Guarantees:
- Never modifies or deletes Assessment-supported, Project-supported, Interview-supported,
  or Self-reported claims.
- Never auto-deletes claims whose original resume text is unavailable (flags for manual review).
- Supports dry-run preview with before/after Twin metrics prior to any database mutation.
"""

from typing import Any, Dict, List, Optional

from pymongo import DESCENDING
from pymongo.database import Database

from app.algorithms.pathforge import generate_adaptive_roadmap
from app.algorithms.twin_engine import VERIFIED_SOURCES, compute_live_twin
from app.repositories.evidence_repository import EvidenceRepository
from app.services.history_service import record_competency_snapshot
from app.services.resume_extractor import extract_skills_with_traceability

SUSPECTED_LEGACY_IDS = {"cloud", "networks", "communication", "rest-apis", "git", "c-cpp"}


def _diagnose_retraction_reason(skill_id: str, resume_text: str) -> str:
    lower = resume_text.lower()
    if skill_id == "c-cpp":
        if "c#" in lower:
            return (
                "Legacy regex treated '#' as a word boundary and misclassified 'C#' as 'C / C++'. "
                "Corrected extraction separates C# outside the C/C++ mapping."
            )
        return "No valid standalone C or C++ programming skill match under corrected boundary rules."
    if skill_id == "cloud":
        if "mongodb atlas" in lower or "atlas" in lower:
            return (
                "Unsupported 'Cloud Fundamentals' claim triggered by 'MongoDB Atlas' or generic 'cloud' text; "
                "no explicit cloud platform (AWS/GCP/Azure/Cloud Computing) evidence found."
            )
        return "Generic 'cloud' wording without explicit cloud platform competency evidence."
    if skill_id == "networks":
        return (
            "Unsupported 'Computer Networks & Security' claim likely triggered by URLs ('http') or generic "
            "prose ('network'/'security') rather than explicit networking/cybersecurity skills."
        )
    if skill_id == "communication":
        if "electronics" in lower and "communication" in lower:
            return (
                "Unsupported 'Technical Communication & Analysis' claim triggered by academic degree name "
                "('Electronics and Communication') or generic wording."
            )
        return "Generic word ('communication'/'documentation'/'presentation') without explicit technical competency."
    if skill_id == "rest-apis":
        if "fastapi" in lower or "fast api" in lower or "rest" in lower:
            return (
                "Unsupported 'REST API Design' claim (triggered by FastAPI or bare English word 'rest'); "
                "REST API Design is not explicitly evidenced."
            )
        return "REST API Design was not explicitly evidenced in the resume text."
    if skill_id == "git":
        if "github" in lower:
            return (
                "Unsupported 'Git & Version Control' claim triggered by GitHub link/tool; "
                "standalone Git or Version Control is not explicitly mentioned."
            )
        return "Standalone Git / Version Control skill was not matched under strict boundaries."
    return "Not supported by corrected deterministic extraction rules on the original resume text."


def _match_resume_for_evidence(
    ev: Dict[str, Any],
    resumes: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    artifact = str(ev.get("artifact_title") or "")
    if artifact.startswith("Resume upload: "):
        fname = artifact.replace("Resume upload: ", "", 1).strip()
        for r in resumes:
            if str(r.get("filename") or "").strip() == fname:
                return r
        return None
    return resumes[0] if len(resumes) == 1 else None


def _summarize_twin_metrics(
    user_id: str,
    profile: Dict[str, Any],
    evidence_docs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    role_slug = profile.get("target_role_slug") or "backend-engineer"
    twin = compute_live_twin(
        user_id=user_id,
        target_role_slug=role_slug,
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
    )
    active_rec = next(
        (r for r in twin.role_recommendations if r.role_slug == role_slug),
        twin.role_recommendations[0] if twin.role_recommendations else None,
    )
    return {
        "target_role_slug": role_slug,
        "target_role_title": twin.target_role_title,
        "readiness_index": twin.readiness_index,
        "role_compatibility_score": active_rec.compatibility_score if active_rec else 0.0,
        "verified_skills_count": sum(1 for c in twin.competencies if c.verified_level > 0),
        "claimed_skills_count": len(twin.competencies),
        "resume_mentioned_count": sum(
            1 for d in evidence_docs if d.get("evidence_source") == "Resume-mentioned"
        ),
        "gap_count": len(twin.gap_matrix),
    }


def _get_readonly_profile(db: Database, user_id: str) -> Dict[str, Any]:
    doc = db.student_profiles.find_one({"user_id": user_id}, {"_id": 0})
    return doc or {
        "user_id": user_id,
        "target_role_slug": "backend-engineer",
        "career_interests": [],
        "self_reported_skills": [],
        "weekly_learning_hours": 8,
        "learning_preference": "balanced",
    }


def build_resume_claim_audit(
    db: Database,
    user_id: str,
    resume_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Revalidate all 'Resume-mentioned' ProofVault claims for a user against saved resume text
    without mutating database state.
    """
    profile = _get_readonly_profile(db, user_id)
    evidence_docs = EvidenceRepository(db).list_for_user(user_id)
    resumes = list(
        db.resumes.find({"user_id": user_id}, {"_id": 0}).sort("created_at", DESCENDING)
    )
    if resume_id:
        specific = [r for r in resumes if r.get("id") == resume_id]
        if specific:
            resumes = specific

    resume_claims = [d for d in evidence_docs if d.get("evidence_source") == "Resume-mentioned"]
    verified_other = [d for d in evidence_docs if d.get("evidence_source") in VERIFIED_SOURCES]
    self_reported_ev = [
        d for d in evidence_docs if d.get("evidence_source") == "Self-reported"
    ]

    # Cache corrected re-extractions per resume id
    reextraction_cache: Dict[str, Dict[str, Any]] = {}
    for r in resumes:
        rid = str(r.get("id") or r.get("filename") or "")
        raw_text = str(r.get("extracted_text_preview") or "").strip()
        if len(raw_text) >= 20:
            reextraction_cache[rid] = extract_skills_with_traceability(text=raw_text)

    claim_items: List[Dict[str, Any]] = []
    retract_ids_default: set[str] = set()

    for ev in resume_claims:
        matched_resume = _match_resume_for_evidence(ev, resumes)
        rid = str((matched_resume or {}).get("id") or (matched_resume or {}).get("filename") or "")
        raw_text = str((matched_resume or {}).get("extracted_text_preview") or "").strip()

        if not matched_resume or len(raw_text) < 20:
            claim_items.append(
                {
                    "evidence_id": ev["id"],
                    "skill_id": ev["skill_id"],
                    "skill_name": ev["skill_name"],
                    "evidence_source": ev["evidence_source"],
                    "artifact_title": ev.get("artifact_title", "Resume upload"),
                    "source_available": False,
                    "status": "manual_review_required",
                    "recommended_selected": False,
                    "reason": (
                        "Original resume text unavailable for automatic revalidation; "
                        "preserved for manual user review."
                    ),
                    "corrected_matched_terms": [],
                    "is_suspected_legacy": ev["skill_id"] in SUSPECTED_LEGACY_IDS,
                }
            )
            continue

        extracted = reextraction_cache[rid]
        mapped_by_id = {c["skill_id"]: c for c in extracted["mapped_competencies"]}
        comp = mapped_by_id.get(ev["skill_id"])

        if comp is not None:
            terms = comp.get("matched_terms", [])
            sections = comp.get("source_sections", [])
            claim_items.append(
                {
                    "evidence_id": ev["id"],
                    "skill_id": ev["skill_id"],
                    "skill_name": ev["skill_name"],
                    "evidence_source": ev["evidence_source"],
                    "artifact_title": ev.get("artifact_title", "Resume upload"),
                    "source_available": True,
                    "status": "preserved_valid",
                    "recommended_selected": False,
                    "reason": (
                        f"Validated by corrected extraction: matched {', '.join(terms)} "
                        f"in {', '.join(sections) or 'Resume'}."
                    ),
                    "corrected_matched_terms": terms,
                    "is_suspected_legacy": ev["skill_id"] in SUSPECTED_LEGACY_IDS,
                }
            )
        else:
            full_raw = str((matched_resume or {}).get("extracted_text_preview") or "")
            expected_words = int(((matched_resume or {}).get("analysis") or {}).get("word_count") or 0)
            preview_words = len(raw_text.split())
            is_truncated = len(full_raw) >= 4000 and (expected_words == 0 or expected_words > preview_words + 2)

            if is_truncated:
                claim_items.append(
                    {
                        "evidence_id": ev["id"],
                        "skill_id": ev["skill_id"],
                        "skill_name": ev["skill_name"],
                        "evidence_source": ev["evidence_source"],
                        "artifact_title": ev.get("artifact_title", "Resume upload"),
                        "source_available": True,
                        "status": "manual_review_required",
                        "recommended_selected": False,
                        "reason": (
                            f"Stored resume text preview is truncated at {len(full_raw)} characters "
                            f"({preview_words}/{expected_words or '?'} words); remaining content "
                            "cannot be verified automatically. Manual review required before retraction."
                        ),
                        "corrected_matched_terms": [],
                        "is_suspected_legacy": ev["skill_id"] in SUSPECTED_LEGACY_IDS,
                    }
                )
            else:
                reason = _diagnose_retraction_reason(ev["skill_id"], raw_text)
                retract_ids_default.add(ev["id"])
                claim_items.append(
                    {
                        "evidence_id": ev["id"],
                        "skill_id": ev["skill_id"],
                        "skill_name": ev["skill_name"],
                        "evidence_source": ev["evidence_source"],
                        "artifact_title": ev.get("artifact_title", "Resume upload"),
                        "source_available": True,
                        "status": "proposed_retraction",
                        "recommended_selected": True,
                        "reason": reason,
                        "corrected_matched_terms": [],
                        "is_suspected_legacy": ev["skill_id"] in SUSPECTED_LEGACY_IDS,
                    }
                )

    before_metrics = _summarize_twin_metrics(user_id, profile, evidence_docs)
    projected_docs = [d for d in evidence_docs if d.get("id") not in retract_ids_default]
    projected_after_metrics = _summarize_twin_metrics(user_id, profile, projected_docs)

    snapshots_count = db.competency_snapshots.count_documents({"user_id": user_id})

    return {
        "user_id": user_id,
        "summary": {
            "total_resume_claims_inspected": len(resume_claims),
            "proposed_retraction_count": sum(
                1 for c in claim_items if c["status"] == "proposed_retraction"
            ),
            "preserved_valid_count": sum(
                1 for c in claim_items if c["status"] == "preserved_valid"
            ),
            "manual_review_count": sum(
                1 for c in claim_items if c["status"] == "manual_review_required"
            ),
        },
        "unaffected_records": {
            "verified_assessment_project_interview_count": len(verified_other),
            "manual_self_reported_evidence_count": len(self_reported_ev),
            "profile_self_reported_skills_count": len(profile.get("self_reported_skills", [])),
            "uploaded_resumes_count": len(resumes),
            "historical_snapshots_count": snapshots_count,
        },
        "before_metrics": before_metrics,
        "projected_after_metrics": projected_after_metrics,
        "claims": claim_items,
    }


def execute_selective_retraction(
    db: Database,
    user_id: str,
    evidence_ids: Optional[List[str]] = None,
    resume_id: Optional[str] = None,
    skill_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Execute user-approved, selective retraction of Resume-mentioned claims,
    record a new competency snapshot, and refresh dependent PathForge cache.
    """
    profile = _get_readonly_profile(db, user_id)
    evidence_repo = EvidenceRepository(db)
    all_evidence = evidence_repo.list_for_user(user_id)
    before_metrics = _summarize_twin_metrics(user_id, profile, all_evidence)

    target_ev_ids: set[str]
    if evidence_ids is not None:
        target_ev_ids = set(evidence_ids)
    elif skill_ids is not None:
        skill_set = set(skill_ids)
        target_ev_ids = {
            ev["id"]
            for ev in all_evidence
            if ev.get("evidence_source") == "Resume-mentioned" and ev.get("skill_id") in skill_set
        }
    else:
        audit = build_resume_claim_audit(db, user_id=user_id, resume_id=resume_id)
        target_ev_ids = {
            c["evidence_id"] for c in audit["claims"] if c["status"] == "proposed_retraction"
        }

    retracted_skill_ids: List[str] = []
    retracted_evidence_ids: List[str] = []
    preserved_verified_count = 0
    preserved_resume_count = 0

    for ev in all_evidence:
        if ev.get("evidence_source") != "Resume-mentioned":
            if ev.get("is_verified_source"):
                preserved_verified_count += 1
            continue

        if ev["id"] in target_ev_ids:
            if evidence_repo.delete_evidence(user_id, ev["id"]):
                retracted_skill_ids.append(ev["skill_id"])
                retracted_evidence_ids.append(ev["id"])
        else:
            preserved_resume_count += 1

    updated_evidence = evidence_repo.list_for_user(user_id)
    after_metrics = _summarize_twin_metrics(user_id, profile, updated_evidence)

    if retracted_evidence_ids:
        record_competency_snapshot(db, user_id, "proofvault:retract_resume_claims")
        # Refresh persisted PathForge roadmap cache for the active role if present
        role_slug = profile.get("target_role_slug") or "backend-engineer"
        if hasattr(db, "learning_roadmaps"):
            refreshed = generate_adaptive_roadmap(
                user_id=user_id,
                target_role_slug=role_slug,
                career_interests=profile.get("career_interests", []),
                self_reported_skills=profile.get("self_reported_skills", []),
                evidence_docs=updated_evidence,
                weekly_learning_hours=int(profile.get("weekly_learning_hours", 8)),
                learning_preference=profile.get("learning_preference", "balanced"),
            )
            db.learning_roadmaps.update_one(
                {"user_id": user_id, "target_role_slug": refreshed["target_role_slug"]},
                {"$set": refreshed},
                upsert=True,
            )

    return {
        "retracted_count": len(retracted_evidence_ids),
        "retracted_evidence_ids": retracted_evidence_ids,
        "retracted_skill_ids": sorted(set(retracted_skill_ids)),
        "preserved_verified_count": preserved_verified_count,
        "preserved_resume_count": preserved_resume_count,
        "before_metrics": before_metrics,
        "after_metrics": after_metrics,
    }
