# Hybrid dev: Docker Qdrant + local API + local frontend
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$Root = (Join-Path $PSScriptRoot "..")
Set-Location $Root

# Refresh PATH so newly installed Node.js is visible in spawned windows
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
            [System.Environment]::GetEnvironmentVariable("Path", "User")

if (-not (Test-Path ".env")) {
    Write-Host "Missing .env — copy .env.example to .env and fill in API keys." -ForegroundColor Yellow
    exit 1
}

$MineruExe = Join-Path $Root ".venv-mineru\Scripts\mineru.exe"
if (-not (Test-Path $MineruExe)) {
    Write-Host "WARN: .venv-mineru not found — run .\scripts\setup_mineru.ps1 (PARSER=mineru)" -ForegroundColor Yellow
}

Write-Host "Starting Qdrant (Docker)..." -ForegroundColor Cyan
docker compose up -d qdrant

$Python = if (Get-Command py -ErrorAction SilentlyContinue) { "py -3.14" }
          elseif (Test-Path "C:\Python314\python.exe") { "C:\Python314\python.exe" }
          else { "python" }
$BackendCmd = "Set-Location '$Root\backend'; $Python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
$Npm = if (Get-Command npm -ErrorAction SilentlyContinue) { "npm" }
       elseif (Test-Path "C:\Program Files\nodejs\npm.cmd") { "& 'C:\Program Files\nodejs\npm.cmd'" }
       else { "npm" }
$FrontendCmd = "Set-Location '$Root\frontend'; $Npm run dev -- --host 127.0.0.1"

Write-Host "Starting backend (new window)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCmd

Write-Host "Starting frontend (new window)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", $FrontendCmd

Write-Host ""
Write-Host "Hybrid dev running:" -ForegroundColor Green
Write-Host "  Qdrant   http://localhost:6333  (Docker)"
Write-Host "  API      http://localhost:8000/health"
Write-Host "  Frontend http://localhost:5173"
Write-Host "  LLM      DeepSeek-V3 (default, LLM_PROVIDER=deepseek)"
Write-Host ""
Write-Host "Stop Qdrant: docker compose down" -ForegroundColor DarkGray
