# Install MinerU in project-local Python 3.12 venv (.venv-mineru)
# MinerU requires Python 3.10–3.13 (not 3.14).

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$Root = (Join-Path $PSScriptRoot "..")
Set-Location $Root

$Py314 = "C:\Python314\python.exe"
if (-not (Test-Path $Py314)) {
    Write-Host "Need Python 3.14+ at C:\Python314\python.exe to bootstrap uv." -ForegroundColor Red
    exit 1
}

Write-Host "Installing uv (if needed)..." -ForegroundColor Cyan
& $Py314 -m pip install uv -q

$env:PATH = "$env:USERPROFILE\.local\bin;$env:PATH"
Write-Host "Installing Python 3.12 via uv..." -ForegroundColor Cyan
& $Py314 -m uv python install 3.12

Write-Host "Creating .venv-mineru..." -ForegroundColor Cyan
& $Py314 -m uv venv .venv-mineru --python 3.12

Write-Host "Installing mineru[pipeline] + six..." -ForegroundColor Cyan
& $Py314 -m uv pip install --python .venv-mineru "mineru[pipeline]" six

Write-Host ""
Write-Host "MinerU ready:" -ForegroundColor Green
Write-Host "  .\.venv-mineru\Scripts\mineru.exe --help"
Write-Host ""
Write-Host "Run spike:" -ForegroundColor Green
Write-Host "  C:\Python314\python.exe scripts\parser_spike.py --parsers mineru"
Write-Host ""
Write-Host "Windows tip: HF_HUB_DISABLE_SYMLINKS=1 and MINERU_FORMULA_ENABLE=false are set by mineru_backend." -ForegroundColor DarkGray
