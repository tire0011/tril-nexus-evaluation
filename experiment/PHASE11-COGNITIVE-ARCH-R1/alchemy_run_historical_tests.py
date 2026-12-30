"""Run the official Symbolic Alchemy suite with the verified historical dependencies.

Prerequisite experimental copies are created separately from the official clone:
- external/phase11/dm_alchemy-build-canonical (canonical `git -c core.autocrlf=false archive`)
- external/phase11/alchemy-canonical-site (package installed with --no-deps)
- external/phase11/alchemy-numpy123 (NumPy 1.23.5)
- external/phase11/alchemy-scipy110 (SciPy 1.10.1)

This script changes no source file and writes no hidden environment state.  It writes
an actual interpreter/dependency receipt before invoking the official tests.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import os
import runpy
import subprocess
import sys

from sanitize_phase11_evidence import clean_value

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXT = ROOT / "external" / "phase11"
SOURCE = EXT / "dm_alchemy"
ENV_OUT = HERE / "alchemy_historical_environment.json"
REQUIRED = [
    EXT / "dm_alchemy-build-canonical" / "dm_alchemy" / "symbolic_alchemy_test.py",
    EXT / "alchemy-canonical-site" / "dm_alchemy" / "__init__.py",
    EXT / "alchemy-numpy123" / "numpy" / "__init__.py",
    EXT / "alchemy-scipy110" / "scipy" / "__init__.py",
]


def relative_module(module):
    try:
        return Path(module.__file__).resolve().relative_to(ROOT).as_posix()
    except Exception:
        return "outside-workspace"


def git_value(*args):
    return subprocess.check_output(["git", "-C", str(SOURCE), *args], text=True).strip()


def main():
    missing = [str(p.relative_to(ROOT)) for p in REQUIRED if not p.is_file()]
    if missing:
        print("Missing prepared experimental dependencies:", *missing, sep="\n  ")
        print("See PHASE10-CORRECTIONS-PHASE11.md section 4.2 for the canonical archive and isolated install procedure.")
        return 2
    # Avoid importing a source tree or the originally corrupted site-packages by accident.
    sys.path = [p for p in sys.path if p not in ("", os.getcwd())]
    for name in ["alchemy-canonical-site", "alchemy-scipy110", "alchemy-numpy123"]:
        sys.path.insert(0, str(EXT / name))
    import numpy
    import scipy
    import dm_alchemy

    receipt = {
        "artifact": "Symbolic Alchemy historical runtime receipt",
        "run_id": os.environ.get("PHASE11_RUN_ID"),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0],
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "dm_alchemy": getattr(dm_alchemy, "__version__", "unknown"),
        "module_paths": {
            "numpy": relative_module(numpy),
            "scipy": relative_module(scipy),
            "dm_alchemy": relative_module(dm_alchemy),
        },
        "dependency_targets": [
            "external/phase11/alchemy-canonical-site",
            "external/phase11/alchemy-scipy110",
            "external/phase11/alchemy-numpy123",
        ],
        "canonical_test_copy": "external/phase11/dm_alchemy-build-canonical/dm_alchemy/symbolic_alchemy_test.py",
        "source_revision": git_value("rev-parse", "HEAD"),
        "source_git_status": git_value("status", "--porcelain", "--untracked-files=all"),
    }
    ENV_OUT.write_text(json.dumps(clean_value(receipt), indent=2), encoding="utf-8")
    print("numpy", numpy.__version__, flush=True)
    print("scipy", scipy.__version__, flush=True)
    print("dm_alchemy", dm_alchemy.__file__, flush=True)
    print("Running tests under Python %s: %s" % (sys.version.split()[0], sys.executable), flush=True)
    expected = {"python": "3.11.9", "numpy": "1.23.5", "scipy": "1.10.1", "dm_alchemy": "1.0.0"}
    observed = {key: receipt[key] for key in expected}
    if observed != expected:
        print("Historical dependency mismatch:", observed, "expected", expected, flush=True)
        return 2
    test = EXT / "dm_alchemy-build-canonical" / "dm_alchemy" / "symbolic_alchemy_test.py"
    runpy.run_path(str(test), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
