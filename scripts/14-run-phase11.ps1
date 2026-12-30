# Phase 11 - cognitive architecture research, Phase 10 corrections, and TRIL mechanism map.
# Read-only with respect to upstream. No external LLM, no commit, no push, no upstream comments.
# Requires isolated venv-engine, venv-phase11 and venv-alchemy plus the official source copies.
# The full Alchemy suite additionally requires the prepared canonical/historical dependency copies
# documented in PHASE10-CORRECTIONS-PHASE11.md section 4.2.
param(
    [string]$Out = "experiment/PHASE11-COGNITIVE-ARCH-R1",
    [string]$EnginePython = "venv-engine/Scripts/python.exe",
    [string]$Phase11Python = "venv-phase11/Scripts/python.exe",
    [string]$AlchemyPython = "venv-alchemy/Scripts/python.exe",
    [switch]$SkipOfficialArchitecture,
    [switch]$SkipAlchemyFullSuite
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root
$RunId = [guid]::NewGuid().ToString("N")
$env:PHASE11_RUN_ID = $RunId
$env:PHASE11_SKIP_PACKAGE = "0"

function Invoke-Phase11Step {
    param([string]$Name, [scriptblock]$Action)
    Write-Host "`n== $Name ==" -ForegroundColor Cyan
    & $Action
    if ($LASTEXITCODE -ne 0) { throw "$Name failed with exit code $LASTEXITCODE" }
}

function Assert-GitRevision {
    param([string]$Path, [string]$Expected, [switch]$RequireClean)
    $actual = git -C $Path rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or ($actual -join "").Trim() -ne $Expected) {
        throw "Revision mismatch for ${Path}: expected $Expected, got $actual"
    }
    $status = (git -C $Path status --porcelain --untracked-files=all) -join "`n"
    if ($RequireClean -and $status.Trim()) {
        throw "Source clone is not clean: $Path`n$status"
    }
    Write-Host "Verified $Path at $Expected (clean=$RequireClean)"
}

Write-Host "== Phase 11 cognitive architecture research ==" -ForegroundColor Cyan
Write-Host "Workspace-local execution only; upstream is not modified. Run ID: $RunId" -ForegroundColor Yellow

$InitArgs = @("-B", (Join-Path $Out "phase11_run_context.py"), "init", "--run-id", $RunId)
if ($SkipOfficialArchitecture) { $InitArgs += "--skip-official" }
if ($SkipAlchemyFullSuite) { $InitArgs += "--skip-alchemy" }
& $EnginePython @InitArgs
if ($LASTEXITCODE -ne 0) { throw "Could not initialize frozen run context" }

Invoke-Phase11Step "[0/7] Verify isolated dependencies and exact source revisions" {
    & $EnginePython -B -c "import aalpy; print('AALpy import OK')"
    if ($LASTEXITCODE -ne 0) { throw "AALpy is missing in $EnginePython" }
    & $Phase11Python -B -c "import soar_sml, xminigrid, hyperon; print('Soar/XLand/Hyperon imports OK')"
    if ($LASTEXITCODE -ne 0) { throw "Phase 11 reference dependencies are missing in $Phase11Python" }
    & $AlchemyPython -B -c "import dm_alchemy; print('dm-alchemy import OK')"
    if ($LASTEXITCODE -ne 0) { throw "dm-alchemy is missing in $AlchemyPython" }
    Assert-GitRevision "repo/tril-nexus-phase11-src" "d4a53b14714d93a7deb8ae14088c5ec6c57d5215" -RequireClean
    Assert-GitRevision "repo/tril-nexus-phase6" "06fea2940a991c0231ee3426b346e583097cd8bc"
    Write-Host "Historical Phase 6 worktree may be sparse/dirty; only canonical Git blobs are compared." -ForegroundColor Yellow
    Assert-GitRevision "external/phase11/Soar" "6956c1942254c5b3f428bdd634a2a071511fe4c3" -RequireClean
    Assert-GitRevision "external/phase11/OpenNARS-for-Applications" "dc4efd0abd520cdb79bf53bfa3c285ebb24f2e8a" -RequireClean
    Assert-GitRevision "external/phase11/hyperon-experimental" "3f76dc460da6961f57f69f6c3e550c59c74ada83" -RequireClean
    Assert-GitRevision "external/phase11/dm_alchemy" "68a26254b5c0f15e84fa0c15d66bf0c626ede8e0" -RequireClean
    Assert-GitRevision "external/phase11/xland-minigrid" "0d306d1414dcb6e451358d94e7d9a91879462ee1" -RequireClean
    & $EnginePython -B (Join-Path $Out "icarus_manual_receipt.py")
    if ($LASTEXITCODE -ne 0) { throw "ICARUS manual receipt failed" }
}

