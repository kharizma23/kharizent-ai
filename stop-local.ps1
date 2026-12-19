#Requires -Version 5.1
<#
.SYNOPSIS
  Safely stops only KHARIZENT AI launcher shells recorded in .kharizent_local_pids.json.
  Never terminates unrelated system processes or MongoDB service.
#>
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $RootDir ".kharizent_local_pids.json"

if (-not (Test-Path $PidFile)) {
    Write-Host "[INFO] No tracked launcher processes found ($PidFile absent)." -ForegroundColor Yellow
    exit 0
}

try {
    $data = Get-Content -Path $PidFile -Raw | ConvertFrom-Json
    foreach ($prop in @("backend_shell_pid", "frontend_shell_pid")) {
        $pidVal = $data.$prop
        if ($pidVal) {
            $proc = Get-Process -Id $pidVal -ErrorAction SilentlyContinue
            if ($proc) {
                Stop-Process -Id $pidVal -Force -ErrorAction SilentlyContinue
                Write-Host "[OK] Stopped KHARIZENT launcher shell PID $pidVal ($prop)." -ForegroundColor Green
            }
        }
    }
} finally {
    Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
}
