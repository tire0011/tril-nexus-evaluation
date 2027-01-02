# Phase 23 runner — M1 resource-enforcement fix (NEXUS-172-M1-R2) + hard native learning.
# Reproducible on Windows PowerShell. No push, no upstream commit/PR/comment.
# Usage: powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase23\Run-Phase23.ps1
$ErrorActionPreference = 'Stop'
$PY = 'C:\Python314\python.exe'
$P23 = '<eval-workspace>\phase23'
$P21 = '<eval-workspace>\phase21'
$R1 = "$P21\upstream-r2r2r1\NEXUS-172-M1-R1\m1_adapter.py"

Write-Host '== Phase 23 A: reproduce A3 on R1 (before) =='
& $PY "$P23\tests\repro_a3.py"
if ($LASTEXITCODE -ne 0) { throw 'repro failed' }

Write-Host '== Phase 23 B: enforcement matrix on R1 (before, expect gaps) =='
$env:P23_LABEL = 'r1'; $env:P23_ADAPTER = $R1
& $PY "$P23\tests\run_resource_enforcement.py"

Write-Host '== Phase 23 C: enforcement matrix on R2 (after, expect all pass) =='
$env:P23_LABEL = 'r2'; $env:P23_ADAPTER = $null
& $PY "$P23\tests\run_resource_enforcement.py"
if ($LASTEXITCODE -ne 0) { throw 'R2 enforcement suite had failures' }

Write-Host '== Phase 23 D: re-run Phase21 compat + Tier4 (R1 preserved) =='
& $PY "$P21\tests\verify_freeze_compat.py"
if ($LASTEXITCODE -ne 0) { throw 'phase21 compat re-run failed' }
& $PY "$P21\tests\run_tier4.py"
if ($LASTEXITCODE -ne 0) { throw 'phase21 tier4 re-run had failures' }

Write-Host '== Phase 23 E: re-run Phase22 adversarial (R1) =='
& $PY '<eval-workspace>\phase22\tests\run_adversarial.py'
if ($LASTEXITCODE -ne 0) { throw 'adversarial suite had failures' }

Write-Host '== Phase 23 F: hard native learning on R2 (H2/H3/H4, 5 seeds) =='
& $PY "$P23\tests\run_hard_learning.py"
if ($LASTEXITCODE -ne 0) { throw 'hard learning suite failed' }

Write-Host '== Phase 23 G: summary =='
& $PY "$P23\tests\build_phase23_summary.py"
Write-Host "Phase 23 complete. Summary: $P23\results\phase23-results.json"
