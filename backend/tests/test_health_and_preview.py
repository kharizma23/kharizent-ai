from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.preview_service import calculate_next_move_priority

client = TestClient(create_app())


def test_root_identity_has_kharizent_and_no_legacy_name() -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["product"] == "KHARIZENT AI"
    assert payload["tagline"] == "Your potential. Decoded."
    assert payload["core_concept"] == "Personal Career Digital Twin"
    legacy_name = "career" + "pilot"
    assert legacy_name not in str(payload).lower()


def test_health_endpoint_reports_unconfigured_mongodb_gracefully(monkeypatch) -> None:
    monkeypatch.setenv("MONGODB_URI", "")
    from app.core.config import get_settings

    get_settings.cache_clear()
    test_client = TestClient(create_app())
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "KHARIZENT AI"
    assert data["database"]["provider"] == "mongodb"
    assert data["database"]["configured"] is False
    assert data["database"]["status"] == "not_configured"
    get_settings.cache_clear()


def test_platform_overview_exposes_17_signature_modules_and_loop() -> None:
    response = client.get("/api/v1/platform/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["product_name"] == "KHARIZENT AI"
    assert len(data["feedback_loop"]) == 8
    assert len(data["modules"]) == 17
    module_names = [m["name"] for m in data["modules"]]
    assert "Kharizent Twin" in module_names
    assert "Potential DNA" in module_names
    assert "FutureLab" in module_names
    assert "SkillGenome" in module_names
    assert "NextMove Engine" in module_names
    assert "Institutional Intelligence" in module_names


def test_twin_demo_preview_is_clearly_labeled_and_sorted_by_priority() -> None:
    response = client.get("/api/v1/twin/demo-preview")
    assert response.status_code == 200
    data = response.json()
    assert data["is_demo_data"] is True
    assert "DEMO DATA" in data["demo_notice"]
    assert len(data["potential_dna"]) == 6
    assert len(data["proof_vault"]) >= 4
    scores = [action["priority_score"] for action in data["next_moves"]]
    assert scores == sorted(scores, reverse=True)


def test_next_move_priority_gates_unmet_prerequisites() -> None:
    ready_score = calculate_next_move_priority(
        importance=0.8,
        competency_gap=0.5,
        prerequisites_met=True,
        evidence_strength=0.2,
        estimated_effort_hours=8.0,
    )
    blocked_score = calculate_next_move_priority(
        importance=0.8,
        competency_gap=0.5,
        prerequisites_met=False,
        evidence_strength=0.2,
        estimated_effort_hours=8.0,
    )
    assert ready_score > blocked_score
    assert 0.0 <= blocked_score <= 100.0


def test_settings_cors_parsing() -> None:
    settings = Settings(cors_origins="http://localhost:5173, http://127.0.0.1:5173")
    assert settings.parsed_cors_origins == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_database_mode_explicit_selection_has_no_silent_fallback() -> None:
    local_cfg = Settings(database_mode="local", mongodb_uri="mongodb+srv://example.mongodb.net/x")
    assert local_cfg.resolved_database_mode == "local"
    assert local_cfg.resolved_mongodb_uri == "mongodb://127.0.0.1:27017"

    atlas_empty = Settings(database_mode="atlas", mongodb_uri="")
    assert atlas_empty.resolved_database_mode == "unconfigured"
    assert atlas_empty.resolved_mongodb_uri == ""

    atlas_configured = Settings(
        database_mode="atlas",
        mongodb_uri="mongodb+srv://cluster.example.mongodb.net/kharizent_ai",
    )
    assert atlas_configured.resolved_database_mode == "atlas"
    assert "cluster.example.mongodb.net" in atlas_configured.resolved_mongodb_uri

    auto_empty = Settings(database_mode="auto", mongodb_uri="")
    assert auto_empty.resolved_database_mode == "unconfigured"
    assert auto_empty.resolved_mongodb_uri == ""


def test_health_endpoint_exposes_db_mode_and_ai_diagnostics(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_MODE", "auto")
    monkeypatch.setenv("MONGODB_URI", "")
    from app.core.config import get_settings

    get_settings.cache_clear()
    test_client = TestClient(create_app())
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["database"]["mode"] == "unconfigured"
    assert data["ai"]["provider"] == "gemini"
    assert data["ai"]["model"]
    assert data["ai"]["timeout_ms"] >= 1000
    get_settings.cache_clear()


def test_next_move_includes_career_decision_trace() -> None:
    from app.algorithms.twin_engine import compute_live_twin

    twin = compute_live_twin(
        user_id="u-trace",
        target_role_slug="python-developer",
        career_interests=["python-developer"],
        self_reported_skills=["Python"],
        evidence_docs=[],
    )
    assert len(twin.next_moves) > 0
    first_move = twin.next_moves[0]
    assert first_move.decision_trace is not None
    assert "Python Developer" in first_move.decision_trace.target_role
    assert first_move.decision_trace.why_recommended
    assert first_move.decision_trace.how_to_verify


def test_twin_evolution_replay_computes_role_safe_deltas() -> None:
    from app.services.history_service import list_competency_history

    class _FakeCursor:
        def __init__(self, docs):
            self._docs = list(docs)

        def sort(self, field, direction):
            self._docs.sort(key=lambda d: d.get(field, ""), reverse=(direction == -1))
            return self

        def limit(self, n):
            self._docs = self._docs[:n]
            return self

        def __iter__(self):
            return iter(self._docs)

    class _FakeCollection:
        def __init__(self, docs):
            self._docs = docs

        def find(self, query, projection=None):
            return _FakeCursor([d for d in self._docs if d.get("user_id") == query.get("user_id")])

    class _FakeDb:
        def __init__(self, docs):
            self.competency_snapshots = _FakeCollection(docs)

    snapshots = [
        {
            "id": "s1",
            "user_id": "u1",
            "trigger_event": "onboarding",
            "target_role_slug": "python-developer",
            "target_role_title": "Python Developer",
            "compatibility_score": 12.0,
            "verified_skills_count": 0,
            "created_at": "2026-12-18T10:00:00+00:00",
        },
        {
            "id": "s2",
            "user_id": "u1",
            "trigger_event": "assessment:technical",
            "target_role_slug": "python-developer",
            "target_role_title": "Python Developer",
            "compatibility_score": 38.5,
            "verified_skills_count": 2,
            "created_at": "2026-12-18T11:00:00+00:00",
        },
        {
            "id": "s3",
            "user_id": "u1",
            "trigger_event": "profile:role-switch",
            "target_role_slug": "data-analyst",
            "target_role_title": "Data Analyst",
            "compatibility_score": 21.0,
            "verified_skills_count": 2,
            "created_at": "2026-12-18T12:00:00+00:00",
        },
    ]
    replay = list_competency_history(_FakeDb(snapshots), "u1")  # type: ignore[arg-type]
    assert len(replay) == 3
    assert replay[0]["compatibility_delta"] is None
    assert replay[1]["compatibility_delta"] == 26.5
    assert replay[1]["verified_count_delta"] == 2
    assert replay[1]["role_changed_from_previous"] is False
    assert replay[2]["role_changed_from_previous"] is True
    assert replay[2]["compatibility_delta"] is None


def test_pdf_report_includes_career_proof_portfolio() -> None:
    from app.algorithms.twin_engine import compute_live_twin
    from app.services.report_pdf import build_twin_pdf_report

    twin = compute_live_twin(
        user_id="u-pdf",
        target_role_slug="python-developer",
        career_interests=["python-developer"],
        self_reported_skills=["Python"],
        evidence_docs=[
            {
                "skill_name": "Python",
                "evidence_source": "Assessment-supported",
                "artifact_title": "Technical Diagnostic #1",
                "is_verified_source": True,
                "proficiency_score": 78,
            }
        ],
    )
    growthpulse = {
        "overall_readiness_index": twin.readiness_index,
        "evidence_coverage_pct": 12.5,
        "weights_assumption_note": "Deterministic baseline rubric.",
        "twin_snapshot": twin.model_dump(),
    }
    pdf_bytes = build_twin_pdf_report(
        full_name="Test Candidate",
        email="candidate@example.com",
        growthpulse=growthpulse,
        attempts=[],
        evidence_docs=[
            {
                "skill_name": "Python",
                "evidence_source": "Assessment-supported",
                "artifact_title": "Technical Diagnostic #1",
                "is_verified_source": True,
            }
        ],
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1500
