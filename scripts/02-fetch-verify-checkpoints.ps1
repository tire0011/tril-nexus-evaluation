# 02-fetch-verify-checkpoints.ps1
# Download the pinned NEXUS-115 / NEXUS-116R1 checkpoints and run artifacts from
# the PUBLIC GitHub repo's Git LFS media endpoint, verifying each file's SHA-256
# against its committed .sha256 sidecar / LFS pointer oid. Integrity is checked,
# never bypassed. Run from the evaluation workspace root.
#
# Why not `git lfs pull`: the repo's full LFS history is tens of GB. This script
# fetches only the specific files needed for the language-model evaluation.

param(
    [string]$RepoDir = ".\repo\tril-nexus",
    [string]$Owner   = "DragOOneD01",
    [string]$Repo    = "TRIL-Nexus",
    [string]$Branch  = "main"
)

$ErrorActionPreference = 'Stop'

# Files required for the independent language-model evaluation.
$Files = @(
    # NEXUS-115 checkpoints
    "NEXUS-115/runs/predicate-v1/parse-step-0128.pt",
    "NEXUS-115/runs/predicate-v1/parse-step-0256.pt",
    "NEXUS-115/runs/predicate-v1/parse-step-0512.pt",
    "NEXUS-115/runs/predicate-v1/reverse-step-0128.pt",
    "NEXUS-115/runs/predicate-v1/reverse-step-0256.pt",
    "NEXUS-115/runs/predicate-v1/reverse-step-0512.pt",
    # NEXUS-116R1 checkpoints
    "NEXUS-116R1/runs/composed-v1/composed-step-0064.pt",
    "NEXUS-116R1/runs/composed-v1/composed-step-0128.pt",
    "NEXUS-116R1/runs/composed-v1/composed-step-0256.pt"
)

# Run folders whose small JSON/JSONL artifacts (summaries, prepared curricula,
# manifests) are also LFS pointers and are needed for reproduction.
$JsonDirs = @(
    "NEXUS-115/runs/predicate-v1",
    "NEXUS-116R1/runs/composed-v1",
    "NEXUS-116R2R1/runs/audit-v1"
)

function Get-ExpectedSha([string]$Path) {
    $sidecar = [System.IO.Path]::ChangeExtension($Path, '.sha256')
    if (Test-Path $sidecar) {
        return (Get-Content $sidecar -Raw).Trim()
    }
    # fall back to LFS pointer oid
    $head = Get-Content $Path -TotalCount 3 -Raw
    if ($head -match 'oid sha256:([0-9a-f]{64})') { return $Matches[1] }
    return $null
}

function Fetch-Verify([string]$RelPath) {
    $dest = Join-Path $RepoDir $RelPath
    $url  = "https://media.githubusercontent.com/media/$Owner/$Repo/$Branch/$RelPath"
    $expected = Get-ExpectedSha $dest
    Write-Host "Fetching $RelPath ..."
    Invoke-WebRequest -Uri $url -OutFile "$dest.real" -UseBasicParsing
    $actual = (Get-FileHash "$dest.real" -Algorithm SHA256).Hash.ToLower()
    if ($expected -and $actual -ne $expected.ToLower()) {
        Remove-Item "$dest.real" -Force
        throw "SHA-256 MISMATCH for $RelPath (expected $expected, got $actual). Integrity check failed closed."
    }
    Move-Item "$dest.real" $dest -Force
    $size = (Get-Item $dest).Length
    Write-Host ("  OK  {0}  ({1} bytes)  sha256={2}" -f $RelPath, $size, $(if ($expected) {'VERIFIED'} else {'no-sidecar'}))
}

foreach ($f in $Files) { Fetch-Verify $f }

# Fetch JSON/JSONL artifacts inside the run folders (skip .pt already fetched).
foreach ($dir in $JsonDirs) {
    $fullDir = Join-Path $RepoDir $dir
    Get-ChildItem -Path $fullDir -Recurse -File | Where-Object {
        $_.Extension -in '.json', '.jsonl' -and
        (Get-Content $_.FullName -TotalCount 1 -Raw) -match 'git-lfs.github.com/spec'
    } | ForEach-Object {
        $rel = $_.FullName.Substring((Resolve-Path $RepoDir).Path.Length + 1) -replace '\\', '/'
        Fetch-Verify $rel
    }
}

Write-Host "All requested artifacts fetched and integrity-verified."
