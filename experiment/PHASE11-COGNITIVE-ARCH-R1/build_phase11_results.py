"""Build sanitized Phase 11 machine-readable results and evidence from executed artifacts.

Run from the workspace root with any Python 3.11 interpreter.  The builder reads only
relative artifact paths, writes repository-relative references, and does not modify upstream.
"""
from pathlib import Path
import datetime
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RES = ROOT / "results"
sys.path.insert(0, str(HERE))
from phase11_mechanism_map import TRIL_REV, PHASE10_REV, MECHANISMS, ARCHITECTURES
from sanitize_phase11_evidence import clean, clean_log

EXP_REL = "experiment/PHASE11-COGNITIVE-ARCH-R1"
CONTEXT = HERE / "phase11_run_context.json"


def active_run_id():
    if os.environ.get("PHASE11_RUN_ID"):
        return os.environ["PHASE11_RUN_ID"]
    try:
        return json.loads(CONTEXT.read_text(encoding="utf-8")).get("run_id")
    except Exception:
        return None


RUN_ID = active_run_id()


def load(name):
    if not RUN_ID:
        raise ValueError("A non-null frozen run ID is required for every current input")
    data = json.loads((HERE / name).read_text(encoding="utf-8"))
    if data.get("run_id") != RUN_ID:
        raise ValueError("Stale or mixed-run artifact: %s (expected run %s, found %s)" %
                         (name, RUN_ID, data.get("run_id")))
    return data


def verify_frozen_context():
    if not CONTEXT.is_file():
        raise ValueError("Builder requires phase11_run_context.json; use scripts/14-run-phase11.ps1")
    if not RUN_ID:
        raise ValueError("Builder requires a non-null frozen run ID")
    context = json.loads(CONTEXT.read_text(encoding="utf-8"))
    if context.get("run_id") != RUN_ID:
        raise ValueError("Run context/run ID mismatch")
    if context.get("status") != "READY_FOR_BUILD":
        raise ValueError("Builder requires a frozen READY_FOR_BUILD context; current status=%s" % context.get("status"))
    for name, expected in context.get("input_artifact_hashes", {}).items():
        path = HERE / name
        if not path.is_file():
            raise FileNotFoundError("Frozen input missing: " + name)
        if sha(path) != expected:
            raise ValueError("Frozen input changed before build: " + name)
    return context


def write_skip_package(context):
    """Write a conservative development package without reading stale result inputs."""
    RES.mkdir(exist_ok=True)
    if not context or not RUN_ID:
        raise ValueError("Skip packages require a frozen context and non-null run ID")
    skipped = context.get("skipped_steps", [])
    record = {
        "evidence_id": "P11-SKIP", "phase": 11, "run_id": RUN_ID, "tested_revision": TRIL_REV,
        "hypothesis": "A skipped Phase 11 run can reuse earlier verified artifacts.",
        "experimental_setup": "Runner-requested skipped steps: %s" % skipped,
        "expected_outcome": "No skipped result is promoted.",
        "observed_outcome": "Skip package only; all current capability claims are NOT_RUN/UNKNOWN and no earlier result was read.",
        "evidence_refs": [EXP_REL + "/phase11_run_context.json"],
        "capability_attribution": "No cognitive attribution; orchestration skip receipt only",
        "capability_status": "NOT_RUN", "provenance_status": "UNKNOWN", "promotable": False,
        "limitations": "Development skip package; rerun all required steps for a promotable frozen package.",
    }
    results = {
        "phase": 11, "run_id": RUN_ID, "title": "Phase 11 skipped development run",
        "date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "SKIPPED_DEVELOPMENT_RUN_NOT_PROMOTABLE", "tested_revision": TRIL_REV,
        "taxonomy": {"capability_status": ["PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT_RUN", "UNSUPPORTED"],
                     "provenance_status": ["VERIFIED", "UNKNOWN", "MISMATCH"]},
        "sections": {}, "key_findings": ["Skipped steps were not replaced with stale verified artifacts."],
        "evidence": ["results/phase11-evidence.jsonl"], "artifact_hashes": {}, "historical_artifact_hashes": {},
    }
    (RES / "phase11-evidence.jsonl").write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    results_path = RES / "phase11-results.json"
    results_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    (RES / "phase11-results.sha256").write_text(sha(results_path) + "  results/phase11-results.json\n", encoding="utf-8")
    print("WROTE non-promotable skip package for", skipped)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def mean_sd(values):
    values = list(values)
    return {
        "n": len(values),
        "mean": statistics.mean(values) if values else None,
        "sample_sd": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values) if values else None,
        "max": max(values) if values else None,
    }


def clean_text(text):
    """Remove local absolute paths and identity strings without embedding them here."""
    return clean(text)


