# System Architecture — KHARIZENT AI

## 1. High-Level Architecture

```text
+-----------------------------------------------------------------------+
|                    React 18 + TypeScript Frontend                     |
|  AppShell (Light/Dark, Ctrl+K Search, Auto JWT Refresh Interceptor)   |
|  Landing | Auth | Onboarding | MyTwin | TwinCore | FutureLab/Genome   |
|  ResumeLens/RoleSync | PathForge | Assessments | Interview/GrowthPulse|
+-----------------------------------+-----------------------------------+
                                    | HTTPS / JSON (/api/v1/*)
                                    v
+-----------------------------------------------------------------------+
|                       Python 3.12 FastAPI Backend                     |
|  Auth (Argon2id + HS256 JWT + Rotating Refresh) | RBAC Dependencies   |
|  Twin Engine | PathForge | ResumeLens (PyMuPDF/DOCX) | RoleSync TF-IDF|
|  AptiCore/Tech/CodeArena | InterviewLab | GrowthPulse + PyMuPDF PDF   |
|  GeminiProvider (gemini-3.5-flash-lite, backend-only, consent-gated)  |
+-----------------------------------+-----------------------------------+
                                    | PyMongo (TLS + certifi)
                                    v
+-----------------------------------------------------------------------+
|                    MongoDB Atlas (kharizent_ai)                       |
|  users, refresh_sessions, student_profiles, skill_evidence, resumes,  |
|  resume_analyses, job_match_results, learning_roadmaps,               |
|  assessment_attempts, interview_sessions, readiness_snapshots,        |
|  competency_snapshots, ai_conversations                               |
+-----------------------------------------------------------------------+
```

## 2. Key Design Boundaries
- FastAPI lifespan initializes MongoDB indexes on a non-blocking daemon thread so server startup never hangs on transient Atlas latency.
- Arbitrary user Python execution is intentionally disabled in `CodeArena` (`execution_enabled: false`).
- All AI keys (`GEMINI_API_KEY`) and database URIs (`MONGODB_URI`) live strictly inside `backend/.env`.
