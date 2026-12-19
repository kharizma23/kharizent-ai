import fitz
from fastapi.testclient import TestClient

from app.ai.gemini_client import GeminiStructuredResult
from app.core.config import get_settings
from app.main import create_app
from app.security.dependencies import get_db
from tests.test_full_pipeline import FullPipelineDB


def _make_client(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def _onboard_user(client: TestClient, email: str, *, ai_consent: bool = False) -> tuple[str, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword#2026", "full_name": "Copilot QA Student"},
    )
    assert reg.status_code == 201
    uid = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    onb = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "NIT QA",
            "degree": "B.Tech",
            "branch_or_major": "Computer Science",
            "graduation_year": 2027,
            "target_role_slug": "python-developer",
            "career_interests": ["Backend Systems"],
            "self_reported_skills": ["Python", "SQL & Relational Databases", "Data Structures & Algorithms"],
            "weekly_learning_hours": 10,
            "learning_preference": "balanced",
            "ai_processing_consent": ai_consent,
        },
    )
    assert onb.status_code == 200
    return uid, headers


def test_copilot_intent_aware_deterministic_consent_persistence_and_fallback(monkeypatch) -> None:
    client, _ = _make_client(monkeypatch)
    _, headers_a = _onboard_user(client, "copilot_a@kharizent.edu", ai_consent=False)
    _, headers_b = _onboard_user(client, "copilot_b@kharizent.edu", ai_consent=False)

    # Seed realistic evidence: Python 1/2 (50% raw -> 32% calibrated), DSA 0/1 (0% needs practice), plus manual project
    sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers_a,
        json={"track": "technical", "answers": {"tech-1": 2, "tech-2": 0, "tech-7": 0}, "duration_seconds": 90},
    )
    assert sub.status_code == 200

    proj = client.post(
        "/api/v1/twin/evidence",
        headers=headers_a,
        json={
            "skill_name": "FastAPI",
            "evidence_source": "Project-supported",
            "proficiency_score": 55,
            "artifact_title": "Course API Project",
            "description": "Built CRUD endpoints for student projects.",
        },
    )
    assert proj.status_code == 201

    # Ensure Gemini is NEVER called when ai_processing_consent is False
    def _forbid_gemini(*args, **kwargs):
        raise AssertionError("GeminiProvider must never be invoked when ai_processing_consent is False")

    monkeypatch.setattr(
        "app.ai.gemini_client.GeminiProvider.generate_structured_detailed",
        _forbid_gemini,
    )

    questions = [
        ("How is my readiness score calculated?", "score_calculation"),
        ("What is my readiness and evidence coverage?", "readiness"),
        ("What are my top skill gaps?", "skill_gaps"),
        ("Which skills are verified vs claimed?", "verified_skills"),
        ("Which career roles match my profile best?", "role_compatibility"),
        ("What should I learn next in my roadmap?", "learning_roadmap"),
        ("How did I score on assessments?", "assessments"),
        ("How was my interview performance?", "interview_performance"),
        ("Do my projects verify my skills?", "project_evidence"),
    ]

    answers: list[str] = []
    for q_text, expected_intent in questions:
        resp = client.post(
            "/api/v1/intelligence/copilot",
            headers=headers_a,
            json={"question": q_text},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["mode"] == "deterministic_grounded"
        assert body["ai_status"] == "consent_required"
        assert expected_intent in body["detected_intents"]
        assert body["answer"]
        assert len(body["suggested_links"]) >= 1
        answers.append(body["answer"])

    # Every intent must produce a distinct answer (not one identical static template!)
    assert len(set(answers)) == len(questions)
    assert "Scoring Calculation Breakdown" in answers[0]
    assert "Career Readiness Index" in answers[1] and "Compatibility" in answers[1]
    assert "Needs Practice" in answers[3]

    # Verify persistent history & strict user isolation
    hist_a = client.get("/api/v1/intelligence/copilot/history", headers=headers_a)
    assert hist_a.status_code == 200
    assert hist_a.json()["count"] == len(questions)

    hist_b = client.get("/api/v1/intelligence/copilot/history", headers=headers_b)
    assert hist_b.status_code == 200
    assert hist_b.json()["count"] == 0

    # Enable AI consent & simulate Gemini outage -> falls back to question-specific deterministic answer
    assert (
        client.patch("/api/v1/profile/me", headers=headers_a, json={"ai_processing_consent": True}).status_code
        == 200
    )
    monkeypatch.setattr(
        "app.ai.gemini_client.GeminiProvider.generate_structured_detailed",
        lambda *args, **kwargs: GeminiStructuredResult(
            parsed=None,
            status="unavailable",
            user_message="Your analysis is complete. AI-powered suggestions are temporarily unavailable.",
        ),
    )
    gap_fb = client.post(
        "/api/v1/intelligence/copilot",
        headers=headers_a,
        json={"question": "What are my missing skill gaps?"},
    ).json()
    proj_fb = client.post(
        "/api/v1/intelligence/copilot",
        headers=headers_a,
        json={"question": "Do my ProofVault projects verify my skills?"},
    ).json()
    assert gap_fb["ai_status"] == "unavailable"
    assert gap_fb["answer"] != proj_fb["answer"]
    assert "Priority Skill Gaps" in gap_fb["answer"]
    assert "Unverified Claims" in proj_fb["answer"]

    # New Chat clears only authenticated user's history
    clr = client.delete("/api/v1/intelligence/copilot/history", headers=headers_a)
    assert clr.status_code == 200
    assert clr.json()["deleted_count"] == len(questions) + 2
    assert client.get("/api/v1/intelligence/copilot/history", headers=headers_a).json()["count"] == 0


def test_non_responsive_interview_zero_assessment_labels_and_vector_pdf_reports(monkeypatch) -> None:
    client, _ = _make_client(monkeypatch)
    _, headers = _onboard_user(client, "reports_qa@kharizent.edu", ai_consent=True)

    # Mock Gemini as strict fail if called for non-responsive answers
    monkeypatch.setattr(
        "app.ai.gemini_client.GeminiProvider.generate_structured_detailed",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("Should skip Gemini on non-substantive input")),
    )

    # 1. Start InterviewLab and submit non-responsive & gibberish answers
    sess = client.post(
        "/api/v1/interviews/start",
        headers=headers,
        json={"interview_type": "technical", "target_role_slug": "python-developer"},
    ).json()
    bad_1 = client.post(
        f"/api/v1/interviews/{sess['id']}/answer",
        headers=headers,
        json={"question_index": 0, "answer_text": "I don't know, please skip this question."},
    )
    assert bad_1.status_code == 200
    eval_1 = bad_1.json()["evaluation"]
    assert eval_1["overall_score"] == 0.0
    assert eval_1["evaluation_mode"] == "non_responsive_guard"
    assert eval_1["is_substantive"] is False
    assert eval_1["contributes_verified_evidence"] is False

    bad_2 = client.post(
        f"/api/v1/interviews/{sess['id']}/answer",
        headers=headers,
        json={"question_index": 1, "answer_text": "asdfghjkl zxcvbnm qwertyuiop aaaaaaaaa"},
    )
    assert bad_2.status_code == 200
    assert bad_2.json()["evaluation"]["overall_score"] == 0.0

    # Non-responsive interview must NOT create any verified ProofVault skills!
    dash_after_bad_iv = client.get("/api/v1/profile/dashboard-state", headers=headers).json()
    assert dash_after_bad_iv["verified_skills_count"] == 0

    # 2. Submit assessment with Python (1/2 = 50% raw -> 32% calibrated) + DSA (0/1 = 0% zero score)
    sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers,
        json={"track": "technical", "answers": {"tech-1": 2, "tech-2": 0, "tech-7": 0}, "duration_seconds": 75},
    )
    assert sub.status_code == 200

    # Check GrowthPulse: DSA 0% is assessed, so technical_competency averages Python (32%) + DSA (0%) = 16.0%
    gp = client.get("/api/v1/intelligence/growthpulse", headers=headers).json()
    comps_gp = {c["key"]: c["score"] for c in gp["components"]}
    assert comps_gp["technical_competency"] == 16.0
    assert comps_gp["problem_solving_coding"] == 0.0
    assert comps_gp["aptitude"] is None  # missing pillar != 0%
    assert gp["skill_verification_coverage_pct"] > 0.0

    # Check ProofVault labeling: DSA 0% must NOT say "Verified System Evidence"
    ev_list = client.get("/api/v1/twin/evidence", headers=headers).json()
    dsa_ev = next(e for e in ev_list if e["skill_id"] == "dsa")
    assert dsa_ev["verification_status"] == "Assessed — Needs Practice (0% Demonstrated)"
    assert "0% Demonstrated" in dsa_ev["score_label"]

    # 3. Verify Markdown report consistency
    md_resp = client.get("/api/v1/intelligence/report", headers=headers)
    assert md_resp.status_code == 200
    md_text = md_resp.text
    assert "## 1. Executive Summary & Readiness Breakdown" in md_text
    assert "GrowthPulse Pillar Coverage:" in md_text
    assert "Target-Role Skill Verification Coverage:" in md_text
    assert "## 5. PathForge & NextMove Prioritized Learning Roadmap" in md_text
    assert "## 7. Twin Evolution Replay" in md_text
    assert "Authenticated 0% Assessment Records — Needs Practice (1):" in md_text

    # 4. Verify formatted PDF bytes with PyMuPDF parser
    pdf_resp = client.get("/api/v1/intelligence/report/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    pdf_doc = fitz.open("pdf", pdf_resp.content)
    assert len(pdf_doc) >= 2
    full_pdf_text = "\n".join(page.get_text() for page in pdf_doc)
    for expected_heading in [
        "1. Executive Summary",
        "2. Potential DNA",
        "3. GrowthPulse",
        "4. Opportunity Radar",
        "5. GapMatrix",
        "6. PathForge & NextMove",
        "7. Assessment Performance Summary",
        "8. InterviewLab Performance Summary",
        "9. Twin Evolution Replay",
        "10. Career Proof Portfolio",
    ]:
        assert expected_heading in full_pdf_text
    assert f"Page 1 of {len(pdf_doc)}" in full_pdf_text
    assert f"Page {len(pdf_doc)} of {len(pdf_doc)}" in full_pdf_text
    assert "Authenticated 0% Attempt" in full_pdf_text
    # Ensure inline vector SVG charts rendered drawings into the PDF
    total_drawings = sum(len(page.get_drawings()) for page in pdf_doc)
    assert total_drawings > 15
    pdf_doc.close()
