# Phase 7B - Established benchmarks (SyGuS synthesis on native VM) + DreamCoder assessment
# Read-only w.r.t. upstream and external repos; no external LLM; CPU-only.
# Requires:
#   - venv-engine (Python 3.11.9)
#   - repo/tril-nexus-phase6 (upstream source clone, commit 06fea294; NEXUS-120/*.py restored from git objects)
#   - external/sygus-benchmarks (github.com/SyGuS-Org/benchmarks clone)
#   - external/dreamcoder-ec (github.com/ellisk42/ec clone) [assessment only]
param(
    [string]$Repo = "repo/tril-nexus-phase6",
    [string]$SyGuS = "external/sygus-benchmarks",
    [string]$Out  = "experiment/PHASE7B-SYGUS-R1",
    [string]$Python = "venv-engine/Scripts/python.exe"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root

Write-Host "== Phase 7B established-benchmarks evaluation ==" -ForegroundColor Cyan

# 0. Ensure NEXUS-120 source files are restored from git objects (working tree may be incomplete)
Write-Host "`n-- [0/3] restore NEXUS-120 source from git objects --" -ForegroundColor Cyan
git -C $Repo checkout HEAD -- NEXUS-120/synth120.py NEXUS-120/tasks120.py NEXUS-120/run.py 2>&1 | Out-Null

# 1. SyGuS synthesis benchmark on native VM (arms A-exec / A-synth / B / C)
Write-Host "`n-- [1/3] SyGuS synthesis benchmark --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase7b_sygus.py") --repo $Repo --sygus $SyGuS --out $Out
if ($LASTEXITCODE -ne 0) { Write-Host "SyGuS harness FAILED" -ForegroundColor Red; exit 1 }

# 2. DreamCoder reproduction feasibility probe (captures exact blocker)
Write-Host "`n-- [2/3] DreamCoder feasibility probe --" -ForegroundColor Cyan
& $Python -B -c "import sys; sys.path.insert(0,'external/dreamcoder-ec');
try:
    from dreamcoder.domains.list.main import main; print('DreamCoder list import OK')
except Exception as e:
    print('DreamCoder BLOCKED:', type(e).__name__, e)"

# 3. Consolidate into results/
Write-Host "`n-- [3/3] consolidate results --" -ForegroundColor Cyan
& $Python -B "harness/consolidate_phase7b.py"
if ($LASTEXITCODE -ne 0) { Write-Host "consolidation FAILED" -ForegroundColor Red; exit 1 }

Write-Host "`n== Phase 7B complete ==" -ForegroundColor Green
Write-Host "  PHASE7B-ESTABLISHED-BENCHMARKS.md"
Write-Host "  results/phase7b-results.json, results/phase7b-evidence.jsonl"
Write-Host "  experiment/PHASE7B-SYGUS-R1/"
