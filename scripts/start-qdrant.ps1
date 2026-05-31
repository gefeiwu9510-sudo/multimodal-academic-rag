# Start Qdrant in Docker (hybrid dev)
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

Write-Host "Starting Qdrant (Docker)..." -ForegroundColor Cyan
docker compose up -d qdrant

Write-Host ""
Write-Host "Qdrant: http://localhost:6333" -ForegroundColor Green
Write-Host "Stop with: docker compose down" -ForegroundColor DarkGray
