"""Create sanitized, bounded Phase 11 evidence copies from raw local logs.

Raw ``.log`` files and raw generator output are never modified.  The publication copy
uses repository-relative paths and removes local identity strings.  Official Alchemy
test parameter/expected-observation payloads are redacted from published logs while
retaining generic test-case IDs, counts, failures, and final status. Official test
identifiers and detailed payloads are redacted. The workspace-only publication review
performs an additional fail-closed forbidden-token scan.
"""
from pathlib import Path
import hashlib
import json
import os
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LOGS = [
    "phase10_interaction_reaudit_paired.log",
    "phase10_revision_reaudit_paired.log",
    "verify_openars_example2.log",
    "verify_openars_activequestion.log",
    "verify_openars_avoid.log",
    "verify_openars_plandeep.log",
    "verify_openars_c_tests.log",
    "verify_hyperon_a1_symbols.log",
    "verify_hyperon_b1_equal_chain.log",
    "verify_hyperon_c3_pln_stv.log",
    "verify_hyperon_e2_states.log",
    "verify_hyperon_test_run_metta.log",
    "verify_hyperon_test_examples.log",
    "alchemy_official_tests_rerun.log",
    "alchemy_official_tests_canonical.log",
    "alchemy_official_tests_numpy126_canonical.log",
    "alchemy_official_tests_numpy123_canonical.log",
    "alchemy_official_tests_historical.log",
    "alchemy_official_tests_historical_runner.log",
]

# These markers describe official test fixtures/expected outputs, not a claim that
# every occurrence is hidden runtime state.  They are used only for redaction and
# for explicit, scoped provenance flags.
ALCHEMY_PAYLOAD_MARKERS = (
    "SeeChemistry", "GroupInChemistry", "POTION_MAP", "STONE_MAP",
    "expected_obs", "make_env_kwargs", "constraint=",
)
SOAR_IDENTITY = re.compile(
    r"(?i)(Soar\s+\d+(?:\.\d+)*\s+on\s+)([^\s\r\n]+)(\s+at\s+)[^\r\n]*"
)


def clean(text):
    """Remove generic local paths and Soar host/timestamp identity from text."""
    text = text.replace(str(ROOT), "<WORKSPACE>")
    text = text.replace(str(ROOT).replace("\\", "/"), "<WORKSPACE>")
    # UNC and POSIX home paths are handled in addition to drive-letter paths.
    text = re.sub(r"(?i)\\\\[^\s\"'`]+", "<WORKSPACE>", text)
    text = re.sub(r"(?i)(?<![\w])/(?:home|Users)/[^\s\"'`]+", "<WORKSPACE>", text)
    text = re.sub(r"(?i)\b[a-z]:[\\/]+[^\s\"'`]+", "<WORKSPACE>", text)
    return SOAR_IDENTITY.sub(r"\1<HOST>\3<TIMESTAMP>", text)


def clean_value(value):
    """Recursively clean strings in a JSON-compatible value before serialization."""
    if isinstance(value, dict):
        return {key: clean_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clean_value(item) for item in value]
    if isinstance(value, tuple):
        return [clean_value(item) for item in value]
    if isinstance(value, str):
        return clean(value)
    return value


