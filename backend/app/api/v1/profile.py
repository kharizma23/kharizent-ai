from fastapi import APIRouter, Depends
from pymongo.database import Database

from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserPublic
from app.schemas.profile import (
    AuthenticatedDashboardState,
    OnboardingRequest,
    ProfileUpdateRequest,
    StudentProfileResponse,
)
from app.security.dependencies import get_current_user, get_db
from app.services.history_service import record_competency_snapshot

router = APIRouter(prefix="/profile", tags=["Profile & Onboarding"])


@router.get("/me", response_model=StudentProfileResponse, summary="Get current user profile")
def get_my_profile(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> StudentProfileResponse:
    repo = ProfileRepository(db)
    doc = repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    return StudentProfileResponse(**doc)


@router.put(
    "/onboarding",
    response_model=StudentProfileResponse,
    summary="Complete guided student onboarding and persist profile",
)
def complete_onboarding(
    payload: OnboardingRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> StudentProfileResponse:
    profile_repo = ProfileRepository(db)
    user_repo = UserRepository(db)

    updates = payload.model_dump()
    updates["career_interests"] = [item.strip() for item in payload.career_interests if item.strip()]
    updates["self_reported_skills"] = [
        item.strip() for item in payload.self_reported_skills if item.strip()
    ]
    updates["custom_skills"] = [item.strip() for item in payload.custom_skills if item.strip()]

    updated_doc = profile_repo.upsert_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        updates=updates,
        mark_onboarding_complete=True,
    )
    user_repo.mark_onboarding_completed(current_user.id)
    record_competency_snapshot(db, current_user.id, "onboarding")
    return StudentProfileResponse(**updated_doc)


@router.patch("/me", response_model=StudentProfileResponse, summary="Update profile fields")
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> StudentProfileResponse:
    profile_repo = ProfileRepository(db)
    existing = profile_repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    prev_role = existing.get("target_role_slug")
    updates = payload.model_dump(exclude_unset=True)
    updated_doc = profile_repo.upsert_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        updates=updates,
        mark_onboarding_complete=False,
    )
    if "target_role_slug" in updates and updates["target_role_slug"] and updates["target_role_slug"] != prev_role:
        record_competency_snapshot(db, current_user.id, "settings:target_role")
    return StudentProfileResponse(**updated_doc)


@router.get(
    "/dashboard-state",
    response_model=AuthenticatedDashboardState,
    summary="Get real authenticated user dashboard counts and empty-state guidance",
)
def get_dashboard_state(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> AuthenticatedDashboardState:
    profile_repo = ProfileRepository(db)
    profile = profile_repo.ensure_initial_profile(
        user_id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    counts = profile_repo.count_user_artifacts(current_user.id)
    guidance: list[str] = []
    if not profile.get("onboarding_completed"):
        guidance.append("Complete guided onboarding to set your target career role and baseline skills.")
    if counts["resumes_count"] == 0:
        guidance.append("Upload your resume in ResumeLens to extract structured education, project, and skill claims.")
    if counts["verified_skills_count"] == 0:
        guidance.append("Complete an AptiCore or technical assessment—or pass an InterviewLab evaluation—to verify claimed skills.")
    if counts["interviews_completed"] == 0:
        guidance.append("Run an InterviewLab mock session to evaluate communication clarity and role readiness.")

    has_sufficient_evidence = (
        counts["verified_skills_count"] > 0 or counts["assessments_completed"] > 0
    )

    return AuthenticatedDashboardState(
        user_id=current_user.id,
        full_name=current_user.full_name,
        onboarding_completed=profile.get("onboarding_completed", False),
        target_role_slug=profile.get("target_role_slug", ""),
        claimed_skills_count=len(profile.get("self_reported_skills", []))
        + len(profile.get("custom_skills", [])),
        verified_skills_count=counts["verified_skills_count"],
        resumes_count=counts["resumes_count"],
        assessments_completed=counts["assessments_completed"],
        interviews_completed=counts["interviews_completed"],
        has_sufficient_evidence=has_sufficient_evidence,
        empty_state_guidance=guidance,
    )
