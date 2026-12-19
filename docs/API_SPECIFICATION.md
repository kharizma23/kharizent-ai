# API Specification — KHARIZENT AI (`/api/v1`)

Base URL (local): `http://127.0.0.1:8000/api/v1`  
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

## 1. Health & Platform Metadata
- `GET /health` — Service health, current phase, and MongoDB Atlas ping status (never leaks credentials).
- `GET /platform/overview` — KHARIZENT AI identity, 8-stage Twin feedback loop, and 17 signature modules.
- `GET /twin/demo-preview` — Clearly labeled synthetic Phase 1 demonstration dataset.

## 2. Authentication & Profile (Phase 2)
- `POST /auth/register` — Register student account (Argon2id hash, returns JWT access + refresh pair).
- `POST /auth/login` — Authenticate user credentials.
- `POST /auth/refresh` — Rotate opaque refresh token and revoke previous session.
- `POST /auth/logout` — Revoke refresh token session.
- `GET /auth/me` — Authenticated user metadata.
- `GET /profile/me`, `PUT /profile/onboarding`, `PATCH /profile/me` — Persisted academic & career profile.
- `GET /profile/dashboard-state` — Real counts & authentic empty-state guidance.

## 3. Kharizent Twin Core & FutureLab (Phases 3 & 5)
- `GET /twin/catalog/roles` — Curated engineering career-role dataset.
- `GET /twin/catalog/skills` — Normalized skill taxonomy.
- `GET /twin/me` — Compute live Potential DNA, GapMatrix, Opportunity Radar, NextMoves, and SkillGenome.
- `GET /twin/evidence`, `POST /twin/evidence`, `DELETE /twin/evidence/{id}` — ProofVault evidence ledger.
- `POST /twin/futurelab/simulate` — Non-mutating what-if compatibility projection.

## 4. ResumeLens, RoleSync & PathForge (Phases 4 & 5)
- `POST /resumelens/upload` — Multipart PDF/DOCX extraction + quality diagnostics + optional Gemini writing advice.
- `GET /resumelens/history`, `DELETE /resumelens/{id}` — User-isolated resume history.
- `POST /rolesync/analyze`, `GET /rolesync/history` — Job description compatibility (weighted coverage + TF-IDF).
- `GET /pathforge/roadmap` — Adaptive prerequisite-ordered learning roadmap & portfolio project suggestions.

## 5. Assessments, InterviewLab & Intelligence (Phases 6 & 7)
- `GET /assessments/bank?track=technical|apticore` — Validated assessment questions (answer keys stripped).
- `POST /assessments/submit` — Grade answers, record attempt, and auto-update ProofVault.
- `GET /assessments/history` — User attempt history.
- `GET /codearena/problems` — Python coding practice catalog (server-side arbitrary code execution disabled).
- `POST /interviews/start`, `POST /interviews/{session_id}/answer`, `GET /interviews/history` — Rubric-scored text mock interviews.
- `GET /intelligence/growthpulse` — Weighted Career Readiness Index & historical snapshots.
- `POST /intelligence/copilot` — Context-aware Career Copilot grounded in deterministic Twin state.
- `GET /intelligence/report` — Downloadable Markdown Twin intelligence report.
