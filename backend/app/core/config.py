from functools import lru_cache
from typing import List, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="KHARIZENT AI")
    app_tagline: str = Field(default="Your potential. Decoded.")
    app_env: str = Field(default="development")
    app_version: str = Field(default="0.3.0")
    api_v1_prefix: str = Field(default="/api/v1")
    log_level: str = Field(default="INFO")

    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8000)
    cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")

    # MongoDB (explicit mode selection prevents accidental runtime database switching)
    database_mode: Literal["auto", "local", "atlas"] = Field(default="auto")
    mongodb_local_uri: str = Field(default="mongodb://127.0.0.1:27017")
    mongodb_uri: str = Field(default="")
    mongodb_db_name: str = Field(default="kharizent_ai")
    mongodb_connect_timeout_ms: int = Field(default=10000, ge=250, le=30000)

    # Authentication & Security
    jwt_secret_key: str = Field(default="")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30, ge=5, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)

    # AI Provider (Backend only)
    gemini_api_key: str = Field(default="")
    ai_provider: str = Field(default="gemini")
    gemini_model: str = Field(default="gemini-3.5-flash-lite")
    gemini_timeout_ms: int = Field(default=8000, ge=1000, le=30000)
    gemini_max_retries: int = Field(default=2, ge=0, le=4)
    gemini_retry_base_delay_seconds: float = Field(default=0.45, ge=0.0, le=5.0)

    # Upload limits (MB)
    max_upload_size_mb: int = Field(default=5, ge=1, le=25)

    @property
    def parsed_cors_origins(self) -> List[str]:
        """Return a cleaned list of allowed CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_mongodb_uri(self) -> str:
        """
        Resolve active MongoDB URI deterministically from `database_mode`.
        Never silently falls back between local and Atlas at runtime.
        """
        mode = (self.database_mode or "auto").strip().lower()
        if mode == "local":
            return self.mongodb_local_uri.strip()
        if mode == "atlas":
            return self.mongodb_uri.strip()
        return self.mongodb_uri.strip()

    @property
    def resolved_database_mode(self) -> Literal["local", "atlas", "unconfigured"]:
        """Return normalized active database mode without leaking credentials."""
        uri = self.resolved_mongodb_uri
        if not uri:
            return "unconfigured"
        mode = (self.database_mode or "auto").strip().lower()
        if mode == "local" or uri.startswith("mongodb://127.0.0.1") or uri.startswith("mongodb://localhost"):
            return "local"
        return "atlas"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
