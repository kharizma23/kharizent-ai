# Changelog — KHARIZENT AI

All notable changes, verified enhancements, and resolved defects in **KHARIZENT AI** (*Your potential. Decoded.*) are recorded here. Dates reflect actual documented release records.

## [0.3.0] — 2026-12-19 (Feature Freeze & Academic Release)

### Added
- **Career Decision Comparator (`FutureLab`):** Non-mutating comparison of up to 3 hypothetical skill-improvement scenarios against the active target role (`POST /api/v1/twin/futurelab/compare`), reusing the deterministic `evaluate_role_compatibility` engine. Includes user-entered learning hours, gain-per-hour efficiency ranking, tie handling (`#1, #1, #3`), explainable reasoning panel, comparative horizontal bar chart, prerequisite detection, and PathForge/Technical Assessment action links.
- **CodeArena Expansion:** Upgraded from 4 read-only items to **102 original, test-verified Python problems** across 17 CS topics (6 per topic; 34 Easy / 34 Medium / 34 Hard) with search, topic/difficulty/status/bookmark filters, sorting, pagination, draft persistence, revision tracking, progressive hints, reference solutions, complexity analysis, and an extensible bulk import script (`backend/scripts/import_codearena_problems.py`). Remains explicitly **practice-only** (no host-side execution).
- **Career Decision Trace & Twin Evolution Replay:** Explainable NextMove priority reasoning on Dashboard and chronological role-safe snapshot history (`Previous -> Current` compatibility and verified-skill deltas) on My Twin and Career Explorer.
- **Career Proof Portfolio:** Categorized ProofVault view distinguishing verified proficiency, authenticated zero-score attempts, limited-coverage assessments, interview-supported evaluations, and unverified resume/project/certification claims, plus a printable portfolio view.
- **Career Intelligence Reports:** 5-page vector-charted PDF (`PyMuPDF`) and Markdown exports covering all 10 report sections with repeated table headers, inline SVG charts, running `Page X of N` footers, and consistent backend metrics.
- **Explicit Database Mode & Launchers:** `DATABASE_MODE=auto|local|atlas` without silent fallback, `start-local.ps1`, `start-atlas.ps1`, `stop-local.ps1`, and isolated local demo seeding (`backend/scripts/seed_local_demo.py`).
- **Gemini Live Diagnostics:** `POST /api/v1/health/ai/verify` separating `Configured (Unverified)` from `Verified Live` connectivity.
- **GitHub Actions CI:** Minimal backend (`ruff` + `pytest`) and frontend (`eslint` + `vitest` + `vite build`) continuous integration workflow (`.github/workflows/ci.yml`).
- **Documentation:** Added `CHANGELOG.md`, `SECURITY.md`, and `CONTRIBUTING.md`; cleaned root README and installation/demo guides to use portable repository-relative paths.

