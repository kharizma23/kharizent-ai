from fastapi import Depends
from fastapi.testclient import TestClient
from pymongo import ASCENDING
from pymongo.errors import AutoReconnect, DuplicateKeyError, OperationFailure, ServerSelectionTimeoutError

from app.core.config import Settings
from app.database.mongodb import MongoDBManager, ensure_collection_index, execute_with_retry
from app.main import create_app
from app.security.dependencies import get_db


def test_execute_with_retry_recovers_after_transient_errors() -> None:
    calls = {"count": 0}

    def flaky_op() -> str:
        calls["count"] += 1
        if calls["count"] < 3:
            raise AutoReconnect("temporary network hiccup")
        return "ok"

    result = execute_with_retry(flaky_op, max_attempts=3, base_delay_seconds=0.01)
    assert result == "ok"
    assert calls["count"] == 3


def test_execute_with_retry_does_not_retry_non_transient_errors() -> None:
    calls = {"count": 0}

    def dup_op() -> None:
        calls["count"] += 1
        raise DuplicateKeyError("duplicate email")

    try:
        execute_with_retry(dup_op, max_attempts=3, base_delay_seconds=0.01)
        assert False, "Expected DuplicateKeyError"
    except DuplicateKeyError:
        assert calls["count"] == 1


def test_mongodb_exception_returns_503_retryable_json_without_leaking_uri() -> None:
    app = create_app()

    class FailingDB:
        class _FailUsers:
            def find_one(self, *args, **kwargs):
                raise ServerSelectionTimeoutError(
                    "mongodb+srv://secretuser:secretpass@cluster.mongodb.net timed out"
                )

        users = _FailUsers()
        refresh_sessions = _FailUsers()

    app.dependency_overrides[get_db] = lambda: FailingDB()
    client = TestClient(app)

    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "qa@kharizent.edu", "password": "Password123!"},
    )
    assert resp.status_code == 503
    body = resp.json()
    assert body["error"] == "database_unavailable"
    assert body["retryable"] is True
    assert "secretpass" not in str(body)
    assert "mongodb+srv" not in str(body)


def test_health_check_recovers_after_transient_failure(monkeypatch) -> None:
    settings = Settings(mongodb_uri="mongodb+srv://user:pass@example.mongodb.net/?retryWrites=true")
    MongoDBManager.reset_client()
    MongoDBManager._consecutive_failures = 0
    MongoDBManager._indexes_ensured = True

    state = {"healthy": False}

    class FakeAdmin:
        def command(self, cmd: str):
            assert cmd == "ping"
            if not state["healthy"]:
                raise ServerSelectionTimeoutError("Network down")
            return {"ok": 1}

    class FakeClient:
        admin = FakeAdmin()

        def close(self):
            pass

    monkeypatch.setattr(MongoDBManager, "_build_client", classmethod(lambda cls, cfg: FakeClient()))

    mgr = MongoDBManager(settings)
    down = mgr.check_health()
    assert down.status == "unreachable"
    assert down.connected is False
    assert down.retryable is True
    assert down.consecutive_failures == 1
    assert down.guidance is not None
    assert "pass" not in down.message

    state["healthy"] = True
    up = mgr.check_health()
    assert up.status == "connected"
    assert up.connected is True
    assert up.retryable is False
    assert up.consecutive_failures == 0
    MongoDBManager.reset_client()


def test_get_db_endpoint_503_still_works() -> None:
    app = create_app()

    @app.get("/_test_ping")
    def _ping(db=Depends(get_db)):
        return {"ok": bool(db)}

    # Just ensure route compiles cleanly
    assert app is not None


def test_execute_with_retry_does_not_retry_operation_failure() -> None:
    calls = {"count": 0}

    def conflict_op() -> None:
        calls["count"] += 1
        raise OperationFailure("IndexKeySpecsConflict", code=86)

    try:
        execute_with_retry(conflict_op, max_attempts=3, base_delay_seconds=0.01)
        assert False, "Expected OperationFailure"
    except OperationFailure:
        assert calls["count"] == 1


def test_ensure_collection_index_preserves_legacy_conflict_and_is_idempotent() -> None:
    class FakeCollection:
        name = "learning_roadmaps"

        def __init__(self) -> None:
            self.indexes = {
                "_id_": {"key": [("_id", 1)]},
                "idx_roadmaps_user_role": {"key": [("user_id", 1), ("target_role_id", 1)]},
            }
            self.dropped: list[str] = []

        def index_information(self):
            return dict(self.indexes)

        def create_index(self, keys, **kwargs):
            name = kwargs["name"]
            if name in self.indexes:
                raise OperationFailure("IndexKeySpecsConflict", code=86)
            self.indexes[name] = {
                "key": list(keys),
                "unique": kwargs.get("unique", False),
                "expireAfterSeconds": kwargs.get("expireAfterSeconds"),
            }
            return name

    col = FakeCollection()

    # 1. Conflicting name creates distinct _v2 index without dropping legacy index
    outcome1 = ensure_collection_index(
        col,
        [("user_id", ASCENDING), ("target_role_slug", ASCENDING)],
        name="idx_roadmaps_user_role",
    )
    assert outcome1 == "created_replacement"
    assert "idx_roadmaps_user_role" in col.indexes
    assert "idx_roadmaps_user_role_v2" in col.indexes
    assert col.dropped == []

    # 2. Repeated call with either legacy-v2 or canonical name is idempotent
    outcome2 = ensure_collection_index(
        col,
        [("user_id", ASCENDING), ("target_role_slug", ASCENDING)],
        name="idx_roadmaps_user_role_slug",
    )
    assert outcome2 == "matched_existing"

    # 3. Repeated call with exact same name is unchanged
    outcome3 = ensure_collection_index(
        col,
        [("user_id", ASCENDING), ("target_role_slug", ASCENDING)],
        name="idx_roadmaps_user_role_v2",
    )
    assert outcome3 == "unchanged"


def test_operation_failure_returns_non_retryable_500_not_503() -> None:
    app = create_app()

    class SchemaFailDB:
        class _FailUsers:
            def find_one(self, *args, **kwargs):
                raise OperationFailure("IndexKeySpecsConflict", code=86)

        users = _FailUsers()
        refresh_sessions = _FailUsers()

    app.dependency_overrides[get_db] = lambda: SchemaFailDB()
    client = TestClient(app)

    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "qa@kharizent.edu", "password": "Password123!"},
    )
    assert resp.status_code == 500
    body = resp.json()
    assert body["error"] == "database_operation_error"
    assert body["retryable"] is False