Invoke-Phase11Step "[1/7] Phase 10 paired interaction-accounting re-audit" {
    & $EnginePython -B (Join-Path $Out "phase10_interaction_reaudit.py") 2>&1 |
        Tee-Object -FilePath (Join-Path $Out "phase10_interaction_reaudit_paired.log")
    if ($LASTEXITCODE -ne 0) { throw "Interaction re-audit failed" }
}

Invoke-Phase11Step "[2/7] Phase 10 paired adaptation/revision re-audit" {
    & $EnginePython -B (Join-Path $Out "phase10_revision_reaudit.py") 2>&1 |
        Tee-Object -FilePath (Join-Path $Out "phase10_revision_reaudit_paired.log")
    if ($LASTEXITCODE -ne 0) { throw "Revision re-audit failed" }
}

Invoke-Phase11Step "[3/7] Official Soar smoke and chunking ablation" {
    & $Phase11Python -B (Join-Path $Out "soar_smoke.py")
    if ($LASTEXITCODE -ne 0) { throw "Soar smoke failed" }
    & $Phase11Python -B (Join-Path $Out "soar_chunking_ablation.py")
    if ($LASTEXITCODE -ne 0) { throw "Soar chunking ablation failed" }
}

Invoke-Phase11Step "[4/7] Official XLand-MiniGrid and Symbolic Alchemy smoke tests" {
    & $Phase11Python -B (Join-Path $Out "xminigrid_smoke.py")
    if ($LASTEXITCODE -ne 0) { throw "XLand smoke failed" }
    & $AlchemyPython -B (Join-Path $Out "alchemy_symbolic_smoke.py")
    if ($LASTEXITCODE -ne 0) { throw "Alchemy symbolic smoke failed" }
}

if ($SkipOfficialArchitecture) {
    Write-Host "`n== [5/7] Official OpenNARS/Hyperon verification SKIPPED; skip package will be non-promotable ==" -ForegroundColor Yellow
} else {
    Invoke-Phase11Step "[5/7] Official OpenNARS and Hyperon verification" {
        & $Phase11Python -B (Join-Path $Out "official_architecture_verify.py")
    }
}

if ($SkipAlchemyFullSuite) {
    Write-Host "`n== [6/7] Full official Alchemy suite SKIPPED; skip package will be non-promotable ==" -ForegroundColor Yellow
} else {
    Invoke-Phase11Step "[6/7] Full official Alchemy suite with canonical bytes and historical dependencies" {
        & $AlchemyPython -B (Join-Path $Out "alchemy_run_historical_tests.py") 2>&1 |
            Tee-Object -FilePath (Join-Path $Out "alchemy_official_tests_historical_runner.log")
        if ($LASTEXITCODE -ne 0) { throw "Official Alchemy suite failed" }
    }
}

Invoke-Phase11Step "[7/7] Sanitize, audit, freeze inputs, and build Phase 11 results" {
    & $EnginePython -B (Join-Path $Out "sanitize_phase11_evidence.py")
    if ($LASTEXITCODE -ne 0) { throw "Evidence sanitization failed" }
    if (-not $SkipAlchemyFullSuite) {
        & $EnginePython -B (Join-Path $Out "alchemy_reproduction_audit.py")
        if ($LASTEXITCODE -ne 0) { throw "Alchemy audit build failed" }
    }
    # Skip behavior is derived from context.skipped_steps by the fail-closed builder.
    & $EnginePython -B (Join-Path $Out "phase11_run_context.py") freeze --run-id $RunId
    if ($LASTEXITCODE -ne 0) { throw "Could not freeze run inputs" }
    & $EnginePython -B (Join-Path $Out "build_phase11_results.py")
    if ($LASTEXITCODE -ne 0) { throw "Phase 11 result build failed" }
}

& $EnginePython -B (Join-Path $Out "phase11_run_context.py") complete --run-id $RunId
if ($LASTEXITCODE -ne 0) { throw "Could not complete frozen run context" }

Write-Host "`n== Phase 11 execution complete; NO commit or push performed ==" -ForegroundColor Green
Write-Host "Run ID: $RunId"
Write-Host "Reports: PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md / PHASE11-TRIL-MECHANISM-MAP.md"
Write-Host "Proposal: PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md; corrections: PHASE10-CORRECTIONS-PHASE11.md"
Write-Host "Results: results/phase11-results.json and results/phase11-evidence.jsonl"
Write-Host "Before publication, run the workspace-only forbidden-token review; never commit harness/sync_* or harness/sanitize_check.py."
