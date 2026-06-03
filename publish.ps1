# Запуск API + публичная ссылка (Cloudflare Quick Tunnel)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) { python -m venv .venv }
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -q
python -m playwright install chromium 2>$null

if (-not (Test-Path ".env")) { Copy-Item .env.example .env }

$env:PYTHONPATH = $PSScriptRoot
$port = 8000

# Освободить порт
Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue |
  ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
Start-Sleep 1

Write-Host "Starting API on http://127.0.0.1:$port ..."
Start-Process -WindowStyle Hidden -FilePath ".\.venv\Scripts\uvicorn.exe" `
  -ArgumentList "app.main:app","--host","127.0.0.1","--port",$port `
  -WorkingDirectory $PSScriptRoot

Start-Sleep 4
try {
  $health = Invoke-RestMethod -Uri "http://127.0.0.1:$port/health" -TimeoutSec 10
  Write-Host "Health: api_version=$($health.api_version) accepts_query=$($health.accepts_query_field)"
} catch {
  Write-Host "API not ready yet — open http://127.0.0.1:$port in a few seconds"
}

$cfExe = $null
$cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
if ($cmd) { $cfExe = $cmd.Source }
if (-not $cfExe) {
  foreach ($p in @(
    "${env:ProgramFiles}\Cloudflare\cloudflared\cloudflared.exe",
    "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe",
    "$env:LOCALAPPDATA\Microsoft\WinGet\Links\cloudflared.exe"
  )) {
    if (Test-Path $p) { $cfExe = $p; break }
  }
}
if (-not $cfExe) {
  $found = Get-ChildItem -Path "${env:ProgramFiles}","${env:LOCALAPPDATA}" -Filter "cloudflared.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($found) { $cfExe = $found.FullName }
}

if (-not $cfExe) {
  Write-Host ""
  Write-Host "Локально:  http://127.0.0.1:$port"
  Write-Host "Публично:  winget install Cloudflare.cloudflared  затем снова .\publish.ps1"
  Write-Host "Или:       задеплойте на Render — см. README.md"
  Start-Process "http://127.0.0.1:$port"
  exit 0
}

$log = Join-Path $env:TEMP "cf-vibe.log"
Remove-Item $log -ErrorAction SilentlyContinue
Write-Host "cloudflared: $cfExe"
Start-Process -WindowStyle Hidden -FilePath $cfExe `
  -ArgumentList "tunnel","--url","http://127.0.0.1:$port","--logfile",$log

$url = $null
for ($i = 0; $i -lt 35; $i++) {
  Start-Sleep 1
  if (Test-Path $log) {
    $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
    if ($m) { $url = $m.Matches[0].Value; break }
  }
}

if ($url) {
  Write-Host ""
  Write-Host "Публичная ссылка: $url"
  $url | Set-Content -Path "PUBLIC_URL.txt" -Encoding utf8NoBOM
  Start-Process $url
} else {
  Write-Host "Туннель запускается… Локально: http://127.0.0.1:$port"
  Start-Process "http://127.0.0.1:$port"
}
