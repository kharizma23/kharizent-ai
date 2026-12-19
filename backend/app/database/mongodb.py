import random
import time
from typing import Any, Callable, List, Literal, Optional, Tuple, TypeVar

import certifi
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import (
    AutoReconnect,
    ConnectionFailure,
    NetworkTimeout,
    NotPrimaryError,
    OperationFailure,
    PyMongoError,
    ServerSelectionTimeoutError,
)

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.schemas.health import DatabaseHealth

logger = get_logger("kharizent.database")
T = TypeVar("T")

# Only network / topology election faults are transient and eligible for retry.
# Schema / index / command errors (OperationFailure) must NEVER be retried as network failures.
TRANSIENT_MONGO_ERRORS = (
    AutoReconnect,
    ConnectionFailure,
    NetworkTimeout,
    NotPrimaryError,
    ServerSelectionTimeoutError,
)


def execute_with_retry(
    operation: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay_seconds: float = 0.25,
    max_delay_seconds: float = 2.0,
    on_transient_failure: Optional[Callable[[Exception, int], None]] = None,
) -> T:
    """
    Execute a MongoDB operation with bounded exponential backoff on transient failures.
    Never retries non-transient schema, index, validation, or duplicate-key errors.
    """
    attempts = max(1, max_attempts)
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except TRANSIENT_MONGO_ERRORS as exc:
            if on_transient_failure is not None:
                on_transient_failure(exc, attempt)
            if attempt >= attempts:
                raise
            delay = min(max_delay_seconds, base_delay_seconds * (2 ** (attempt - 1)))
            jitter = random.uniform(0.0, delay * 0.25)
            logger.warning(
                "Transient MongoDB error (%s) on attempt %d/%d; retrying in %.2fs",
                exc.__class__.__name__,
                attempt,
                attempts,
                delay + jitter,
            )
            time.sleep(delay + jitter)
    raise RuntimeError("Retry loop terminated unexpectedly.")


def ensure_collection_index(
    collection: Collection,
    keys: List[Tuple[str, int]],
    *,
    name: str,
    unique: bool = False,
    expire_after_seconds: Optional[int] = None,
) -> str:
    """
    Idempotently ensure a MongoDB index exists without dropping legacy indexes.

    - If `name` already exists with matching keys/options: returns "unchanged".
    - If an existing index already covers the exact same keys/options under another name: returns "matched_existing".
    - If `name` exists with conflicting keys (legacy IndexKeySpecsConflict): logs a warning and
      creates a distinctly named `{name}_v2` index instead of dropping existing indexes or crashing.
    """
    existing = collection.index_information()
    expected_keys = list(keys)

    def _same_spec(meta: dict[str, Any]) -> bool:
        return (
            list(meta.get("key", [])) == expected_keys
            and bool(meta.get("unique", False)) == bool(unique)
            and meta.get("expireAfterSeconds") == expire_after_seconds
        )

    for existing_name, meta in existing.items():
        if _same_spec(meta):
            return "unchanged" if existing_name == name else "matched_existing"

    target_name = name
    if name in existing and not _same_spec(existing[name]):
        logger.warning(
            "Legacy index conflict on %s.%s (existing=%s, requested=%s). "
            "Preserving legacy index and creating non-conflicting replacement '%s_v2'.",
            collection.name,
            name,
            existing[name].get("key"),
            expected_keys,
            name,
        )
        target_name = f"{name}_v2"
        if target_name in existing and _same_spec(existing[target_name]):
            return "unchanged"

    kwargs: dict[str, Any] = {"name": target_name}
    if unique:
        kwargs["unique"] = True
    if expire_after_seconds is not None:
        kwargs["expireAfterSeconds"] = expire_after_seconds

    collection.create_index(expected_keys, **kwargs)
    return "created_replacement" if target_name != name else "created"


