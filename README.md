# KHARIZENT AI

**An Explainable Human Potential Intelligence and Adaptive Career Evolution System**

> *Your potential. Decoded.*

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?logo=typescript&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Local%20%7C%20Atlas-47A248?logo=mongodb&logoColor=white)
![Release v0.3](https://img.shields.io/badge/Release-v0.3%20Feature%20Frozen-4F46E5)

**Developer:** Kharizma A  
**Core Innovation:** Personal Career Digital Twin (`Kharizent Twin`)  
**Release:** `v0.3` (Feature Frozen — 2026-12-19)

---

## 1. Overview & Problem Statement

Students and early-career engineers often rely on fragmented tools—generic chatbots, static resume scorers, and isolated quiz platforms—that provide unexplainable ratings, treat self-reported claims as verified skills, and offer no continuous feedback loop as a learner improves.

**Motivation & Objectives:**
- Build a unified, explainable career intelligence platform anchored in **evidence-backed competency modeling**.
- Strictly separate **unverified claims** (self-reports, resume mentions, manual projects/certifications) from **system-verified evidence** (server-graded assessments and substantive rubric-evaluated interviews).
- Keep all quantitative scores, compatibility calculations, readiness indices, and rankings **deterministic and reproducible**—independent of external LLM outputs.
- Support both **offline local demonstration** (MongoDB Community Server) and **optional cloud deployment** (MongoDB Atlas with strict TLS).

**Proposed Solution & Key Innovation:**  
KHARIZENT AI centers all 17 platform modules on a continuously evolving **Personal Career Digital Twin (`Kharizent Twin`)** driven by a closed 8-stage evidence feedback loop. Every module reads from and contributes traceable evidence to the same canonical skill taxonomy (`SKILL_BY_ID`).

---

## 2. System Architecture & Feedback Loop

```mermaid
flowchart LR
    Client["React 18 + TypeScript + Vite Client\n(Tailwind CSS, Recharts, React Flow)"]
    API["FastAPI REST API (/api/v1)\nArgon2id + JWT Rotation"]
    Engine["Deterministic Core\n(Kharizent Twin, NextMove,\nFutureLab, PathForge, RoleSync TF-IDF)"]
    AI["Optional Gemini Client\n(gemini-3.5-flash-lite)\nConsent-Gated + Bounded Retries"]
    DB[("MongoDB\nLocal (127.0.0.1:27017)\nor Atlas (TLS + certifi)")]

    Client -->|HTTPS / JSON + Bearer JWT| API
    API --> Engine
    API -->|Only if consent enabled| AI
    AI -.->|Graceful deterministic fallback| Engine
    Engine --> DB
    API --> DB
```

### 8-Stage Career Digital Twin Feedback Loop

```mermaid
flowchart TD
    S1["1. Collect Evidence\n(ResumeLens & ProofVault)"] --> S2["2. Update Competency Model\n(Kharizent Twin & Potential DNA)"]
    S2 --> S3["3. Calculate Compatibility\n(RoleSync & Opportunity Radar)"]
    S3 --> S4["4. Identify Skill Gaps\n(GapMatrix & SkillGenome)"]
    S4 --> S5["5. Recommend Actions\n(NextMove Trace & PathForge)"]
    S5 --> S6["6. Conduct Assessments\n(AptiCore, Technical, CodeArena, InterviewLab)"]
    S6 --> S7["7. Record Verified Proof\n(ProofVault)"]
    S7 --> S8["8. Recalculate & Replay\n(GrowthPulse & Twin Evolution Replay)"]
    S8 --> S2
```

---

## 3. Application Modules

| Module | Capability | Verification & Scoring Boundary |
| :--- | :--- | :--- |
| **Kharizent Twin & My Twin** | Canonical skill competencies, claimed vs. verified levels, calibrated proficiency, and **Twin Evolution Replay** | Deterministic (`twin-compat-v0.3`) |
| **Potential DNA & Opportunity Radar** | Stable target-role benchmark matrix/radar and cross-role compatibility rankings | Deterministic |
| **GapMatrix** | Prerequisite-aware skill-gap breakdown against target role benchmarks | Deterministic |
| **NextMove Engine** | Prioritized actions with expandable **Career Decision Trace** (*Why Recommended*) | Deterministic |
| **ResumeLens** | Punctuation-safe PDF/DOCX extraction, explicit vs. mapped skills, traceability snippets, review-confirmed sync, claim retraction | Skills remain `Resume-mentioned` (unverified) |
| **RoleSync** | JD requirement extraction (`Required`/`Preferred`), `A or B` alternatives, outside-catalog tools, duplicate prevention, version history | TF-IDF + weighted coverage (deterministic) |
| **FutureLab Simulator** | Non-mutating what-if simulation of target skill improvements | Hypothetical only; zero DB writes |
| **Career Decision Comparator** | Compares up to 3 hypothetical scenarios ranked by compatibility pts per user-estimated hour, tie handling (`#1, #1, #3`), zero-hour exclusion (`N/A (0h)` / `Excluded (0h)`), decimal support, explainable reasoning | Hypothetical only; zero DB writes |
| **SkillGenome** | Interactive prerequisite dependency graph (`@xyflow/react`) plus accessible list view | Derived from canonical taxonomy |
| **PathForge** | Topological prerequisite-ordered learning roadmap, weekly availability scaling, linked CodeArena problems | Mastery requires qualifying verified evidence |
| **AptiCore** | Aptitude diagnostic (`quantitative`, `logical`, `verbal` domains) separated from technical competency | Server-side grading |
| **Technical Assessments** | Confidence-calibrated MCQ assessments (removes legacy `35%`/`40%` floors; `1/1` MCQ does not imply `100%` mastery) | Server-side grading |
| **CodeArena** | **102 original, test-verified Python problems** across 17 CS topics (34 Easy / 34 Medium / 34 Hard), filters, pagination, drafts, bookmarks, revisions, progressive hints, reference solutions, bulk importer | **Practice-only** (no host execution; never grants verified proof) |
| **InterviewLab** | Structured interview evaluation (`interview-rubric-v2.0`) with non-responsive/evasive/repeat/copy guard (`0%`) and auditable historical correction script | Optional Gemini phrasing; guard runs deterministically |
| **GrowthPulse** | 6 weighted readiness pillars (`30/25/15/15/10/5`), measured `0%` vs. missing evidence (`null`), deduplicated anti-inflation project scoring | Deterministic |
| **ProofVault & Career Proof Portfolio** | Distinct evidence categories (verified, `0%` attempt, limited coverage, interview-supported, unverified claims) + printable view | Manual API cannot submit system-verified sources |
| **Career Copilot & Reports** | Multi-intent grounded guidance (`top-3`/`top-5`, learning plans, persisted history, consent enforcement) and **5-page vector PDF / Markdown reports** (10 sections) | Gemini never invents scores or hiring probabilities |

---

## 4. Evidence-Driven Competency & AI Boundaries

- **Deterministic Scoring Boundary:** Readiness Index, role compatibility, confidence calibration, TF-IDF matching, topological roadmaps, and comparator rankings are computed exclusively by deterministic Python algorithms (`backend/app/algorithms/`).
- **AI Integration Boundary:** Google Gemini (`gemini-3.5-flash-lite`) is used only when `ai_processing_consent` is enabled and `GEMINI_API_KEY` is configured. All Gemini calls use bounded timeouts, retries with backoff, structured delimiter isolation for untrusted inputs, and deterministic fallback responses on outages.
- **Database Architecture:** MongoDB (`kharizent_ai`) with **20 idempotent indexes** across user-scoped collections (`users`, `student_profiles`, `skill_evidence`, `assessment_attempts`, `interview_sessions`, `resumes`, `resume_analyses`, `rolesync_comparisons`, `learning_roadmaps`, `competency_snapshots`, `readiness_snapshots`, `refresh_sessions`, `ai_conversations`, `codearena_progress`, `codearena_custom_problems`). Explicit `DATABASE_MODE=local|atlas|auto` prevents silent database fallback.

---

## 5. Technology Stack

- **Frontend:** React 18, TypeScript 5.6, Vite 5, Tailwind CSS 3, Radix UI primitives, Lucide React, Recharts, React Flow (`@xyflow/react`), TanStack Query, React Router 7, Axios
- **Backend:** Python 3.12, FastAPI, Pydantic v2, Uvicorn, PyMongo, `certifi`, Argon2id (`argon2-cffi`), JWT (`python-jose` / rotating refresh tokens)
- **Analytics & Documents:** Scikit-learn, Pandas, NumPy, PyMuPDF (`fitz`), `python-docx`
- **AI (Optional):** Google Gemini API (`google-genai`)
- **Testing & Quality:** Pytest, HTTPX, Ruff, Vitest, ESLint, React Testing Library, GitHub Actions CI

---

## 6. Repository Structure

```text
kharizent-ai/
├── .github/
│   └── workflows/
│       └── ci.yml           # Backend (Ruff + Pytest) & Frontend (ESLint + Vitest + Build)
├── backend/
│   ├── app/
│   │   ├── ai/              # Bounded Gemini client with retry, timeout, and fallback
│   │   ├── algorithms/      # Kharizent Twin, NextMove Trace, FutureLab, Comparator, PathForge
│   │   ├── api/v1/          # FastAPI routers (auth, profile, twin, resumelens, rolesync, assessments, codearena, interviews, intelligence)
│   │   ├── core/            # Settings (DATABASE_MODE=auto|local|atlas) & logging
│   │   ├── database/        # MongoDBManager (20 idempotent indexes, TLS verification)
│   │   ├── repositories/    # User-scoped persistence (profiles, evidence, RoleSync versions)
│   │   ├── schemas/         # Pydantic v2 contracts
│   │   ├── security/        # Argon2id hashing, JWT rotation, auth dependencies
│   │   ├── services/        # CodeArena (102 problems), extractors, Copilot, history, PDF builder
│   │   └── main.py          # FastAPI app factory, CORS, exception handlers
│   ├── scripts/             # Launch helpers, seeding, E2E verification, audit & import scripts
│   ├── tests/               # Pytest automated test suite (62 tests)
│   ├── .env.example         # Backend environment template (placeholders only)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Brand SVG, CodeArena workspace, CareerDecisionComparator, charts, UI primitives
│   │   ├── hooks/           # Auth & Theme providers
│   │   ├── layouts/         # PublicLayout & authenticated AppShell
│   │   ├── pages/           # Landing, Demo, Onboarding, Dashboard, TwinCore, Assessments, FutureLab, Intelligence, Settings
│   │   ├── services/        # Typed Axios API client with single-flight JWT refresh
│   │   ├── test/            # Vitest & React Testing Library specs (30 tests)
│   │   └── types/           # TypeScript domain interfaces
│   ├── .env.example         # Frontend environment template
│   ├── package.json
│   └── package-lock.json
├── docs/                    # Architecture, algorithms, API, schema, security, QA, bug report, demo & viva guides
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── README.md
├── SECURITY.md
├── start-local.ps1          # Local Demonstration Mode launcher (127.0.0.1:27017)
├── start-atlas.ps1          # Optional MongoDB Atlas Mode launcher (strict TLS)
└── stop-local.ps1           # Safely stops KHARIZENT launcher processes
```

---

## 7. Setup, Configuration & Running

### System Requirements
- Windows (PowerShell 5.1) — manual backend/frontend commands also work on macOS/Linux
- Python `3.12+`
- Node.js `22.x` & npm `10.x`
- Local MongoDB Community Server `8.x` (primary demo DB) **or** optional MongoDB Atlas cluster

### Quick Start (Windows PowerShell — Local Mode)
1. **Install Backend Dependencies:**
   ```powershell
   python -m venv backend\.venv
   backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
   Copy-Item backend\.env.example backend\.env -Force
   ```
2. **Install Frontend Dependencies:**
   ```powershell
   cd frontend
   npm ci
   Copy-Item .env.example .env -Force
   cd ..
   ```
3. **Start Local MongoDB + Backend + Frontend:**
   ```powershell
   .\start-local.ps1
   ```
4. **Access URLs:**
   - Frontend: `http://localhost:5173`
   - Backend API: `http://127.0.0.1:8000`
   - OpenAPI Docs: `http://127.0.0.1:8000/docs`
   - Health Check: `http://127.0.0.1:8000/api/v1/health`
5. **Optional Fictional Local Demo Account (localhost only):**
   ```powershell
   cd backend
   $env:DATABASE_MODE="local"
   .\.venv\Scripts\python.exe scripts\seed_local_demo.py
   ```
   Credentials: `demo.student@kharizent-demo.com` / `DemoPass#2026`.
6. **Stop Safely:**
   ```powershell
   .\stop-local.ps1
   ```

For optional **MongoDB Atlas** TLS setup, Gemini configuration, and manual startup commands, see [docs/INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md).

---

## 8. Testing & Verified Results

**Commands:**
```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m ruff check app tests scripts
.\.venv\Scripts\python.exe -m pytest -v

# Frontend
cd frontend
npm run lint
npm run test -- --run
npm run build
```

**Latest Verified Results (`2026-12-19`, Feature Freeze `v0.3`):**

| Check | Result |
| :--- | :--- |
| Backend `ruff check app tests scripts` | **PASS** (`All checks passed!`) |
| Backend `pytest -v` | **PASS** (`62 passed, 6 third-party warnings in 11.24s`) |
| Frontend `eslint .` | **PASS** (`0 errors, 0 warnings`) |
| Frontend `vitest run --run` | **PASS** (`9 files / 30 tests passed in 15.44s`) |
| Frontend `tsc -b && vite build` | **PASS** (`✓ built in 8.76s`) |
| CodeArena Dataset Audit | **PASS** (`102` original problems, `17` topics, `34 Easy / 34 Medium / 34 Hard`) |
| Live Local HTTP QA Suite (`http://127.0.0.1:8000`) | **PASS** (`25/25 checks`, Gemini `verified_live`, non-mutating ProofVault verified) |
| `BUG-30` Manual Browser Retest (User-Confirmed) | **PASS** (`7/7 checks`: mixed `0h`, all `0h`, `#1/#1/#3` ties, negative, decimal `1.5h -> 2.333 pts/h`, blank, ProofVault integrity) |
| GitHub Actions CI #2 (`main`, commit `e59d6d6`, User-Verified) | **SUCCESS** (`54s`, following `pytest -v` → `python -m pytest -v` fix; CI #1 `0be853d` failure preserved in `docs/TEST_RESULTS.md`) |
| Automated Browser DevTools Inspection | **BLOCKED** (`DevToolsActivePort` unavailable on host) |

Detailed test matrices and defect history are documented in [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md) and [docs/BUG_REPORT.md](docs/BUG_REPORT.md).

---

## 9. Security & Known Limitations

### Security Highlights
See [SECURITY.md](SECURITY.md) and [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md).
- Argon2id password hashing + single-use rotating refresh tokens stored as SHA-256 hashes.
- Strict user-level authorization scoping across all endpoints.
- Strict CA TLS verification (`certifi`) for MongoDB Atlas `mongodb+srv://` connections.
- Real `.env` files, keys, databases, caches, and generated `.zip` archives excluded from Git.

### Known Limitations
- **CodeArena is practice-only:** Arbitrary user Python code is never executed on the FastAPI host; isolated container judging is future scope.
- **CodeArena Catalog Size:** Ships **102 genuinely distinct, original, test-verified problems** (not 1,000+ filler problems); `backend/scripts/import_codearena_problems.py` supports validated licensed bulk import.
- **Automated Browser Testing:** Chrome DevTools MCP could not attach (`DevToolsActivePort` unavailable); manual UI regression checks for `BUG-30` were executed directly by the user.
- **Gemini Free-Tier Variability:** Upstream `503`/timeout errors can occur transiently; all core scoring and deterministic fallback modes continue functioning independently.
- **Legacy Items:** Preserved unused Atlas index (`NOTE-01`) and truncated legacy resume preview manual review flag (`CLEANUP-01`) remain documented in [docs/BUG_REPORT.md](docs/BUG_REPORT.md).

---

## 10. Development Timeline

| Milestone | Date / Order | Summary |
| :--- | :--- | :--- |
| Foundation & Core Twin (`v0.1.0`) | 2026-12-15 | FastAPI backend, React Vite frontend, MongoDB persistence, Auth, 17-module baseline, deterministic Digital Twin |
| Integrity & Resilience Hardening (`v0.2.0`) | 2026-12-15 – 2026-12-18 | Atlas resilience (`BUG-01`–`BUG-07`), Gemini retries (`BUG-08`), ResumeLens (`BUG-09`), ProofVault integrity (`BUG-10`), RoleSync versioning (`BUG-11`–`BUG-13`), Assessment calibration (`BUG-14`) |
| Final Feature Release & Freeze (`v0.3.0`) | 2026-12-19 | Local/Atlas modes, CodeArena (102 problems + `BUG-27`–`BUG-29`), Copilot v2, InterviewLab v2 + audit, GrowthPulse anti-inflation, PathForge topo, 5-page PDF, Career Decision Comparator (`BUG-30` Closed 7/7), GitHub CI, final documentation |

---

## 11. Documentation Index

- [Changelog](CHANGELOG.md) | [Security Policy](SECURITY.md) | [Contributing Guide](CONTRIBUTING.md)
- [Installation Guide](docs/INSTALLATION_GUIDE.md) | [User Guide](docs/USER_GUIDE.md) | [Demo Script (25-Step)](docs/DEMO_SCRIPT.md)
- [Product Requirements](docs/PRODUCT_REQUIREMENTS.md) | [System Architecture](docs/SYSTEM_ARCHITECTURE.md) | [Algorithms](docs/ALGORITHMS.md)
- [API Specification](docs/API_SPECIFICATION.md) | [Database Schema](docs/DATABASE_SCHEMA.md) | [Design System](docs/DESIGN_SYSTEM.md)
- [Security & Privacy](docs/SECURITY_AND_PRIVACY.md) | [Decision Log](docs/DECISION_LOG.md) | [Project Novelty](docs/PROJECT_NOVELTY.md)
- [Bug Report](docs/BUG_REPORT.md) | [Test Results](docs/TEST_RESULTS.md) | [Development Tracker](docs/DEVELOPMENT_TRACKER.md) | [Viva & Submission Guide](docs/VIVA_AND_SUBMISSION_GUIDE.md)

---

*Developed by **Kharizma A**. No open-source license has been assigned pending owner approval.*
