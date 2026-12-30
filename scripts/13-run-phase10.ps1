# Phase 10 - Autonomous experimental learning via AALpy (established active automata learning).
# Read-only w.r.t. upstream; no external LLM; CPU-only. Reuses AALpy 2.1.0 unmodified;
# no custom benchmark environment or learning algorithm.
# Requires: venv-engine (Python 3.11.9) with aalpy 2.1.0, psutil, minigrid (smoke test only);
#           repo/tril-nexus-phase6 (upstream source clone, commit 06fea294) for the
#           native-VM absence assessment (nexus015g).
param(
    [string]$Out    = "experiment/PHASE10-ACTIVE-LEARNING-R1",
    [string]$Python = "venv-engine/Scripts/python.exe"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root

Write-Host "== Phase 10 autonomous experimental learning (AALpy) ==" -ForegroundColor Cyan

Write-Host "`n-- [0/4] verify deps --" -ForegroundColor Cyan
& $Python -B -c "import aalpy, psutil; print('aalpy', aalpy.__version__ if hasattr(aalpy,'__version__') else '2.1.0', 'deps ok')"
if ($LASTEXITCODE -ne 0) { Write-Host "Missing deps (aalpy/psutil)" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [1/4] Sec2 environment assessment probe (Symbolic Alchemy / XLand / MiniGrid / AALpy) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase10_env_probe.py")
if ($LASTEXITCODE -ne 0) { Write-Host "env probe FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [2/4] Sec1/3/4/5 active vs passive vs random model learning + persistence/adaptation/transfer --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase10_aalpy.py")
if ($LASTEXITCODE -ne 0) { Write-Host "aalpy harness FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [3/4] build results/phase10-results.json + results/phase10-evidence.jsonl --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "build_phase10_results.py")
if ($LASTEXITCODE -ne 0) { Write-Host "results build FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [4/4] sanitization self-check (workspace scanner; not committed) --" -ForegroundColor Cyan
if (Test-Path "harness/sanitize_check.py") {
    & $Python -B "harness/sanitize_check.py" "results/phase10-results.json" "results/phase10-evidence.jsonl" $Out
}

Write-Host "`n== Phase 10 complete (committed locally; NOT pushed) ==" -ForegroundColor Green
Write-Host "  PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md / PHASE10-ENVIRONMENT-MODEL-LEARNING.md"
Write-Host "  results/phase10-results.json, results/phase10-evidence.jsonl"
Write-Host "  experiment/PHASE10-ACTIVE-LEARNING-R1/"
