# Public URL via Cloudflare Quick Tunnel (no account) + local API
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) { python -m venv .venv }
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -q
python -m playwright install chromium 2>$null

if (-not (Test-Path ".env")) { Copy-Item .env.example .env }

$port = 8000
try {
  (Invoke-WebRequest -Uri "http://127.0.0.1:$port/health" -UseBasicParsing -TimeoutSec 2) | Out-Null
  Write-Host "API already running on port $port"
} catch {
  Start-Process -WindowStyle Hidden python -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port",$port
  Start-Sleep 3
}

$cf = Get-Command cloudflared -ErrorAction SilentlyContinue
if (-not $cf -and (Test-Path "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe")) {
  $cf = Get-Item "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe"
}
if (-not $cf) {
  Write-Host "Install cloudflared: winget install Cloudflare.cloudflared"
  Write-Host "Local only: http://127.0.0.1:$port"
  Start-Process "http://127.0.0.1:$port"
  exit
}

Write-Host "Starting public tunnel..."
$log = Join-Path $env:TEMP "cf-tunnel-vibe.log"
Remove-Item $log -ErrorAction SilentlyContinue
Start-Process -WindowStyle Hidden -FilePath $cf.Source -ArgumentList "tunnel","--url","http://127.0.0.1:$port","--logfile",$log

$url = $null
for ($i = 0; $i -lt 30; $i++) {
  Start-Sleep 1
  if (Test-Path $log) {
    $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
    if ($m) { $url = $m.Matches[0].Value; break }
  }
}

if ($url) {
  Write-Host "Public URL: $url"
  $url | Set-Content -Path "PUBLIC_URL.txt" -Encoding utf8
  Start-Process $url
} else {
  Write-Host "Tunnel starting... open $log or use http://127.0.0.1:$port"
  Start-Process "http://127.0.0.1:$port"
}
