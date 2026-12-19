from typing import Literal, Optional

from pydantic import BaseModel, Field


class DatabaseHealth(BaseModel):
    """Health details for the MongoDB persistence layer."""

    provider: str = Field(default="mongodb")
    mode: Literal["local", "atlas", "unconfigured"] = Field(default="unconfigured")
    configured: bool
    connected: bool
    database_name: str
    status: Literal["connected", "not_configured", "unreachable"]
    message: str
    guidance: Optional[str] = None
    retryable: bool = False
    consecutive_failures: int = 0


class AiServiceHealth(BaseModel):
    """Safe, non-secret status of backend AI integration differentiating configured vs verified live."""

    provider: str
    model: str
    configured: bool
    status: Literal["configured", "not_configured", "verified_live", "verification_failed"]
    timeout_ms: int
    connectivity_verified: Optional[bool] = None
    last_verified_at: Optional[str] = None
    verification_message: Optional[str] = None


class HealthResponse(BaseModel):
    """Standardized health check payload for KHARIZENT AI."""

    status: Literal["healthy", "degraded"]
    service: str
    tagline: str
    version: str
    environment: str
    phase: str
    timestamp_utc: str
    database: DatabaseHealth
    ai: Optional[AiServiceHealth] = None