def compact_interaction(data):
    runs = []
    for r in data["runs"]:
        a = r["active"]
        p = r["passive_matched_total"]
        l = r["passive_matched_learning_only"]
        runs.append({
            "seed": r["seed"], "eq_step_budget": r["eq_step_budget"],
            "evaluation_seed": r["evaluation_seed"],
            "active_accuracy": a["accuracy"], "passive_total_accuracy": p["accuracy"],
            "passive_learning_only_accuracy": l["accuracy"],
            "active_total_actions": a["total_actions"], "passive_total_actions": p["total_actions"],
            "active_total_resets": a["total_resets"], "passive_total_resets": p["total_resets"],
            "active_learning_membership_queries": a["counts"]["learning"]["membership_queries"],
            "active_learning_actions": a["learning_actions"],
            "active_conformance_actions": a["conformance_actions"],
            "active_conformance_resets": a["conformance_resets"],
            "active_cached_queries": a.get("cached_queries", a.get("cache_saved")),
            "passive_learning_only_actions": l["total_actions"],
            "passive_learning_only_resets": l["total_resets"],
            "counter_crosscheck": a["counter_crosscheck"],
        })
    aggregates = []
    for budget in data["eq_step_budgets"]:
        rs = [r for r in data["runs"] if r["eq_step_budget"] == budget]
        av = [r["active"]["accuracy"] for r in rs]
        pv = [r["passive_matched_total"]["accuracy"] for r in rs]
        lv = [r["passive_matched_learning_only"]["accuracy"] for r in rs]
        aggregates.append({
            "eq_step_budget": budget,
            "active_accuracy": mean_sd(av), "passive_total_accuracy": mean_sd(pv),
            "passive_learning_only_accuracy": mean_sd(lv),
            "paired_accuracy_difference_active_minus_passive": mean_sd([a - p for a, p in zip(av, pv)]),
            "active_total_actions": [r["active"]["total_actions"] for r in rs],
            "passive_total_actions": [r["passive_matched_total"]["total_actions"] for r in rs],
            "active_total_resets": [r["active"]["total_resets"] for r in rs],
            "passive_total_resets": [r["passive_matched_total"]["total_resets"] for r in rs],
            "active_learning_membership_queries": [r["active"]["counts"]["learning"]["membership_queries"] for r in rs],
            "active_conformance_actions": [r["active"]["conformance_actions"] for r in rs],
            "active_conformance_resets": [r["active"]["conformance_resets"] for r in rs],
            "active_cached_queries": [r["active"].get("cached_queries", r["active"].get("cache_saved")) for r in rs],
            "all_action_reset_budgets_match": all(
                r["active"]["total_actions"] == r["passive_matched_total"]["total_actions"]
                and r["active"]["total_resets"] == r["passive_matched_total"]["total_resets"] for r in rs),
            "all_evaluation_seeds_match": all(
                r["active"]["evaluation_seed"] == r["passive_matched_total"]["evaluation_seed"]
                == r["passive_matched_learning_only"]["evaluation_seed"] for r in rs),
            "exactly_equal_accuracy_pairs": sum(a == p for a, p in zip(av, pv)),
        })
    return {
        "tool": data["tool"], "seeds": data["seeds"], "eq_step_budgets": data["eq_step_budgets"],
        "protocol": data["held_out_evaluation"],
        "metric_definitions": {
            "membership_queries": "Whole SUL.query calls reaching the counting SUL (CacheSUL misses); one query can execute multiple environment actions.",
            "cached_queries": "Whole-query CacheSUL hits (AALpy cache_saved/num_cached_queries); a hit executes no environment action and is not an action count.",
            "actions": "Input symbols executed by the environment, separated into learning and conformance phases; units are actions, not membership queries.",
            "resets": "SUL.pre/reset calls, separated into learning and conformance phases.",
            "conformance": "RandomWalkEqOracle interactions; queries_eq_oracle in AALpy data is reported as conformance resets, not as a perfect equivalence-query count.",
            "held_out": "400 evaluator-only sequences; identical seed/sequences across arms within each paired run and excluded from learning totals.",
        },
        "aggregates": aggregates, "runs": runs,
        "source_artifact": EXP_REL + "/phase10_interaction_reaudit_results.json",
        "superseded_unpaired_artifact": EXP_REL + "/phase10_interaction_reaudit_results_initial_unpaired.json",
    }


def compact_revision(data):
    runs = []
    for r in data["runs"]:
        c = r["complete_relearning"]
        f = r["fresh_lsharp"]
        a = r["adaptive_reference"]
        runs.append({
            "seed": r["seed"], "mutation": r["mutation"],
            "original_evaluation_seed": r["original_evaluation_seed"],
            "changed_evaluation_seed": r["changed_evaluation_seed"],
            "old_model_accuracy_on_changed_env": r["old_model_accuracy_on_changed_env"],
            "detection_monitor": r["detection_monitor"],
            "complete": {k: c.get(k) for k in ["accuracy", "learned_states", "learning_membership_queries", "learning_actions", "learning_resets", "conformance_actions", "conformance_resets", "total_actions", "total_resets", "cached_queries", "learning_rounds", "evaluation_seed", "counter_crosscheck"]},
            "fresh_lsharp": {k: f.get(k) for k in ["accuracy", "learned_states", "learning_membership_queries", "learning_actions", "learning_resets", "conformance_actions", "conformance_resets", "total_actions", "total_resets", "cached_queries", "learning_rounds", "evaluation_seed", "counter_crosscheck"]},
            "adaptive_reference": {k: a.get(k) for k in ["accuracy", "learned_states", "learning_membership_queries", "learning_actions", "learning_resets", "conformance_actions", "conformance_resets", "total_actions", "total_resets", "cached_queries", "learning_rounds", "evaluation_seed", "counter_crosscheck", "reference_assistance"]},
            "comparison": r.get("comparison"),
            "same_changed_environment_evaluation_seed": len({c.get("evaluation_seed"), f.get("evaluation_seed"), a.get("evaluation_seed"), r["changed_evaluation_seed"]}) == 1,
            "complete_relearning_fields_populated": all(c.get(k) is not None for k in ["learned_states", "learning_membership_queries", "cached_queries", "learning_rounds"]),
        })
    return {
        "tool": data["tool"], "eq_step_budget": data["eq_step_budget"],
        "protocol": data["held_out_evaluation"], "runs": runs,
        "complete_total_actions": [r["complete_relearning"]["total_actions"] for r in data["runs"]],
        "fresh_lsharp_total_actions": [r["fresh_lsharp"]["total_actions"] for r in data["runs"]],
        "adaptive_total_actions": [r["adaptive_reference"]["total_actions"] for r in data["runs"]],
        "complete_vs_adaptive_total_actions_ratio": [r["comparison"]["complete_vs_adaptive_total_actions_ratio"] for r in data["runs"]],
        "complete_vs_adaptive_learning_actions_ratio": [r["comparison"]["complete_vs_adaptive_learning_actions_ratio"] for r in data["runs"]],
        "source_artifact": EXP_REL + "/phase10_revision_reaudit_results.json",
        "superseded_unpaired_artifact": EXP_REL + "/phase10_revision_reaudit_results_initial_unpaired.json",
        "interpretation": "Reference-assisted Adaptive L# is not labeled incremental belief revision. It shows no consistent total-cost advantage and still performs about 1000 conformance actions per run; complete fresh L* remains complete relearning.",
    }


