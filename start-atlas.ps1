#Requires -Version 5.1
<#
.SYNOPSIS
  Optional launcher for MongoDB Atlas Cloud Mode (DATABASE_MODE=atlas) using credentials in backend\.env.
  Enforces TLS verification and checks Atlas connectivity before launching services.
#>
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host " KHARIZENT AI - Optional MongoDB Atlas Cloud Mode" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan

if (-not (Test-Path (Join-Path $BackendDir ".env"))) {
    Write-Host "[ERROR] backend\.env not found. Copy backend\.env.example to backend\.env and configure Atlas URI first." -ForegroundColor Red
    exit 1
}

$env:DATABASE_MODE = "atlas"
Push-Location $BackendDir
try {
    & $VenvPython "scripts\verify_external_services.py"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] MongoDB Atlas connectivity check failed. Check IP Access List / TLS or use .\start-local.ps1 instead." -ForegroundColor Red
        exit 1
    }
} finally {
    Pop-Location
}

if (-not (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath "powershell.exe" -ArgumentList @(
        "-NoExit",
        "-Command",
        "Set-Location '$BackendDir'; `$env:DATABASE_MODE='atlas'; & '$VenvPython' -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
    ) | Out-Null
} else {
    Write-Host "[INFO] Port 8000 already listening; keeping existing process." -ForegroundColor Yellow
}

if (-not (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath "powershell.exe" -ArgumentList @(
        "-NoExit",
        "-Command",
        "Set-Location '$FrontendDir'; npm.cmd run dev"
    ) | Out-Null
} else {
    Write-Host "[INFO] Port 5173 already listening; keeping existing process." -ForegroundColor Yellow
}

Write-Host "KHARIZENT AI launched in Atlas Mode -> http://localhost:5173" -ForegroundColor Green
