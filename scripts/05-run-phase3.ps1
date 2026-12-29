# 05-run-phase3.ps1 — Reproduce the Phase 3 language-generalization evaluation.
# Read-only inference on SHA-256-verified checkpoints. No retraining, no upstream
# modification, no external LLM. Run from <WORKSPACE>.
#
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\05-run-phase3.ps1

ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Py = Join-Path $Root 'venv\Scripts\python.exe'

if (-not (Test-Path $Py)) {
    Write-Error "venv python not found at $Py — run .\scripts\01-setup-environment.ps1 first."
    exit 1
}

Write-Host '=== Phase 3: root-cause probe (original vs oracle-masked encoding) ===' -ForegroundColor Cyan
& $Py -B (Join-Path $Root 'harness\phase3_probe.py')

Write-Host '=== Phase 3: full variant evaluation (A/B/C/D + baseline) on frozen tests ===' -ForegroundColor Cyan
& $Py -B (Join-Path $Root 'experiment\PHASE3-LANGGEN-R1\run_phase3.py')

Write-Host '=== Phase 3: augment headline metrics into phase3-results.json ===' -ForegroundColor Cyan
& $Py -B (Join-Path $Root 'experiment\PHASE3-LANGGEN-R1\augment_headline.py')

Write-Host '=== Done. Outputs: phase3-results.json, phase3-evidence.jsonl, PHASE3-LANGUAGE-GENERALIZATION.md ===' -ForegroundColor Green
