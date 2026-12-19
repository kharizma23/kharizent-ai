from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database

from app.algorithms.twin_engine import (
    compare_career_decisions,
    compute_live_twin,
    simulate_futurelab_scenario,
)
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.auth import UserPublic
from app.schemas.twin_core import (
    CareerDecisionCompareRequest,
    CareerDecisionCompareResponse,
    FutureLabRequest,
    FutureLabResponse,
    LiveTwinResponse,
    SkillEvidenceCreate,
    SkillEvidenceRecord,
)
from app.security.dependencies import get_current_user, get_db
from app.services.catalog_data import CAREER_ROLES, SKILL_CATALOG
from app.services.history_service import list_competency_history, record_competency_snapshot
from app.services.institution_catalog import (
    ACADEMIC_STATUS_OPTIONS,
    COUNTRIES,
    DEGREE_QUALIFICATION_CATALOG,
    search_institutions,
)

router = APIRouter(prefix="/twin", tags=["Kharizent Twin Core"])


@router.get("/catalog/roles", summary="Curated career roles dataset")
def list_career_roles():
    return {"roles": CAREER_ROLES, "count": len(CAREER_ROLES)}


@router.get("/catalog/skills", summary="Normalized skill taxonomy")
def list_skills():
    return {"skills": SKILL_CATALOG, "count": len(SKILL_CATALOG)}


@router.get("/catalog/institutions", summary="Searchable institution directory with provenance")
def list_institutions(
    q: str = Query(default="", max_length=120),
    country: str = Query(default="", max_length=60),
    limit: int = Query(default=15, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
):
    return search_institutions(query=q, country=country, limit=limit, offset=offset)


@router.get("/catalog/qualifications", summary="Degrees, adapted specializations, and countries")
def list_qualifications():
    return {
        "countries": COUNTRIES,
        "academic_statuses": ACADEMIC_STATUS_OPTIONS,
        "degrees": DEGREE_QUALIFICATION_CATALOG,
    }


@router.get("/me", response_model=LiveTwinResponse, summary="Compute authenticated Kharizent Twin")
def read_my_twin(
    target_role: str | None = Query(default=None),
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> LiveTwinResponse:
    profile_repo = ProfileRepository(db)
    evidence_repo = EvidenceRepository(db)

    profile = profile_repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    evidence_docs = evidence_repo.list_for_user(current_user.id)
    role_slug = target_role or profile.get("target_role_slug") or "backend-engineer"

    return compute_live_twin(
        user_id=current_user.id,
        target_role_slug=role_slug,
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
    )


@router.get(
    "/evidence",
    response_model=List[SkillEvidenceRecord],
    summary="List user's ProofVault evidence records",
)
def list_my_evidence(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> List[SkillEvidenceRecord]:
    repo = EvidenceRepository(db)
    return [SkillEvidenceRecord(**doc) for doc in repo.list_for_user(current_user.id)]


@router.post(
    "/evidence",
    response_model=SkillEvidenceRecord,
    status_code=status.HTTP_201_CREATED,
    summary="Add manual unverified skill evidence to ProofVault",
)
def add_my_evidence(
    payload: SkillEvidenceCreate,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> SkillEvidenceRecord:
    """
    Create manual user-submitted ProofVault evidence (Self-reported, Project-supported, Certification).
    Manual submissions are strictly unverified (verified_by_system=False) and cannot fabricate
    system-evaluated Assessment-supported or Interview-supported evidence.
    """
    repo = EvidenceRepository(db)
    effective_score = payload.proficiency_score
    source_meta: dict[str, str] = {}
    notes = payload.notes

    if payload.evidence_source == "Project-supported":
        effective_score = 55
        if payload.description:
            source_meta["description"] = payload.description.strip()
            notes = notes or payload.description.strip()
        if payload.artifact_url:
            source_meta["repository_url"] = payload.artifact_url.strip()
    elif payload.evidence_source == "Certification":
        effective_score = 55
        if payload.issuing_organization:
            source_meta["issuing_organization"] = payload.issuing_organization.strip()
            notes = notes or f"Issued by {payload.issuing_organization.strip()} (unverified)."
        if payload.artifact_url:
            source_meta["credential_url"] = payload.artifact_url.strip()
    else:
        source_meta["self_assessed_proficiency"] = str(payload.proficiency_score)

    try:
        created = repo.add_evidence(
            user_id=current_user.id,
            skill_name=payload.skill_name,
            proficiency_score=effective_score,
            evidence_source=payload.evidence_source,
            artifact_title=payload.artifact_title,
            artifact_url=payload.artifact_url,
            notes=notes,
            verified_by_system=False,
            source_metadata=source_meta or None,
            require_canonical=True,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    record_competency_snapshot(db, current_user.id, f"proofvault:{created['skill_name']}")
    return SkillEvidenceRecord(**created)


@router.delete("/evidence/{evidence_id}", summary="Delete user's ProofVault evidence record")
def delete_my_evidence(
    evidence_id: str,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, bool]:
    repo = EvidenceRepository(db)
    deleted = repo.delete_evidence(current_user.id, evidence_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence record not found.",
        )
    record_competency_snapshot(db, current_user.id, "proofvault:delete")
    return {"deleted": True}


@router.get("/history", summary="List chronological Twin competency snapshots")
def read_competency_history(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    return list_competency_history(db, current_user.id)


@router.post(
    "/futurelab/simulate",
    response_model=FutureLabResponse,
    summary="Run non-mutating FutureLab career what-if simulation",
)
def run_futurelab_simulation(
    payload: FutureLabRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> FutureLabResponse:
    profile_repo = ProfileRepository(db)
    evidence_repo = EvidenceRepository(db)

    profile = profile_repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    evidence_docs = evidence_repo.list_for_user(current_user.id)

    return simulate_futurelab_scenario(
        target_role_slug=payload.target_role_slug,
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
        hypothetical_skills=payload.hypothetical_skills,
    )


@router.post(
    "/futurelab/compare",
    response_model=CareerDecisionCompareResponse,
    summary="Compare up to three non-mutating hypothetical skill scenarios",
)
def compare_futurelab_decisions(
    payload: CareerDecisionCompareRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> CareerDecisionCompareResponse:
    """
    Compare 1-3 hypothetical skill-improvement scenarios against a target career role
    using the deterministic compatibility engine. Performs zero database writes.
    """
    profile_repo = ProfileRepository(db)
    evidence_repo = EvidenceRepository(db)

    profile = profile_repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    evidence_docs = evidence_repo.list_for_user(current_user.id)

    try:
        return compare_career_decisions(
            target_role_slug=payload.target_role_slug,
            career_interests=profile.get("career_interests", []),
            self_reported_skills=profile.get("self_reported_skills", []),
            evidence_docs=evidence_docs,
            scenarios=[s.model_dump() for s in payload.scenarios],
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
