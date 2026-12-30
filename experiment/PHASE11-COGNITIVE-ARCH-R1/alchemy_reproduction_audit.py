"""Derive the Symbolic Alchemy reproduction audit from Git, runtimes, and raw logs.

The official Python environment is executed from separate build/install copies.  The
original clone is read only.  No success, cleanliness, version, or hidden-state flag is
assumed: missing/stale/failed evidence produces a non-promotable result.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

from sanitize_phase11_evidence import clean_value, payload_markers, payload_occurrences

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXT = ROOT / "external" / "phase11"
SOURCE = EXT / "dm_alchemy"
OUT = HERE / "alchemy_reproduction_audit.json"
ENV_RECEIPT = HERE / "alchemy_historical_environment.json"
SMOKE_RESULT = HERE / "alchemy_symbolic_smoke_results.json"
BINARY_REL = "dm_alchemy/ideal_observer/data/perceptual_mapping_randomized_with_random_bottleneck/no_effect_from_partial_chem"
EXPECTED_SOURCE_REV = "68a26254b5c0f15e84fa0c15d66bf0c626ede8e0"
EXPECTED_VERSIONS = {"python": "3.11.9", "numpy": "1.23.5", "scipy": "1.10.1", "dm_alchemy": "1.0.0"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_info(path):
    if not path.is_file():
        return {"available": False}
    data = path.read_bytes()
    return {"available": True, "bytes": len(data), "sha256": sha(data), "first_16_hex": data[:16].hex()}


def git_value(*args):
    return subprocess.check_output(["git", "-C", str(SOURCE), *args], text=True).strip()


def log_info(name, expected_tests=None):
    path = HERE / name
    text_copy = path.with_suffix(".txt")
    base = {
        "workspace_source_log": "experiment/PHASE11-COGNITIVE-ARCH-R1/" + name,
        "sanitized_text_evidence": text_copy.relative_to(ROOT).as_posix() if text_copy.is_file() else None,
        "sanitized_text_sha256": sha(text_copy.read_bytes()) if text_copy.is_file() else None,
    }
    if not path.is_file():
        return {**base, "available": False, "ok": False, "status": "MISSING"}
    raw_hash = sha(path.read_bytes())
    text = path.read_text(encoding="utf-8", errors="replace")
    ran = re.search(r"Ran (\d+) tests in ([0-9.]+)s", text)
    errors = len(re.findall(r"^ERROR:", text, re.M))
    failures = len(re.findall(r"^FAIL:", text, re.M))
    ok_cases = len(re.findall(r"^\[       OK \]", text, re.M))
    final_ok = bool(re.search(r"^OK[ \t]*\r?$", text, re.M))
    tests_run = int(ran.group(1)) if ran else None
    summary_ok = bool(ran and final_ok and errors == 0 and failures == 0)
    expected_ok = expected_tests is None or (tests_run == expected_tests and ok_cases == expected_tests)
    sanitized_current = False
    if text_copy.is_file():
        copy_text = text_copy.read_text(encoding="utf-8", errors="replace")
        match = re.search(r"Raw local log SHA-256: ([0-9a-f]{64})", copy_text)
        sanitized_current = bool(match and match.group(1) == raw_hash)
    ok = summary_ok and expected_ok
    return {
        **base,
        "available": True,
        "workspace_source_log_sha256": raw_hash,
        "sanitized_copy_current": sanitized_current,
        "tests_run": tests_run,
        "seconds": float(ran.group(2)) if ran else None,
        "errors": errors,
        "failures": failures,
        "ok_test_cases": ok_cases,
        "final_ok": final_ok,
        "expected_tests": expected_tests,
        "ok": ok,
        "status": "PASS" if ok else "FAIL",
        "decode_error": "DecodeError" in text,
        "numpy_stack_type_error": "TypeError: arrays to stack must be passed" in text,
        "numpy_stack_deprecation_warning": "FutureWarning: arrays to stack must be passed" in text,
        "missing_numpy_exceptions": "No module named 'numpy.exceptions'" in text,
    }


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8")), True
    except Exception:
        return {}, False


def main():
    current_run = os.environ.get("PHASE11_RUN_ID")
    source_revision = git_value("rev-parse", "HEAD")
    source_status = git_value("status", "--porcelain", "--untracked-files=all")
    source_modified = bool(source_status)
    canonical = subprocess.check_output(["git", "-C", str(SOURCE), "show", "HEAD:" + BINARY_REL])
    worktree_path = SOURCE / BINARY_REL
    worktree = worktree_path.read_bytes()
    canonical_copy = EXT / "dm_alchemy-build-canonical" / BINARY_REL
    installed_copy = EXT / "alchemy-canonical-site" / BINARY_REL
    canonical_info = file_info(canonical_copy)
    installed_info = file_info(installed_copy)
    canonical_hash = sha(canonical)
    copies_match = bool(
        canonical_info.get("available") and installed_info.get("available")
        and canonical_info.get("sha256") == canonical_hash
        and installed_info.get("sha256") == canonical_hash
    )
    crlf_expansion = worktree != canonical and worktree.replace(b"\r\n", b"\n") == canonical
    binary_diagnosis = bool(crlf_expansion and copies_match)

    runs = {
        "original_checkout_current_dependencies": log_info("alchemy_official_tests_rerun.log"),
        "canonical_checkout_numpy_2_4_6": log_info("alchemy_official_tests_canonical.log"),
        "canonical_checkout_numpy_1_26_4": log_info("alchemy_official_tests_numpy126_canonical.log"),
        "canonical_checkout_numpy_1_23_5_without_compatible_scipy": log_info("alchemy_official_tests_numpy123_canonical.log"),
        "canonical_checkout_numpy_1_23_5_scipy_1_10_1": log_info("alchemy_official_tests_historical.log", expected_tests=88),
        "canonical_checkout_historical_runner_verification": log_info("alchemy_official_tests_historical_runner.log", expected_tests=88),
    }
    receipt, receipt_available = load_json(ENV_RECEIPT)
    receipt_versions_ok = all(receipt.get(key) == value for key, value in EXPECTED_VERSIONS.items())
    receipt_run_ok = receipt.get("run_id") == current_run
    receipt_paths_ok = all(
        (ROOT / value).is_file()
        for value in receipt.get("module_paths", {}).values()
        if value != "outside-workspace"
    ) and bool(receipt.get("module_paths"))
    receipt_source_ok = (
        receipt.get("source_revision") == source_revision
        and receipt.get("source_git_status", "") == source_status
    )
    environment_ok = bool(
        receipt_available and receipt_versions_ok and receipt_run_ok
        and receipt_paths_ok and receipt_source_ok
    )
    smoke, smoke_available = load_json(SMOKE_RESULT)
    smoke_ok = bool(smoke_available and smoke.get("checks", {}).get("pass"))
    smoke_payload_count = payload_occurrences(json.dumps(smoke, ensure_ascii=False))
    full_payload_count = 0
    full_payload_file_categories = 0
    for name in [
        "alchemy_official_tests_rerun.log", "alchemy_official_tests_canonical.log",
        "alchemy_official_tests_numpy126_canonical.log", "alchemy_official_tests_numpy123_canonical.log",
        "alchemy_official_tests_historical.log", "alchemy_official_tests_historical_runner.log",
    ]:
        path = HERE / name
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            full_payload_count += payload_occurrences(text)
            full_payload_file_categories += len(payload_markers(text))

    successful = runs["canonical_checkout_numpy_1_23_5_scipy_1_10_1"]
    runner = runs["canonical_checkout_historical_runner_verification"]
    suite_ok = bool(
        successful.get("ok") and runner.get("ok")
        and successful.get("sanitized_copy_current") and runner.get("sanitized_copy_current")
    )
    source_rev_ok = source_revision == EXPECTED_SOURCE_REV
    capability_ok = bool(binary_diagnosis and suite_ok and environment_ok and smoke_ok and source_rev_ok)
    provenance_ok = bool(capability_ok and not source_modified)
    result = {
        "phase": 11,
        "run_id": current_run,
        "component": "Symbolic Alchemy official-source reproduction audit",
        "source_revision": source_revision,
        "source_revision_expected": EXPECTED_SOURCE_REV,
        "source_revision_match": source_rev_ok,
        "source_git_status": source_status,
        "source_modified": source_modified,
        "package": "dm-alchemy 1.0.0",
        "binary_checkout_diagnosis": {
            "file": BINARY_REL,
            "canonical_git_blob": {"bytes": len(canonical), "sha256": canonical_hash, "first_16_hex": canonical[:16].hex()},
            "original_worktree": file_info(worktree_path),
            "canonical_archive_copy": canonical_info,
            "canonical_install_copy": installed_info,
            "canonical_copies_match": copies_match,
            "worktree_has_crlf_expansion": crlf_expansion,
            "crlf_pairs_in_worktree": worktree.count(b"\r\n"),
            "lf_bytes_in_canonical": canonical.count(b"\n"),
            "interpretation": "The original Windows checkout expanded binary 0x0a bytes to 0x0d 0x0a. This corrupted protobuf wire data; it was not an LFS pointer or evidence that the official environment was unavailable.",
            "canonical_recovery": "git -c core.autocrlf=false archive HEAD, extracted into a separate build copy; no upstream files edited",
            "diagnosis_pass": binary_diagnosis,
        },
        "runs": runs,
        "runtime_receipt": {
            "path": ENV_RECEIPT.relative_to(ROOT).as_posix(),
            "available": receipt_available,
            "run_id_match": receipt_run_ok,
            "versions_match": receipt_versions_ok,
            "module_paths_exist": receipt_paths_ok,
            "source_revision_and_status_match": receipt_source_ok,
            "environment_pass": environment_ok,
            "observed": receipt,
        },
        "payload_and_hidden_state_assessment": {
            "smoke_scope": "serialized symbolic smoke result only",
            "smoke_sensitive_payload_marker_occurrences": smoke_payload_count,
            "smoke_hidden_chemistry_or_latent_state_logged": bool(smoke_payload_count),
            "full_suite_official_fixture_or_expected_output_payloads_present": full_payload_count > 0,
            "full_suite_payload_marker_occurrences": full_payload_count,
            "full_suite_payload_marker_occurrence_definition": "Sum of case-sensitive substring counts for each of the seven redaction markers across the six available raw logs; repeated occurrences are counted.",
            "full_suite_payload_marker_file_categories": full_payload_file_categories,
            "full_suite_payload_marker_file_category_definition": "Sum of distinct marker names present per raw log (maximum seven per file); this is not a substring-occurrence count.",
            "full_suite_hidden_runtime_state_logged": None,
            "full_suite_assessment": "Official test fixtures/expected outputs are present in raw logs and redacted in publication; hidden runtime state was not established either way.",
            "publication_redaction": "Generic test-case IDs and summary/status lines are retained; detailed fixture and expected-observation payloads are omitted from published logs.",
        },
        "successful_environment": {
            "python": receipt.get("python"),
            "numpy": receipt.get("numpy"),
            "scipy": receipt.get("scipy"),
            "dm_alchemy": receipt.get("dm_alchemy"),
            "official_symbolic_alchemy_test": {key: successful.get(key) for key in ["tests_run", "seconds", "errors", "failures", "ok_test_cases", "final_ok", "ok"]},
            "independent_runner_verification": {key: runner.get(key) for key in ["tests_run", "seconds", "errors", "failures", "ok_test_cases", "final_ok", "ok", "sanitized_text_evidence", "sanitized_copy_current"]},
            "runner_script": "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_run_historical_tests.py",
            "symbolic_smoke": "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_symbolic_smoke_results.json",
            "unity_or_docker_required_for_symbolic_python": False if smoke_ok else None,
            "scope": "tested symbolic Python smoke and official suite only",
        },
        "capability_status": "PASS" if capability_ok else ("PARTIAL" if suite_ok or smoke_ok else "BLOCKED"),
        "provenance_status": "VERIFIED" if provenance_ok else "UNKNOWN",
        "promotable": provenance_ok,
        "capability_attribution": "Official dm-alchemy environment and test suite; this is environment reproduction, not autonomous learning or TRIL capability.",
        "limitations": [
            "The successful full-suite run uses historical NumPy/SciPy versions selected for the 2023 codebase; current dependency versions expose legacy API incompatibilities.",
            "The smoke test and test suite do not train an agent or establish cognitive learning.",
            "Full-suite raw logs contain official test fixture/expected-output payloads; published copies redact them, and hidden runtime state is not inferred from their presence.",
            "Build/install copies are experimental artifacts and are not redistributed.",
        ],
    }
    raw_text = json.dumps(result, indent=2, ensure_ascii=False)
    OUT.with_suffix(".raw.log").write_text(raw_text, encoding="utf-8")
    OUT.write_text(json.dumps(clean_value(result), indent=2, ensure_ascii=False), encoding="utf-8")
    print("WROTE", OUT)
    print(json.dumps({"binary_diagnosis": binary_diagnosis, "successful_suite": suite_ok,
                      "environment": environment_ok, "capability_status": result["capability_status"],
                      "provenance_status": result["provenance_status"]}, indent=2))
    return 0 if provenance_ok else 1


if __name__ == "__main__":
    sys.exit(main())