### Fixed
- **BUG-30 (Closed — Manual Retest Passed 7/7):** Fixed zero-hour frontend/backend validation inconsistency in Career Decision Comparator. Allowed `0` hours consistently (`step="any"`, neutral `0h` helper text, `N/A (0h)` gain/hour, `rank=None` / `Excluded (0h)`), preserved `#1, #1, #3` competition tie ranking for positive-hour scenarios, added explicit all-zero-hours explanation, rejected blank/negative/`>500`/non-numeric/non-finite inputs across UI, Pydantic (`allow_inf_nan=False`), and direct engine calls, and added a non-finite-safe FastAPI `RequestValidationError` handler (returning HTTP `422` instead of `500`).
- **BUG-29:** Restored selected CodeArena problem and filter/sort/pagination state via URL query parameters and user-scoped `localStorage`, with graceful fallback for invalid problem IDs and unsaved draft preservation.
- **BUG-28:** Converted `PUT /api/v1/codearena/problems/{id}/progress` to atomic MongoDB field-level updates with monotonic status progression (`unattempted < attempted < self_completed < system_verified`) so drafts, bookmarks, hints, solution views, and revisions never downgrade completion status.
- **BUG-27:** Corrected CodeArena skill-gap recommendation mapping to algorithmic/coding competencies only, replaced `"Closes ... gap"` with `"Supports practice for ..."`, and surfaced non-coding gaps separately as `non_coding_gap_suggestions`.
- **BUG-26:** Refactored PDF report layout into 5 explicit section-paged HTML documents, resolving dropped sections, orphan pagination, and clipped radar/bar labels.
- **BUG-25:** Deduplicated manual project claims in GrowthPulse to prevent score inflation, removed default resume baseline assumption, and distinguished unique verified skills from evidence record counts.
- **BUG-24:** Upgraded InterviewLab rubric (`interview-rubric-v2.0`) with repeated-word, copied-question, and domain-relevance guards; added auditable non-destructive historical correction script (`backend/scripts/audit_and_correct_interviews.py`).
- **BUG-23:** Enforced topological prerequisite ordering in PathForge, corrected mastery criteria wording, linked CodeArena practice problems, and added Gemini live connectivity check.
- **BUG-22:** Added inline SVG charts, running footers, and distinct `Verified Proficiency` vs `Authenticated 0% Attempt` labels in Career Intelligence Reports and GrowthPulse.
- **BUG-21:** Added non-responsive/evasive/gibberish answer guard in InterviewLab (`0.0%`, no verified ProofVault entry).
- **BUG-20:** Implemented multi-intent deterministic Career Copilot (`copilot_service.py`) with exact `top-3`/`top-5` counts, learning-plan intent, persisted chat history, consent enforcement, and graceful fallback.
- **BUG-19:** Wired `TwinEvolutionReplayCard` into both `/my-twin` and `/twin-core` with role-safe deltas.
- **BUG-18:** Updated seeded local demo email domain to `demo.student@kharizent-demo.com` to comply with strict `EmailStr` validation.
- **BUG-17:** Fixed `MongoDBManager.get_client()` resetting `_indexes_ensured` during initial URI setup.
- **BUG-16:** Fixed Windows PowerShell 5.1 parser errors in `start-local.ps1` and `start-atlas.ps1`.
- **BUG-15:** Fixed import path and raw docstring in `seed_local_demo.py`.

## [0.2.0] — Pre-Freeze Hardening & Integrity Milestones (2026-12-15 to 2026-12-18)

### Added & Fixed
- **Assessment Pipeline Integrity (`BUG-14`):** Canonical skill taxonomy enforcement, confidence-calibrated MCQ scoring (`twin-compat-v0.3`), removal of `35%`/`40%` floors, AptiCore domain separation, pure `claimed_level` preservation, and stable role benchmarks.
- **RoleSync Deduplication & Versioning (`BUG-11` to `BUG-13`):** Persistent `job_description`, atomic historical restoration, punctuation-safe JD extraction, `Required`/`Preferred` priority promotion, `A or B` alternatives, outside-catalog tracking, user-scoped unique comparison keys, version history, and confirmed deletion.
- **ProofVault Integrity (`BUG-10`):** Restricted manual API submissions to unverified sources (`Self-reported`, `Project-supported`, `Certification`); reserved system verification strictly for server-graded Assessments and substantive InterviewLab sessions.
- **ResumeLens Accuracy (`BUG-09`):** Punctuation-safe extraction (`C`/`C++`/`C#`, `Java`/`JS`, `SQL`/`NoSQL`, `React`/`React Native`, `Git`/`GitHub`), URL/ECE masking, explicit vs mapped skill separation, traceability snippets, review-confirmed ProofVault sync, and safe claim retraction.
- **AI Resilience (`BUG-08`):** Bounded Gemini client timeouts, retry with backoff/jitter, deterministic persistence before optional AI calls, non-duplicating AI retry endpoints, and explicit fallback notices.
- **Onboarding & Redesign:** Standalone public landing/demo/about pages, redesigned authenticated workspace shell, and 4-step intelligent onboarding wizard with searchable institution/qualification catalogs.
- **Atlas Resilience (`BUG-01` to `BUG-07`):** Idempotent MongoDB index creation (`idx_roadmaps_user_role_slug`), transient retry separation from `OperationFailure`, non-blocking startup index init, PyMuPDF `BytesIO` export fix, and Axios single-flight JWT refresh rotation.

## [0.1.0] — Initial Foundation (2026-12-15)

- Initial FastAPI backend, React TypeScript Vite frontend, MongoDB persistence, authentication, core 17-module KHARIZENT AI architecture, and deterministic Personal Career Digital Twin baseline.
