# Start-CognitivePlayground.ps1 — one-command launcher for the TRIL-Nexus cognitive playground.
#
# COMPONENT-LEVEL playground (NOT the fully reproduced integrated TRIL Engine — that remains
# blocked by the 015H/015IR2 provenance gate and undeclared spacy/transformers dependencies).
# Native TRIL components (parser, episodic memory, formal VM) are labeled separately from
# adapter code (concept store). No external LLM. Read-only on SHA-256-verified checkpoints.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-CognitivePlayground.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-CognitivePlayground.ps1 -Port 9000 -OpenBrowser

param(
    [int]$Port = 8137,
    [switch]$OpenBrowser,
    [string]$SessionDir = ""
)

ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$Py = Join-Path $Root 'venv\Scripts\python.exe'
$Server = Join-Path $Root 'experiment\PHASE4-CONCEPT-R1\playground\playground_server.py'

if (-not (Test-Path $Py)) { Write-Error "venv python not found at $Py — run .\scripts\01-setup-environment.ps1 first."; exit 1 }
if (-not (Test-Path $Server)) { Write-Error "playground server not found at $Server"; exit 1 }

$args = @('-B', $Server, '--port', "$Port")
if ($SessionDir) { $args += @('--session-dir', $SessionDir) }

Write-Host "Starting TRIL cognitive playground (component-level) on http://127.0.0.1:$Port/" -ForegroundColor Cyan
Write-Host 'Native: parser / episodic memory / formal VM.  Adapter: concept store (isa/inheritance).' -ForegroundColor Yellow
Write-Host 'No external LLM. Press Ctrl+C in this window to stop.' -ForegroundColor Yellow

if ($OpenBrowser) { Start-Process "http://127.0.0.1:$Port/" }

& $Py @args