def redact_alchemy_log(text):
    """Keep unittest counts/status but remove all detailed official test payloads.

    Test-case identifiers are replaced by sequential generic IDs because some official
    class names themselves contain chemistry terminology.  Continuation lines are
    discarded; the raw local log remains available for independent audit.
    """
    output = []
    in_case = False
    case_number = 0
    current_case = None
    for line in text.splitlines():
        run = re.match(r"^\[ RUN      \] (\S+)", line)
        if run:
            case_number += 1
            current_case = "test-case-%04d" % case_number
            output.append("[ RUN      ] %s <official test parameters redacted>" % current_case)
            in_case = True
            continue
        status = re.match(r"^\[(       OK |  FAILED  |  SKIPPED )\] (\S+)", line)
        if status and in_case:
            output.append("[%s] %s <official test parameters redacted>" %
                          (status.group(1), current_case))
            in_case = False
            continue
        if in_case:
            # If a crashed case did not emit a status line, retain the unittest
            # summary/diagnostic rather than discarding the rest of the log.
            if (line.startswith("Ran ") or line.startswith("FAIL:") or
                    line.startswith("ERROR:") or line.strip() in {"OK", "FAILED"} or
                    line.startswith("FAILED ")):
                in_case = False
            else:
                continue
        # Outside a case, retain only dependency, summary, and diagnostic lines.
        # In particular, array/parameter continuation lines are never copied.
        stripped = line.strip()
        safe = (
            not stripped or line.startswith(("numpy ", "scipy ", "dm_alchemy ",
            "Running tests under ", "Ran ", "OK", "FAILED", "ERROR:", "FAIL:",
            "Traceback", "FutureWarning", "TypeError", "ModuleNotFoundError",
            "DecodeError", "----------------------------------------------------------------------"))
            or "arrays to stack" in line or "numpy.exceptions" in line
            or "No module named" in line or "DecodeError" in line
        )
        if any(marker in line for marker in ALCHEMY_PAYLOAD_MARKERS):
            output.append("<redacted official test fixture/expected-observation payload>")
        elif safe:
            output.append(line)
    suffix = "\n" if text.endswith(("\n", "\r")) else ""
    return "\n".join(output) + suffix


def clean_log(text, name):
    """Clean one raw log, applying format-specific payload redaction."""
    if name.startswith("alchemy_"):
        text = redact_alchemy_log(text)
    return clean(text)


def payload_markers(text):
    """Return distinct marker names that require explicit publication review."""
    return [marker for marker in ALCHEMY_PAYLOAD_MARKERS if marker in text]


def payload_occurrences(text):
    """Count case-sensitive substring occurrences, not distinct marker categories."""
    return sum(text.count(marker) for marker in ALCHEMY_PAYLOAD_MARKERS)


def refresh_official_nested_hashes():
    """Bind standalone official-run JSON to the final centrally sanitized text copies.

    The official runner writes an initial copy for immediate diagnostics. This central
    sanitizer subsequently applies the canonical publication header, so it must also
    refresh every nested evidence digest before the frozen-input manifest is created.
    """
    path = HERE / "official_architecture_verify.json"
    if not path.is_file():
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    active_run = os.environ.get("PHASE11_RUN_ID")
    if active_run and data.get("run_id") != active_run:
        print("Official nested-hash refresh skipped for stale run:", data.get("run_id"))
        return 0
    refreshed = 0
    for key, run in data.get("runs", {}).items():
        reference = run.get("sanitized_text_evidence")
        if not reference:
            continue
        text_path = ROOT / reference
        if not text_path.is_file():
            raise FileNotFoundError("Official sanitized evidence missing for %s: %s" % (key, reference))
        run["sanitized_text_sha256"] = hashlib.sha256(text_path.read_bytes()).hexdigest()
        refreshed += 1
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Fail closed on the exact standalone artifact that will be frozen and published.
    check = json.loads(path.read_text(encoding="utf-8"))
    for key, run in check.get("runs", {}).items():
        reference = run.get("sanitized_text_evidence")
        if reference and run.get("sanitized_text_sha256") != hashlib.sha256((ROOT / reference).read_bytes()).hexdigest():
            raise ValueError("Official nested sanitized hash did not persist: " + key)
    print("Official nested sanitized hashes refreshed:", refreshed)
    return refreshed


def main():
    written = []
    for name in LOGS:
        src = HERE / name
        if not src.is_file():
            print("MISSING (skipped):", name)
            continue
        raw = src.read_bytes()
        text = src.read_text(encoding="utf-8", errors="replace")
        header = (
            "Sanitized evidence copy of " + name + ". Raw local log SHA-256: "
            + hashlib.sha256(raw).hexdigest()
            + ". Local paths/identity strings are replaced; Alchemy fixture and "
            + "expected-observation payloads are redacted where applicable; generic "
            + "test-case IDs, counts, and final status are retained; official test "
            + "identifiers and detailed payloads are redacted.\n\n"
        )
        dst = src.with_suffix(".txt")
        dst.write_text(header + clean_log(text, name), encoding="utf-8")
        written.append(dst.relative_to(ROOT).as_posix())
        print("WROTE", dst.relative_to(ROOT))
    refresh_official_nested_hashes()
    print("Sanitized evidence files:", len(written))


if __name__ == "__main__":
    main()
