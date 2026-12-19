# QA Test Plan — KHARIZENT AI

## 1. Objectives
Validate authentication security, MongoDB Atlas persistence, deterministic Twin calculations, ResumeLens/RoleSync extraction and TF-IDF matching, non-mutating FutureLab simulations, ProofVault evidence weighting, and React/TypeScript UI integrity prior to December 19, 2026 HOD submission.

## 2. Test Scope
1. **Authentication & Security:** Argon2id password verification, duplicate registration conflict (`409`), invalid login (`401`), unauthorized route rejection (`401`), JWT refresh rotation, logout revocation, `.env` Git exclusion, and magic-byte PDF/DOCX validation.
2. **Digital Twin Core:** Claimed vs. verified separation, deterministic compatibility scoring across 15 curated roles, GapMatrix prioritization, NextMove prerequisite gating, and `competency_snapshots` history.
3. **Signature Innovations:** FutureLab non-mutation guarantee, SkillGenome node/edge generation, PathForge prerequisite ordering, Assessment → ProofVault auto-verification, InterviewLab 6-criteria rubric grading, GrowthPulse coverage-gated readiness, and PDF/Markdown report generation.
4. **Frontend Build & UI Tests:** Strict TypeScript (`tsc -b`), Vite bundle compilation, ESLint zero-warning policy, Vitest/React Testing Library component assertions, and Light/Dark theme persistence.

## 3. Execution Environments
- **Isolated API Integration Suite (`pytest`):** Deterministic `TestClient` + in-memory Mongo test double.
- **Live Cloud Integration Script (`scripts/qa_atlas_e2e.py`):** Exercises all 12 workflow stages directly against MongoDB Atlas `kharizent_ai` using disposable `qa_*@kharizent.test` accounts.
