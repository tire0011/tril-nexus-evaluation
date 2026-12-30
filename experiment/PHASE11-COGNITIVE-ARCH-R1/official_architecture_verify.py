"""Re-run bounded official OpenNARS and Hyperon examples with strict evidence checks.

OpenNARS runs its unmodified static Linux binary under WSL2. Hyperon runs the official
Metta scripts and Python unittest suites with the isolated Phase 11 environment. No
upstream source is edited and no hidden answers are used. PASS requires anchored
actual-output matches, exact expected counts, zero error markers, and exit code zero.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess

from sanitize_phase11_evidence import clean_log

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXT = ROOT / "external" / "phase11"
OPENARS = EXT / "openars-build-zig"
OPENARS_SRC = EXT / "OpenNARS-for-Applications"
HYPERON = EXT / "hyperon-experimental"
PYTHON = ROOT / "venv-phase11" / "Scripts" / "python.exe"
METTA = ROOT / "venv-phase11" / "Scripts" / "metta.exe"
OUT = HERE / "official_architecture_verify.json"

ERROR_PATTERNS = {
    "traceback": r"^Traceback",
    "failed_summary": r"^FAILED",
    "error_summary": r"^ERROR:",
    "failure_summary": r"^FAIL:",
    "error_line": r"^\s*Error:",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wsl_path(path):
    text = str(path).replace("\\", "/")
    if len(text) >= 3 and text[1] == ":":
        return "/mnt/" + text[0].lower() + text[2:]
    return text


def line_literal(value):
    return r"^[ \t]*" + re.escape(value) + r"[ \t]*\r?$"


def line_prefix(value):
    return r"^[ \t]*" + re.escape(value) + r"[^\r\n]*\r?$"


def line_with_fragments(prefix, *fragments):
    """Anchor a line prefix and require every quoted fragment on that same line."""
    lookaheads = "".join(r"(?=[^\r\n]*" + re.escape(fragment) + r")" for fragment in fragments)
    return r"^[ \t]*" + re.escape(prefix) + lookaheads + r"[^\r\n]*\r?$"


def run_logged(name, command, cwd=None, env=None, timeout=120, expected=None):
    """Execute once and record anchored expected-count and error-marker checks."""
    expected = expected or {}
    log = HERE / (name + ".log")
    try:
        proc = subprocess.run(command, cwd=cwd, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=timeout)
        output = proc.stdout or ""
        rc = proc.returncode
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        rc = None
        timed_out = True
    log.write_text(output, encoding="utf-8")
    text_copy = log.with_suffix(".txt")
    header = (
        "Sanitized evidence copy of " + log.name + ". Raw local log SHA-256: " + sha(log)
        + ". Local paths/identity strings are replaced; bounded scientific output is retained.\n\n"
    )
    text_copy.write_text(header + clean_log(output, log.name), encoding="utf-8")
    checks = {}
    for label, (pattern, expected_count) in expected.items():
        observed_count = len(re.findall(pattern, output, re.M))
        checks[label] = {
            "pattern": pattern,
            "expected_count": expected_count,
            "observed_count": observed_count,
            "pass": observed_count == expected_count,
        }
    error_counts = {
        label: len(re.findall(pattern, output, re.M))
        for label, pattern in ERROR_PATTERNS.items()
    }
    errors_absent = all(value == 0 for value in error_counts.values())
    passed = (
        rc == 0 and not timed_out and errors_absent
        and all(check["pass"] for check in checks.values())
    )
    return {
        "workspace_source_log": log.relative_to(ROOT).as_posix(),
        "workspace_source_log_sha256": sha(log),
        "sanitized_text_evidence": text_copy.relative_to(ROOT).as_posix(),
        "sanitized_text_sha256": sha(text_copy),
        "returncode": rc,
        "timed_out": timed_out,
        "output_lines": len(output.splitlines()),
        "expected_checks": checks,
        "error_marker_counts": error_counts,
        "errors_absent": errors_absent,
        "pass": passed,
    }


def openars_command(example=None, selftest=False):
    binary = wsl_path(OPENARS / "NAR")
    if selftest:
        inside = "cd %s && ./NAR" % wsl_path(OPENARS)
    else:
        source = wsl_path(OPENARS_SRC / "examples" / "nal" / (example + ".nal"))
        inside = "cd %s && ./NAR shell < %s" % (wsl_path(OPENARS), source)
    return ["wsl", "-e", "bash", "-lc", inside]


def add_run(result, architecture, key, log_name, command, **kwargs):
    run = run_logged(log_name, command, **kwargs)
    run["architecture"] = architecture
    result["runs"][key] = run


def main():
    result = {
        "phase": 11,
        "component": "Official OpenNARS and Hyperon verification",
        "run_id": os.environ.get("PHASE11_RUN_ID"),
        "runs": {},
    }
    openars = "OpenNARS for Applications"
    hyperon = "OpenCog Hyperon"
    examples = {
        "example2": {
            "pick_operation": (line_literal("^pick executed with args ({SELF} * duck)"), 1),
            "go_operation": (line_literal("^go executed with args ({SELF} * away)"), 1),
        },
        "activequestion": {
            "go_operation": (line_literal("^go executed with args ({SELF} * bedroom)"), 1),
            "say_operation": (line_literal("^say executed with args ({SELF} * bedroom)"), 1),
        },
        "avoid": {
            "right_operation": (line_prefix("^right executed with args"), 1),
            "decision_expectation": (line_with_fragments(
                "decision expectation=0.545723 ",
                "implication: <(a &/ ^right) =/> G>.",
                "Truth: frequency=0.700000 confidence=0.900000"), 1),
        },
        "plandeep": {
            "left_operation": (line_prefix("^left executed with args"), 1),
            "decision_expectation": (line_with_fragments(
                "decision expectation=0.540624 ",
                "implication: <(a &/ ^left) =/> b>.",
                "Truth: frequency=1.000000 confidence=0.900000"), 1),
        },
    }
    for name, expected in examples.items():
        add_run(result, openars, "openars_" + name, "verify_openars_" + name,
                openars_command(name), expected=expected, timeout=120)
    add_run(result, openars, "openars_c_tests", "verify_openars_c_tests",
            openars_command(selftest=True),
            expected={"c_tests_success": (line_literal("All C tests ran successfully, run python3 evaluation.py for more comprehensive evaluation!"), 1)},
            timeout=120)

    script_counts = {"a1_symbols": 7, "b1_equal_chain": 8, "c3_pln_stv": 5, "e2_states": 14}
    for name, count in script_counts.items():
        script = HYPERON / "python" / "tests" / "scripts" / (name + ".metta")
        add_run(result, hyperon, "hyperon_" + name, "verify_hyperon_" + name,
                [str(METTA), str(script)], cwd=HYPERON,
                expected={"unit_result_lines": (line_literal("[()]"), count)}, timeout=120)

    env = os.environ.copy()
    env["PYTHONPATH"] = "python/tests"
    for name, count in [("test_run_metta", 5), ("test_examples", 8)]:
        add_run(result, hyperon, "hyperon_" + name, "verify_hyperon_" + name,
                [str(PYTHON), "-u", "-m", "unittest", name], cwd=HYPERON, env=env,
                expected={
                    "test_count": (r"^Ran %d tests in [0-9.]+s[ \t]*\r?$" % count, 1),
                    "final_ok": (line_literal("OK"), 1),
                }, timeout=120)

    values = list(result["runs"].values())
    result["pass"] = all(x["pass"] for x in values)
    result["capability_status"] = (
        "PASS" if result["pass"] else ("PARTIAL" if any(x["pass"] for x in values) else "FAIL")
    )
    result["provenance_status"] = (
        "VERIFIED" if all((HERE / (Path(x["workspace_source_log"]).name)).is_file() for x in values)
        else "UNKNOWN"
    )
    result["capability_attribution"] = "Official OpenNARS-for-Applications and Hyperon examples/tests; not TRIL execution and not general-intelligence evidence."
    result["limitations"] = [
        "OpenNARS uses a separately built static Linux/musl binary under WSL2; the official source clone is unchanged.",
        "Hyperon describes itself as pre-alpha; these are smoke/tests of existing examples, not a cognitive evaluation.",
        "Anchored output/count checks validate these bounded examples only; they do not establish learned cognition or TRIL integration.",
        "No Soar episodic/semantic-memory or reinforcement-learning behavior is claimed from these runs.",
    ]
    OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    print(json.dumps({k: {"pass": v["pass"], "returncode": v["returncode"]} for k, v in result["runs"].items()}, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
