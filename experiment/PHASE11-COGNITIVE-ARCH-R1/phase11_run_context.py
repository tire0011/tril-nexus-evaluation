"""Create and verify a frozen Phase 11 run context (orchestration only)."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CONTEXT = HERE / "phase11_run_context.json"
EXP_REL = "experiment/PHASE11-COGNITIVE-ARCH-R1"
CURRENT_JSON = [
    "phase10_interaction_reaudit_results.json",
    "phase10_revision_reaudit_results.json",
    "soar_smoke_results.json",
    "soar_chunking_ablation_results.json",
    "xminigrid_smoke_results.json",
    "alchemy_symbolic_smoke_results.json",
    "alchemy_historical_environment.json",
    "alchemy_reproduction_audit.json",
    "official_architecture_verify.json",
]
STATIC_RECEIPTS = ["xland_dataset_provenance.json", "icarus_manual_receipt.json"]
RAW_LOGS = [
    "phase10_interaction_reaudit_paired.log", "phase10_revision_reaudit_paired.log",
    "verify_openars_example2.log", "verify_openars_activequestion.log",
    "verify_openars_avoid.log", "verify_openars_plandeep.log", "verify_openars_c_tests.log",
    "verify_hyperon_a1_symbols.log", "verify_hyperon_b1_equal_chain.log",
    "verify_hyperon_c3_pln_stv.log", "verify_hyperon_e2_states.log",
    "verify_hyperon_test_run_metta.log", "verify_hyperon_test_examples.log",
    "alchemy_official_tests_rerun.log", "alchemy_official_tests_canonical.log",
    "alchemy_official_tests_numpy126_canonical.log", "alchemy_official_tests_numpy123_canonical.log",
    "alchemy_official_tests_historical.log", "alchemy_official_tests_historical_runner.log",
]
STEPS = ["0_dependencies", "1_interaction", "2_revision", "3_soar", "4_environments", "5_official", "6_alchemy", "7_build"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_context():
    return json.loads(CONTEXT.read_text(encoding="utf-8"))


def write_context(context):
    CONTEXT.write_text(json.dumps(context, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_completion_receipt(context):
    """Write an external digest after finalization, avoiding a self-hash cycle."""
    if context.get("status") not in {"COMPLETED", "COMPLETED_WITH_SKIPS"}:
        raise ValueError("Completion receipt requires a finalized context")
    receipt = CONTEXT.with_suffix(".sha256")
    receipt.write_text(sha(CONTEXT) + "  phase11_run_context.json\n", encoding="utf-8")
    return receipt


def input_names(context):
    names = list(CURRENT_JSON) + list(STATIC_RECEIPTS) + list(RAW_LOGS)
    names += [p.name for p in sorted(HERE.glob("*.py")) if p.name != "alchemy_run_canonical_tests.py"]
    names += [p.name for p in sorted(HERE.glob("requirements-*.txt"))]
    names += [p.name for p in sorted(HERE.glob("venv-*-freeze.txt"))]
    # Skipped steps' stale outputs are deliberately not frozen as current inputs.
    skipped = set(context.get("skipped_steps", []))
    if "5_official" in skipped:
        names = [n for n in names if not n.startswith("verify_") and n != "official_architecture_verify.json"]
    if "6_alchemy" in skipped:
        names = [n for n in names if not n.startswith("alchemy_official_tests_") and n not in {
            "alchemy_historical_environment.json", "alchemy_reproduction_audit.json"}]
    return list(dict.fromkeys(names))


def verify_hashes(context):
    errors = []
    for name, expected in context.get("input_artifact_hashes", {}).items():
        path = HERE / name
        if not path.is_file():
            errors.append("missing:" + name)
        elif sha(path) != expected:
            errors.append("changed:" + name)
    return errors


def init(args):
    stale_receipt = CONTEXT.with_suffix(".sha256")
    if stale_receipt.is_file():
        stale_receipt.unlink()
    skipped = []
    if args.skip_official:
        skipped.append("5_official")
    if args.skip_alchemy:
        skipped.append("6_alchemy")
    context = {
        "artifact": "Phase 11 frozen run context",
        "run_id": args.run_id,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "status": "RUNNING",
        "skipped_steps": skipped,
        "steps": {step: ("SKIPPED" if step in skipped else "PENDING") for step in STEPS},
        "input_artifact_hashes": {},
        "policy": "Current generators must carry this run ID; freeze verifies inputs before build; skipped runs are non-promotable.",
    }
    write_context(context)
    print(json.dumps({"run_id": args.run_id, "skipped_steps": skipped}, indent=2))
    return 0


def freeze(args):
    context = read_context()
    if context.get("run_id") != args.run_id:
        raise ValueError("Run ID mismatch during freeze")
    for step in STEPS[:-1]:
        if step not in context.get("skipped_steps", []):
            context["steps"][step] = "EXECUTED"
    context["steps"]["7_build"] = "PENDING"
    hashes = {}
    missing = []
    for name in input_names(context):
        path = HERE / name
        if not path.is_file():
            missing.append(name)
            continue
        hashes[name] = sha(path)
        if name in CURRENT_JSON:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("run_id") != args.run_id:
                missing.append(name + ":run-id-mismatch")
    if missing:
        raise FileNotFoundError("Cannot freeze run; missing/stale inputs: %s" % missing)
    context["input_artifact_hashes"] = hashes
    context["status"] = "READY_FOR_BUILD"
    context["frozen_utc"] = datetime.now(timezone.utc).isoformat()
    write_context(context)
    print("Frozen input artifacts:", len(hashes))
    return 0


def complete(args):
    context = read_context()
    if context.get("run_id") != args.run_id:
        raise ValueError("Run ID mismatch during completion")
    errors = verify_hashes(context)
    if errors:
        raise ValueError("Inputs changed after freeze: %s" % errors)
    context["steps"]["7_build"] = "EXECUTED"
    context["status"] = "COMPLETED_WITH_SKIPS" if context.get("skipped_steps") else "COMPLETED"
    context["completed_utc"] = datetime.now(timezone.utc).isoformat()
    write_context(context)
    receipt = write_completion_receipt(context)
    print("Run context:", context["status"], context["run_id"])
    print("Run context SHA-256:", receipt.name)
    return 0


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ["init", "freeze", "complete"]:
        p = sub.add_parser(name)
        p.add_argument("--run-id", required=True)
        if name == "init":
            p.add_argument("--skip-official", action="store_true")
            p.add_argument("--skip-alchemy", action="store_true")
    args = parser.parse_args()
    try:
        return {"init": init, "freeze": freeze, "complete": complete}[args.command](args)
    except Exception as exc:
        print("Run-context error: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
