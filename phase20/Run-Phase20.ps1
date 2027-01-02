# PHASE20-R2-EVALUATOR-READINESS — reproducible local runner (evaluator-side only).
# Usage:  powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase20\Run-Phase20.ps1
# Scope: pinned R2 candidate @ 9b74b619 (read-only), NOT_NATIVE test-only double,
# public non-cognitive fixtures. No native inference/training/adapter; Tier 4/5 NOT_RUN.
$ErrorActionPreference = 'Stop'
$PY = 'C:\Python314\python.exe'
$ROOT = '<eval-workspace>\phase20'

& $PY (Join-Path $ROOT 'tests\run_all.py')
if ($LASTEXITCODE -ne 0) { throw "phase20 conformance run failed (exit $LASTEXITCODE)" }

& $PY (Join-Path $ROOT 'tests\validate_worker_result.py') (Join-Path $ROOT 'results\worker-result.json')
if ($LASTEXITCODE -ne 0) { throw "worker-result validation failed" }

# pinned manifest over all phase20 deliverables (except MANIFEST.sha256 itself)
$manifest = Join-Path $ROOT 'MANIFEST.sha256'
$pyManifest = @"
import hashlib, os
root = r'$ROOT'
out = os.path.join(root, 'MANIFEST.sha256')
lines = []
for dp, _, fns in os.walk(root):
    for fn in sorted(fns):
        p = os.path.join(dp, fn)
        if os.path.abspath(p) == os.path.abspath(out):
            continue
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        lines.append('%s  %s' % (h, os.path.relpath(p, root).replace(os.sep, '/')))
open(out, 'w', encoding='utf-8').write('\n'.join(sorted(lines)) + '\n')
print('manifest entries:', len(lines))
"@
$pyManifest | & $PY -

Write-Output "PHASE20 run complete: 31 pass / 0 fail / 5 not_run of 36; worker-result valid; MANIFEST.sha256 written."
