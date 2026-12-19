from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pymongo.database import Database


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ProfileRepository:
    """User-isolated MongoDB persistence for student onboarding and Twin settings."""

    def __init__(self, db: Database) -> None:
        self._db = db
        self._profiles = db.student_profiles

    def get_by_user_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        return self._profiles.find_one({"user_id": user_id}, {"_id": 0})

    def ensure_initial_profile(
        self,
        user_id: str,
        email: str,
        full_name: str,
    ) -> Dict[str, Any]:
        existing = self.get_by_user_id(user_id)
        if existing:
            return existing
        now = _utc_now_iso()
        doc: Dict[str, Any] = {
            "user_id": user_id,
            "email": email,
            "full_name": full_name,
            "country": "India",
            "institution": "",
            "institution_is_custom": False,
            "degree": "",
            "branch_or_major": "",
            "academic_status": "",
            "graduation_year": None,
            "target_role_slug": "",
            "career_interests": [],
            "self_reported_skills": [],
            "custom_skills": [],
            "weekly_learning_hours": 8,
            "learning_preference": "balanced",
            "ai_processing_consent": False,
            "onboarding_completed": False,
            "created_at": now,
            "updated_at": now,
        }
        self._profiles.insert_one(dict(doc))
        return doc

    def upsert_profile(
        self,
        user_id: str,
        email: str,
        full_name: str,
        updates: Dict[str, Any],
        mark_onboarding_complete: bool = False,
    ) -> Dict[str, Any]:
        self.ensure_initial_profile(user_id, email, full_name)
        clean_updates = {k: v for k, v in updates.items() if v is not None}
        if mark_onboarding_complete:
            clean_updates["onboarding_completed"] = True
        clean_updates["updated_at"] = _utc_now_iso()
        self._profiles.update_one({"user_id": user_id}, {"$set": clean_updates})
        updated = self.get_by_user_id(user_id)
        assert updated is not None
        return updated

    def count_user_artifacts(self, user_id: str) -> Dict[str, int]:
        """Return real counts of user-owned artifacts for authentic dashboard empty states."""
        ev_docs = list(self._db.skill_evidence.find({"user_id": user_id}, {"_id": 0}))
        verified_count = sum(
            1
            for doc in ev_docs
            if doc.get("is_verified_source") is True
            and doc.get("applies_to_technical_competency", True) is not False
            and doc.get("evidence_source") in {"Assessment-supported", "Project-supported", "Interview-supported"}
            and int(doc.get("proficiency_score") or 0) > 0
        )
        resumes_count = self._db.resumes.count_documents({"user_id": user_id})
        assessments_completed = self._db.assessment_attempts.count_documents({"user_id": user_id})
        interviews_completed = self._db.interview_sessions.count_documents({"user_id": user_id})
        return {
            "verified_skills_count": verified_count,
            "resumes_count": resumes_count,
            "assessments_completed": assessments_completed,
            "interviews_completed": interviews_completed,
        }
