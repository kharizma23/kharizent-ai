from typing import Literal

from pydantic import BaseModel, EmailStr, Field

UserRole = Literal["student", "placement_officer", "admin"]


class RegisterRequest(BaseModel):
    """Payload to register a new KHARIZENT AI user account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)


class LoginRequest(BaseModel):
    """Payload to authenticate an existing user."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Payload to rotate a refresh session and obtain a fresh access token."""

    refresh_token: str = Field(min_length=16)


class LogoutRequest(BaseModel):
    """Payload to revoke an active refresh session."""

    refresh_token: str = Field(min_length=16)


class UserPublic(BaseModel):
    """Safe public representation of an authenticated user (never includes password hash)."""

    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    onboarding_completed: bool
    created_at: str
    updated_at: str


class TokenPairResponse(BaseModel):
    """Access + refresh token response alongside public user metadata."""

    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in_seconds: int
    user: UserPublic


class LogoutResponse(BaseModel):
    """Confirmation of session revocation."""

    revoked: bool
    message: str
