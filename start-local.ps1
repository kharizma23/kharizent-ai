#Requires -Version 5.1
<#
.SYNOPSIS
  Starts KHARIZENT AI in safe Local Demonstration Mode using MongoDB Community Server (127.0.0.1:27017).
  Preserves backend\.env untouched and never terminates unrelated processes.
#>
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$PidFile = Join-Path $RootDir ".kharizent_local_pids.json"

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host " KHARIZENT AI - Local Demonstration Mode Launcher" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan

if (-not (Test-Path $VenvPython)) {
    Write-Host "[ERROR] Backend Python virtual environment not found at: $VenvPython" -ForegroundColor Red
    Write-Host "Run: cd backend; python -m venv .venv; .\.venv\Scripts\pip.exe install -r requirements.txt"
    exit 1
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[ERROR] Frontend dependencies not installed. Run: cd frontend; npm.cmd install" -ForegroundColor Red
    exit 1
}

# 1. Check local MongoDB Windows service
$mongoSvc = Get-Service -Name "MongoDB" -ErrorAction SilentlyContinue
if ($null -eq $mongoSvc) {
    Write-Host "[WARNING] Windows service 'MongoDB' was not found by name; verifying direct TCP connectivity..." -ForegroundColor Yellow
} elseif ($mongoSvc.Status -ne "Running") {
    Write-Host "[INFO] Starting local MongoDB service..." -ForegroundColor Yellow
    try {
        Start-Service -Name "MongoDB"
        Start-Sleep -Seconds 2
    } catch {
        Write-Host "[ERROR] Could not start Windows service 'MongoDB'. Start it from Services (services.msc) as Administrator and retry." -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[OK] Windows MongoDB service is Running." -ForegroundColor Green
}

# 2. Set explicit local mode environment variables for this launcher session only (.env remains untouched)
$env:DATABASE_MODE = "local"
$env:MONGODB_LOCAL_URI = "mongodb://127.0.0.1:27017"
if (-not $env:MONGODB_DB_NAME) {
    $env:MONGODB_DB_NAME = "kharizent_ai"
}

# 3. Verify local MongoDB connectivity & initialize all 18 indexes
Write-Host "[INFO] Verifying local MongoDB ping and indexes..." -ForegroundColor Gray
Push-Location $BackendDir
try {
    $verifyPy = "from app.core.config import get_settings; from app.database.mongodb import MongoDBManager; get_settings.cache_clear(); s = get_settings(); h = MongoDBManager(s).check_health(); print(f'[DB] mode={h.mode} status={h.status} db={h.database_name} msg={h.message}'); raise SystemExit(0 if h.connected else 1)"
    & $VenvPython -c $verifyPy
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Local MongoDB at mongodb://127.0.0.1:27017 is unreachable." -ForegroundColor Red
        Write-Host "Ensure MongoDB Community Server is running locally and retry." -ForegroundColor Yellow
        exit 1
    }
    $idxPy = "from app.core.config import get_settings; from app.database.mongodb import MongoDBManager; s = get_settings(); idx = MongoDBManager.ensure_indexes(s); print(f'[DB Indexes] total={len(idx)} status=ensured')"
    & $VenvPython -c $idxPy
} finally {
    Pop-Location
}

# 4. Safe port checks (never terminate existing unrelated processes)
$backendInUse = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
$frontendInUse = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue

$backendPid = $null
$frontendPid = $null

if ($backendInUse) {
    Write-Host "[INFO] Port 8000 is already listening (existing process preserved)." -ForegroundColor Yellow
} else {
    Write-Host "[INFO] Starting FastAPI backend on http://127.0.0.1:8000 (DATABASE_MODE=local)..." -ForegroundColor Green
    $backendProc = Start-Process -FilePath "powershell.exe" -ArgumentList @(
        "-NoExit",
        "-Command",
        "Set-Location '$BackendDir'; `$env:DATABASE_MODE='local'; `$env:MONGODB_LOCAL_URI='mongodb://127.0.0.1:27017'; & '$VenvPython' -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
    ) -PassThru
    $backendPid = $backendProc.Id
}

if ($frontendInUse) {
    Write-Host "[INFO] Port 5173 is already listening (existing process preserved)." -ForegroundColor Yellow
} else {
    Write-Host "[INFO] Starting React frontend on http://localhost:5173 ..." -ForegroundColor Green
    $frontendProc = Start-Process -FilePath "powershell.exe" -ArgumentList @(
        "-NoExit",
        "-Command",
        "Set-Location '$FrontendDir'; npm.cmd run dev"
    ) -PassThru
    $frontendPid = $frontendProc.Id
}

if ($backendPid -or $frontendPid) {
    @{
        backend_shell_pid = $backendPid
        frontend_shell_pid = $frontendPid
        started_at = (Get-Date).ToString("o")
        mode = "local"
    } | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8
}

Write-Host ""
Write-Host "KHARIZENT AI is launching in Local Demonstration Mode." -ForegroundColor Cyan
Write-Host "  Frontend App : http://localhost:5173" -ForegroundColor White
Write-Host "  Backend API  : http://127.0.0.1:8000" -ForegroundColor White
Write-Host "  API Docs     : http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "  Health Check : http://127.0.0.1:8000/api/v1/health" -ForegroundColor White
Write-Host "Note: backend\.env was NOT modified. Use .\stop-local.ps1 to stop launched windows cleanly." -ForegroundColor Gray
