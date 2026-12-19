import io

import docx
import fitz
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.repositories.evidence_repository import EvidenceRepository
from app.security.dependencies import get_db
from app.services.resume_extractor import (
    extract_resume_pages,
    extract_skills_with_traceability,
)
from tests.test_full_pipeline import FullPipelineDB


def _build_pdf(text_pages: list[str]) -> bytes:
    doc = fitz.open()
    for p_text in text_pages:
        page = doc.new_page()
        page.insert_text((50, 50), p_text)
    return doc.tobytes()


def _build_docx(paragraphs: list[str]) -> bytes:
    document = docx.Document()
    for para in paragraphs:
        document.add_paragraph(para)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def _build_client(monkeypatch) -> tuple[TestClient, FullPipelineDB]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    get_settings.cache_clear()
    fake_db = FullPipelineDB()
    fake_db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    return TestClient(app), fake_db


def test_real_resume_profile_accuracy_no_false_positives_and_traceability() -> None:
    sample_resume = """
John Doe
https://github.com/johndoe | http://portfolio.example.com | john@example.com
Education
B.Tech in Electronics and Communication Engineering (Grade C cleared in elective)
Projects
Built a social network tracker using Fast API and MongoDB Atlas, handling the rest of the UI workflow with strong team communication and application security awareness.
Skills
Java, Python, C, C#, MATLAB, Object-Oriented Programming, HTML, CSS, JavaScript, React, Next.js, Tailwind CSS, Flask, Fast API, Node.js, SQLite, MongoDB, SQL, GitHub, VS Code, OpenAI GPT, Prompt Engineering, Figma, Canva
"""
    res = extract_skills_with_traceability(sample_resume)
    extracted_names = {s["skill_name"] for s in res["extracted_skills"]}
    mapped_ids = {c["skill_id"] for c in res["mapped_competencies"]}
    unmapped_names = {s["skill_name"] for s in res["unmapped_skills"]}

    # All 24 explicit skills from the resume are preserved cleanly
    expected_explicit = {
        "Java",
        "Python",
        "C",
        "C#",
        "MATLAB",
        "Object-Oriented Programming",
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Next.js",
        "Tailwind CSS",
        "Flask",
        "FastAPI",
        "Node.js",
        "SQLite",
        "MongoDB",
        "SQL",
        "GitHub",
        "VS Code",
        "OpenAI GPT",
        "Prompt Engineering",
        "Figma",
        "Canva",
    }
    assert expected_explicit.issubset(extracted_names)

    # Unmapped legitimate skills remain visible but stay outside mapped_competencies
    for ext_only in {"Java", "C#", "MATLAB", "HTML", "CSS", "Next.js", "Flask", "Node.js", "GitHub", "VS Code", "OpenAI GPT", "Figma", "Canva"}:
        assert ext_only in unmapped_names

    # Unsupported normalized competencies MUST NOT appear
    assert "cloud" not in mapped_ids, "MongoDB Atlas / generic prose must not trigger Cloud Fundamentals"
    assert "networks" not in mapped_ids, "URLs / social network / generic security must not trigger Computer Networks & Security"
    assert "communication" not in mapped_ids, "ECE degree / generic communication must not trigger Technical Communication"
    assert "rest-apis" not in mapped_ids, "Fast API / word 'rest' must not trigger REST API Design"
    assert "git" not in mapped_ids, "GitHub URL or GitHub tool must not falsely claim Git & Version Control"

    # Traceability check for exact vs alias match
    by_name = {s["skill_name"]: s for s in res["extracted_skills"]}
    assert by_name["FastAPI"]["matched_text"] == "Fast API"
    assert by_name["FastAPI"]["match_type"] == "alias"
    assert by_name["FastAPI"]["source_section"] in {"Projects", "Skills"}
    assert by_name["Python"]["match_type"] == "exact"
    assert by_name["C#"]["normalized_skill_id"] is None
    assert by_name["C"]["normalized_skill_id"] == "c-cpp"
    assert by_name["C"]["source_section"] == "Skills"


def test_negative_boundary_distinction_cases() -> None:
    # 1. C# without C or C++ must NEVER map to C / C++
    r_csharp = extract_skills_with_traceability("Skills\nC#, .NET, ASP.NET")
    assert {s["skill_name"] for s in r_csharp["extracted_skills"]} == {"C#", ".NET"}
    assert r_csharp["mapped_competencies"] == []

    # 2. Java vs JavaScript
    r_java = extract_skills_with_traceability("Skills\nJava")
    assert {s["skill_name"] for s in r_java["extracted_skills"]} == {"Java"}
    assert "javascript" not in {c["skill_id"] for c in r_java["mapped_competencies"]}

    r_js = extract_skills_with_traceability("Skills\nJavaScript")
    assert {s["skill_name"] for s in r_js["extracted_skills"]} == {"JavaScript"}

    # 3. NoSQL without SQL must NOT trigger bare SQL exact match
    r_nosql = extract_skills_with_traceability("Skills\nNoSQL")
    nosql_item = r_nosql["extracted_skills"][0]
    assert nosql_item["skill_name"] == "NoSQL"
    assert nosql_item["normalized_skill_id"] == "mongodb"
    assert "sql" not in {c["skill_id"] for c in r_nosql["mapped_competencies"]}

    # 4. React Native without standalone React must NOT claim React.js
    r_rn = extract_skills_with_traceability("Skills\nReact Native")
    assert {s["skill_name"] for s in r_rn["extracted_skills"]} == {"React Native"}
    assert r_rn["mapped_competencies"] == []

    # 5. GitHub URL + cloud/network prose must match zero false competencies
    r_urls = extract_skills_with_traceability(
        "Header\nhttps://github.com/alice | http://demo.io\nSummary\nBuilt cloud workflows and social network tools."
    )
    assert r_urls["extracted_skills"] == []
    assert r_urls["mapped_competencies"] == []


