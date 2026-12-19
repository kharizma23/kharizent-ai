# Installation & Run Guide — KHARIZENT AI

## 1. Verified Prerequisites
- Windows (PowerShell 5.1) — also compatible with macOS/Linux manual commands
- Python `3.12.x`
- Node.js `22.x` & npm `10.x`
- Git `2.x`
- Local MongoDB Community Server `8.x` (primary academic demonstration database) **or** optional MongoDB Atlas cluster
- Optional Gemini API key (`GEMINI_MODEL=gemini-3.5-flash-lite`)

## 2. Backend Setup
Run from the repository root:

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
```

Configure `backend\.env` using safe local values:
- For **Local Mode (default):** `DATABASE_MODE=local`, `MONGODB_LOCAL_URI=mongodb://127.0.0.1:27017`, `MONGODB_DB_NAME=kharizent_ai`, and a strong random `JWT_SECRET_KEY`.
- For **Optional Gemini AI:** set `GEMINI_API_KEY` (leave blank to run fully in deterministic fallback mode).
- For **Optional MongoDB Atlas Cloud Mode:** set `DATABASE_MODE=atlas` and supply your Atlas SRV connection string in `MONGODB_URI` only inside `backend\.env`.

Never commit `backend\.env` or real credentials to version control.

Verify configured external services (optional):
```powershell
cd backend
.\.venv\Scripts\python.exe scripts\verify_external_services.py
```

## 3. Frontend Setup
Run from the repository root:

```powershell
cd frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

## 4. Explicit Database Modes & Running the Application (PowerShell 5.1)

KHARIZENT AI supports explicit `DATABASE_MODE` selection (`auto`, `local`, `atlas`) in `backend/app/core/config.py` so runtime execution never silently falls back between local and cloud databases.

### Option A — Local Demonstration Mode (Recommended)
Uses local MongoDB Community Server (`mongodb://127.0.0.1:27017`, Windows service `MongoDB`) while leaving `backend\.env` untouched:

```powershell
.\start-local.ps1
```

What `start-local.ps1` does:
1. Checks that Windows service `MongoDB` is running and pings `127.0.0.1:27017`.
2. Ensures all `20` idempotent MongoDB indexes.
3. Checks ports `8000` and `5173` safely without terminating unrelated processes.
4. Starts the FastAPI backend (`http://127.0.0.1:8000`) and React Vite frontend (`http://localhost:5173`).

Optional isolated local demo seed account (`demo.student@kharizent-demo.com` / `DemoPass#2026`; strictly localhost-only and preserves existing personal accounts):
```powershell
cd backend
$env:DATABASE_MODE="local"
.\.venv\Scripts\python.exe scripts\seed_local_demo.py
```

To stop only the launcher-started backend and frontend processes:
```powershell
.\stop-local.ps1
```

### Option B — MongoDB Atlas Cloud Mode (Optional)
Requires a whitelisted public IPv4 address under **Atlas → Security → Network Access → IP Access List**. TLS CA verification (`certifi`) is always enforced and never disabled:

```powershell
.\start-atlas.ps1
```

### Option C — Manual Startup
**Terminal 1 (Backend — Local Mode):**
```powershell
cd backend
$env:DATABASE_MODE="local"
$env:MONGODB_LOCAL_URI="mongodb://127.0.0.1:27017"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 (Frontend):**
```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173`. FastAPI OpenAPI docs are available at `http://127.0.0.1:8000/docs`, and health diagnostics at `http://127.0.0.1:8000/api/v1/health`.

## 5. MongoDB Atlas Network Access & Resilience Notes
If using Atlas on dynamic home/campus/hotspot IP addresses, add your current public IPv4 under **Network Access → Add Current IP Address** if TLS handshakes time out (`ServerSelectionTimeoutError`). Avoid leaving unrestricted `0.0.0.0/0` open in production. The backend automatically handles transient outages with bounded retries (`execute_with_retry`), stale-pool reset, and clean HTTP `503` responses (`database_unavailable`).

## 6. Maintenance & Data-Integrity Scripts
- **Validate & Import External Licensed CodeArena Problem Packs (dry-run by default):**
  ```powershell
  cd backend
  $env:DATABASE_MODE="local"
  .\.venv\Scripts\python.exe scripts\import_codearena_problems.py --input pack.json
  # Persist valid unique problems into MongoDB codearena_custom_problems:
  .\.venv\Scripts\python.exe scripts\import_codearena_problems.py --input pack.json --apply
  ```
- **Auditable Historical InterviewLab Integrity Audit (non-destructive; dry-run by default):**
  ```powershell
  cd backend
  $env:DATABASE_MODE="local"
  .\.venv\Scripts\python.exe scripts\audit_and_correct_interviews.py
  ```
- **CodeArena Built-in Problem Bank Verification:**
  Executed automatically inside `pytest` (`tests/test_final_hardening.py` and `tests/test_codearena_corrections.py`).
