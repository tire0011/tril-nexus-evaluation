# 01-setup-environment.ps1
# Create an ISOLATED Python venv for the TRIL-Nexus independent evaluation and
# install the pinned core dependencies. Does NOT touch global Python or any
# existing AI infrastructure. Run from the evaluation workspace root
# (the folder that contains this scripts\ directory, repo\, harness\, etc.).
#
# The repo pins torch==2.7.1+cu118 + numpy==2.2.6 (verified by the owner on
# Python 3.10.2 / GTX 1060). This script defaults to the CPU wheel because the
# models are tiny (~1.34M params) and CPU inference is deterministic and
# sufficient for evaluation; set -UseCuda to install the cu118 wheel instead
# (requires a compatible NVIDIA driver).

param(
    [string]$PythonExe = "py -3.11",   # repo verified on 3.10.2; 3.11 works with torch 2.7.1
    [string]$VenvDir   = ".\venv",
    [switch]$UseCuda
)

$ErrorActionPreference = 'Stop'
Write-Host "Creating isolated venv at $VenvDir ..."
& $PythonExe -m venv $VenvDir
$py = Join-Path $VenvDir "Scripts\python.exe"

& $py -m pip install --upgrade pip

if ($UseCuda) {
    Write-Host "Installing torch==2.7.1+cu118 (CUDA) ..."
    & $py -m pip install torch==2.7.1+cu118 --index-url https://download.pytorch.org/whl/cu118
} else {
    Write-Host "Installing torch==2.7.1 (CPU) ..."
    & $py -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
}
Write-Host "Installing numpy==2.2.6 and psutil (measurement only) ..."
& $py -m pip install numpy==2.2.6 psutil

& $py -c "import torch,numpy; print('torch', torch.__version__, '| numpy', numpy.__version__, '| cuda', torch.cuda.is_available())"
Write-Host "Done. Python: $py"
