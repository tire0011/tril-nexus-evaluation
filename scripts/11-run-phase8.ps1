# Phase 8 - Integrated continual learning (cvc5 + Stitch + native TRIL VM)
# Read-only w.r.t. upstream and external repos; no external LLM; CPU-only.
# Requires:
#   - venv-engine (Python 3.11.9) with cvc5 1.5.0, stitch-core 0.1.25, psutil
#   - repo/tril-nexus-phase6 (upstream source clone, commit 06fea294) for nexus015g.py (native VM)
# Installs (isolated, if missing):
#   pip install cvc5==1.5.0 psutil
#   pip install --only-binary=:all: stitch-core==0.1.25   (prebuilt wheel; no Rust toolchain needed)
param(
    [string]$Repo   = "repo/tril-nexus-phase6",
    [string]$Out    = "experiment/PHASE8-INTEGRATED-R1",
    [string]$Python = "venv-engine/Scripts/python.exe"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root

Write-Host "== Phase 8 integrated continual-learning evaluation ==" -ForegroundColor Cyan

# 0. Verify dependencies
Write-Host "`n-- [0/4] verify python deps --" -ForegroundColor Cyan
& $Python -B -c "import cvc5, stitch_core, psutil; print('cvc5', cvc5.__version__ if hasattr(cvc5,'__version__') else 'ok'); print('stitch_core ok'); print('psutil', psutil.__version__)"
if ($LASTEXITCODE -ne 0) { Write-Host "Missing deps. Install: pip install cvc5==1.5.0 psutil ; pip install --only-binary=:all: stitch-core==0.1.25" -ForegroundColor Red; exit 1 }

# 1. Primary integrated cycle (configs A,B,C_default,C_nocurry,D,E) on {x,0,1,+}
Write-Host "`n-- [1/4] primary integrated cycle (configs A-E) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase8_integrated.py")
if ($LASTEXITCODE -ne 0) { Write-Host "primary cycle FAILED" -ForegroundColor Red; exit 1 }

# 2. Scaling arm (A2/B2/C2) on {x,0,1,+,-} with repeated trials (B-vs-C control at Phase-7B scale)
Write-Host "`n-- [2/4] scaling arm (B-vs-C control, 3 reps) --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "phase8_scaling.py")
if ($LASTEXITCODE -ne 0) { Write-Host "scaling arm FAILED" -ForegroundColor Red; exit 1 }

# 3. Consolidate into results/ with dual-axis taxonomy
Write-Host "`n-- [3/4] consolidate results --" -ForegroundColor Cyan
& $Python -B (Join-Path $Out "consolidate_phase8.py")
if ($LASTEXITCODE -ne 0) { Write-Host "consolidation FAILED" -ForegroundColor Red; exit 1 }

# 4. Report reminder
Write-Host "`n-- [4/4] report --" -ForegroundColor Cyan
Write-Host "  PHASE8-INTEGRATED-LEARNING.md (authored from results)"

Write-Host "`n== Phase 8 complete (UNCOMMITTED - held for review) ==" -ForegroundColor Green
Write-Host "  PHASE8-INTEGRATED-LEARNING.md"
Write-Host "  results/phase8-results.json, results/phase8-evidence.jsonl"
Write-Host "  experiment/PHASE8-INTEGRATED-R1/"
