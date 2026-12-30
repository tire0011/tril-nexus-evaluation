# Phase 9 - Adaptive knowledge selection, cross-domain transfer, revision, TRIL contribution
# Read-only w.r.t. upstream; no external LLM; CPU-only. Reuses phase8_lib + native VM (nexus015g).
# Requires: venv-engine (Python 3.11.9) with cvc5 1.5.0, stitch-core 0.1.25, psutil;
#           repo/tril-nexus-phase6 (upstream source clone, commit 06fea294).
param(
    [string]$Out    = "experiment/PHASE9-ADAPTIVE-LEARNING-R1",
    [string]$Python = "venv-engine/Scripts/python.exe"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root

Write-Host "== Phase 9 adaptive knowledge selection / transfer / revision ==" -ForegroundColor Cyan

Write-Host "`n-- [0/6] verify deps --" -ForegroundColor Cyan
& $Python -B -c "import cvc5, stitch_core, psutil; print('deps ok')"
if ($LASTEXITCODE -ne 0) { Write-Host "Missing deps" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [1/6] Sec2/4 adaptive selection + scalability (hard subprocess timeouts) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase9_select.py")
if ($LASTEXITCODE -ne 0) { Write-Host "select FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [2/6] Sec2/4 continual-learning aux (growing library, persistence) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase9_adaptive.py")
if ($LASTEXITCODE -ne 0) { Write-Host "adaptive FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [3/6] Sec5 knowledge revision (JTMS-inspired) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase9_revision.py")
if ($LASTEXITCODE -ne 0) { Write-Host "revision FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [4/6] Sec3 cross-domain transfer (multivar/conditional/BV) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase9_crossdomain.py")
if ($LASTEXITCODE -ne 0) { Write-Host "crossdomain FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [5/6] Sec6 TRIL contribution (native vs Python vs cvc5) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase9_tril_contribution.py")
if ($LASTEXITCODE -ne 0) { Write-Host "tril-contribution FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n-- [6/6] consolidate results --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "consolidate_phase9.py")
if ($LASTEXITCODE -ne 0) { Write-Host "consolidation FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n== Phase 9 complete (committed locally; NOT pushed) ==" -ForegroundColor Green
Write-Host "  PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md / PHASE9-CROSS-DOMAIN-TRANSFER.md / PHASE9-KNOWLEDGE-REVISION.md"
Write-Host "  results/phase9-results.json, results/phase9-evidence.jsonl"
Write-Host "  experiment/PHASE9-ADAPTIVE-LEARNING-R1/"
