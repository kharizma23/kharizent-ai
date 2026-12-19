from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field, field_validator
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.config import Settings, get_settings
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.rolesync_repository import RolesyncRepository
from app.schemas.auth import UserPublic
from app.security.dependencies import get_current_user, get_db
from app.services.claim_audit_service import build_resume_claim_audit, execute_selective_retraction
from app.services.history_service import record_competency_snapshot
from app.services.resume_extractor import extract_resume_pages
from app.services.resume_service import (
    analyze_job_description_match,
    compute_deterministic_resume_analysis,
    generate_resume_ai_advice,
)

router = APIRouter(tags=["ResumeLens & RoleSync"])


class RoleSyncRequest(BaseModel):
    job_title: str = Field(min_length=2, max_length=140)
    job_description: str = Field(min_length=40, max_length=12000)

    @field_validator("job_title")
    @classmethod
    def validate_title_non_blank(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Target job title cannot be empty or whitespace.")
        return cleaned

    @field_validator("job_description")
    @classmethod
    def validate_jd_non_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 40:
            raise ValueError("Job description must contain at least 40 non-whitespace characters.")
        return cleaned


class ResumeProofVaultSyncRequest(BaseModel):
    selected_skill_ids: List[str] = Field(default_factory=list, max_length=50)


class RetractResumeClaimsRequest(BaseModel):
    resume_id: Optional[str] = None
    skill_ids: Optional[List[str]] = Field(default=None, max_length=50)
    evidence_ids: Optional[List[str]] = Field(default=None, max_length=100)


def _sync_confirmed_competencies(
    db: Database,
    user_id: str,
    filename: str,
    mapped_competencies: List[Dict[str, Any]],
    selected_ids: Optional[List[str]] = None,
) -> tuple[int, List[str]]:
    """Sync only source-supported mapped competencies as unverified 'Resume-mentioned' ProofVault claims."""
    allowed_by_id = {c["skill_id"]: c for c in mapped_competencies}
    target_ids = (
        [sid for sid in selected_ids if sid in allowed_by_id]
        if selected_ids is not None
        else list(allowed_by_id.keys())
    )
    evidence_repo = EvidenceRepository(db)
    existing_ids = {
        (doc["skill_id"], doc["evidence_source"])
        for doc in evidence_repo.list_for_user(user_id)
    }

    synced_count = 0
    synced_skill_ids: List[str] = []
    for sid in target_ids:
        comp = allowed_by_id[sid]
        synced_skill_ids.append(sid)
        if (sid, "Resume-mentioned") not in existing_ids:
            terms = ", ".join(comp.get("matched_terms", []))
            sections = ", ".join(comp.get("source_sections", []))
            evidence_repo.add_evidence(
                user_id=user_id,
                skill_name=comp["skill_name"],
                proficiency_score=60,
                evidence_source="Resume-mentioned",
                artifact_title=f"Resume upload: {filename}",
                notes=(
                    f"Confirmed resume claim from '{terms}' ({sections}). "
                    "Proficiency not assessed; requires assessment or interview proof to verify."
                ),
                verified_by_system=False,
                source_metadata={
                    "matched_terms": comp.get("matched_terms", []),
                    "source_sections": comp.get("source_sections", []),
                    "page_numbers": comp.get("page_numbers", []),
                    "internal_baseline_weight": 60,
                },
            )
            existing_ids.add((sid, "Resume-mentioned"))
            synced_count += 1
    return synced_count, sorted(set(synced_skill_ids))


@router.post("/resumelens/upload", summary="Upload PDF/DOCX resume and analyze against Twin")
async def upload_and_analyze_resume(
    file: UploadFile = File(...),
    use_ai_suggestions: bool = Form(default=False),
    sync_claims_to_proofvault: bool = Form(default=True),
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    filename = file.filename or "resume.pdf"
    if not (filename.lower().endswith(".pdf") or filename.lower().endswith(".docx")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf and .docx files are supported.",
        )

    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) == 0 or len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size must be between 1 byte and {settings.max_upload_size_mb} MB.",
        )

    try:
        pages = extract_resume_pages(filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    extracted_text = "\n".join(p["text"] for p in pages).strip()
    profile_repo = ProfileRepository(db)
    profile = profile_repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    ai_consent = bool(profile.get("ai_processing_consent", False))

    # 1. Core deterministic extraction & persistence MUST succeed independently of Gemini
    analysis = compute_deterministic_resume_analysis(
        filename=filename,
        text=extracted_text,
        pages=pages,
    )

    synced_count = 0
    if sync_claims_to_proofvault and analysis["mapped_competencies"]:
        synced_count, synced_ids = _sync_confirmed_competencies(
            db=db,
            user_id=current_user.id,
            filename=filename,
            mapped_competencies=analysis["mapped_competencies"],
            selected_ids=None,
        )
        analysis["synced_to_proofvault"] = True
        analysis["synced_skill_ids"] = synced_ids

    resume_doc = {
        "id": analysis["id"],
        "user_id": current_user.id,
        "filename": filename,
        "extracted_text_preview": extracted_text[:20000],
        "analysis": analysis,
        "created_at": analysis["created_at"],
    }
    db.resumes.insert_one(dict(resume_doc))
    db.resume_analyses.insert_one({"user_id": current_user.id, **analysis})

    record_competency_snapshot(db, current_user.id, f"resumelens:{filename}")

    # 2. Optional AI suggestions run AFTER core persistence and degrade gracefully
    if use_ai_suggestions:
        ai_advice, ai_status, ai_message = generate_resume_ai_advice(
            text=extracted_text,
            use_ai_suggestions=True,
            ai_consent=ai_consent,
        )
        analysis["ai_advice"] = ai_advice
        analysis["ai_status"] = ai_status
        analysis["ai_message"] = ai_message
        db.resumes.update_one(
            {"id": analysis["id"], "user_id": current_user.id},
            {"$set": {"analysis": analysis}},
        )
        db.resume_analyses.update_one(
            {"id": analysis["id"], "user_id": current_user.id},
            {
                "$set": {
                    "ai_advice": ai_advice,
                    "ai_status": ai_status,
                    "ai_message": ai_message,
                }
            },
        )

    return {
        "resume_id": resume_doc["id"],
        "synced_resume_claims_count": synced_count,
        "analysis": analysis,
    }


@router.post(
    "/resumelens/{resume_id}/ai-suggestions",
    summary="Retry optional Gemini suggestions for an already-saved resume",
)
def retry_resume_ai_suggestions(
    resume_id: str,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Retry only optional AI phrasing advice without re-uploading or duplicating DB writes."""
    resume_doc = db.resumes.find_one({"id": resume_id, "user_id": current_user.id}, {"_id": 0})
    if not resume_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    profile = ProfileRepository(db).ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    ai_consent = bool(profile.get("ai_processing_consent", False))
    extracted_text = str(resume_doc.get("extracted_text_preview") or "")
    analysis = dict(resume_doc.get("analysis") or {})

    ai_advice, ai_status, ai_message = generate_resume_ai_advice(
        text=extracted_text,
        use_ai_suggestions=True,
        ai_consent=ai_consent,
    )
    analysis["ai_advice"] = ai_advice
    analysis["ai_status"] = ai_status
    analysis["ai_message"] = ai_message

    db.resumes.update_one(
        {"id": resume_id, "user_id": current_user.id},
        {"$set": {"analysis": analysis}},
    )
    db.resume_analyses.update_one(
        {"id": resume_id, "user_id": current_user.id},
        {
            "$set": {
                "ai_advice": ai_advice,
                "ai_status": ai_status,
                "ai_message": ai_message,
            }
        },
    )

    return {
        "resume_id": resume_id,
        "ai_status": ai_status,
        "ai_message": ai_message,
        "ai_advice": ai_advice,
        "analysis": analysis,
    }


@router.post(
    "/resumelens/{resume_id}/sync-proofvault",
    summary="Confirm and sync user-reviewed resume competencies to ProofVault",
)
def confirm_resume_proofvault_sync(
    resume_id: str,
    payload: ResumeProofVaultSyncRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Synchronize only user-selected, source-supported resume competencies into ProofVault."""
    resume_doc = db.resumes.find_one({"id": resume_id, "user_id": current_user.id}, {"_id": 0})
    if not resume_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    analysis = dict(resume_doc.get("analysis") or {})
    mapped = list(analysis.get("mapped_competencies") or [])
    filename = str(resume_doc.get("filename") or analysis.get("filename") or "resume.pdf")

    synced_count, synced_ids = _sync_confirmed_competencies(
        db=db,
        user_id=current_user.id,
        filename=filename,
        mapped_competencies=mapped,
        selected_ids=payload.selected_skill_ids,
    )

    merged_synced = sorted(set(list(analysis.get("synced_skill_ids") or []) + synced_ids))
    analysis["synced_to_proofvault"] = len(merged_synced) > 0
    analysis["synced_skill_ids"] = merged_synced

    db.resumes.update_one(
        {"id": resume_id, "user_id": current_user.id},
        {"$set": {"analysis": analysis}},
    )
    db.resume_analyses.update_one(
        {"id": resume_id, "user_id": current_user.id},
        {
            "$set": {
                "synced_to_proofvault": analysis["synced_to_proofvault"],
                "synced_skill_ids": merged_synced,
            }
        },
    )
    if synced_count > 0:
        record_competency_snapshot(db, current_user.id, f"resumelens_confirmed:{filename}")

    return {
        "resume_id": resume_id,
        "synced_resume_claims_count": synced_count,
        "synced_skill_ids": merged_synced,
        "analysis": analysis,
    }


@router.get(
    "/resumelens/retract-preview",
    summary="Preview legacy Resume-mentioned ProofVault claims requiring cleanup or preservation",
)
def preview_resume_claim_retraction(
    resume_id: Optional[str] = Query(default=None),
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Read-only revalidation preview of Resume-mentioned evidence against saved resumes."""
    if resume_id:
        doc = db.resumes.find_one({"id": resume_id, "user_id": current_user.id}, {"_id": 0, "id": 1})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return build_resume_claim_audit(db, user_id=current_user.id, resume_id=resume_id)


@router.post(
    "/resumelens/retract-claims",
    summary="Safely retract approved Resume-mentioned ProofVault claims and recalculate Twin",
)
def retract_resume_claims(
    payload: RetractResumeClaimsRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """
    Remove user-approved or demonstrably unsupported 'Resume-mentioned' evidence records without touching
    assessments, projects, interviews, manual claims, user profiles, or history snapshots.
    """
    if payload.resume_id:
        doc = db.resumes.find_one(
            {"id": payload.resume_id, "user_id": current_user.id},
            {"_id": 0, "id": 1},
        )
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    return execute_selective_retraction(
        db=db,
        user_id=current_user.id,
        evidence_ids=payload.evidence_ids,
        resume_id=payload.resume_id,
        skill_ids=payload.skill_ids,
    )


@router.get("/resumelens/history", summary="List uploaded resume analyses for current user")
def list_resume_history(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> List[Dict[str, Any]]:
    docs = list(
        db.resumes.find({"user_id": current_user.id}, {"_id": 0, "extracted_text_preview": 0}).sort(
            "created_at", DESCENDING
        )
    )
    return docs


@router.delete("/resumelens/{resume_id}", summary="Delete an uploaded resume record")
def delete_resume(
    resume_id: str,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, bool]:
    res = db.resumes.delete_one({"id": resume_id, "user_id": current_user.id})
    db.resume_analyses.delete_one({"id": resume_id, "user_id": current_user.id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return {"deleted": True}


@router.post("/rolesync/analyze", summary="Analyze job description compatibility against Twin")
def analyze_job_description(
    payload: RoleSyncRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    profile_repo = ProfileRepository(db)
    evidence_repo = EvidenceRepository(db)
    profile = profile_repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    evidence_docs = evidence_repo.list_for_user(current_user.id)

    latest_resume: Optional[Dict[str, Any]] = db.resumes.find_one(
        {"user_id": current_user.id},
        {"_id": 0, "extracted_text_preview": 1},
        sort=[("created_at", DESCENDING)],
    )
    latest_text = latest_resume.get("extracted_text_preview", "") if latest_resume else ""
    latest_snapshot: Optional[Dict[str, Any]] = db.competency_snapshots.find_one(
        {"user_id": current_user.id},
        {"_id": 0, "id": 1},
        sort=[("created_at", DESCENDING)],
    )
    snapshot_id = latest_snapshot.get("id") if latest_snapshot else None

    result = analyze_job_description_match(
        job_title=payload.job_title,
        jd_text=payload.job_description,
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
        latest_resume_text=latest_text,
        competency_snapshot_id=snapshot_id,
    )

    return RolesyncRepository(db).upsert_evaluation(current_user.id, result)


@router.get("/rolesync/history", summary="List grouped RoleSync job comparisons with version history")
def list_rolesync_history(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> List[Dict[str, Any]]:
    return RolesyncRepository(db).list_grouped_history(current_user.id)


@router.delete(
    "/rolesync/comparisons/{comparison_id}",
    summary="Delete a grouped RoleSync job comparison and all of its versions",
)
def delete_rolesync_comparison(
    comparison_id: str,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    outcome = RolesyncRepository(db).delete_comparison(current_user.id, comparison_id)
    if not outcome.get("deleted"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job comparison not found.")
    return outcome
