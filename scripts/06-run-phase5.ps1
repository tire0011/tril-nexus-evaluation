# 06-run-phase5.ps1 — Reproduce the Phase 5 autonomous competency-acquisition evaluation.
# Read-only inference on SHA-256-verified checkpoints. No retraining, no upstream
# modification, no external LLM. Run from the evaluation workspace root.
#
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\06-run-phase5.ps1

ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Py = Join-Path $Root 'venv\Scripts\python.exe'

if (-not (Test-Path $Py)) {
    Write-Error "venv python not found at $Py — run .\scripts\01-setup-environment.ps1 first."
    exit 1
}

Write-Host '=== Phase 5: native-VM induction probe (de-risk) ===' -ForegroundColor Cyan
& $Py -B (Join-Path $Root 'harness\phase5_probe.py')

Write-Host '=== Phase 5: autonomous acquisition A/B/C/D across scenarios A/C/D/E ===' -ForegroundColor Cyan
& $Py -B (Join-Path $Root 'experiment\PHASE5-ACQUISITION-R1\run_phase5.py')

Write-Host '=== Done. Outputs: phase5-results.json, phase5-evidence.jsonl, PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md ===' -ForegroundColor Green
