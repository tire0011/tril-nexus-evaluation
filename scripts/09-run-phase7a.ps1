# Phase 7A - Native HRL Frontier causal-contribution evaluation (reproducible)
# Central question: does the learned HRL Frontier beat classical BFS/heuristics/random?
# Read-only w.r.t. upstream; frozen hash-verified checkpoints; no external LLM; CPU-only.
# Requires: venv-engine (Python 3.11.9) and a clone WITH the frozen Frontier checkpoints,
#           e.g. repo/tril-nexus-fresh-9f7b6c4 (commit 9f7b6c4; source identical to 06fea294
#           for nexus039_frontier_core.py / nexus009.py). No bulk LFS pull needed.
param(
    [string]$Repo = "repo/tril-nexus-fresh-9f7b6c4",
    [string]$Out  = "experiment/PHASE7A-HRL-CAUSAL-R1",
    [string]$Python = "venv-engine/Scripts/python.exe",
    [int]$GraphsPerCell = 4,
    [int]$Seed = 7001
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root

Write-Host "== Phase 7A HRL causal-contribution evaluation ==" -ForegroundColor Cyan
Write-Host "Repo (checkpoints): $Repo"; Write-Host "Out: $Out"

# 0. Verify the frozen checkpoint hashes against nexus009_reference.json before running
Write-Host "`n-- [0/4] verify frozen checkpoint provenance --" -ForegroundColor Cyan
& $Python -B -c "import json,hashlib,pathlib; r=pathlib.Path('$Repo'); ref=json.loads((r/'nexus009_reference.json').read_text())['checkpoints']; paths={'core':'runs/NEXUS-007/replay/selected.pt','head':'runs/NEXUS-005R7/frontier_deep/selected.pt','controller':'runs/NEXUS-006/controller.pt','verifier':'runs/NEXUS-008/verifier.pt'}; ok=True
for k,p in paths.items():
    h=hashlib.sha256((r/p).read_bytes()).hexdigest(); m=(h==ref[k]); ok=ok and m; print(('PASS' if m else 'FAIL'),k,h)
raise SystemExit(0 if ok else 1)"
if ($LASTEXITCODE -ne 0) { Write-Host "checkpoint provenance FAILED" -ForegroundColor Red; exit 1 }

# 1. Smoke test: engine loads and computes correct distances on a tiny graph
Write-Host "`n-- [1/4] Frontier engine smoke test --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "smoke_frontier.py") (Resolve-Path $Repo)
if ($LASTEXITCODE -ne 0) { Write-Host "smoke test FAILED" -ForegroundColor Red; exit 1 }

# 2. Main causal harness (answer-free fixtures; Frontier vs BFS vs heuristic vs random)
Write-Host "`n-- [2/4] causal harness (seed $Seed) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase7a_hrl_causal.py") --repo $Repo --out $Out --graphs-per-cell $GraphsPerCell --seed $Seed
if ($LASTEXITCODE -ne 0) { Write-Host "causal harness FAILED" -ForegroundColor Red; exit 1 }

# 3. Second independent seed (robustness / statistical uncertainty)
Write-Host "`n-- [3/4] robustness seed 7002 --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase7a_hrl_causal.py") --repo $Repo --out (Join-Path $Out "seed7002") --graphs-per-cell $GraphsPerCell --seed 7002
if ($LASTEXITCODE -ne 0) { Write-Host "seed 7002 FAILED" -ForegroundColor Red; exit 1 }

# 4. Consolidate into results/
Write-Host "`n-- [4/4] consolidate results --" -ForegroundColor Cyan
& $Python -B "harness/consolidate_phase7a.py"
if ($LASTEXITCODE -ne 0) { Write-Host "consolidation FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n== Phase 7A complete. Deliverables: ==" -ForegroundColor Green
Write-Host "  PHASE7A-HRL-CAUSAL-EVALUATION.md"
Write-Host "  PHASE7A-ARTIFACT-REQUIREMENTS.md"
Write-Host "  PHASE7B-NATIVE-LEARNING-PROPOSAL.md"
Write-Host "  results/phase7a-results.json, results/phase7a-evidence.jsonl"
Write-Host "  experiment/PHASE7A-HRL-CAUSAL-R1/"