def test_pdf_and_docx_consistency_and_page_traceability() -> None:
    lines = [
        "Skills",
        "Python, Fast API, React Native, SQLite, MongoDB",
        "Projects",
        "Engineered backend tool in Node.js with 95% test reliability.",
    ]
    pdf_bytes = _build_pdf(["\n".join(lines[:2]), "\n".join(lines[2:])])
    docx_bytes = _build_docx(lines)

    pdf_pages = extract_resume_pages("cv.pdf", pdf_bytes)
    docx_pages = extract_resume_pages("cv.docx", docx_bytes)
    assert len(pdf_pages) == 2

    pdf_ext = extract_skills_with_traceability("", pages=pdf_pages)
    docx_ext = extract_skills_with_traceability("", pages=docx_pages)

    assert {s["skill_name"] for s in pdf_ext["extracted_skills"]} == {
        s["skill_name"] for s in docx_ext["extracted_skills"]
    }
    pdf_node = next(s for s in pdf_ext["extracted_skills"] if s["skill_name"] == "Node.js")
    assert pdf_node["page_number"] == 2
    assert pdf_node["source_section"] == "Projects"


def test_user_review_sync_and_retract_preserves_verified_evidence(monkeypatch) -> None:
    client, fake_db = _build_client(monkeypatch)
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "trace_qa@kharizent.edu", "password": "StrongPassword#2026", "full_name": "Trace Student"},
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    onb = client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "country": "India",
            "institution": "NITQA",
            "degree": "B.Tech",
            "branch_or_major": "Computer Science",
            "graduation_year": 2027,
            "target_role_slug": "backend-engineer",
            "career_interests": [],
            "self_reported_skills": ["Python"],
            "weekly_learning_hours": 10,
            "learning_preference": "balanced",
            "ai_processing_consent": False,
        },
    )
    assert onb.status_code == 200

    # Seed one legacy unsupported Resume-mentioned claim AND one verified Assessment claim
    ev_repo = EvidenceRepository(fake_db)
    ev_repo.add_evidence(
        user_id=user_id,
        skill_name="Cloud Fundamentals",
        proficiency_score=60,
        evidence_source="Resume-mentioned",
        artifact_title="Old contaminated upload",
    )
    ev_repo.add_evidence(
        user_id=user_id,
        skill_name="Python",
        proficiency_score=85,
        evidence_source="Assessment-supported",
        artifact_title="Technical Quiz",
        verified_by_system=True,
    )

    # 1. Upload resume WITHOUT auto-syncing (review stage)
    pdf_bytes = _build_pdf(["Skills\nPython, SQLite, Fast API, C#, Java, GitHub"])
    upload = client.post(
        "/api/v1/resumelens/upload",
        headers=headers,
        files={"file": ("review_cv.pdf", pdf_bytes, "application/pdf")},
        data={"use_ai_suggestions": "false", "sync_claims_to_proofvault": "false"},
    )
    assert upload.status_code == 200
    body = upload.json()
    assert body["synced_resume_claims_count"] == 0
    assert body["analysis"]["synced_to_proofvault"] is False
    assert "quality_breakdown" in body["analysis"]

    resume_id = body["resume_id"]

    # 2. Confirm only SQL & FastAPI (excluding unmapped C#/Java/bogus ID)
    confirm = client.post(
        f"/api/v1/resumelens/{resume_id}/sync-proofvault",
        headers=headers,
        json={"selected_skill_ids": ["sql", "fastapi", "java", "nonexistent-bogus"]},
    )
    assert confirm.status_code == 200
    confirm_json = confirm.json()
    assert confirm_json["synced_resume_claims_count"] == 2
    assert confirm_json["synced_skill_ids"] == ["fastapi", "sql"]

    # Repeat confirm prevents duplicates
    confirm_again = client.post(
        f"/api/v1/resumelens/{resume_id}/sync-proofvault",
        headers=headers,
        json={"selected_skill_ids": ["sql", "fastapi"]},
    )
    assert confirm_again.status_code == 200
    assert confirm_again.json()["synced_resume_claims_count"] == 0

    # 3. Retract unsupported resume claims against this resume -> deletes Cloud Fundamentals only
    retract = client.post(
        "/api/v1/resumelens/retract-claims",
        headers=headers,
        json={"resume_id": resume_id},
    )
    assert retract.status_code == 200
    ret_json = retract.json()
    assert ret_json["retracted_count"] == 1
    assert ret_json["retracted_skill_ids"] == ["cloud"]
    assert ret_json["preserved_verified_count"] == 1

    # Twin still preserves Python Assessment-supported verified competency and has zero Cloud Fundamentals
    twin = client.get("/api/v1/twin/me", headers=headers).json()
    comp_by_id = {c["skill_id"]: c for c in twin["competencies"]}
    assert "cloud" not in comp_by_id
    assert comp_by_id["python"]["verified_level"] == 85
