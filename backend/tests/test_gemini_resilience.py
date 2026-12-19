import io
from types import SimpleNamespace

import docx
import fitz
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
import httpx

from app.ai.gemini_client import (
    AI_TEMPORARY_UNAVAILABLE_MESSAGE,
    GeminiProvider,
)
from app.core.config import Settings, get_settings
from app.main import create_app
from app.security.dependencies import get_db
from app.services.resume_service import GeminiResumeAdvice
from tests.test_full_pipeline import FullPipelineDB


def _make_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 50),
        "Education\nB.Tech Computer Science\n"
        "Skills\nPython, FastAPI, SQL, MongoDB, Git\n"
        "Projects\nEngineered a REST API service with 90% pytest coverage.",
    )
    return doc.tobytes()


def _make_docx_bytes() -> bytes:
    document = docx.Document()
    document.add_heading("Skills", level=1)
    document.add_paragraph("Python, SQL, Docker, Git")
    document.add_heading("Projects", level=1)
    document.add_paragraph("Built and validated backend microservices reducing latency by 25%.")
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def _build_client(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-test-key-never-called-live")
    monkeypatch.setenv("GEMINI_MAX_RETRIES", "2")
    monkeypatch.setenv("GEMINI_RETRY_BASE_DELAY_SECONDS", "0.0")
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def _register_and_onboard(client: TestClient, email: str, ai_consent: bool) -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "QA Resilience User"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    onb = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "QA Engineering College",
            "degree": "B.Tech",
            "branch_or_major": "Computer Science & Engineering",
            "graduation_year": 2027,
            "target_role_slug": "backend-engineer",
            "career_interests": [],
            "self_reported_skills": ["Python"],
            "weekly_learning_hours": 10,
            "learning_preference": "balanced",
            "ai_processing_consent": ai_consent,
        },
    )
    assert onb.status_code == 200
    return headers


def test_gemini_provider_retries_503_then_recovers(monkeypatch) -> None:
    calls = {"count": 0}

    class FakeModels:
        def generate_content(self, **_kwargs):
            calls["count"] += 1
            if calls["count"] < 3:
                resp = httpx.Response(
                    503,
                    json={"error": {"code": 503, "message": "Model overloaded", "status": "UNAVAILABLE"}},
                )
                raise genai_errors.ServerError(503, resp)
            advice = GeminiResumeAdvice(
                summary_feedback="Strong API portfolio.",
                bullet_improvements=["Quantify test coverage further."],
                role_positioning_tip="Highlight FastAPI async experience.",
            )
            return SimpleNamespace(text=advice.model_dump_json())

    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(models=FakeModels()),
    )

    provider = GeminiProvider(
        Settings(
            gemini_api_key="dummy-key",
            gemini_max_retries=2,
            gemini_retry_base_delay_seconds=0.0,
        )
    )
    res = provider.generate_structured_detailed(
        prompt="Analyze",
        response_schema=GeminiResumeAdvice,
        system_instruction="Be concise",
    )
    assert calls["count"] == 3
    assert res.status == "generated"
    assert res.attempts == 3
    assert res.parsed is not None
    assert res.parsed.summary_feedback == "Strong API portfolio."


def test_gemini_provider_handles_503_timeout_429_and_auth_error(monkeypatch) -> None:
    settings = Settings(
        gemini_api_key="dummy-key",
        gemini_max_retries=2,
        gemini_retry_base_delay_seconds=0.0,
    )
    provider = GeminiProvider(settings)

    # 1. Persistent 503 UNAVAILABLE
    def raise_503(**_kwargs):
        resp = httpx.Response(503, json={"error": {"code": 503, "status": "UNAVAILABLE"}})
        raise genai_errors.ServerError(503, resp)

    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(models=SimpleNamespace(generate_content=raise_503)),
    )
    res_503 = provider.generate_structured_detailed("p", GeminiResumeAdvice, "sys")
    assert res_503.parsed is None
    assert res_503.status == "unavailable"
    assert res_503.attempts == 3
    assert res_503.user_message == AI_TEMPORARY_UNAVAILABLE_MESSAGE

    # 2. Timeout
    def raise_timeout(**_kwargs):
        raise TimeoutError("Read timed out")

    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(models=SimpleNamespace(generate_content=raise_timeout)),
    )
    res_timeout = provider.generate_structured_detailed("p", GeminiResumeAdvice, "sys")
    assert res_timeout.parsed is None
    assert res_timeout.status == "timeout"
    assert res_timeout.attempts == 3

    # 3. 429 Rate Limit
    def raise_429(**_kwargs):
        resp = httpx.Response(429, json={"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}})
        raise genai_errors.ClientError(429, resp)

    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(models=SimpleNamespace(generate_content=raise_429)),
    )
    res_429 = provider.generate_structured_detailed("p", GeminiResumeAdvice, "sys")
    assert res_429.parsed is None
    assert res_429.status == "rate_limited"
    assert res_429.attempts == 3

    # 4. Non-retryable 403 fails fast in 1 attempt
    auth_calls = {"n": 0}

    def raise_403(**_kwargs):
        auth_calls["n"] += 1
        resp = httpx.Response(403, json={"error": {"code": 403, "status": "PERMISSION_DENIED"}})
        raise genai_errors.ClientError(403, resp)

    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(models=SimpleNamespace(generate_content=raise_403)),
    )
    res_403 = provider.generate_structured_detailed("p", GeminiResumeAdvice, "sys")
    assert auth_calls["n"] == 1
    assert res_403.attempts == 1
    assert res_403.parsed is None