def compact_soar():
    smoke = load("soar_smoke_results.json")
    ab = load("soar_chunking_ablation_results.json")
    arms = []
    for a in ab["arms"]:
        arms.append({k: a.get(k) for k in ["learning_mode", "decision_budget", "productions_after_source", "productions_after_run", "new_productions", "stats_decisions", "stats_firings", "decisions_executed", "production_firings", "source_error", "run_error", "new_production_lines", "pass"]})
    return {
        "source_revision": ab["soar_source_revision"], "package": ab["soar_python_package"],
        "license": "BSD-2-Clause", "agent": ab["agent_relative_path"],
        "official_test_reference": ab["official_test_reference"],
        "smoke_pass": smoke["checks"].get("pass"), "ablation_pass": ab.get("pass"),
        "arms": arms, "comparison": ab["comparison"],
        "source_artifacts": [EXP_REL + "/soar_smoke_results.json", EXP_REL + "/soar_chunking_ablation_results.json"],
        "attribution": "Official Soar mechanism only; not TRIL and not general intelligence.",
    }


def compact_official_verify():
    data = load("official_architecture_verify.json")
    runs = data["runs"]
    for key, run in runs.items():
        raw_name = Path(run["workspace_source_log"]).name
        text_copy = HERE / (Path(raw_name).stem + ".txt")
        if not text_copy.is_file():
            raise FileNotFoundError("Missing sanitized official evidence: %s" % text_copy.name)
        expected_reference = rel(text_copy)
        actual_digest = sha(text_copy)
        if run.get("sanitized_text_evidence") != expected_reference:
            raise ValueError("Standalone official evidence reference is stale: " + key)
        if run.get("sanitized_text_sha256") != actual_digest:
            raise ValueError("Standalone official nested sanitized hash is stale: " + key)
        # Keep the consolidated copy identical to the validated standalone record.
        run["sanitized_text_evidence"] = expected_reference
        run["sanitized_text_sha256"] = actual_digest
    specifications = [
        ("OpenNARS for Applications", "openars_", {
            "openars_example2", "openars_activequestion", "openars_avoid",
            "openars_plandeep", "openars_c_tests"},
         "Official OpenNARS-for-Applications C tests and NAL examples only."),
        ("OpenCog Hyperon", "hyperon_", {
            "hyperon_a1_symbols", "hyperon_b1_equal_chain", "hyperon_c3_pln_stv",
            "hyperon_e2_states", "hyperon_test_run_metta", "hyperon_test_examples"},
         "Official Hyperon Metta scripts and Python unittest suites only; pre-alpha project."),
    ]
    grouped = {}
    claimed_keys = set()
    for architecture, prefix, expected_keys, attribution in specifications:
        selected = {key: value for key, value in runs.items() if key.startswith(prefix)}
        if set(selected) != expected_keys:
            raise ValueError("Unexpected %s run keys: %s" % (architecture, sorted(selected)))
        if any(value.get("architecture") != architecture for value in selected.values()):
            raise ValueError("Cross-attributed official run in " + architecture)
        claimed_keys.update(selected)
        group_pass = all(value.get("pass") is True for value in selected.values())
        group_prov = "VERIFIED" if data.get("provenance_status") == "VERIFIED" else "UNKNOWN"
        grouped[architecture] = {
            "pass": group_pass,
            "capability_status": "PASS" if group_pass else "PARTIAL",
            "provenance_status": group_prov,
            "runs": selected,
            "source_artifact": EXP_REL + "/official_architecture_verify.json",
            "attribution": attribution,
            "limitations": data["limitations"],
        }
    if set(runs) != claimed_keys:
        raise ValueError("Unassigned official runs: %s" % sorted(set(runs) - claimed_keys))
    return grouped


