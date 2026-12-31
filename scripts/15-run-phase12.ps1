# Phase 12 - semantic grounding vs formal synthesis (A) and Gate 0 chunking audit (B).
# Read-only with respect to upstream. No external LLM, no commit, no push, no upstream comments.
# Reuses the read-only pinned source clone and Python environment from the local evaluation
# root. Absolute local paths are intentionally NOT stored in this repo: pass -TrilSrc and
# -EnginePython (or set PHASE12_EVAL_ROOT) pointing at your local evaluation checkout.
param(
    [string]$Out = "experiment/PHASE12-SEMANTIC-GROUNDING-R1",
    [string]$EnginePython = "",
    [string]$TrilSrc = "",
    [string]$ExpectedRevision = "d4a53b14714d93a7deb8ae14088c5ec6c57d5215",
    [switch]$SkipHoldout
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root
if (-not $TrilSrc -and $env:PHASE12_EVAL_ROOT) {
    $TrilSrc = Join-Path $env:PHASE12_EVAL_ROOT "repo/tril-nexus-phase11-src"
}
if (-not $EnginePython -and $env:PHASE12_EVAL_ROOT) {
    $EnginePython = Join-Path $env:PHASE12_EVAL_ROOT "venv-engine/Scripts/python.exe"
}
if (-not $TrilSrc -or -not $EnginePython) {
    throw "pass -TrilSrc and -EnginePython (or set PHASE12_EVAL_ROOT) pointing at your local evaluation checkout"
}
$env:PHASE12_TRIL_SRC = $TrilSrc
$env:PYTHONDONTWRITEBYTECODE = "1"
$RunId = [guid]::NewGuid().ToString("N")
$env:PHASE12_RUN_ID = $RunId

$actual = (git -C $TrilSrc rev-parse HEAD).Trim()
if ($actual -ne $ExpectedRevision) {
    throw "Pinned source revision mismatch: expected $ExpectedRevision, got $actual"
}
$status = (git -C $TrilSrc status --porcelain) -join "`n"
if ($status.Trim()) { throw "Pinned source clone is not clean: $status" }
Write-Host "Pinned source verified at $ExpectedRevision (clean)" -ForegroundColor Green

Write-Host "== Phase 12 (run $RunId) ==" -ForegroundColor Cyan

& $EnginePython -B "$Out/phase12_runtime_audit.py"
if ($LASTEXITCODE -ne 0) { throw "runtime audit failed" }

& $EnginePython -B "$Out/phase12_gate0_audit.py"
if ($LASTEXITCODE -ne 0) { throw "gate0 audit failed" }

& $EnginePython -B "$Out/phase12_fixtures.py" "$Out/fixtures"
if ($LASTEXITCODE -ne 0) { throw "fixture generation failed" }

# Dev split: harness validation only (preregistration freeze happens before holdout).
& $EnginePython -B "$Out/phase12_arms.py" dev
if ($LASTEXITCODE -ne 0) { throw "dev arm run failed" }

if (-not $SkipHoldout) {
    # NOTE: run only after PREREGISTRATION.md + fixtures are committed (freeze).
    & $EnginePython -B "$Out/phase12_arms.py" holdout --shuffle-control
    if ($LASTEXITCODE -ne 0) { throw "holdout arm run failed" }
}

& $EnginePython -B "$Out/phase12_consolidate.py"
if ($LASTEXITCODE -ne 0) { throw "consolidation failed" }

Write-Host "Phase 12 complete. Results: results/phase12-results.json, results/phase12-evidence.jsonl" -ForegroundColor Green
