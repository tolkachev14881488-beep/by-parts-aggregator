# Local start (Windows)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -q
python -m playwright install chromium
if (-not (Test-Path ".env")) {
    Copy-Item .env.example .env
}
$env:PYTHONPATH = $PSScriptRoot
$on8000 = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($on8000) {
    Write-Host "Port 8000 is busy — stop the old server (Ctrl+C in its terminal), then run .\run.ps1 again."
}
Write-Host "Open http://127.0.0.1:8000"
Write-Host "Check http://127.0.0.1:8000/health — must show api_version: 2"
Write-Host "First search may take 1-2 min (Playwright opens store sites)."
& .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
