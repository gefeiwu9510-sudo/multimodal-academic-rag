# Hybrid dev: Docker Qdrant + local API + local frontend
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$Root = (Join-Path $PSScriptRoot "..")
Set-Location $Root

if (-not (Test-Path ".env")) {
    Write-Host "Missing .env — copy .env.example to .env and fill in API keys." -ForegroundColor Yellow
    exit 1
}

Write-Host "Starting Qdrant (Docker)..." -ForegroundColor Cyan
docker compose up -d qdrant

$BackendCmd = "Set-Location '$Root\backend'; py -3.14 -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
$FrontendCmd = "Set-Location '$Root\frontend'; npm run dev"

Write-Host "Starting backend (new window)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCmd

Write-Host "Starting frontend (new window)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", $FrontendCmd

Write-Host ""
Write-Host "Hybrid dev running:" -ForegroundColor Green
Write-Host "  Qdrant   http://localhost:6333  (Docker)"
Write-Host "  API      http://localhost:8000/health"
Write-Host "  Frontend http://localhost:5173"
Write-Host ""
Write-Host "Stop Qdrant: docker compose down" -ForegroundColor DarkGray
