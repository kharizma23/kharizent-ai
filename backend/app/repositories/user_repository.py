from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.schemas.auth import UserPublic


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class UserRepository:
    """MongoDB persistence for users and refresh sessions."""

    def __init__(self, db: Database) -> None:
        self._users = db.users
        self._sessions = db.refresh_sessions

    @staticmethod
    def to_public(doc: Dict[str, Any]) -> UserPublic:
        return UserPublic(
            id=doc["id"],
            email=doc["email"],
            full_name=doc["full_name"],
            role=doc["role"],
            is_active=doc.get("is_active", True),
            onboarding_completed=doc.get("onboarding_completed", False),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        return self._users.find_one({"email": email.strip().lower()}, {"_id": 0})

    def get_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        return self._users.find_one({"id": user_id}, {"_id": 0})

    def create_user(
        self,
        email: str,
        full_name: str,
        password_hash: str,
        role: str = "student",
    ) -> Dict[str, Any]:
        now = _utc_now_iso()
        doc: Dict[str, Any] = {
            "id": str(uuid4()),
            "email": email.strip().lower(),
            "full_name": full_name.strip(),
            "password_hash": password_hash,
            "role": role,
            "is_active": True,
            "onboarding_completed": False,
            "created_at": now,
            "updated_at": now,
        }
        try:
            self._users.insert_one(dict(doc))
        except DuplicateKeyError as exc:
            raise ValueError("An account with this email already exists.") from exc
        return doc

    def mark_onboarding_completed(self, user_id: str) -> None:
        self._users.update_one(
            {"id": user_id},
            {"$set": {"onboarding_completed": True, "updated_at": _utc_now_iso()}},
        )

    def create_refresh_session(
        self,
        user_id: str,
        token_hash: str,
        expires_at: datetime,
    ) -> None:
        self._sessions.insert_one(
            {
                "id": str(uuid4()),
                "user_id": user_id,
                "token_hash": token_hash,
                "expires_at": expires_at,
                "revoked": False,
                "created_at": _utc_now_iso(),
            }
        )

    def get_active_refresh_session(self, token_hash: str) -> Optional[Dict[str, Any]]:
        session = self._sessions.find_one(
            {"token_hash": token_hash, "revoked": False},
            {"_id": 0},
        )
        if not session:
            return None
        expires_at = session["expires_at"]
        if isinstance(expires_at, datetime):
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= datetime.now(timezone.utc):
                return None
        return session

    def revoke_refresh_session(self, token_hash: str) -> bool:
        result = self._sessions.update_one(
            {"token_hash": token_hash, "revoked": False},
            {"$set": {"revoked": True, "revoked_at": _utc_now_iso()}},
        )
        return result.modified_count > 0

    def revoke_all_user_sessions(self, user_id: str) -> None:
        self._sessions.update_many(
            {"user_id": user_id, "revoked": False},
            {"$set": {"revoked": True, "revoked_at": _utc_now_iso()}},
        )
