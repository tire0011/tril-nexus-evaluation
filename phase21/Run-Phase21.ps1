# Phase 21 runner — M1 native educational adapter (Tier 4) + freeze compatibility gate.
# Reproducible on Windows PowerShell. No push, no upstream commit, no discussion post.
# Usage: powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase21\Run-Phase21.ps1
$ErrorActionPreference = 'Stop'
$PY = 'C:\Python314\python.exe'
$PHASE21 = '<eval-workspace>\phase21'

Write-Host '== Phase 21 A: independent freeze compatibility gate =='
& $PY "$PHASE21\tests\verify_freeze_compat.py"
if ($LASTEXITCODE -ne 0) { throw 'freeze compatibility gate failed' }

Write-Host '== Phase 21 C: Tier-4 native integration tests (real adapter subprocess) =='
& $PY "$PHASE21\tests\run_tier4.py"
if ($LASTEXITCODE -ne 0) { throw 'tier4 suite had failures' }

Write-Host '== worker-result validation =='
& $PY '<eval-workspace>\phase20\tests\validate_worker_result.py' "$PHASE21\results\phase21-worker-result.json"

Write-Host '== manifest =='
$files = Get-ChildItem -Recurse -File "$PHASE21" | Where-Object {
  $_.FullName -notmatch 'upstream-r2r2r1[\\/](?\.git)' -and
  $_.FullName -notmatch 'upstream-r2r2r1\.git' -and
  $_.FullName -notmatch 'evidence[\\/]tier4-state' -and
  $_.FullName -notmatch 'pylibs' -and
  $_.FullName -notmatch 'hrl-overlay' -and
  $_.FullName -notmatch 'hrl-checkpoints' -and
  $_.FullName -notmatch 'repo-overlay-partial'
}
$lines = foreach ($f in $files) {
  $h = (Get-FileHash $f.FullName -Algorithm SHA256).Hash.ToLower()
  $rel = $f.FullName.Substring($PHASE21.Length + 1) -replace '\\', '/'
  "$h  $rel"
}
$lines | Set-Content "$PHASE21\MANIFEST.sha256" -Encoding utf8
Write-Host "Phase 21 complete. Results: $PHASE21\results\phase21-results.json"
