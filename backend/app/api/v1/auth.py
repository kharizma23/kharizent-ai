from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.core.config import Settings, get_settings
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    LogoutResponse,
    RefreshRequest,
    RegisterRequest,
    TokenPairResponse,
    UserPublic,
)
from app.security.dependencies import get_current_user, get_db
from app.security.passwords import hash_password, verify_password
from app.security.tokens import (
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_session_tokens(
    user_doc: dict,
    user_repo: UserRepository,
    settings: Settings,
) -> TokenPairResponse:
    access_token, expires_in = create_access_token(
        user_id=user_doc["id"],
        email=user_doc["email"],
        role=user_doc["role"],
        settings=settings,
    )
    raw_refresh = generate_refresh_token()
    refresh_expires = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    user_repo.create_refresh_session(
        user_id=user_doc["id"],
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=refresh_expires,
    )
    return TokenPairResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in_seconds=expires_in,
        user=UserRepository.to_public(user_doc),
    )


@router.post(
    "/register",
    response_model=TokenPairResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
def register(
    payload: RegisterRequest,
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenPairResponse:
    user_repo = UserRepository(db)
    profile_repo = ProfileRepository(db)

    if user_repo.get_by_email(payload.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    password_hash = hash_password(payload.password)
    try:
        user_doc = user_repo.create_user(
            email=payload.email,
            full_name=payload.full_name,
            password_hash=password_hash,
            role="student",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    profile_repo.ensure_initial_profile(
        user_id=user_doc["id"],
        email=user_doc["email"],
        full_name=user_doc["full_name"],
    )
    return _issue_session_tokens(user_doc, user_repo, settings)


@router.post("/login", response_model=TokenPairResponse, summary="Authenticate with email and password")
def login(
    payload: LoginRequest,
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenPairResponse:
    user_repo = UserRepository(db)
    user_doc = user_repo.get_by_email(payload.email)
    if not user_doc or not verify_password(payload.password, user_doc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user_doc.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )
    return _issue_session_tokens(user_doc, user_repo, settings)


@router.post("/refresh", response_model=TokenPairResponse, summary="Rotate refresh token")
def refresh_session(
    payload: RefreshRequest,
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenPairResponse:
    user_repo = UserRepository(db)
    token_hash = hash_refresh_token(payload.refresh_token)
    session = user_repo.get_active_refresh_session(token_hash)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh session.",
        )

    user_doc = user_repo.get_by_id(session["user_id"])
    if not user_doc or not user_doc.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account unavailable.",
        )

    user_repo.revoke_refresh_session(token_hash)
    return _issue_session_tokens(user_doc, user_repo, settings)


@router.post("/logout", response_model=LogoutResponse, summary="Revoke active refresh session")
def logout(
    payload: LogoutRequest,
    db: Database = Depends(get_db),
) -> LogoutResponse:
    user_repo = UserRepository(db)
    revoked = user_repo.revoke_refresh_session(hash_refresh_token(payload.refresh_token))
    return LogoutResponse(
        revoked=revoked,
        message="Session logged out." if revoked else "Session already revoked or unknown.",
    )


@router.get("/me", response_model=UserPublic, summary="Get authenticated user identity")
def read_me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    return current_user