def source_audit():
    names = ["nexus_academy_learn.py", "nexus_academy_procedural.py", "nexus_academy_compose.py", "nexus_academy_organize.py", "nexus_academy_rules.py", "nexus_academy_compiler.py", "nexus_academy_math_baseline.py", "nexus_academy_a1.py", "acl_controller.py", "evaluate.py", "train.py"]
    old = ROOT / "repo" / "tril-nexus-phase6"
    new = ROOT / "repo" / "tril-nexus-phase11-src"

    def revision(base):
        return subprocess.check_output(["git", "-C", str(base), "rev-parse", "HEAD"], text=True).strip()

    def status(base):
        return subprocess.check_output(["git", "-C", str(base), "status", "--porcelain", "--untracked-files=all"], text=True)

    old_revision, new_revision = revision(old), revision(new)
    if old_revision != PHASE10_REV or new_revision != TRIL_REV:
        raise ValueError("Source revision mismatch: phase6=%s phase11=%s" % (old_revision, new_revision))
    old_status, new_status = status(old), status(new)

    def info(base, name):
        # Compare canonical Git blobs, not a sparse/dirty worktree.  Missing blobs
        # are explicit failures and can never compare equal to another missing blob.
        proc = subprocess.run(["git", "-C", str(base), "show", "HEAD:" + name],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            return {"exists": False}
        data = proc.stdout
        return {"exists": True, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    rows = []
    for name in names:
        a, b = info(old, name), info(new, name)
        identical = bool(a.get("exists") and b.get("exists") and a.get("sha256") == b.get("sha256"))
        rows.append({"file": name, "phase6": a, "phase11": b, "byte_identical": identical})
    return {
        "current_revision": new_revision, "previous_revision": old_revision,
        "comparison_basis": "canonical Git blobs at the pinned HEAD revisions; sparse/dirty worktrees are not used as byte evidence",
        "phase6_worktree_clean": not bool(old_status.strip()),
        "phase11_worktree_clean": not bool(new_status.strip()),
        "phase6_worktree_status_lines": len(old_status.splitlines()),
        "phase11_worktree_status_lines": len(new_status.splitlines()),
        "clone": "shallow blob:none sparse source clone with Git LFS smudge disabled",
        "clone_limitations": ["JSON/JSONL/PT files are unfetched LFS pointers in this checkout", "nexus/ and older NEXUS directories absent from the sparse checkout are not evidence of project absence", "Markdown reports are maintainer-authored claims unless independently executed", "The historical Phase 6 worktree is sparse/dirty; only its pinned Git blobs are compared"],
        "root_module_comparison": rows,
        "all_listed_root_modules_exist": all(r["phase6"].get("exists") and r["phase11"].get("exists") for r in rows),
        "all_listed_root_modules_byte_identical": all(r["byte_identical"] for r in rows),
    }


def trace_extracts():
    selections = {
        "verify_openars_example2.log": ["^pick executed", "^go executed"],
        "verify_openars_activequestion.log": ["^go executed", "^say executed"],
        "verify_openars_avoid.log": ["decision expectation", "^right executed"],
        "verify_openars_plandeep.log": ["decision expectation", "^left executed"],
        "verify_openars_c_tests.log": ["All C tests ran successfully", "Sequence Test successful", "UDPNAR test successful"],
        "verify_hyperon_test_run_metta.log": [],
        "verify_hyperon_test_examples.log": [],
        "alchemy_official_tests_historical_runner.log": [],
    }
    records = []
    for name, needles in selections.items():
        p = HERE / name
        if not p.is_file():
            raise FileNotFoundError("Required trace log is missing: " + name)
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        if name.startswith("alchemy_"):
            # Never select unittest case lines: their parameters can contain expected
            # observations.  Keep only dependency/diagnostic/final-summary lines.
            chosen = [line for line in lines if line.startswith(("numpy ", "scipy ", "Running tests under ", "Ran "))
                      or line.strip() == "OK" or "FutureWarning: arrays to stack" in line]
        elif name.startswith("verify_hyperon_test"):
            chosen = [line for line in lines if line.startswith("Ran ") or line.strip() == "OK"]
        else:
            chosen = [line for line in lines if any(n in line for n in needles)]
        selected = [clean_log(line, name) for line in chosen]
        text_copy = p.with_suffix(".txt")
        if not text_copy.is_file():
            raise FileNotFoundError("Missing sanitized trace copy: " + text_copy.name)
        records.append({
            "run_id": RUN_ID,
            "source_log": EXP_REL + "/" + name,
            "workspace_source_log_sha256": sha(p),
            "sanitized_text_evidence": rel(text_copy),
            "sanitized_text_sha256": sha(text_copy),
            "selected_lines": selected[:30],
        })
    out = HERE / "trace-extracts.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return rel(out)


def main():
    context = verify_frozen_context()
    context_skip = bool(context.get("skipped_steps"))
    environment_skip = os.environ.get("PHASE11_SKIP_PACKAGE") == "1"
    if context_skip or environment_skip:
        write_skip_package(context)
        return
    interaction = compact_interaction(load("phase10_interaction_reaudit_results.json"))
    revision = compact_revision(load("phase10_revision_reaudit_results.json"))
    alchemy = load("alchemy_reproduction_audit.json")
    xland = load("xminigrid_smoke_results.json")
    alchemy_smoke = load("alchemy_symbolic_smoke_results.json")
    official = compact_official_verify()
    soar = compact_soar()
    source = source_audit()
    if not source["all_listed_root_modules_exist"]:
        raise ValueError("One or more compared root-module Git blobs are missing")
    if not source["all_listed_root_modules_byte_identical"]:
        raise ValueError("Root-module Git blobs differ from the reported byte-identity claim")
    traces = trace_extracts()
    icarus_receipt_path = HERE / "icarus_manual_receipt.json"
    icarus_receipt = json.loads(icarus_receipt_path.read_text(encoding="utf-8")) if icarus_receipt_path.is_file() else {}
    architectures = {a["name"]: a for a in ARCHITECTURES}
    architectures["Soar"]["results"] = soar
    architectures["OpenNARS for Applications"]["results"] = official["OpenNARS for Applications"]
    architectures["OpenCog Hyperon"]["results"] = official["OpenCog Hyperon"]
    architectures["ICARUS"]["manual"] = {
        "url": icarus_receipt.get("url", "http://www.isle.org/~langley/papers/manual.pdf"),
        "retrieval_receipt": rel(icarus_receipt_path) if icarus_receipt_path.is_file() else None,
        "http_status": icarus_receipt.get("http_status"),
        "bytes": icarus_receipt.get("bytes"),
        "sha256": icarus_receipt.get("sha256"),
        "retrieval_status": "VERIFIED_RECEIPT" if icarus_receipt.get("http_status") == 200 else "UNKNOWN",
        "claims": "Author documentation describes hierarchical concepts/skills, teleoreactive execution, means-ends problem solving, incremental skill learning and monotonic addition of symbolic structures.",
        "implementation": "No official implementation obtained; documented ZIP URLs returned 404/TLS/403 errors. These are documentation claims, not executed behavior.",
    }

    results = {
        "phase": 11,
        "run_id": RUN_ID,
        "title": "Cognitive Architecture Research and TRIL Improvement",
        "date_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "EXECUTED_LOCALLY_NOT_PUBLISHED",
        "tested_revision": TRIL_REV,
        "phase10_tested_revision": PHASE10_REV,
        "taxonomy": {
            "capability_status": ["PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT_RUN", "UNSUPPORTED"],
            "provenance_status": ["VERIFIED", "UNKNOWN", "MISMATCH"],
            "tril_status": ["already_implemented_natively", "partially_implemented", "external_diagnostic_harness", "previously_investigated_unsuccessful", "missing", "not_independently_verifiable"],
            "rule": "UNKNOWN/MISMATCH provenance is non-promotable; negative VERIFIED results remain valid negative evidence. tril_status is a separate source-classification namespace, not a capability result.",
        },
        "evidence_legend": {"S": "direct source inspection", "E": "independent execution", "M": "maintainer/upstream-authored claim", "NV": "not independently verifiable from available artifacts"},
        "evidence_tag_namespace": "Mechanism rows use evidence_by_claim with source/executed/maintainer/unverified field mappings; tags are not combined row-level provenance statuses.",
        "reproducibility": {
            "runner": "scripts/14-run-phase11.ps1",
            "run_id": RUN_ID,
            "run_context": EXP_REL + "/phase11_run_context.json",
            "run_context_sha256": EXP_REL + "/phase11_run_context.sha256",
            "run_status_at_build": context.get("status"),
            "frozen_input_hash_count": len(context.get("input_artifact_hashes", {})),
            "frozen_input_policy": "Current JSON inputs must carry the active run ID; missing required artifacts and stale sanitized copies fail the build. Historical superseded artifacts are labeled and excluded from current conclusions.",
            "requirements": [
                EXP_REL + "/requirements-phase11-direct.txt",
                EXP_REL + "/requirements-alchemy-build.txt",
                EXP_REL + "/requirements-alchemy-historical.txt",
                EXP_REL + "/venv-phase11-freeze.txt",
                EXP_REL + "/venv-alchemy-freeze.txt",
                EXP_REL + "/venv-engine-freeze.txt",
            ],
            "source_revisions": {
                "TRIL-Nexus": TRIL_REV,
                "Soar": "6956c1942254c5b3f428bdd634a2a071511fe4c3",
                "OpenNARS-for-Applications": "dc4efd0abd520cdb79bf53bfa3c285ebb24f2e8a",
                "dm_alchemy": "68a26254b5c0f15e84fa0c15d66bf0c626ede8e0",
                "xland-minigrid": "0d306d1414dcb6e451358d94e7d9a91879462ee1",
                "hyperon-experimental": "3f76dc460da6961f57f69f6c3e550c59c74ada83",
            },
            "publication": "local only; no push or upstream communication",
        },
        "sections": {
            "1_phase10_review_and_corrections": {
                "original_headline_withdrawn": "The original 6-8x active-versus-passive interaction-efficiency headline compared active membership-only steps with passive total dataset steps and omitted active conformance actions/resets.",
                "interaction_reaudit": interaction,
                "revision_reaudit": revision,
                "environment_reassessment": {
                    "XLand-MiniGrid": {"package": xland["package"], "version": xland["package_version"], "jax": xland["jax_version"], "devices": xland["devices"], "registered_environments": xland["registered_environment_count"], "registered_benchmarks": xland["registered_benchmark_count"], "checks": xland["checks"], "dataset_provenance": xland.get("dataset_provenance"), "capability_status": xland.get("capability_status"), "provenance_status": xland.get("provenance_status"), "source_artifact": EXP_REL + "/xminigrid_smoke_results.json", "provenance_receipt": EXP_REL + "/xland_dataset_provenance.json"},
                    "Symbolic Alchemy": {"smoke": alchemy_smoke, "reproduction_audit": alchemy, "source_artifact": EXP_REL + "/alchemy_reproduction_audit.json"},
                },
                "corrected_conclusions": [
                    "At matched total actions and resets, active L* has no demonstrated meaningful accuracy or interaction advantage over passive RPNI on these four-state fixtures; one budget-250 pair differs by 0.0125 and the other pairs are equal.",
                    "The original adaptation experiment was complete relearning, not incremental revision. Reference-assisted Adaptive L# does not show a consistent total-cost advantage in the three tested mutations.",
                    "Symbolic Alchemy and XLand-MiniGrid are executable official environments; absence of a similarly named PyPI package was not a valid impracticality proof.",
                    "Finite-state model acquisition is not general intelligence, and no native TRIL learning contribution is inferred from AALpy results.",
                ],
                "capability_status": "PARTIAL", "provenance_status": "VERIFIED",
                "capability_attribution": "AALpy algorithms and independent evaluator accounting; environment results belong to official external packages, not TRIL.",
            },
            "2_established_cognitive_architectures": {
                "architectures": architectures,
                "capability_status": "PARTIAL", "provenance_status": "UNKNOWN",
                "capability_attribution": "Soar/OpenNARS/Hyperon results are external reference implementations; ICARUS is documentation-only and non-promotable.",
            },
            "3_current_tril_mechanism_map": {
                "source_audit": source, "mechanisms": MECHANISMS,
                "documentation_status": "CURRENT_ARCHITECTURE.md says external diagnostic harness owns hypothesis enumeration/update; NEXUS-142R2 HRL only schedules external operations; NEXUS-125-128 are separate and not yet integrated; Section 3 is proposed, not implemented.",
                "upstream_report_conflicts": [
                    "NEXUS-128R1/runs/hrl-selection-v1/REPORT.md is titled FAIL and records a logging TypeError.",
                    "NEXUS-142/runs/progressive-v1/REPORT.md is titled FAIL and records a logging TypeError; retraction text is narrative, not executed proof.",
                    "NEXUS-141/IMPLEMENTATION_REPORT.md says IMPLEMENTED_NOT_RUN while a separate diagnostic REPORT.md exists; underlying JSON is unavailable as an LFS pointer.",
                    "NEXUS-151A/runs/audit-v1/REPORT.md is a maintainer audit reporting 1 correct/29 wrong accepted diagnostic cases and no HRL/associative/epistemic/core calls in the per-answer path; it is not independent execution.",
                ],
                "capability_status": "PARTIAL", "provenance_status": "UNKNOWN",
                "capability_attribution": "Source-inspected mechanisms are classified by responsibility; current integrated runtime behavior and maintainer metrics remain unverified.",
            },
            "4_tril_improvement_proposal": {
                "recommended_smallest_experiment": "Native verified-derivation chunking in the existing formal VM, gated by a source/interface audit for an existing equivalent mechanism.",
                "why": "Soar provides executed reference evidence for experience-based procedural chunking; TRIL already has execution, verification and persistence interfaces. The experiment must distinguish genuine trace-derived reusable chunks from supplied rules or exact-input memoization.",
                "not_recommended_now": ["Routing more acquisition through HRL solely because HRL exists", "Reference-assisted Adaptive L# as a proven incremental-revision win", "A replacement cognitive architecture"],
                "capability_status": "NOT_RUN", "provenance_status": "UNKNOWN",
                "capability_attribution": "Proposal only; no upstream modification or implementation performed.",
            },
        },
        "key_findings": [
            "Phase 10's active-learning efficiency headline was an accounting artifact; paired total-interaction results do not support it on the tested fixtures.",
            "Phase 10 adaptation was complete relearning; adaptive reference-assisted L# is not established as incremental revision or as consistently cheaper.",
            "Official Soar chunking, OpenNARS examples, Hyperon tests, XLand-MiniGrid and Symbolic Alchemy were executed locally with bounded probes; these are external reference/environment results.",
            "Symbolic Alchemy's initial protobuf errors were caused by CRLF expansion of binary checkout data; canonical bytes plus NumPy 1.23.5/SciPy 1.10.1 produced 88/88 official tests OK.",
            "Current TRIL source contains bounded hybrid/external mechanisms for induction, selection, planning, memory and revision; architecture-wide claims that no related mechanism exists are unsupported, while narrower integrated-native absence remains UNKNOWN.",
            "No current TRIL improvement is claimed or implemented; the smallest proposed next experiment is native verified-derivation chunking with equivalence, reuse, persistence and negative controls.",
        ],
        "evidence": ["results/phase11-evidence.jsonl", EXP_REL + "/trace-extracts.jsonl"],
        "artifact_hashes": {},
        "historical_artifact_hashes": {},
    }

    E = []
    def ev(eid, cap, prov, hypothesis, setup, expected, observed, refs, attribution, limitations, alternatives=""):
        E.append({
            "evidence_id": eid, "phase": 11, "run_id": RUN_ID, "tested_revision": TRIL_REV,
            "hypothesis": hypothesis, "experimental_setup": setup,
            "expected_outcome": expected, "observed_outcome": observed,
            "evidence_refs": refs, "capability_attribution": attribution,
            "capability_status": cap, "provenance_status": prov,
            "promotable": bool(
                prov == "VERIFIED" and RUN_ID and context
                and context.get("status") == "READY_FOR_BUILD"
                and not context.get("skipped_steps")
            ),
            "limitations": limitations,
            "alternative_explanations": alternatives,
        })

    iref = [EXP_REL + "/phase10_interaction_reaudit.py", EXP_REL + "/phase10_interaction_reaudit_results.json"]
    ev("P11-E01", "FAIL", "VERIFIED", "Phase 10's reported 6-8x active-learning advantage survives total-interaction accounting.", "Re-audit AALpy L* and RPNI with counting SUL, matched actions/resets and paired held-out sequences.", "Active retains a large advantage when all interactions are counted.", "The headline is withdrawn: budget-250 mean accuracy 0.998125 active vs 0.995 passive-total; budgets 1000/5000 are both 1.0. Only one of four budget-250 pairs differs (0.0125).", iref, "AALpy plus independent evaluator; not TRIL", "Four seeds and small four-state machines; no asymptotic or universal active-learning claim.", "Different oracle or larger structured environments could change the result.")
    ev("P11-E02", "PARTIAL", "VERIFIED", "Active learning reduces total environment interactions at equal accuracy on the tested machines.", "Seeds 11/22/33/44; eq budgets 250/1000/5000; exact action/reset matching and common evaluator seeds.", "Active dominates passive-total at matched total budget.", "No meaningful dominance is observed; passive-total is equal in 11/12 paired accuracy comparisons and slightly lower in one. Passive learning-only is weaker because it receives fewer interactions.", iref, "AALpy L*/RPNI; evaluator orchestration", "Small sample; random-walk conformance is not a perfect oracle; no p-value or scaling claim.", "Active may help under membership-only accounting or other oracle/environment assumptions.")
    rref = [EXP_REL + "/phase10_revision_reaudit.py", EXP_REL + "/phase10_revision_reaudit_results.json"]
    ev("P11-E03", "PARTIAL", "VERIFIED", "Reference-assisted Adaptive L# provides incremental revision with consistent savings.", "Three output-flip mutations, seeds 99/100/101; complete fresh L*, fresh L#, Adaptive L# with previous reference; common changed-environment holdout.", "Adaptive reuses the old model and consistently lowers total cost.", "All methods reach accuracy 1.0; complete/adaptive total-action ratios are 0.9835/1.0745/1.0644. Adaptive still uses about 1000 conformance actions and is not proven incremental revision.", rref, "AALpy algorithms; independent monitor/evaluator", "Three mutations only; L# membership counter fields are preserved raw where their semantics differ; no general revision claim.", "Other reference matching, mutation types or budgets could favor adaptation.")
    ev("P11-E04", "PASS", "VERIFIED", "An online monitor can detect a changed environment from old-model predictions.", "Separate diagnostic monitor compares old-model and environment outputs after output-flip mutations.", "A mismatch is detected within the bounded monitor budget.", "Detected after 15/21/2 actions and 1/2/1 resets for seeds 99/100/101; this is separate from the original offline evaluator accuracy calculation.", rref, "Independent diagnostic monitor using AALpy models", "Detection is not autonomous belief revision and does not identify the correct replacement rule.", "A different mutation may remain undetected within the budget.")
    xref = [EXP_REL + "/xminigrid_smoke.py", EXP_REL + "/xminigrid_smoke_results.json", EXP_REL + "/xland_dataset_provenance.json"]
    xp = xland.get("dataset_provenance", {})
    xobserved = ("Environment smoke pass=%s; %s environments/%s benchmarks; reset and four actions produced [5,5,2] observations. "
                 "Dataset SHA-256 %s verified before deserialization; ruleset ID %s/%s recorded without ruleset contents; license %s."
                 % (xland.get("checks", {}).get("pass"), xland.get("registered_environment_count"),
                    xland.get("registered_benchmark_count"), str(xp.get("dataset_sha256_observed", "unavailable"))[:16],
                    xp.get("ruleset_id"), xp.get("ruleset_count"), xp.get("dataset_license")))
    ev("P11-E05", xland.get("capability_status", "BLOCKED"), xland.get("provenance_status", "UNKNOWN"), "XLand-MiniGrid is unavailable merely because xland-minigrid is not a PyPI name.", "Official xminigrid 0.9.3 CPU reset/step smoke test on hash-pinned trivial-21k bytes with staged license/API receipt.", "Environment construction and bounded steps fail.", xobserved, xref, "Official XLand-MiniGrid/JAX environment", "Smoke test only; no RL training, active learning or TRIL integration. Dataset/license receipt is required for promotability.", "Other benchmarks or platforms may have different dependencies.")
    aref = [EXP_REL + "/alchemy_reproduction_audit.py", EXP_REL + "/alchemy_reproduction_audit.json", EXP_REL + "/alchemy_run_historical_tests.py", EXP_REL + "/alchemy_historical_environment.json", EXP_REL + "/alchemy_official_tests_historical_runner.txt", EXP_REL + "/trace-extracts.jsonl"]
    aenv = alchemy.get("successful_environment", {})
    atest = aenv.get("official_symbolic_alchemy_test", {})
    arun = aenv.get("independent_runner_verification", {})
    aobserved = ("Symbolic smoke pass=%s; official suite tests=%s, OK cases=%s, errors=%s, failures=%s, final OK=%s; "
                 "independent runner tests=%s/OK cases=%s; runtime Python/NumPy/SciPy=%s/%s/%s; CRLF diagnosis=%s. "
                 "Full-suite fixture/expected-output payloads are redacted in published logs; hidden runtime state is not inferred."
                 % (alchemy_smoke.get("checks", {}).get("pass"), atest.get("tests_run"), atest.get("ok_test_cases"),
                    atest.get("errors"), atest.get("failures"), atest.get("final_ok"), arun.get("tests_run"),
                    arun.get("ok_test_cases"), aenv.get("python"), aenv.get("numpy"), aenv.get("scipy"),
                    alchemy.get("binary_checkout_diagnosis", {}).get("diagnosis_pass")))
    ev("P11-E06", alchemy.get("capability_status", "BLOCKED"), alchemy.get("provenance_status", "UNKNOWN"), "Symbolic Alchemy is impractical/blocked on this Windows CPU environment.", "Official source archive, isolated build copies, symbolic Python smoke test and official test suite; derive runtime receipt and strict log counts; diagnose binary checkout and legacy dependencies.", "Environment cannot be reproduced without Unity/Docker or source changes.", aobserved, aref, "Official dm-alchemy 1.0.0 environment/tests", "Historical dependency pins are required; no agent training or cognitive learning was performed; build copies are not redistributed; full-suite hidden runtime state remains unassessed.", "Other dependency combinations may also work; this establishes feasibility, not universal compatibility.")
    sref = [EXP_REL + "/soar_smoke.py", EXP_REL + "/soar_smoke_results.json", EXP_REL + "/soar_chunking_ablation.py", EXP_REL + "/soar_chunking_ablation_results.json"]
    sa, sn = soar["arms"]
    sobserved = ("Always: source/decisions/firings/new=%s/%s/%s/%s; never=%s/%s/%s/%s; "
                 "equal controls=%s/%s/%s; strict comparison pass=%s."
                 % (sa.get("productions_after_source"), sa.get("decisions_executed"), sa.get("production_firings"), sa.get("new_productions"),
                    sn.get("productions_after_source"), sn.get("decisions_executed"), sn.get("production_firings"), sn.get("new_productions"),
                    soar["comparison"].get("control_source_productions_equal"), soar["comparison"].get("control_decisions_equal"),
                    soar["comparison"].get("control_firings_equal"), soar.get("ablation_pass")))
    scap = "PASS" if soar.get("ablation_pass") and soar.get("smoke_pass") else "PARTIAL"
    sprov = "VERIFIED" if soar.get("source_revision") == "6956c1942254c5b3f428bdd634a2a071511fe4c3" else "UNKNOWN"
    ev("P11-E07", scap, sprov, "Soar chunking causes new procedural productions in the official demo.", "Unmodified official Blocks World operator-subgoaling agent; fresh kernels; chunk always versus chunk never applied after sourcing; six-decision budget; exact control and causal acceptance predicate.", "Both arms behave identically or chunking has no causal effect.", sobserved, sref, "Official Soar 9.6.5 chunking mechanism", "One demo and bounded run; justifications are not counted as learned productions; no TRIL or general-intelligence inference.", "Other Soar agents, settings and explanation-based chunking variants may differ.")
    oraw = official["OpenNARS for Applications"]
    hraw = official["OpenCog Hyperon"]
    oref = [EXP_REL + "/official_architecture_verify.py", EXP_REL + "/official_architecture_verify.json"] + [v["sanitized_text_evidence"] for v in oraw["runs"].values()]
    href = [EXP_REL + "/official_architecture_verify.py", EXP_REL + "/official_architecture_verify.json"] + [v["sanitized_text_evidence"] for v in hraw["runs"].values()]
    oobserved = ("OpenNARS runs=%s; all strict anchored/count/error checks pass=%s; C tests and four examples have separate run records."
                 % (len(oraw["runs"]), oraw.get("pass")))
    hobserved = ("Hyperon runs=%s; all strict anchored/count/error checks pass=%s; four scripts and two suites have separate run records."
                 % (len(hraw["runs"]), hraw.get("pass")))
    ev("P11-E08", oraw.get("capability_status", "PARTIAL"), oraw.get("provenance_status", "UNKNOWN"), "Official OpenNARS examples execute their documented goal-directed behaviors.", "Static Linux/musl NAR built in a separate copy and run under WSL2; C tests plus example2/activequestion/avoid/plandeep; anchored actual-operation lines and exact counts.", "Official binary or examples fail to run.", oobserved, oref, "Official OpenNARS-for-Applications", "Examples are not independent cognitive benchmarks and do not establish TRIL capability or general intelligence.", "Other OpenNARS domains and learning settings were not exhaustively tested.")
    ev("P11-E09", hraw.get("capability_status", "PARTIAL"), hraw.get("provenance_status", "UNKNOWN"), "Hyperon's existing official scripts/tests can serve as a local reference smoke suite.", "hyperon 0.2.10; four official Metta scripts and test_run_metta/test_examples unittest suites; exact output/test counts and error rejection.", "Installation or official examples fail.", hobserved, href, "Official Hyperon experimental project", "Project is pre-alpha; assertion-style smoke output is not evidence of learned cognition or TRIL integration.", "Broader Hyperon functionality was not evaluated.")
    iref = [rel(icarus_receipt_path)] if icarus_receipt_path.is_file() else ["http://www.isle.org/~langley/papers/manual.pdf"]
    iobserved = ("No official implementation obtained; manual retrieval receipt status=%s, bytes=%s, SHA-256=%s; "
                 "documented ZIP/site attempts returned 404/TLS/403. Manual claims are M only."
                 % (icarus_receipt.get("http_status"), icarus_receipt.get("bytes"), icarus_receipt.get("sha256")))
    ev("P11-E10", "NOT_RUN", "UNKNOWN", "ICARUS hierarchical skill learning can be independently executed locally.", "Official manual retrieval receipt; documented implementation URLs investigated.", "An official implementation and examples are available for execution.", iobserved, iref, "ICARUS author documentation only", "Non-promotable; no executed behavior, license/implementation verification or performance measurement.", "An official accessible distribution could change this status; no unofficial mirror was substituted.")
    mref = ["upstream:DOCS/docs/CURRENT_ARCHITECTURE.md", "upstream:NEXUS-078/native.py", EXP_REL + "/phase11_mechanism_map.py"]
    ev("P11-E11", "PARTIAL", "UNKNOWN", "Current TRIL has no hypothesis generation, planning, memory or revision mechanisms outside nexus015g.", "Source-scoped audit of current revision d4a53b1 and prior executed evidence; sparse/LFS limitations recorded.", "Absence in one component proves architecture-wide absence.", "Rejected only the broad claim that no related mechanism exists anywhere: bounded/external proposal, scheduling, journal/revision and verification mechanisms appear in several lineages. This does not disprove a narrower integrated-native absence claim; that claim and current integrated runtime remain UNKNOWN/NV.", mref, "Direct source inspection plus prior phase-specific execution; maintainer claims labeled M", "Sparse clone lacks fetched JSON/PT artifacts and some directories; no current end-to-end run; do not promote maintainer metrics. External/hybrid source mechanisms and native integrated absence are separate claims.", "Other unfetched lineages may contain additional mechanisms; absence is not inferred.")
    ev("P11-E12", "NOT_RUN", "UNKNOWN", "NEXUS-128R1/142/151A maintainer reports independently verify current HRL selection, retraction and semantic competence.", "Read current source and upstream-authored reports; inspect artifact availability.", "Reports provide executed proof of the claimed capabilities.", "NEXUS-128R1 and NEXUS-142 reports are explicitly FAIL with logging TypeErrors; NEXUS-141 says IMPLEMENTED_NOT_RUN; NEXUS-151A is a maintainer audit reporting 1 correct/29 wrong and missing semantic grounding checks.", ["upstream:NEXUS-128R1/runs/hrl-selection-v1/REPORT.md", "upstream:NEXUS-142/runs/progressive-v1/REPORT.md", "upstream:NEXUS-141/IMPLEMENTATION_REPORT.md", "upstream:NEXUS-151A/runs/audit-v1/REPORT.md"], "Maintainer-authored reports (M), not independent execution", "Underlying JSON/checkpoints are LFS pointers in the audit clone; non-promotable.", "Failed logging may be repairable upstream, but no repair or rerun was performed here.")
    ev("P11-E13", "NOT_RUN", "UNKNOWN", "A native TRIL improvement has been demonstrated in Phase 11.", "Compare reference mechanisms and current interfaces; prepare a proposal only.", "A measured TRIL improvement is available.", "No TRIL modification or improvement experiment was implemented. Proposed smallest next test: native verified-derivation chunking with independent equivalence, reuse, persistence, ablation and negative controls.", ["PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md"], "Proposal only", "Non-promotable until executed with frozen revisions and artifact hashes.", "The source/interface gate may reveal an existing equivalent mechanism, in which case the proposal must be revised.")

    RES.mkdir(exist_ok=True)
    artifacts = [
        "experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_interaction_reaudit.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_interaction_reaudit_results.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_revision_reaudit.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_revision_reaudit_results.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/soar_smoke.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/soar_smoke_results.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/soar_chunking_ablation.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/soar_chunking_ablation_results.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/xminigrid_smoke.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/xminigrid_smoke_results.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/xland_dataset_provenance.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_symbolic_smoke.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_symbolic_smoke_results.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_reproduction_audit.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_reproduction_audit.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_run_historical_tests.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_historical_environment.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/build_phase11_results.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/sanitize_phase11_evidence.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/icarus_manual_receipt.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/icarus_manual_receipt.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_interaction_reaudit_results_initial_unpaired.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_revision_reaudit_results_initial_unpaired.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/official_architecture_verify.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/official_architecture_verify.json",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/phase11_mechanism_map.py",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/requirements-phase11-direct.txt",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/requirements-alchemy-build.txt",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/requirements-alchemy-historical.txt",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/venv-phase11-freeze.txt",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/venv-alchemy-freeze.txt",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/venv-engine-freeze.txt",
        "experiment/PHASE11-COGNITIVE-ARCH-R1/trace-extracts.jsonl",
        "results/phase11-evidence.jsonl",
        "PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md",
        "PHASE11-TRIL-MECHANISM-MAP.md",
        "PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md",
        "PHASE11-ARCHITECTURE-DIAGRAM.md",
        "PHASE10-CORRECTIONS-PHASE11.md",
        "RESEARCH-JOURNAL.md",
        "RESEARCH-FINDINGS.md",
        "RESEARCH-ROADMAP.md",
        "TRIL-NEXUS-EVALUATION.md",
        "README.md",
        "THIRD-PARTY-NOTICES.md",
        "scripts/14-run-phase11.ps1",
    ]
    # Write evidence before hashing so its digest is covered by this manifest.
    with (RES / "phase11-evidence.jsonl").open("w", encoding="utf-8") as f:
        for record in E:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    artifacts.extend(rel(p) for p in sorted(HERE.glob("*.py")) if p.name != "alchemy_run_canonical_tests.py")
    artifacts.extend(rel(p) for p in sorted(HERE.glob("*.txt")))
    required_artifacts = list(dict.fromkeys(artifacts))
    missing = [name for name in required_artifacts if not (ROOT / name).is_file()]
    if missing:
        raise FileNotFoundError("Required Phase 11 artifacts missing: %s" % missing)
    for name in required_artifacts:
        results["artifact_hashes"][name] = sha(ROOT / name)

    # Preserved Phase 10 originals use a separate historical manifest.  The one
    # historical Markdown report is hashed after generic workspace-path cleaning,
    # matching its already-sanitized publication copy; no original is rewritten.
    historical = [
        "PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md",
        "PHASE10-ENVIRONMENT-MODEL-LEARNING.md",
        "results/phase10-results.json",
        "results/phase10-evidence.jsonl",
    ]
    for name in historical:
        path = ROOT / name
        if not path.is_file():
            raise FileNotFoundError("Required historical artifact missing: " + name)
        if path.suffix.lower() == ".md":
            digest = hashlib.sha256(clean(path.read_bytes().decode("utf-8")).encode("utf-8")).hexdigest()
        else:
            digest = sha(path)
        results["historical_artifact_hashes"][name] = digest

    results_path = RES / "phase11-results.json"
    results_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    sidecar = RES / "phase11-results.sha256"
    sidecar.write_text(sha(results_path) + "  results/phase11-results.json\n", encoding="utf-8")
    print("WROTE", results_path)
    print("WROTE", RES / "phase11-evidence.jsonl", len(E), "evidence lines")
    print("WROTE", sidecar)
    print("WROTE", HERE / "trace-extracts.jsonl")
    print("artifact hashes:", len(results["artifact_hashes"]), "historical:", len(results["historical_artifact_hashes"]))


if __name__ == "__main__":
    main()
