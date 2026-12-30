"""Phase 11 Soar smoke test using the official soar-sml wheel and official Soar test agents.

This is an execution/provenance probe, not a TRIL integration and not a claim of general
intelligence. It loads an unmodified agent from the official SoarGroup/Soar repository,
runs a bounded number of decision cycles, and records production/chunk counts and command
output. Paths are discovered relative to this file; result JSON uses relative paths only.
"""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import time

from sanitize_phase11_evidence import clean_value

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SOAR_SRC = ROOT / "external" / "phase11" / "Soar"
OUT = HERE / "soar_smoke_results.json"


def git_rev(path):
    try:
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception as exc:
        return "unavailable: %s" % type(exc).__name__


def production_lines(text):
    return [line for line in (text or "").splitlines() if line.lstrip().startswith("sp {")]


def main():
    from soar_sml import Kernel, sml_DECIDE

    test_dir = SOAR_SRC / "UnitTests" / "SoarTestAgents" / "Chunking" / "tests"
    agent_file = test_dir / "ChunkingDemoTests_Demo_Blocks_World_Operator_Subgoaling.soar"
    result = {
        "phase": 11,
        "run_id": os.environ.get("PHASE11_RUN_ID"),
        "component": "Soar official smoke test",
        "soar_source_revision": git_rev(SOAR_SRC),
        "soar_python_package": "soar-sml 9.6.5",
        "agent_relative_path": agent_file.relative_to(ROOT).as_posix(),
        "decision_budget": 6,
        "checks": {},
    }
    old_cwd = Path.cwd()
    kernel = None
    try:
        kernel = Kernel.CreateKernelInNewThread()
        if not kernel:
            raise RuntimeError("Could not create Soar kernel")
        agent = kernel.CreateAgent("Phase11Soar")
        if not agent:
            raise RuntimeError("Could not create Soar agent")
        name = agent.GetAgentName()
        result["checks"]["kernel_created"] = True
        result["checks"]["version"] = agent.ExecuteCommandLine("version")
        result["checks"]["chunk_settings_before"] = agent.ExecuteCommandLine("chunk ?")
        before_text = agent.ExecuteCommandLine("print -f")
        result["checks"]["productions_before"] = len(production_lines(before_text))

        # The official test agent uses pushd/source relative to this directory.
        os.chdir(test_dir)
        # Soar's command parser treats backslashes as escapes; use a POSIX-style
        # Windows path with forward slashes for the source command.
        source_result = agent.ExecuteCommandLine('source "%s"' % agent_file.as_posix())
        result["checks"]["source_result"] = source_result
        result["checks"]["source_error"] = agent.GetLastErrorDescription()
        result["checks"]["learning_enabled"] = agent.ExecuteCommandLine("chunk always")
        loaded_text = agent.ExecuteCommandLine("print -f")
        result["checks"]["productions_after_source"] = len(production_lines(loaded_text))
        result["checks"]["source_ok"] = (
            result["checks"]["productions_after_source"] > 0
            and "Failed to open" not in (source_result or "")
            and "Error while sourcing" not in (source_result or "")
        )

        started = time.perf_counter()
        run_result = agent.RunSelf(6, sml_DECIDE)
        elapsed = time.perf_counter() - started
        result["checks"]["run_result"] = run_result
        result["checks"]["run_error"] = agent.GetLastErrorDescription()
        result["checks"]["elapsed_seconds"] = round(elapsed, 6)
        after_text = agent.ExecuteCommandLine("print -f")
        result["checks"]["productions_after_run"] = len(production_lines(after_text))
        result["checks"]["chunk_settings_after"] = agent.ExecuteCommandLine("chunk ?")
        result["checks"]["stats"] = agent.ExecuteCommandLine("stats")
        result["checks"]["production_firing_count"] = agent.ExecuteCommandLine("production firing-count")
        result["checks"]["last_command_result"] = agent.GetLastCommandLineResult()
        result["checks"]["new_production_lines"] = [
            line for line in production_lines(after_text)
            if line not in set(production_lines(loaded_text))
        ][:20]
        result["checks"]["pass"] = (
            result["checks"]["source_ok"]
            and result["checks"]["productions_after_run"] > 0
            and result["checks"]["run_error"] in ("", "No Error")
        )
    except Exception as exc:
        result["checks"]["pass"] = False
        result["checks"]["exception"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        os.chdir(old_cwd)
        if kernel is not None:
            try:
                kernel.Shutdown()
            except Exception:
                pass
    # Preserve the unmodified local snapshot outside the publication set, then
    # serialize a recursively sanitized result (including Soar host/timestamp text).
    raw_text = json.dumps(result, indent=2, default=str)
    OUT.with_suffix(".raw.log").write_text(raw_text, encoding="utf-8")
    public_text = json.dumps(clean_value(result), indent=2, default=str)
    OUT.write_text(public_text, encoding="utf-8")
    print(public_text)
    print("WROTE", OUT)
    return 0 if result["checks"].get("pass") else 1


if __name__ == "__main__":
    sys.exit(main())
