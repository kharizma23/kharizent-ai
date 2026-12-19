from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.algorithms.pathforge import generate_adaptive_roadmap
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.auth import UserPublic
from app.security.dependencies import get_current_user, get_db

router = APIRouter(prefix="/pathforge", tags=["PathForge Adaptive Roadmap"])


@router.get("/roadmap", summary="Generate adaptive learning roadmap from Twin gaps")
def get_my_roadmap(
    target_role: str | None = Query(default=None),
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
    role_slug = target_role or profile.get("target_role_slug") or "backend-engineer"

    roadmap = generate_adaptive_roadmap(
        user_id=current_user.id,
        target_role_slug=role_slug,
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
        weekly_learning_hours=int(profile.get("weekly_learning_hours", 8)),
        learning_preference=profile.get("learning_preference", "balanced"),
    )

    db.learning_roadmaps.update_one(
        {"user_id": current_user.id, "target_role_slug": roadmap["target_role_slug"]},
        {"$set": roadmap},
        upsert=True,
    )
    return roadmap