class MongoDBManager:
    """Manages MongoDB Atlas/local client lifecycle, automatic reconnection, indexes, and health."""

    _client: Optional[MongoClient] = None
    _client_uri: Optional[str] = None
    _consecutive_failures: int = 0
    _indexes_ensured: bool = False

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @classmethod
    def _build_client(cls, settings: Settings) -> MongoClient:
        uri = settings.resolved_mongodb_uri
        kwargs: dict = {
            "serverSelectionTimeoutMS": settings.mongodb_connect_timeout_ms,
            "connectTimeoutMS": settings.mongodb_connect_timeout_ms,
            "socketTimeoutMS": max(5000, settings.mongodb_connect_timeout_ms),
            "retryWrites": True,
            "retryReads": True,
            "maxPoolSize": 20,
            "minPoolSize": 1,
            "heartbeatFrequencyMS": 10000,
        }
        if uri.startswith("mongodb+srv://"):
            kwargs["tls"] = True
            kwargs["tlsCAFile"] = certifi.where()
        return MongoClient(uri, **kwargs)

    @classmethod
    def get_client(cls, settings: Optional[Settings] = None) -> MongoClient:
        cfg = settings or get_settings()
        uri = cfg.resolved_mongodb_uri
        if not uri:
            raise RuntimeError(
                "MongoDB URI is not configured for the active DATABASE_MODE."
            )
        if cls._client is not None and cls._client_uri != uri:
            cls.reset_client()
            cls._indexes_ensured = False
        if cls._client is None:
            cls._client = cls._build_client(cfg)
            cls._client_uri = uri
        return cls._client

    @classmethod
    def get_database(cls, settings: Optional[Settings] = None) -> Database:
        cfg = settings or get_settings()
        return cls.get_client(cfg)[cfg.mongodb_db_name]

    @classmethod
    def reset_client(cls) -> None:
        """Dispose stale client pool so the next operation reconnects cleanly."""
        if cls._client is not None:
            try:
                cls._client.close()
            finally:
                cls._client = None
                cls._client_uri = None

    @classmethod
    def close_client(cls) -> None:
        cls.reset_client()

    @classmethod
    def ensure_indexes(cls, settings: Optional[Settings] = None) -> dict[str, str]:
        """
        Create required unique and query-pattern indexes idempotently.
        Retries transient network errors only; permanent schema/OperationFailure errors raise immediately.
        """
        index_specs: List[Tuple[str, List[Tuple[str, int]], str, bool, Optional[int]]] = [
            ("users", [("email", ASCENDING)], "uq_users_email", True, None),
            ("refresh_sessions", [("token_hash", ASCENDING)], "uq_refresh_token_hash", True, None),
            ("refresh_sessions", [("expires_at", ASCENDING)], "ttl_refresh_expires", False, 0),
            ("refresh_sessions", [("user_id", ASCENDING)], "idx_refresh_user", False, None),
            ("student_profiles", [("user_id", ASCENDING)], "uq_profile_user", True, None),
            (
                "skill_evidence",
                [("user_id", ASCENDING), ("skill_id", ASCENDING)],
                "idx_evidence_user_skill",
                False,
                None,
            ),
            (
                "career_recommendations",
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                "idx_recommendations_user_time",
                False,
                None,
            ),
            (
                "readiness_snapshots",
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                "idx_readiness_user_time",
                False,
                None,
            ),
            (
                "resumes",
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                "idx_resumes_user_time",
                False,
                None,
            ),
            (
                "job_match_results",
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                "idx_job_matches_user_time",
                False,
                None,
            ),
            (
                "rolesync_comparisons",
                [("user_id", ASCENDING), ("comparison_key", ASCENDING)],
                "uq_rolesync_comp_user_key",
                True,
                None,
            ),
            (
                "rolesync_comparisons",
                [("user_id", ASCENDING), ("id", ASCENDING)],
                "uq_rolesync_comp_user_id",
                True,
                None,
            ),
            (
                "rolesync_comparisons",
                [("user_id", ASCENDING), ("last_evaluated_at", DESCENDING)],
                "idx_rolesync_comp_user_time",
                False,
                None,
            ),
            (
                "rolesync_comparisons",
                [("user_id", ASCENDING), ("job_description_fingerprint", ASCENDING)],
                "idx_rolesync_comp_user_fp",
                False,
                None,
            ),
            # Canonical roadmap index uses target_role_slug under a distinct non-conflicting name
            # so legacy Atlas index `idx_roadmaps_user_role` (user_id, target_role_id) is preserved safely.
            (
                "learning_roadmaps",
                [("user_id", ASCENDING), ("target_role_slug", ASCENDING)],
                "idx_roadmaps_user_role_slug",
                False,
                None,
            ),
            (
                "assessment_attempts",
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                "idx_assessments_user_time",
                False,
                None,
            ),
            (
                "interview_sessions",
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                "idx_interviews_user_time",
                False,
                None,
            ),
            (
                "competency_snapshots",
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                "idx_competency_user_time",
                False,
                None,
            ),
            (
                "codearena_progress",
                [("user_id", ASCENDING), ("problem_id", ASCENDING)],
                "uq_codearena_prog_user_prob",
                True,
                None,
            ),
            (
                "codearena_custom_problems",
                [("id", ASCENDING)],
                "uq_codearena_custom_id",
                True,
                None,
            ),
        ]

        def _create_all() -> dict[str, str]:
            db = cls.get_database(settings)
            outcomes: dict[str, str] = {}
            for col_name, keys, idx_name, is_unique, ttl_seconds in index_specs:
                outcomes[f"{col_name}.{idx_name}"] = ensure_collection_index(
                    db[col_name],
                    keys,
                    name=idx_name,
                    unique=is_unique,
                    expire_after_seconds=ttl_seconds,
                )
            cls._indexes_ensured = True
            logger.info("MongoDB indexes ensured on database '%s'", db.name)
            return outcomes

        return execute_with_retry(_create_all, max_attempts=3, base_delay_seconds=0.5)

    def check_health(self) -> DatabaseHealth:
        """Verify MongoDB reachability with bounded retries and client recycle on transient failure."""
        uri = self._settings.resolved_mongodb_uri
        mode = self._settings.resolved_database_mode
        if not uri:
            return DatabaseHealth(
                provider="mongodb",
                mode="unconfigured",
                configured=False,
                connected=False,
                database_name=self._settings.mongodb_db_name,
                status="not_configured",
                message="MongoDB connection URI is not configured for the selected mode.",
                retryable=False,
                consecutive_failures=0,
            )

        def _ping() -> None:
            client = self.get_client(self._settings)
            client.admin.command("ping")

        def _on_fail(_: Exception, attempt: int) -> None:
            if attempt == 1:
                self.reset_client()

        mode_label = "Local MongoDB" if mode == "local" else "MongoDB Atlas"
        try:
            execute_with_retry(
                _ping,
                max_attempts=2,
                base_delay_seconds=0.2,
                on_transient_failure=_on_fail,
            )
            MongoDBManager._consecutive_failures = 0
            index_warning: Optional[str] = None
            if not MongoDBManager._indexes_ensured:
                try:
                    self.ensure_indexes(self._settings)
                except OperationFailure as exc:
                    index_warning = (
                        f"Index check warning (code {exc.code}): review schema indexes."
                    )
                    logger.warning("Non-transient MongoDB index error: %s", exc.code)
                except TRANSIENT_MONGO_ERRORS:
                    pass
            status: Literal["connected", "not_configured", "unreachable"] = "connected"
            return DatabaseHealth(
                provider="mongodb",
                mode=mode,
                configured=True,
                connected=True,
                database_name=self._settings.mongodb_db_name,
                status=status,
                message=f"{mode_label} connection verified via ping.",
                guidance=index_warning,
                retryable=False,
                consecutive_failures=0,
            )
        except TRANSIENT_MONGO_ERRORS as exc:
            MongoDBManager._consecutive_failures += 1
            self.reset_client()
            guidance = (
                "Confirm the local Windows 'MongoDB' service is running and listening on 127.0.0.1:27017."
                if mode == "local"
                else (
                    "Verify your internet connection and confirm your current public IP address "
                    "is active in MongoDB Atlas -> Network Access -> IP Access List."
                )
            )
            return DatabaseHealth(
                provider="mongodb",
                mode=mode,
                configured=True,
                connected=False,
                database_name=self._settings.mongodb_db_name,
                status="unreachable",
                message=(
                    f"{mode_label} is temporarily unreachable ({exc.__class__.__name__}). "
                    "Your unsaved inputs remain preserved; please retry."
                ),
                guidance=guidance,
                retryable=True,
                consecutive_failures=MongoDBManager._consecutive_failures,
            )
        except PyMongoError as exc:
            return DatabaseHealth(
                provider="mongodb",
                mode=mode,
                configured=True,
                connected=False,
                database_name=self._settings.mongodb_db_name,
                status="unreachable",
                message=f"{mode_label} operation error ({exc.__class__.__name__}).",
                guidance="Inspect server logs for schema or permission diagnostics.",
                retryable=False,
                consecutive_failures=MongoDBManager._consecutive_failures,
            )