def test_resumelens_pdf_and_docx_persist_without_gemini_and_retry_without_duplicates(
    monkeypatch,
) -> None:
    client, fake_db = _build_client(monkeypatch)
    headers = _register_and_onboard(client, "resume_resilience@kharizent.edu", ai_consent=True)

    # A. Gemini unavailable (503) during PDF upload -> core analysis + ProofVault still succeed
    def raise_503(**_kwargs):
        resp = httpx.Response(503, json={"error": {"code": 503, "status": "UNAVAILABLE"}})
        raise genai_errors.ServerError(503, resp)

    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(models=SimpleNamespace(generate_content=raise_503)),
    )

    pdf_upload = client.post(
        "/api/v1/resumelens/upload",
        headers=headers,
        files={"file": ("candidate_cv.pdf", _make_pdf_bytes(), "application/pdf")},
        data={"use_ai_suggestions": "true", "sync_claims_to_proofvault": "true"},
    )
    assert pdf_upload.status_code == 200
    pdf_body = pdf_upload.json()
    resume_id = pdf_body["resume_id"]
    assert pdf_body["synced_resume_claims_count"] >= 2
    assert pdf_body["analysis"]["ai_status"] == "unavailable"
    assert pdf_body["analysis"]["ai_message"] == AI_TEMPORARY_UNAVAILABLE_MESSAGE
    assert pdf_body["analysis"]["ai_advice"] is None
    assert len(fake_db.resumes._docs) == 1
    assert len(fake_db.resume_analyses._docs) == 1
    evidence_count_after_upload = len(fake_db.skill_evidence._docs)
    snapshots_count_after_upload = len(fake_db.competency_snapshots._docs)

    # B. Retry ONLY AI suggestions after Gemini recovers -> zero duplicate DB records!
    advice_json = GeminiResumeAdvice(
        summary_feedback="Clear FastAPI and SQL foundation.",
        bullet_improvements=["Include request throughput benchmark."],
        role_positioning_tip="Emphasize database indexing skills.",
    ).model_dump_json()
    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(
            models=SimpleNamespace(generate_content=lambda **_kw: SimpleNamespace(text=advice_json))
        ),
    )

    retry_res = client.post(f"/api/v1/resumelens/{resume_id}/ai-suggestions", headers=headers)
    assert retry_res.status_code == 200
    retry_body = retry_res.json()
    assert retry_body["ai_status"] == "generated"
    assert retry_body["ai_advice"]["summary_feedback"] == "Clear FastAPI and SQL foundation."
    assert len(fake_db.resumes._docs) == 1
    assert len(fake_db.resume_analyses._docs) == 1
    assert len(fake_db.skill_evidence._docs) == evidence_count_after_upload
    assert len(fake_db.competency_snapshots._docs) == snapshots_count_after_upload

    # History reflects updated AI advice cleanly
    hist = client.get("/api/v1/resumelens/history", headers=headers)
    assert hist.status_code == 200
    assert hist.json()[0]["analysis"]["ai_status"] == "generated"

    # C. DOCX upload with AI disabled succeeds deterministically
    docx_upload = client.post(
        "/api/v1/resumelens/upload",
        headers=headers,
        files={
            "file": (
                "candidate_cv.docx",
                _make_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"use_ai_suggestions": "false", "sync_claims_to_proofvault": "true"},
    )
    assert docx_upload.status_code == 200
    assert docx_upload.json()["analysis"]["ai_status"] == "not_requested"
    assert docx_upload.json()["analysis"]["internal_quality_estimate"] > 0


def test_copilot_interviewlab_and_core_modules_work_during_gemini_503(monkeypatch) -> None:
    client, _ = _build_client(monkeypatch)
    headers = _register_and_onboard(client, "copilot_resilience@kharizent.edu", ai_consent=True)

    def raise_503(**_kwargs):
        resp = httpx.Response(503, json={"error": {"code": 503, "status": "UNAVAILABLE"}})
        raise genai_errors.ServerError(503, resp)

    monkeypatch.setattr(
        GeminiProvider,
        "_get_client",
        lambda self: SimpleNamespace(models=SimpleNamespace(generate_content=raise_503)),
    )

    # Career Copilot falls back cleanly
    copilot = client.post(
        "/api/v1/intelligence/copilot",
        headers=headers,
        json={"question": "What should I learn next?"},
    )
    assert copilot.status_code == 200
    copilot_json = copilot.json()
    assert copilot_json["mode"] == "deterministic_grounded"
    assert copilot_json["ai_status"] == "unavailable"
    assert copilot_json["ai_message"] == AI_TEMPORARY_UNAVAILABLE_MESSAGE
    assert "NextMove & PathForge Roadmap" in copilot_json["answer"]
    assert "Backend Software Engineer" in copilot_json["answer"]

    # InterviewLab falls back to rule-based rubric cleanly
    session = client.post(
        "/api/v1/interviews/start",
        headers=headers,
        json={"interview_type": "technical", "target_role_slug": "backend-engineer"},
    )
    assert session.status_code == 201
    sid = session.json()["id"]

    ans = client.post(
        f"/api/v1/interviews/{sid}/answer",
        headers=headers,
        json={
            "question_index": 0,
            "answer_text": "First I indexed foreign key columns in SQL and reduced query latency by 40% in our API project.",
        },
    )
    assert ans.status_code == 200
    eval_obj = ans.json()["evaluation"]
    assert eval_obj["evaluation_mode"] == "deterministic_rubric"
    assert eval_obj["ai_status"] == "unavailable"
    assert eval_obj["ai_message"] == AI_TEMPORARY_UNAVAILABLE_MESSAGE
    assert eval_obj["overall_score"] > 0

    # RoleSync, Twin, PathForge remain unaffected
    assert client.get("/api/v1/twin/me", headers=headers).status_code == 200
    assert client.get("/api/v1/pathforge/roadmap", headers=headers).status_code == 200
