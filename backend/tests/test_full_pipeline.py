import io

import docx
from fastapi.testclient import TestClient

from app.main import create_app
from app.security.dependencies import get_db
from tests.test_auth_and_profile import InMemoryCollection, InMemoryDB


class FullPipelineDB(InMemoryDB):
    """Extended in-memory Mongo-compatible store covering Phases 2-7 collections."""

    def __init__(self) -> None:
        super().__init__()
        self.resume_analyses = InMemoryCollection()
        self.job_match_results = InMemoryCollection()
        self.rolesync_comparisons = InMemoryCollection()
        self.learning_roadmaps = InMemoryCollection()
        self.readiness_snapshots = InMemoryCollection()
        self.competency_snapshots = InMemoryCollection()
        self.ai_conversations = InMemoryCollection()
        self.codearena_progress = InMemoryCollection()
        self.codearena_custom_problems = InMemoryCollection()

    def _extend_collection(self, col: InMemoryCollection) -> InMemoryCollection:
        if not hasattr(col, "_pipeline_extended"):
            orig_matches = col._matches

            def _matches_ext(doc, query):
                for key, value in query.items():
                    if isinstance(value, dict) and "$ne" in value:
                        if doc.get(key) == value["$ne"]:
                            return False
                    elif not orig_matches(doc, {key: value}):
                        return False
                return True

            col._matches = _matches_ext

            def find(query=None, projection=None):
                query = query or {}
                results = [
                    {k: v for k, v in d.items() if not (projection and projection.get("_id") == 0 and k == "_id")}
                    for d in col._docs
                    if col._matches(d, query)
                ]

                class _Cursor(list):
                    def sort(self, field, direction=1):
                        rev = direction == -1
                        return _Cursor(sorted(self, key=lambda x: x.get(field, ""), reverse=rev))

                    def limit(self, n):
                        return _Cursor(self[:n])

                return _Cursor(results)

            def update_one_ext(query, update, upsert=False):
                modified = 0
                upserted_id = None

                def _apply_ops(target_doc):
                    for k, v in update.get("$set", {}).items():
                        target_doc[k] = v
                    for k, v in update.get("$push", {}).items():
                        lst = target_doc.setdefault(k, [])
                        if isinstance(v, dict) and "$each" in v:
                            lst.extend(v["$each"])
                            sl = v.get("$slice")
                            if isinstance(sl, int) and sl < 0:
                                target_doc[k] = lst[sl:]
                        else:
                            lst.append(v)
                    for k, v in update.get("$inc", {}).items():
                        target_doc[k] = (target_doc.get(k) or 0) + v
                    for k, v in update.get("$max", {}).items():
                        cur = target_doc.get(k)
                        if cur is None or v > cur:
                            target_doc[k] = v

                for doc in col._docs:
                    if col._matches(doc, query):
                        _apply_ops(doc)
                        modified = 1
                        break
                if modified == 0 and upsert:
                    new_doc = dict(query)
                    new_doc.update(update.get("$setOnInsert", {}))
                    _apply_ops(new_doc)
                    col._docs.append(new_doc)
                    upserted_id = new_doc.get("id", "upserted")

                class _Res:
                    modified_count = modified

                res = _Res()
                res.upserted_id = upserted_id
                return res

            def delete_one(query):
                for idx, d in enumerate(col._docs):
                    if col._matches(d, query):
                        col._docs.pop(idx)
                        return type("DelRes", (), {"deleted_count": 1})()
                return type("DelRes", (), {"deleted_count": 0})()

            def delete_many(query):
                before = len(col._docs)
                col._docs = [d for d in col._docs if not col._matches(d, query)]
                return type("DelRes", (), {"deleted_count": before - len(col._docs)})()

            col.find = find
            col.update_one = update_one_ext
            col.delete_one = delete_one
            col.delete_many = delete_many
            col._pipeline_extended = True
        return col

    def _setup(self):
        for name in [
            "users",
            "refresh_sessions",
            "student_profiles",
            "skill_evidence",
            "resumes",
            "resume_analyses",
            "job_match_results",
            "rolesync_comparisons",
            "learning_roadmaps",
            "assessment_attempts",
            "interview_sessions",
            "readiness_snapshots",
            "competency_snapshots",
            "ai_conversations",
            "codearena_progress",
            "codearena_custom_problems",
        ]:
            self._extend_collection(getattr(self, name))

        # Enforce compound unique constraint (user_id, comparison_key) on rolesync_comparisons
        orig_rs_insert = self.rolesync_comparisons.insert_one

        def unique_rs_insert(doc):
            for existing in self.rolesync_comparisons._docs:
                if (
                    existing.get("user_id") == doc.get("user_id")
                    and existing.get("comparison_key") == doc.get("comparison_key")
                ) or (existing.get("user_id") == doc.get("user_id") and existing.get("id") == doc.get("id")):
                    from pymongo.errors import DuplicateKeyError

                    raise DuplicateKeyError("Duplicate user comparison_key or id")
            return orig_rs_insert(doc)

        self.rolesync_comparisons.insert_one = unique_rs_insert

        # Patch update_one to support upsert for learning_roadmaps
        orig_update = self.learning_roadmaps.update_one

        def upsert_update(query, update, upsert=False):
            res = orig_update(query, update)
            if res.modified_count == 0 and upsert:
                doc = dict(query)
                doc.update(update.get("$set", {}))
                self.learning_roadmaps.insert_one(doc)
            return res

        self.learning_roadmaps.update_one = upsert_update


