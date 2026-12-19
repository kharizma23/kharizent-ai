from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.ai.gemini_client import GeminiProvider
from app.core.config import Settings, get_settings
from app.database.mongodb import MongoDBManager
from app.schemas.health import AiServiceHealth, HealthResponse

router = APIRouter(tags=["Health"])

# In-memory non-secret cache of the last explicit live Gemini connectivity verification
_LAST_AI_CHECK: Dict[str, Any] = {
    "connectivity_verified": None,
    "last_verified_at": None,
    "verification_message": None,
}


def _build_ai_health(settings: Settings) -> AiServiceHealth:
    ai_configured = bool(settings.gemini_api_key.strip())
    if not ai_configured:
        return AiServiceHealth(
            provider=settings.ai_provider,
            model=settings.gemini_model,
            configured=False,
            status="not_configured",
            timeout_ms=settings.gemini_timeout_ms,
            connectivity_verified=False,
            last_verified_at=None,
            verification_message="GEMINI_API_KEY is not configured. Deterministic intelligence remains active.",
        )

    verified = _LAST_AI_CHECK.get("connectivity_verified")
    if verified is True:
        status_label = "verified_live"
    elif verified is False:
        status_label = "verification_failed"
    else:
        status_label = "configured"
    return AiServiceHealth(
        provider=settings.ai_provider,
        model=settings.gemini_model,
        configured=True,
        status=status_label,
        timeout_ms=settings.gemini_timeout_ms,
        connectivity_verified=verified,
        last_verified_at=_LAST_AI_CHECK.get("last_verified_at"),
        verification_message=_LAST_AI_CHECK.get("verification_message")
        or "API key present, live connectivity not verified in this session yet.",
    )


@router.get("/health", response_model=HealthResponse, summary="System and database health check")
def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service status, database mode, non-secret AI telemetry, and connection state."""
    db_health = MongoDBManager(settings).check_health()
    overall_status = "healthy" if db_health.status != "unreachable" else "degraded"
    ai_health = _build_ai_health(settings)

    return HealthResponse(
        status=overall_status,
        service=settings.app_name,
        tagline=settings.app_tagline,
        version=settings.app_version,
        environment=settings.app_env,
        phase="Release v0.3 — Evidence-Driven Career Digital Twin",
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        database=db_health,
        ai=ai_health,
    )


@router.post("/health/ai/verify", response_model=AiServiceHealth, summary="Verify live Gemini API connectivity")
def verify_ai_live_connectivity(settings: Settings = Depends(get_settings)) -> AiServiceHealth:
    """Execute a bounded non-PII ping to distinguish configured API keys from verified live connectivity."""
    result = GeminiProvider(settings).verify_connectivity()
    _LAST_AI_CHECK["connectivity_verified"] = bool(result.get("connected", False))
    _LAST_AI_CHECK["last_verified_at"] = datetime.now(timezone.utc).isoformat()
    _LAST_AI_CHECK["verification_message"] = str(result.get("message") or "")
    return _build_ai_health(settings)
