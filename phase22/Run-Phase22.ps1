# Phase 22 runner — independent M1 review + native learning experiments.
# Reproducible on Windows PowerShell. No push, no upstream commit, no discussion post.
# Usage: powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase22\Run-Phase22.ps1
$ErrorActionPreference = 'Stop'
$PY = 'C:\Python314\python.exe'
$P22 = '<eval-workspace>\phase22'
$P21 = '<eval-workspace>\phase21'

Write-Host '== Phase 22 A: independent re-run of Phase 21 freeze compat gate =='
& $PY "$P21\tests\verify_freeze_compat.py"
if ($LASTEXITCODE -ne 0) { throw 'phase21 compat re-run failed' }

Write-Host '== Phase 22 B: independent re-run of Phase 21 Tier-4 suite =='
& $PY "$P21\tests\run_tier4.py"
if ($LASTEXITCODE -ne 0) { throw 'phase21 tier4 re-run had failures' }

Write-Host '== Phase 22 C: adversarial / gap tests against NEXUS-172-M1-R1 =='
& $PY "$P22\tests\run_adversarial.py"
if ($LASTEXITCODE -ne 0) { throw 'adversarial suite had failures' }

Write-Host '== Phase 22 D: functional native education experiment (arms A/B/C/D, 5 seeds, cold reload) =='
& $PY "$P22\tests\run_native_learning.py"
if ($LASTEXITCODE -ne 0) { throw 'native learning experiment failed' }

Write-Host "Phase 22 complete. Summary: $P22\results\phase22-results.json"
