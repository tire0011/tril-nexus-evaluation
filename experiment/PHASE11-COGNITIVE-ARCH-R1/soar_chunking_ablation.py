"""Phase 11 Soar chunking ablation on an unmodified official Soar demo agent.

Compares `chunk always` with `chunk never` in fresh kernels, with the same official
Blocks World operator-subgoaling agent and decision budget. This tests whether new
production creation is caused by Soar's chunking mechanism; it does not test TRIL and
does not establish general intelligence.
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
TEST_DIR = SOAR_SRC / "UnitTests" / "SoarTestAgents" / "Chunking" / "tests"
AGENT_FILE = TEST_DIR / "ChunkingDemoTests_Demo_Blocks_World_Operator_Subgoaling.soar"
OUT = HERE / "soar_chunking_ablation_results.json"


def git_rev(path):
    try:
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception as exc:
        return "unavailable: %s" % type(exc).__name__


def prod_lines(text):
    return [x for x in (text or "").splitlines() if x.lstrip().startswith("sp {")]


def stat(pattern, text, default=None):
    m = re.search(pattern, text or "", re.I | re.S)
    return m.group(1).strip() if m else default


def leading_int(value):
    match = re.match(r"\s*(\d+)", value or "")
    return int(match.group(1)) if match else None


def run_arm(mode):
    from soar_sml import Kernel, sml_DECIDE
    old_cwd = Path.cwd()
    kernel = None
    arm = {"learning_mode": mode, "decision_budget": 6}
    try:
        kernel = Kernel.CreateKernelInNewThread()
        agent = kernel.CreateAgent("Phase11" + mode.replace(" ", "_"))
        os.chdir(TEST_DIR)
        source = agent.ExecuteCommandLine('source "%s"' % AGENT_FILE.as_posix())
        source_error = agent.GetLastErrorDescription()
        # The official agent sets its own learning policy while sourcing, so apply
        # the experimental arm only after loading it.
        learning_setting = agent.ExecuteCommandLine("chunk " + mode)
        loaded = agent.ExecuteCommandLine("print -f")
        before = len(prod_lines(loaded))
        started = time.perf_counter()
        run = agent.RunSelf(6, sml_DECIDE)
        run_error = agent.GetLastErrorDescription()
        elapsed = time.perf_counter() - started
        after_text = agent.ExecuteCommandLine("print -f")
        after = len(prod_lines(after_text))
        stats = agent.ExecuteCommandLine("stats")
        decisions = leading_int(stat(r"\n(\d+ decisions \([^\n]*\))", stats))
        firings = leading_int(stat(r"\n(\d+ production firings \([^\n]*\))", stats))
        arm.update({
            "source_result": source,
            "source_error": source_error,
            "learning_setting": learning_setting,
            "source_ok": (before > 0 and source_error in ("", "No Error")
                          and "Failed to open" not in (source or "")
                          and "Error while sourcing" not in (source or "")),
            "productions_after_source": before,
            "run_result": run,
            "run_error": run_error,
            "elapsed_seconds": round(elapsed, 6),
            "productions_after_run": after,
            "new_productions": after - before,
            "new_production_lines": [x for x in prod_lines(after_text)
                                     if x not in set(prod_lines(loaded))][:10],
            "stats": stats,
            "stats_production_summary": stat(r"\n([^\n]*productions \([^\n]*\))", stats),
            "stats_decisions": stat(r"\n(\d+ decisions \([^\n]*\))", stats),
            "stats_firings": stat(r"\n(\d+ production firings \([^\n]*\))", stats),
            "decisions_executed": decisions,
            "production_firings": firings,
            "chunk_stats": agent.ExecuteCommandLine("chunk stats"),
        })
        arm["pass"] = bool(
            arm["source_ok"] and run_error in ("", "No Error")
            and decisions is not None and firings is not None and after >= before
        )
    except Exception as exc:
        arm["pass"] = False
        arm["exception"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        os.chdir(old_cwd)
        if kernel is not None:
            try:
                kernel.Shutdown()
            except Exception:
                pass
    return arm


def main():
    result = {
        "phase": 11,
        "run_id": os.environ.get("PHASE11_RUN_ID"),
        "component": "Soar official chunking ablation",
        "soar_source_revision": git_rev(SOAR_SRC),
        "soar_python_package": "soar-sml 9.6.5",
        "agent_relative_path": AGENT_FILE.relative_to(ROOT).as_posix(),
        "official_test_reference": "UnitTests/SoarUnitTests/ChunkingDemoTests.cpp: Demo_Blocks_World_Operator_Subgoaling (6 decisions, 1 expected chunk)",
        "arms": [run_arm("always"), run_arm("never")],
    }
    always, never = result["arms"]
    source_control = (
        always.get("productions_after_source") is not None
        and always.get("productions_after_source") == never.get("productions_after_source")
    )
    decision_control = (
        always.get("decisions_executed") is not None
        and always.get("decisions_executed") == never.get("decisions_executed")
    )
    firing_control = (
        always.get("production_firings") is not None
        and always.get("production_firings") == never.get("production_firings")
    )
    expected_difference = (
        always.get("new_productions") == 1 and never.get("new_productions") == 0
    )
    result["comparison"] = {
        "new_productions_always": always.get("new_productions"),
        "new_productions_never": never.get("new_productions"),
        "chunking_caused_new_production": (
            always.get("new_productions", 0) > never.get("new_productions", 0)
        ),
        "control_source_productions_equal": source_control,
        "control_decisions_equal": decision_control,
        "control_firings_equal": firing_control,
        "expected_official_chunk_difference": expected_difference,
        "acceptance_predicate": "both arms valid; equal source productions/decisions/firings; always=1 and never=0 new productions",
        "interpretation_limit": "One official demo and one bounded run; evidence for this demo's chunking mechanism only, not general learning or TRIL capability.",
    }
    result["pass"] = bool(
        all(a.get("pass") for a in result["arms"])
        and source_control and decision_control and firing_control and expected_difference
    )
    raw_text = json.dumps(result, indent=2, default=str)
    OUT.with_suffix(".raw.log").write_text(raw_text, encoding="utf-8")
    public_text = json.dumps(clean_value(result), indent=2, default=str)
    OUT.write_text(public_text, encoding="utf-8")
    print(public_text)
    print("WROTE", OUT)
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
