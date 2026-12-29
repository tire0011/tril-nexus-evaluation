# scripts/07-run-task3-engine.ps1
# Task 3 — Integrated Engine (NEXUS-078) verification on the CORRECTED upstream commit 9f7b6c4.
# Reproducible setup + read-only verification. Run from the evaluation-workspace root
# (the directory containing harness/, scripts/, repo/).
#
# What this does (all read-only w.r.t. upstream; no gate bypassed; no sealed/grader files read):
#   1. Clone the CORRECTED upstream commit into repo/tril-nexus-fresh-9f7b6c4 (if absent).
#   2. Create a DEDICATED isolated venv (venv-engine, Python 3.11.9) and install deps.
#   3. Targeted Git LFS pull of only the Engine-boot checkpoints + module-level reference JSONs.
#   4. Verify provenance gates (015H + 015IR2/015IR3).
#   5. Boot the native Engine (read-only diagnostic) + measure resources + encoder test.
#   6. Consolidate results/task3-engine-verification.json.
#
# Owner-run steps (training / full acquisition run.py / sealed exams / scoring via
# grader_only.json) are NOT executed here — see the OWNER-RUN section at the bottom.

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot          # workspace root
$Repo = Join-Path $Root 'repo\tril-nexus-fresh-9f7b6c4'
$VenvPy = Join-Path $Root 'venv-engine\Scripts\python.exe'
$EvalPy = Join-Path $Root 'venv\Scripts\python.exe'   # existing eval venv (has psutil)
$CorrectedCommit = '9f7b6c44c44ffafa1aca1590526f924d7aa84767'
# Python 3.11.9 (torch 2.7.1 has no 3.14 wheel). Adjust if your 3.11 lives elsewhere.
$Py311 = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"

Write-Host "== Task 3: Integrated Engine verification (corrected commit $($CorrectedCommit.Substring(0,7))) =="

# 1. Fresh clone of the CORRECTED commit (separate from the pinned evaluated tree).
if (-not (Test-Path $Repo)) {
  Write-Host "-- cloning corrected upstream into $Repo"
  $env:GIT_LFS_SKIP_SMUDGE = '1'
  git clone --quiet https://github.com/DragOOneD01/TRIL-Nexus $Repo
  Push-Location $Repo; git checkout --quiet $CorrectedCommit; Pop-Location
}

# 2. Dedicated isolated venv on Python 3.11.9 + dependencies.
if (-not (Test-Path $VenvPy)) {
  Write-Host "-- creating venv-engine (Python 3.11.9)"
  & $Py311 -m venv (Join-Path $Root 'venv-engine')
}
Write-Host "-- installing dependencies (torch cpu, numpy, spacy, transformers)"
& $VenvPy -m pip install --extra-index-url https://download.pytorch.org/whl/cpu `
  'torch==2.7.1+cpu' 'numpy==2.2.6' 'spacy<3.9' 'transformers<5' psutil
& $VenvPy -m pip freeze > (Join-Path $Root 'results\task3-engine-venv-freeze.txt')

# 3. Targeted LFS pull: Engine-boot checkpoints + module-level reference JSONs (~162 MB).
Push-Location $Repo
Write-Host "-- pulling Engine checkpoints + reference JSONs (targeted)"
$include = @(
  'runs/NEXUS-007/replay/selected.pt','runs/NEXUS-005R7/frontier_deep/selected.pt',
  'runs/NEXUS-006/controller.pt','runs/NEXUS-008/verifier.pt',
  'runs/NEXUS-005R6/soft_corrupt/selected.pt','runs/NEXUS-012R6/premise_verifier.pt',
  'runs/NEXUS-071R4R13-ACADEMY/selected.pt',
  'runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json',
  'runs/NEXUS-015H-CURRICULUM-DISCOVERY/notation_map.json',
  'runs/NEXUS-015H-CURRICULUM-DISCOVERY/summary.json',
  'runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/formal_memory.json',
  'runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/notation_map.json',
  'runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/summary.json',
  'runs/NEXUS-015IR3-GLOBAL-INVESTIGATION/summary.json',
  'nexus009_reference.json','nexus005r3_previous_graphs.json','nexus005r5_reference.json',
  'nexus005r6_reference.json','nexus005r7_reference.json','nexus006_reference.json',
  'nexus007_reference.json','nexus008_reference.json','nexus010_reference.json',
  'nexus011_reference.json','nexus012_reference.json','nexus012r4_reference.json',
  'nexus012r5_reference.json','nexus012r6_reference.json'
) -join ','
git lfs pull --include="$include"
Pop-Location

# 4. Verify provenance gates (read-only hashing; no torch needed).
Write-Host "-- verifying provenance gates"
& $EvalPy -B (Join-Path $Root 'harness\verify_engine_gates.py') $Repo

# 5. Boot the native Engine (read-only) + resources + open-vocabulary encoder test.
Write-Host "-- booting native Engine (read-only diagnostic)"
& $VenvPy -B (Join-Path $Root 'harness\boot_engine_inner.py') $Repo cpu `
  > (Join-Path $Root 'results\task3-boot-inner.json')

# 6. Consolidate.
Write-Host "-- consolidating results"
& $EvalPy -B (Join-Path $Root 'harness\consolidate_task3.py')

Write-Host "== Done. See results/task3-engine-verification.json and TASK3-INTEGRATED-ENGINE-VERIFICATION.md =="

# ---------------------------------------------------------------------------
# OWNER-RUN (NOT executed by this script; require explicit owner authorization):
#
# Full NEXUS-078 acquisition experiment (launches evaluator.py with hidden mappings,
# acquisition arms, sealing, grading). Owner convention: no training / no domain expansion.
#   Push-Location $Repo\NEXUS-078
#   & $VenvPy -B run.py --device cpu        # exact flags per upstream NEXUS-078/README
#   Pop-Location
#
# Scoring frozen_apply outputs requires grader_only.json (answer key) — owner-only.
# Sealed examinations and any training/weight updates — owner-only.
# ---------------------------------------------------------------------------
