# Functional Test Results — KHARIZENT AI

**Date:** 2026-12-15  
**Scope:** Actual observed results after final Phase 8 code edits.

| Module / Workflow | Verification Method | Result | Notes |
| :--- | :--- | :--- | :--- |
| Health & Platform Metadata | `pytest` + Live HTTP Probe | **PASS** | 15 roles, 27 skills, 13 technical questions, 8 aptitude questions, 4 CodeArena problems. |
| Argon2id & JWT Auth + Rotation | `pytest` (`test_auth_and_profile.py`) | **PASS** | Duplicate email (`409`), bad login (`401`), unauthenticated (`401`), refresh reuse blocked (`401`), logout revocation verified. |
| User Data Isolation & Onboarding | `pytest` (`test_auth_and_profile.py`) | **PASS** | User B profile remains isolated from User A onboarding and skills. |
| Twin Claimed vs. Verified Separation | `pytest` (`test_twin_engine.py`, `test_full_pipeline.py`) | **PASS** | Resume-mentioned skills keep `verified_level == 0` and withhold `readiness_index`. |
| ResumeLens DOCX + RoleSync TF-IDF | `pytest` (`test_full_pipeline.py`) | **PASS** | Extracts skills as `Resume-mentioned`; TF-IDF + skill coverage JD scoring verified. |
| Assessments → ProofVault → PathForge | `pytest` (`test_full_pipeline.py`) | **PASS** | Assessment submission records `Assessment-supported` evidence and updates Twin & PathForge. |
| FutureLab Non-Mutation | `pytest` (`test_twin_engine.py`) | **PASS** | Projected compatibility increases without altering persisted evidence. |
| InterviewLab, GrowthPulse & Copilot | `pytest` (`test_full_pipeline.py`) | **PASS** | 6-criteria rubric scoring, coverage-gated readiness, and grounded Copilot verified. |
| PDF & Markdown Twin Report Export | `pytest` (`test_full_pipeline.py`) | **PASS** | `/api/v1/intelligence/report/pdf` returns valid `%PDF` binary via PyMuPDF. |
| Gemini API (`gemini-3.5-flash-lite`) | `scripts/verify_external_services.py` | **PASS** | Live request returned `'OK'`. |
| MongoDB Atlas Ping & Indexes | `scripts/verify_external_services.py` | **PASS (Earlier) / Network-Blocked (Later)** | Initial Phase 8 verification passed (`connected=True`, `indexes=ensured`). Subsequent `qa_atlas_e2e.py` encountered `TLSV1_ALERT_INTERNAL_ERROR` on Atlas shards (see `BUG_REPORT.md`). |
| Automated Browser Visual Inspection | Chrome DevTools Subagent | **NOT PERFORMED (Blocked)** | Chrome remote debugging (`DevToolsActivePort`) not enabled on host; manual browser walkthrough required. |
