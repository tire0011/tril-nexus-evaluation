# 03-run-independent-evaluation.ps1
# Run the independent evaluation harness end-to-end:
#   1. reproduce_nexus115.py  - reproduce documented NEXUS-115 exam metrics from
#                               the SHA-256-verified checkpoints (independent loader)
#   2. independent_eval.py    - run genuinely-unseen test cases + deterministic
#                               baseline comparison (generalization, composition,
#                               negative controls, realization)
#   3. consolidate.py         - assemble evaluation-results.json + evidence.jsonl
# Run from the evaluation workspace root. Read-only w.r.t. the repo source tree.

param(
    [string]$VenvDir = ".\venv"
)

$ErrorActionPreference = 'Stop'
$py = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $py)) { throw "venv python not found at $py ; run 01-setup-environment.ps1 first" }

Write-Host "=== [1/3] Reproduce documented NEXUS-115 metrics ==="
& $py -B ".\harness\reproduce_nexus115.py"
if ($LASTEXITCODE -ne 0) { throw "reproduce_nexus115.py failed" }

Write-Host "=== [2/3] Independent unseen-case evaluation vs deterministic baseline ==="
& $py -B ".\harness\independent_eval.py"
if ($LASTEXITCODE -ne 0) { throw "independent_eval.py failed" }

Write-Host "=== [3/3] Consolidate results ==="
& $py -B ".\harness\consolidate.py"
if ($LASTEXITCODE -ne 0) { throw "consolidate.py failed" }

Write-Host "Done. Outputs in .\results\ (evaluation-results.json, evidence.jsonl, independent_results.json, reproduce_nexus115.json)"
