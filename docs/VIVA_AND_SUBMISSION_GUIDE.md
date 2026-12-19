# HOD Submission & Viva Preparation Guide — KHARIZENT AI

**Academic Title:** *KHARIZENT AI — An Explainable Human Potential Intelligence and Adaptive Career Evolution System*  
**Tagline:** *Your potential. Decoded.*  
**Core Innovation:** Personal Career Digital Twin (`Kharizent Twin`)  

---

## 1. Signature Architecture & Academic Novelty

1. **Continuous 8-Stage Feedback Loop:**
   `Evidence Collection (ResumeLens / ProofVault)` → `Competency Model Update (Kharizent Twin & Potential DNA)` → `Career Compatibility (RoleSync & Opportunity Radar)` → `Gap Identification (GapMatrix & SkillGenome)` → `Prioritized Learning (NextMove Engine & PathForge)` → `Assessments (CodeArena, AptiCore, InterviewLab)` → `Updated ProofVault` → `Twin Recalculation & Evolution Replay`.
2. **Evidence Integrity Policy (Zero Fake Mastery):**
   - **Unverified Claims:** Self-reported onboarding skills, `Resume-mentioned` keywords, and manual ProofVault project/certification uploads populate `claimed_level` (`verified_level = 0`) and cannot satisfy verified benchmarks.
   - **System-Verified Proof:** Only server-graded `AptiCore`, `Technical Assessments`, and rubric-evaluated `InterviewLab` responses update verified competency levels (`verified_by_system=True`, enforced via API `422` validation against manual spoofing).
   - **Confidence Calibration (`twin-compat-v0.3`):** `calibrated = round(raw_accuracy * (0.45 + 0.55 * min(1.0, distinct_questions / 4)) * difficulty_factor)`. A single `1/1` correct MCQ produces calibrated confidence (`51%`/`46%`) instead of false `100%` mastery, and `0/1` stays `0%` without artificial floors.
3. **Explainable Differentiators Implemented for Submission:**
   - **Career Decision Trace:** Expandable rationale (`Gap Addressed`, `Current Evidence`, `Expected Direction`, `How to Verify`) on every NextMove learning card.
   - **Twin Evolution Replay:** Chronological timeline of `competency_snapshots` with role-safe compatibility deltas (`null` across role changes so disparate roles are never compared misleadingly).
   - **Career Proof Portfolio:** Structured verified-vs-unverified evidence summary in ProofVault (with printable report view) and inside the PyMuPDF `.pdf` export (`GET /api/v1/intelligence/report/pdf`).
   - **Career Decision Comparator (FutureLab):** Compares up to 3 hypothetical skill-improvement scenarios (`POST /api/v1/twin/futurelab/compare`) using the exact same `evaluate_role_compatibility()` engine and strictly **user-entered** learning-hour estimates, ranking options by simulated compatibility improvement per hour with explainable prerequisite, tie, zero-hour, and non-guarantee reasoning (strictly non-mutating; zero ProofVault or snapshot writes).
4. **Strict Deterministic vs. Gemini LLM Boundary:**
   - Compatibility (`RoleSync` = 75% weighted skill coverage + 25% TF-IDF cosine fit), Readiness Index, GapMatrix, and NextMove priority are 100% deterministic Python.
   - Gemini (`gemini-3.5-flash-lite`, `HttpOptions(timeout=8000)`, max 2 retries with backoff) provides natural-language mentoring/suggestions and falls back cleanly to rule-based guidance on outages without losing database writes.

---

## 2. Database Modes, Security & Troubleshooting

| Topic | Operational Detail |
| :--- | :--- |
| **Local Demonstration Mode** | Run `.\start-local.ps1` (`DATABASE_MODE=local`, `mongodb://127.0.0.1:27017`). Preserves `backend\.env` untouched and ensures 20 idempotent MongoDB indexes. |
| **MongoDB Atlas Cloud Mode** | Run `.\start-atlas.ps1` (`DATABASE_MODE=atlas`). Enforces TLS (`certifi`). Requires your active public IPv4 on Atlas **Network Access -> IP Access List**. |
| **Zero Silent Fallback** | Resolved URI comes deterministically from `DATABASE_MODE` (`auto` / `local` / `atlas`) so local and cloud accounts never mix unexpectedly. |
| **Authentication & Data Isolation** | Passwords hashed with Argon2id; JWT access tokens paired with rotating revocable MongoDB `refresh_sessions`; every query scoped by `user_id`. |
| **Local Demo Account** | `demo.student@kharizent-demo.com` / `DemoPass#2026` (created/removed via `scripts/seed_local_demo.py [--remove]` strictly on localhost). |

---

## 3. Common Viva Examiner Q&A

- **Q1: How is KHARIZENT AI different from ChatGPT or a standard quiz app?**  
  A chatbot has no persistent competency state and can hallucinate scores. KHARIZENT AI computes Readiness Index, Potential DNA, Compatibility, GapMatrix, and NextMove rankings deterministically in Python from isolated ProofVault evidence, uses Gemini strictly for explanations/interviews, and records every milestone in `competency_snapshots` (`Twin Evolution Replay`).
- **Q2: Why does uploading a resume or adding a manual project not increase Verified Readiness?**  
  Because resume mentions and self-reported links are claims, not measured performance. ProofVault locks `Assessment-supported` and `Interview-supported` entries behind server-side assessment/interview endpoints (`POST /twin/evidence` rejects manual verified-source requests with HTTP `422`), preventing score inflation.
- **Q3: What happens if Gemini API or internet connectivity drops during evaluation?**  
  Core PDF/DOCX extraction, ProofVault persistence, RoleSync TF-IDF, Assessments, Twin recalculation, and rule-based coaching still complete (`200 OK`) using deterministic fallbacks (`ai_status="unavailable"`), and non-duplicating **Retry AI** buttons let users fetch Gemini output later without re-inserting DB records.
- **Q4: Does running FutureLab "What-If" simulations alter a student's real profile?**  
  No. `POST /api/v1/twin/futurelab/simulate` clones competency inputs in memory, applies hypothetical target gains through `compute_live_twin()`, and performs zero writes to `skill_evidence` or `competency_snapshots`.
- **Q5: Why keep local MongoDB mode alongside Atlas?**  
  Campus/demo Wi-Fi networks frequently change public IPv4 addresses or inspect TLS, causing Atlas `TLSV1_ALERT_INTERNAL_ERROR` blocks. Explicit `DATABASE_MODE=local` lets examiners evaluate every feature offline against real MongoDB 8.0 persistence without altering `.env` credentials or bypassing Atlas TLS.
- **Q6: Why does CodeArena ship 102 problems instead of executing user code on the server or claiming 1,000 fillers?**  
  Academic integrity and host security come first. Running arbitrary user Python code on the FastAPI host is unsafe without an isolated container sandbox, so CodeArena is labeled **Practice-Only** with draft/bookmark/revision persistence and strictly forbids self-awarding `system_verified` status. It ships **102 genuinely distinct, original, test-case-verified problems** across all 17 topics (`34 Easy / 34 Medium / 34 Hard`) plus `scripts/import_codearena_problems.py` for validated, deduplicated imports of licensed problem packs.
