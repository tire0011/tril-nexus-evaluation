# Phase 6 — Independent Native Cognitive Learning evaluation (reproducible)
# Tested upstream revision: 06fea2940a991c0231ee3426b346e583097cd8bc
# Read-only w.r.t. upstream; no external LLM; no integrity-gate bypass; no sealed-exam access.
# Requires: venv-engine (Python 3.11.9) prepared by scripts/07-run-task3-engine.ps1,
#           and a source clone of the upstream repo at repo/tril-nexus-phase6 (commit 06fea294).
# NOTE: bulk Git-LFS binary pull is NOT required for the executed probes (pure-Python native VM).
param(
    [string]$Repo = "repo/tril-nexus-phase6",
    [string]$Out  = "experiment/PHASE6-NATIVE-BASELINE-R1",
    [string]$Python = "venv-engine/Scripts/python.exe"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root

Write-Host "== Phase 6 native cognitive-learning evaluation ==" -ForegroundColor Cyan
Write-Host "Repo: $Repo"; Write-Host "Out: $Out"

# 0. Record tested revision
$commit = git -C $Repo rev-parse HEAD
Write-Host "Tested revision: $commit" -ForegroundColor Yellow

# 1. Native formal VM self-test (pure Python; no LFS needed)
Write-Host "`n-- [1/4] nexus015g native VM self-test --" -ForegroundColor Cyan
& $Python -B (Join-Path $Repo "nexus015g.py") --self-test
if ($LASTEXITCODE -ne 0) { Write-Host "self-test FAILED" -ForegroundColor Red; exit 1 }

# 2. Independent behavioral probe (independent fixtures; isolated memory)
Write-Host "`n-- [2/4] independent native behavioral probe --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase6_native_probe.py") --repo $Repo --out $Out
if ($LASTEXITCODE -ne 0) { Write-Host "probe FAILED" -ForegroundColor Red; exit 1 }

# 3. Scalability probe (native competency store, N=10/100/1000/10000)
Write-Host "`n-- [3/4] scalability probe --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase6_scalability_probe.py") --repo $Repo --out $Out --sizes 10 100 1000 10000
if ($LASTEXITCODE -ne 0) { Write-Host "scalability FAILED" -ForegroundColor Red; exit 1 }

# 4. Consolidate into results/
Write-Host "`n-- [4/4] consolidate results --" -ForegroundColor Cyan
& $Python -B "harness/consolidate_phase6.py"
if ($LASTEXITCODE -ne 0) { Write-Host "consolidation FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n== Phase 6 complete. Deliverables: ==" -ForegroundColor Green
Write-Host "  PHASE6-NATIVE-COGNITIVE-LEARNING.md"
Write-Host "  PHASE6-ARCHITECTURE-ATTRIBUTION.md"
Write-Host "  PHASE6-SCALABILITY.md"
Write-Host "  PHASE7-RESEARCH-PROPOSAL.md"
Write-Host "  PHASE6-ARCHITECTURE-DIAGRAM.md"
Write-Host "  results/phase6-results.json, phase6-evidence.jsonl, phase6-scalability.json"
Write-Host "  experiment/PHASE6-NATIVE-BASELINE-R1/"
