import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

import jwt

from app.core.config import Settings, get_settings


def create_access_token(
    user_id: str,
    email: str,
    role: str,
    settings: Settings | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    cfg = settings or get_settings()
    if not cfg.jwt_secret_key.strip():
        raise RuntimeError("JWT_SECRET_KEY is not configured.")

    expires_delta = timedelta(minutes=cfg.access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    exp = now + expires_delta
    payload: Dict[str, Any] = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, cfg.jwt_secret_key, algorithm=cfg.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str, settings: Settings | None = None) -> Dict[str, Any]:
    """Decode and validate a JWT access token."""
    cfg = settings or get_settings()
    payload = jwt.decode(token, cfg.jwt_secret_key, algorithms=[cfg.jwt_algorithm])
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type.")
    return payload


def generate_refresh_token() -> str:
    """Generate a cryptographically random opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Hash a refresh token with SHA-256 before storing or looking up in MongoDB."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
