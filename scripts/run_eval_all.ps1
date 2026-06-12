# Full eval pipeline: check -> prepare (optional) -> run all suites
param(
    [switch]$Prepare,
    [int]$Limit = 0
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$Root = (Join-Path $PSScriptRoot "..")
Set-Location $Root

$Py = if (Test-Path "C:\Python314\python.exe") { "C:\Python314\python.exe" } else { "python" }

if ($Prepare) {
    $args = @("$Py", "scripts/prepare_eval.py")
    if ($Limit -gt 0) { $args += "--limit", $Limit }
    & @args
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

& $Py scripts/check_eval_ready.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "Eval not ready. Fill .env keys and run: .\scripts\run_eval_all.ps1 -Prepare" -ForegroundColor Yellow
    exit $LASTEXITCODE
}

& $Py scripts/run_eval.py --suite all
exit $LASTEXITCODE