def _make_sample_docx() -> bytes:
    document = docx.Document()
    document.add_heading("Education", level=1)
    document.add_paragraph("B.Tech in Computer Science and Engineering")
    document.add_heading("Skills", level=1)
    document.add_paragraph("Python, FastAPI, SQL, MongoDB, Git, Pytest")
    document.add_heading("Projects", level=1)
    document.add_paragraph(
        "Engineered a REST API service with FastAPI and automated 85% test coverage, reducing latency by 30%."
    )
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def test_end_to_end_twin_feedback_loop(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
    from app.core.config import get_settings

    get_settings.cache_clear()
    db = FullPipelineDB()
    db._setup()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    client = TestClient(app)

    # Register & onboard
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e@kharizent.edu",
            "password": "StrongPassword123",
            "full_name": "Kiran Patel",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    client.put(
        "/api/v1/profile/onboarding",
        headers=headers,
        json={
            "institution": "Engineering College",
            "degree": "B.Tech",
            "branch_or_major": "CSE",
            "graduation_year": 2027,
            "target_role_slug": "backend-engineer",
            "career_interests": ["Backend Systems"],
            "self_reported_skills": ["Python"],
            "weekly_learning_hours": 10,
            "learning_preference": "hands_on",
            "ai_processing_consent": False,
        },
    )

    # 1. ResumeLens DOCX upload -> adds Resume-mentioned claims (NOT verified!)
    docx_bytes = _make_sample_docx()
    res_upload = client.post(
        "/api/v1/resumelens/upload",
        headers=headers,
        files={
            "file": (
                "kiran_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert res_upload.status_code == 200
    assert res_upload.json()["synced_resume_claims_count"] >= 3

    twin_before = client.get("/api/v1/twin/me", headers=headers).json()
    assert twin_before["has_verified_evidence"] is False
    assert twin_before["readiness_index"] is None

    # 2. RoleSync JD analysis
    jd_resp = client.post(
        "/api/v1/rolesync/analyze",
        headers=headers,
        json={
            "job_title": "Junior Backend Engineer",
            "job_description": "Looking for Python, FastAPI, SQL, MongoDB, REST APIs, and automated testing experience.",
        },
    )
    assert jd_resp.status_code == 200
    assert len(jd_resp.json()["extracted_jd_skills"]) >= 4

    # 3. Technical Assessment submission -> automatically verifies skills in ProofVault!
    bank = client.get("/api/v1/assessments/bank?track=technical").json()
    answers = {q["id"]: 1 for q in bank["questions"][:5]}
    sub = client.post(
        "/api/v1/assessments/submit",
        headers=headers,
        json={"track": "technical", "answers": answers, "duration_seconds": 95},
    )
    assert sub.status_code == 200
    assert len(sub.json()["proofvault_updated"]) >= 1

    # 4. Twin now has verified evidence & PathForge generates roadmap
    twin_after = client.get("/api/v1/twin/me", headers=headers).json()
    assert twin_after["has_verified_evidence"] is True
    assert twin_after["readiness_index"] is not None

    roadmap = client.get("/api/v1/pathforge/roadmap", headers=headers).json()
    assert len(roadmap["milestones"]) > 0

    # 5. InterviewLab start & deterministic rubric answer evaluation
    iv_start = client.post(
        "/api/v1/interviews/start",
        headers=headers,
        json={"interview_type": "technical", "target_role_slug": "backend-engineer"},
    )
    assert iv_start.status_code == 201
    sid = iv_start.json()["id"]
    iv_ans = client.post(
        f"/api/v1/interviews/{sid}/answer",
        headers=headers,
        json={
            "question_index": 0,
            "answer_text": "First, in my FastAPI project I separated auth token validation using HTTPBearer dependencies and Pydantic schemas, then tested API endpoints with Pytest to verify schema validation.",
        },
    )
    assert iv_ans.status_code == 200
    assert iv_ans.json()["evaluation"]["overall_score"] > 0

    # 6. GrowthPulse, Career Copilot & Report export
    gp = client.get("/api/v1/intelligence/growthpulse", headers=headers).json()
    assert gp["sufficient_for_overall_score"] is True
    assert gp["overall_readiness_index"] is not None

    copilot = client.post(
        "/api/v1/intelligence/copilot",
        headers=headers,
        json={"question": "What should I focus on next?"},
    )
    assert copilot.status_code == 200
    assert copilot.json()["recommended_next_step"]

    report = client.get("/api/v1/intelligence/report", headers=headers)
    assert report.status_code == 200
    assert "KHARIZENT AI" in report.text

    pdf_report = client.get("/api/v1/intelligence/report/pdf", headers=headers)
    assert pdf_report.status_code == 200
    assert pdf_report.headers["content-type"] == "application/pdf"
    assert pdf_report.content.startswith(b"%PDF")

    history = client.get("/api/v1/twin/history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) >= 4
