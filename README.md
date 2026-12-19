# KHARIZENT AI — Your potential. Decoded.

[![CI](https://github.com/kharizma23/kharizent-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kharizma23/kharizent-ai/actions/workflows/ci.yml)

**An Explainable Human Potential Intelligence and Adaptive Career Evolution System**

**Developer:** Kharizma A  
**Core Innovation:** Personal Career Digital Twin (`Kharizent Twin`)  
**Release:** `v0.3` (Feature Frozen — December 2026)

---

## 1. Project Overview

KHARIZENT AI is an evidence-driven full-stack platform that models a student's evolving career readiness through a persistent **Personal Career Digital Twin**. Rather than treating resume keywords, self-reported checklists, or chatbot estimates as proof of competence, every module reads from and writes to a unified canonical skill taxonomy while keeping **unverified claims** strictly separated from **system-evaluated evidence**.

---

## 2. Developer

**Kharizma A** — Full-stack design, backend architecture, deterministic scoring engines, React/TypeScript frontend, automated testing, security hardening, and documentation.

---

## 3. Problem Statement

Students and early-career engineers commonly rely on fragmented tools—static resume checkers, isolated quiz sites, and generic AI chat interfaces—that suffer from four structural flaws:

1. **Unverified inflation:** Self-reported skills and resume mentions are routinely weighted as demonstrated mastery.
2. **Opaque ratings:** Scores lack prerequisite context, coverage transparency, or explainable attribution.
3. **Disconnected workflows:** Assessments, job description matching, and learning plans do not share a single evolving state.
4. **LLM dependency for numbers:** Generative models are often asked to invent scores or hiring probabilities instead of deferring to deterministic calculations.

---

## 4. Proposed Solution & Core Innovation

KHARIZENT AI solves these gaps with a **deterministic, evidence-backed Personal Career Digital Twin (`Kharizent Twin`)** connected to all 17 platform modules through a closed 8-stage feedback loop:

- **Deterministic Scoring Core:** Readiness Index, role compatibility, confidence calibration, TF-IDF matching, topological roadmaps, and comparator rankings run strictly in reproducible Python algorithms.
- **Consent-Gated AI Layer:** Google Gemini (`gemini-3.5-flash-lite`) provides optional phrasing, resume advice, rubric feedback, and conversational guidance only when user consent is enabled—never overriding numerical scores—and degrades gracefully to deterministic fallbacks.
- **Non-Mutating Decision Sandboxes:** `FutureLab` and the **Career Decision Comparator** evaluate hypothetical skill improvements on deep-copied state without altering ProofVault, readiness, or historical snapshots.
- **Dual Database Mode:** Explicit `DATABASE_MODE=local|atlas|auto` supports offline MongoDB Community Server demonstrations and optional TLS-verified MongoDB Atlas deployments without silent fallback.

---

## 5. Application Preview

All screenshots below are captured from the live running application using the fictional local demo account (`demo.student@kharizent-demo.com`). See the complete visual gallery in [docs/APPLICATION_SHOWCASE.md](docs/APPLICATION_SHOWCASE.md).

### Public Landing Page
![KHARIZENT AI Landing Page](docs/assets/screenshots/landing-page.png)

### Personalized Career Intelligence Dashboard
![Personalized Dashboard](docs/assets/screenshots/dashboard.png)

### Career Explorer & Potential DNA Radar
![Career Explorer](docs/assets/screenshots/career-explorer.png)

### ResumeLens — Extraction & Traceability
![ResumeLens](docs/assets/screenshots/resumelens.png)

### RoleSync — Job Description Compatibility
![RoleSync](docs/assets/screenshots/rolesync.png)

### FutureLab — Career Decision Comparator
![Career Decision Comparator](docs/assets/screenshots/career-decision-comparator.png)

### ProofVault — Verified vs. Unverified Evidence
![ProofVault](docs/assets/screenshots/proofvault.png)

*Additional screenshots (My Career Twin, Skill Gap Matrix, CodeArena Workspace, GrowthPulse, Dark Theme Dashboard, and Mobile Responsive View) are available in [docs/APPLICATION_SHOWCASE.md](docs/APPLICATION_SHOWCASE.md).*

---

## 6. Key Features & 17-Module Overview

| # | Module | Primary Capability | Scoring / Verification Boundary |
| :--- | :--- | :--- | :--- |
| 1 | **Kharizent Twin** | Unified canonical skill profile distinguishing claimed vs. verified levels | Deterministic (`twin-compat-v0.3`) |
| 2 | **My Career Twin & Replay** | Profile baseline with **Twin Evolution Replay** & role-safe snapshot deltas | Deterministic |
| 3 | **Potential DNA** | Stable target-role benchmark radar & matrix (extra assessed skills kept separate) | Deterministic |
| 4 | **Opportunity Radar** | Cross-role compatibility rankings across 15 curated career roles | Deterministic |
| 5 | **GapMatrix** | Prerequisite-aware skill gap breakdown weighted by role importance | Deterministic |
| 6 | **NextMove Engine** | Prioritized actions with expandable **Career Decision Trace** (*Why Recommended*) | Deterministic |
| 7 | **ResumeLens** | Punctuation-safe PDF/DOCX extraction, explicit vs. mapped skills, traceability, review-before-sync | `Resume-mentioned` (unverified) |
| 8 | **RoleSync** | JD parsing (`Required`/`Preferred`), `A or B` alternatives, outside-catalog tools, dedup & version history | TF-IDF + weighted coverage |
| 9 | **FutureLab Simulator** | Non-mutating what-if simulation for hypothetical target proficiencies | Hypothetical only; zero DB writes |
| 10 | **Career Decision Comparator** | Compares up to 3 hypothetical scenarios by pts per user-estimated hour, `#1/#1/#3` ties, `0h` exclusion (`N/A (0h)` / `Excluded (0h)`), decimal hours | Hypothetical only; zero DB writes |
| 11 | **SkillGenome** | Interactive prerequisite dependency DAG (`@xyflow/react`) + accessible list view | Canonical taxonomy graph |
| 12 | **PathForge** | Topological prerequisite-ordered roadmap scaled by weekly availability, linked CodeArena tasks | Mastery requires verified evidence |
| 13 | **AptiCore** | Quantitative, logical, and verbal diagnostic separated from technical competency | Server-side grading |
| 14 | **Technical Assessments** | Confidence-calibrated MCQs (no `35%`/`40%` floors; single `1/1` does not imply `100%` mastery) | Server-side grading |
| 15 | **CodeArena** | **102 original, test-verified Python problems** across 17 CS topics (`34 Easy / 34 Medium / 34 Hard`), search/filter/sort/paginate, drafts, bookmarks, revisions, progressive hints, bulk importer | **Practice-only** (no host execution; never grants verified proof) |
| 16 | **InterviewLab** | 6-criterion evaluation (`interview-rubric-v2.0`) with non-responsive/evasive/repeat/copy `0%` guard & auditable historical correction script | Deterministic guard + optional Gemini phrasing |
| 17 | **GrowthPulse, ProofVault, Copilot & Reports** | 6 weighted readiness pillars (`30/25/15/15/10/5`) with deduplicated project anti-inflation; categorized ProofVault & printable portfolio; multi-intent grounded Copilot (`top-3`/`top-5`, history, consent-gated); **5-page vector PDF & Markdown reports** (10 sections) | Deterministic metrics; Gemini never fabricates scores |

---

## 7. System Architecture

![Overall Client-Server Architecture](docs/assets/diagrams/client-server-architecture.svg)

### Core Workflow & Data Diagrams

- **Evidence-to-Competency Scoring Workflow:**

![Evidence-to-Competency Workflow](docs/assets/diagrams/evidence-to-competency-workflow.svg)

- **Career Compatibility & Recommendation Workflow:**

![Career Compatibility Workflow](docs/assets/diagrams/career-compatibility-workflow.svg)

- **FutureLab & Career Decision Comparator Non-Mutating Workflow:**

![FutureLab Non-Mutating Workflow](docs/assets/diagrams/futurelab-non-mutating-workflow.svg)

- **MongoDB Collection Relationships (`17` collections, `20` custom indexes):**

![MongoDB Collection Relationships](docs/assets/diagrams/mongodb-collection-relationships.svg)

---

## 8. Digital Twin Feedback Loop

![Eight-Stage Career Digital Twin Feedback Loop](docs/assets/diagrams/digital-twin-feedback-loop.svg)

---

## 9. Technology Stack

- **Frontend:** React 18, TypeScript 5.6, Vite 5, Tailwind CSS 3, Radix UI primitives, Lucide React, Recharts, React Flow (`@xyflow/react`), TanStack Query, React Router 7, Axios
- **Backend:** Python 3.12, FastAPI, Pydantic v2, Uvicorn, PyMongo, `certifi`, Argon2id (`argon2-cffi`), PyJWT
- **Analytics & Document Processing:** Scikit-learn, NumPy, PyMuPDF (`fitz`), `python-docx`
- **AI Layer (Optional):** Google Gemini API (`google-genai`, `gemini-3.5-flash-lite`)
- **Database:** MongoDB Community Server `8.x` (primary local mode) or optional MongoDB Atlas (`mongodb+srv://` with strict TLS)
- **Testing & CI:** Pytest, HTTPX, Ruff, Vitest, ESLint, React Testing Library, GitHub Actions

---

## 10. Repository Structure

```text
kharizent-ai/
├── .github/workflows/ci.yml        # Backend (Ruff + Pytest) & Frontend (ESLint + Vitest + Build)
├── backend/
│   ├── app/
│   │   ├── ai/                     # Bounded Gemini client with timeout, retry & fallback
│   │   ├── algorithms/             # Kharizent Twin, NextMove Trace, FutureLab, Comparator, PathForge
│   │   ├── api/v1/                 # Versioned REST routers (52 paths / 55 operations)
│   │   ├── core/                   # Explicit DATABASE_MODE config & logging
│   │   ├── database/               # MongoDBManager (20 idempotent indexes, TLS verification)
│   │   ├── repositories/           # User-scoped persistence (profiles, evidence, RoleSync versions)
│   │   ├── schemas/                # Pydantic v2 contracts
│   │   ├── security/               # Argon2id hashing, JWT rotation & auth dependencies
│   │   ├── services/               # CodeArena (102 problems), extractors, Copilot, history, PDF builder
│   │   └── main.py                 # FastAPI app factory, CORS & exception handlers
│   ├── scripts/                    # Demo seeding, E2E verification, bulk importer & audit scripts
│   ├── tests/                      # 16 Pytest modules (62 tests)
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/             # Brand SVG, CodeArena workspace, Comparator, charts, UI primitives
│   │   ├── hooks/                  # Auth & Theme providers
│   │   ├── layouts/                # PublicLayout & AppShell
│   │   ├── pages/                  # Landing, Demo, Onboarding, Dashboard, TwinCore, Assessments, FutureLab, Intelligence, Settings
│   │   ├── services/               # Typed Axios client with single-flight JWT refresh
│   │   ├── test/                   # 9 Vitest / Testing Library suites (30 tests)
│   │   └── types/                  # TypeScript domain interfaces
│   ├── .env.example
│   ├── package.json
│   └── package-lock.json
├── docs/
│   ├── assets/
│   │   ├── screenshots/            # 13 curated authentic application screenshots (PNG)
│   │   └── diagrams/               # 6 scalable architecture & workflow diagrams (SVG)
│   ├── APPLICATION_SHOWCASE.md     # Complete visual showcase gallery
│   └── ...                         # Architecture, algorithms, API, schema, QA, bug report, demo & viva docs
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── README.md
├── SECURITY.md
├── start-atlas.ps1                 # Optional Atlas Cloud Mode launcher (strict TLS)
├── start-local.ps1                 # Local Demonstration Mode launcher (127.0.0.1:27017)
└── stop-local.ps1                  # Safely stops launcher-started processes
```

---

## 11. Installation & Configuration

### Prerequisites
- Python `3.12+`
- Node.js `22.x` & npm `10.x`
- Local MongoDB Community Server `8.x` (primary demo DB) **or** optional MongoDB Atlas cluster
- Optional Gemini API key (`GEMINI_MODEL=gemini-3.5-flash-lite`)

### Backend Setup (Windows PowerShell)
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
```

Edit `backend\.env` carefully (never commit it):
- **Local Mode (default):** `DATABASE_MODE=local`, `MONGODB_LOCAL_URI=mongodb://127.0.0.1:27017`, `MONGODB_DB_NAME=kharizent_ai`, strong random `JWT_SECRET_KEY`.
- **Optional MongoDB Atlas Mode:** `DATABASE_MODE=atlas` and `MONGODB_URI=mongodb+srv://...` (strict CA TLS enforced via `certifi`).
- **Optional Gemini AI:** set `GEMINI_API_KEY` (leave blank to run fully in deterministic fallback mode).

### Frontend Setup
```powershell
cd frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
cd ..
```

Detailed setup and troubleshooting steps are in [docs/INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md).

---

## 12. Running the Application

### Recommended Launchers (Windows PowerShell)
```powershell
# Local Demonstration Mode (MongoDB on 127.0.0.1:27017; leaves backend\.env untouched)
.\start-local.ps1

# Optional MongoDB Atlas Cloud Mode (strict TLS)
.\start-atlas.ps1

# Clean shutdown of launcher-started processes
.\stop-local.ps1
```

### Verification URLs
- **Frontend:** `http://localhost:5173`
- **Backend API:** `http://127.0.0.1:8000`
- **OpenAPI / Swagger Docs:** `http://127.0.0.1:8000/docs`
- **Health Endpoint:** `http://127.0.0.1:8000/api/v1/health`

---

## 13. Demo Account

An isolated fictional local demo account can be seeded strictly on localhost without modifying personal user records:

```powershell
cd backend
$env:DATABASE_MODE="local"
.\.venv\Scripts\python.exe scripts\seed_local_demo.py
```

- **Email:** `demo.student@kharizent-demo.com`
- **Password:** `DemoPass#2026`

To remove the demo account cleanly later:
```powershell
$env:DATABASE_MODE="local"
.\.venv\Scripts\python.exe scripts\seed_local_demo.py --remove
```

---

## 14. Testing & Quality Assurance

### Run Automated Checks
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

### Verified Results (`2026-12-19`, Feature Freeze `v0.3`)

| Verification Layer | Method | Result |
| :--- | :--- | :--- |
| Backend static lint (`ruff`) | Automated local & CI | **PASS** (`All checks passed!`) |
| Backend suite (`python -m pytest -v`) | Automated local, no-`.env` CI simulation & CI #2 | **PASS** (`62 passed`, 6 third-party warnings) |
| Frontend static lint (`eslint .`) | Automated local & CI | **PASS** (`0 errors, 0 warnings`) |
| Frontend suite (`vitest run --run`) | Automated local & CI | **PASS** (`9 files / 30 tests passed`) |
| Frontend production build (`tsc -b && vite build`) | Automated local & CI | **PASS** |
| Live HTTP QA suite (`http://127.0.0.1:8000`) | Automated live API script | **PASS** (`25/25 checks`, Gemini `verified_live`, non-mutating ProofVault verified) |
| `BUG-30` Comparator manual regression | User-completed manual browser checks | **PASS** (`7/7 checks`: mixed `0h`, all `0h`, `#1/#1/#3` ties, negative, decimal `1.5h -> 2.333 pts/h`, blank, ProofVault integrity) |
| GitHub Actions CI #2 (`main`, commit `e59d6d6`) | User-verified signed-in GitHub browser | **SUCCESS** (`54s`) — preserves historical CI #1 (`0be853d`) failure & fix in [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md) |
| Visual screenshot collection | Isolated Playwright headless Chrome | **29** authentic UI screenshots + **1** PDF export render + **11** technical diagrams collected *(visual capture only, not comprehensive browser regression testing)* |
| Interactive Chrome DevTools MCP regression | Automated browser agent | **BLOCKED** (`DevToolsActivePort` unavailable on host) |

---

## 15. Security & Privacy

See [SECURITY.md](SECURITY.md) and [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md).

- **Credential Protection:** Argon2id password hashing; HS256 JWT access tokens (`30m`) with single-use rotating refresh tokens stored solely as SHA-256 hashes.
- **Authorization & Isolation:** Every user-owned query, mutation, and delete scopes strictly to `current_user.id`.
- **Database TLS:** Atlas `mongodb+srv://` connections enforce CA certificate verification via `certifi.where()`.
- **Upload & Execution Safety:** ResumeLens validates `.pdf`/`.docx` headers and `5 MB` limits. CodeArena disables arbitrary host-side execution (`execution_enabled: false`).
- **AI Consent:** Gemini executes server-side only when `ai_processing_consent` is enabled, isolating untrusted text inside structured delimiters.
- **Secret Hygiene:** Real `.env` files, keys, personal data, and generated archives are excluded via `.gitignore`.

---

## 16. Known Limitations

- **CodeArena is practice-only:** No arbitrary user Python code is executed on the FastAPI host; isolated container judging is future scope.
- **CodeArena Catalog Scope:** Ships **102 genuinely distinct, original, test-verified problems** (not 1,000+ filler items). Use `backend/scripts/import_codearena_problems.py` to validate and import licensed external packs.
- **Browser Regression Coverage:** Chrome DevTools MCP automation was blocked (`DevToolsActivePort` unavailable). Later isolated Playwright execution captured authentic screenshots for visual documentation, which does not substitute for full automated end-to-end browser regression testing.
- **Restart Test Scope:** Full stop/restart persistence test (`QA-24`) was not re-executed during the final pre-publication pass (healthy running servers were preserved untouched).
- **Gemini Free-Tier Variability:** Transient upstream `503`/timeout errors can occur; deterministic fallbacks ensure uninterrupted core functionality.
- **Legacy Items:** Preserved unused Atlas index (`NOTE-01`), truncated legacy resume preview manual review flag (`CLEANUP-01`), and local `backend/.env` reporting `APP_VERSION=0.1.0` (while `config.py` and `.env.example` are `0.3.0`).

---

## 17. Development Timeline

| Milestone | Date / Period | Key Deliverables |
| :--- | :--- | :--- |
| Foundation (`v0.1.0`) | 2026-12-15 | FastAPI backend, React Vite frontend, MongoDB persistence, auth, 17-module baseline & Digital Twin |
| Hardening & Integrity (`v0.2.0`) | 2026-12-15 – 2026-12-18 | Atlas resilience (`BUG-01`–`BUG-07`), Gemini retries (`BUG-08`), ResumeLens (`BUG-09`), ProofVault (`BUG-10`), RoleSync versioning (`BUG-11`–`BUG-13`), Assessment calibration (`BUG-14`) |
| Feature Freeze & Showcase (`v0.3.0`) | 2026-12-19 | Local/Atlas modes, CodeArena (102 + `BUG-27`–`BUG-29`), Copilot v2, InterviewLab v2 + audit, GrowthPulse anti-inflation, PathForge topo, 5-page PDF, Career Decision Comparator (`BUG-30` Closed `7/7`), GitHub Actions CI #2 (`e59d6d6` PASS), visual showcase & portfolio docs |

---

## 18. Project Report

The complete **48-page** finalized academic project report submitted to **Bannari Amman Institute of Technology** (B.E. Electronics and Communication Engineering) documents the system design, mathematical formulation, implementation details, experimental evaluation, testing evidence, and conclusions for **KHARIZENT AI v0.3**.

- **Document:** [KHARIZENT AI Final Project Report (PDF, 48 pages)](docs/KHARIZENT_AI_Final_Report.pdf)

---

## 19. Documentation Index

- **Report, Showcase & Release:** [Academic Project Report (PDF)](docs/KHARIZENT_AI_Final_Report.pdf) · [Application Showcase](docs/APPLICATION_SHOWCASE.md) · [Changelog](CHANGELOG.md) · [Security Policy](SECURITY.md) · [Contributing Guide](CONTRIBUTING.md)
- **Setup & Evaluation:** [Installation Guide](docs/INSTALLATION_GUIDE.md) · [User Guide](docs/USER_GUIDE.md) · [25-Step Demo Script](docs/DEMO_SCRIPT.md) · [Viva & Submission Guide](docs/VIVA_AND_SUBMISSION_GUIDE.md)
- **Architecture & Design:** [Product Requirements](docs/PRODUCT_REQUIREMENTS.md) · [System Architecture](docs/SYSTEM_ARCHITECTURE.md) · [Algorithms](docs/ALGORITHMS.md) · [API Specification](docs/API_SPECIFICATION.md) · [Database Schema](docs/DATABASE_SCHEMA.md) · [Design System](docs/DESIGN_SYSTEM.md) · [Decision Log](docs/DECISION_LOG.md) · [Project Novelty](docs/PROJECT_NOVELTY.md)
- **Quality & Security:** [Bug Report](docs/BUG_REPORT.md) · [Test Results](docs/TEST_RESULTS.md) · [QA Test Plan](docs/QA_TEST_PLAN.md) · [Functional Test Results](docs/FUNCTIONAL_TEST_RESULTS.md) · [Security & Privacy](docs/SECURITY_AND_PRIVACY.md) · [Development Tracker](docs/DEVELOPMENT_TRACKER.md)

---

*Developed by **Kharizma A**. No open-source license has been assigned pending owner approval.*
