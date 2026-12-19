from dataclasses import dataclass
import random
import time
from typing import Any, Generic, Optional, Type, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger("kharizent.ai.gemini")
T = TypeVar("T", bound=BaseModel)

AI_TEMPORARY_UNAVAILABLE_MESSAGE = (
    "Your analysis is complete. AI-powered suggestions are temporarily unavailable. "
    "Please try again later."
)


@dataclass
class GeminiStructuredResult(Generic[T]):
    """Outcome of a bounded, resilient Gemini structured generation attempt."""

    parsed: Optional[T]
    status: str  # generated | unavailable | rate_limited | timeout | invalid_response | not_configured
    user_message: Optional[str] = None
    error_detail: Optional[str] = None
    attempts: int = 0


def classify_gemini_exception(exc: Exception) -> tuple[str, bool, str]:
    """
    Classify Gemini/SDK exceptions into (status, is_retryable, sanitized_detail).
    Never reveals credentials or sensitive request content.
    """
    msg = str(exc)
    lower_msg = msg.lower()

    if isinstance(exc, (TimeoutError, httpx.TimeoutException)) or "timed out" in lower_msg or "timeout" in lower_msg:
        return "timeout", True, "Gemini request timed out under load."

    if isinstance(exc, (ConnectionError, httpx.NetworkError, OSError)):
        return "unavailable", True, "Network interruption while reaching Gemini API."

    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        if code == 429 or "resource_exhausted" in lower_msg or "rate limit" in lower_msg:
            return "rate_limited", True, "Gemini free-tier rate limit temporarily reached (429)."
        if code in {408, 500, 502, 503, 504} or "unavailable" in lower_msg:
            return "unavailable", True, f"Gemini model temporarily unavailable ({code or '503'})."
        if code in {401, 403}:
            return "unavailable", False, f"Gemini API authentication rejected ({code})."
        return "unavailable", False, f"Gemini API error ({code or exc.__class__.__name__})."

    if isinstance(exc, (ValidationError, ValueError)):
        return "invalid_response", False, "Gemini returned an invalid structured response."

    return "unavailable", False, f"AI explanation unavailable ({exc.__class__.__name__})."


class GeminiProvider:
    """Backend-only Gemini AI provider abstraction with bounded retries and timeouts."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._api_key = self._settings.gemini_api_key.strip()
        self._model = self._settings.gemini_model.strip() or "gemini-3.5-flash-lite"
        self._timeout_ms = int(getattr(self._settings, "gemini_timeout_ms", 8000))
        self._max_retries = int(getattr(self._settings, "gemini_max_retries", 2))
        self._base_delay = float(getattr(self._settings, "gemini_retry_base_delay_seconds", 0.45))

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _get_client(self) -> genai.Client:
        if not self._api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        return genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=self._timeout_ms),
        )

    def _sleep_backoff(self, attempt_index: int) -> None:
        if self._base_delay <= 0:
            return
        jitter = random.uniform(0.0, self._base_delay * 0.4)
        delay = min(4.0, (self._base_delay * (2**attempt_index)) + jitter)
        time.sleep(delay)

    def verify_connectivity(self) -> dict[str, Any]:
        """Execute a minimal bounded non-PII Gemini request to verify free-tier API connectivity."""
        if not self.is_configured:
            return {
                "configured": False,
                "connected": False,
                "status": "not_configured",
                "model": self._model,
                "message": "GEMINI_API_KEY is not configured.",
            }

        last_status = "unavailable"
        last_detail = "Gemini connectivity check failed."
        total_attempts = 1 + max(0, self._max_retries)

        for attempt in range(total_attempts):
            try:
                client = self._get_client()
                response = client.models.generate_content(
                    model=self._model,
                    contents="Reply with exact word: OK",
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        max_output_tokens=16,
                    ),
                )
                text = (response.text or "").strip()
                return {
                    "configured": True,
                    "connected": bool(text),
                    "status": "connected" if text else "invalid_response",
                    "model": self._model,
                    "sample_reply": text[:32],
                    "attempts": attempt + 1,
                    "message": "Gemini API connectivity verified.",
                }
            except Exception as exc:
                status, retryable, detail = classify_gemini_exception(exc)
                last_status = status
                last_detail = f"Gemini check failed: {exc.__class__.__name__}: {str(exc)[:180]}"
                logger.warning(
                    "Gemini connectivity attempt %d/%d failed (%s, retryable=%s): %s",
                    attempt + 1,
                    total_attempts,
                    status,
                    retryable,
                    exc.__class__.__name__,
                )
                if retryable and attempt < total_attempts - 1:
                    self._sleep_backoff(attempt)
                    continue
                break

        return {
            "configured": True,
            "connected": False,
            "status": last_status,
            "model": self._model,
            "attempts": total_attempts,
            "message": last_detail,
        }

    def generate_structured_detailed(
        self,
        prompt: str,
        response_schema: Type[T],
        system_instruction: str,
        temperature: float = 0.2,
    ) -> GeminiStructuredResult[T]:
        """
        Request schema-validated structured JSON from Gemini with bounded retries,
        exponential backoff with jitter, and request timeout enforcement.
        Never fabricates AI responses on failure.
        """
        if not self.is_configured:
            return GeminiStructuredResult(
                parsed=None,
                status="not_configured",
                user_message=AI_TEMPORARY_UNAVAILABLE_MESSAGE,
                error_detail="AI provider is not configured.",
                attempts=0,
            )

        total_attempts = 1 + max(0, self._max_retries)
        attempts_made = 0
        last_status = "unavailable"
        last_detail = "AI explanation temporarily unavailable."

        for attempt in range(total_attempts):
            attempts_made = attempt + 1
            try:
                client = self._get_client()
                response = client.models.generate_content(
                    model=self._model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=temperature,
                        response_mime_type="application/json",
                        response_schema=response_schema,
                    ),
                )
                if not response.text:
                    last_status = "invalid_response"
                    last_detail = "AI provider returned an empty response."
                    logger.warning(
                        "Gemini empty response on attempt %d/%d",
                        attempt + 1,
                        total_attempts,
                    )
                    if attempt < total_attempts - 1:
                        self._sleep_backoff(attempt)
                        continue
                    break

                parsed = response_schema.model_validate_json(response.text)
                return GeminiStructuredResult(
                    parsed=parsed,
                    status="generated",
                    user_message=None,
                    error_detail=None,
                    attempts=attempt + 1,
                )
            except Exception as exc:
                status, retryable, detail = classify_gemini_exception(exc)
                last_status = status
                last_detail = detail
                logger.warning(
                    "Gemini structured call attempt %d/%d failed (%s, retryable=%s): %s",
                    attempt + 1,
                    total_attempts,
                    status,
                    retryable,
                    exc.__class__.__name__,
                )
                if retryable and attempt < total_attempts - 1:
                    self._sleep_backoff(attempt)
                    continue
                break

        return GeminiStructuredResult(
            parsed=None,
            status=last_status,
            user_message=AI_TEMPORARY_UNAVAILABLE_MESSAGE,
            error_detail=last_detail,
            attempts=attempts_made,
        )

    def generate_structured(
        self,
        prompt: str,
        response_schema: Type[T],
        system_instruction: str,
        temperature: float = 0.2,
    ) -> tuple[Optional[T], Optional[str]]:
        """Backward-compatible wrapper returning (parsed_model, error_message)."""
        result = self.generate_structured_detailed(
            prompt=prompt,
            response_schema=response_schema,
            system_instruction=system_instruction,
            temperature=temperature,
        )
        if result.parsed is not None:
            return result.parsed, None
        return None, result.error_detail
