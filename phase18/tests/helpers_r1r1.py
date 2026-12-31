"""Shared helpers for Phase18 R1R1 tests: envelope builder + client factory.

Reuses the Phase 16 test framework and evalproto utilities via sys.path (no
copying); the R1R1 client/schemas/lifecycle live in phase18/evalproto_r1r1.
"""

import hashlib
import json
import os
import sys
import tempfile
import uuid

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS_DIR)
PHASE16_ROOT = os.path.normpath(os.path.join(ROOT, "..", "phase16", "PHASE16-EVALUATOR-PROTOCOL-R1"))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(PHASE16_ROOT, "tests"))  # phase16 framework

from evalproto_r1r1 import client as client_mod  # noqa: E402

STUB = os.path.join(ROOT, "stub", "stub_learner_r1r1.py")
PROTOCOL = "tril-nexus-educational-contract"
VERSION = "0.3-proposed-joint-r1"
SCHEMA_VERSION = "tril-educational-interface/0.3-proposed-joint-r1"
PROFILE = "upstream-0.3-proposed-joint-r1r1-candidate"

SESSION = "sess-" + "a" * 16
SESSION2 = "sess-" + "c" * 16
ARM_A = "arm-A_supervised"
ARM_B = "arm-B_situated"
EXPERIMENT = "exp-170-r1r1-eval"
LEARNER = "learner-stub-01"
LEARNER2 = "learner-stub-02"
RUN = "run-phase18"
SEED = 20261231
BASELINE = "base-" + "b" * 16
CORE = hashlib.sha256(
    json.dumps({"protocol": PROTOCOL, "baseline_ref": BASELINE, "seed": SEED},
               sort_keys=True, separators=(",", ":")).encode()).hexdigest()

DEFAULT_BUDGETS = {"max_teach_items": 3, "max_observe_items": 3,
                   "max_feedback_items": 3, "max_query_chars": 20000,
                   "max_wall_seconds": 30, "max_steps": 1000,
                   "max_hrl_calls": 1000, "max_candidate_evaluations": 1000,
                   "max_evidence_items": 1000}

ARCH_BASELINE = {
    "identifier": "tril-nexus-170-design-b-r1r1-proposal-eval-copy",
    "baseline_ref": BASELINE,
    "core_hash": CORE,
    "core_hashes": {"L": "1" * 64, "W": "2" * 64, "P": "3" * 64, "C": "4" * 64,
                    "S": "5" * 64, "TIER4": "6" * 64, "R12": "7" * 64},
    "frozen_artifact_refs": ["NEXUS-170-DESIGN-B-R1R1/SOURCE_MANIFEST.json"],
}


def envelope(op, payload, session=SESSION, arm=ARM_A, experiment=EXPERIMENT,
             learner=LEARNER, run=RUN, seed=SEED, budgets=None,
             request_id=None, event_id=None, arch=None):
    return {
        "protocol": PROTOCOL, "version": VERSION, "schema_version": SCHEMA_VERSION,
        "op": op,
        "request_id": request_id or str(uuid.uuid4()),
        "event_id": event_id or ("evt-" + uuid.uuid4().hex[:16]),
        "session_id": session, "arm_id": arm,
        "experiment_id": experiment, "learner_id": learner, "run_id": run,
        "seed": seed, "budgets": budgets or dict(DEFAULT_BUDGETS),
        "architecture_baseline": arch or copy_arch(),
        "payload": payload,
    }


def copy_arch():
    return json.loads(json.dumps(ARCH_BASELINE))


def reset_payload(core=CORE, baseline=BASELINE):
    return {"baseline_ref": baseline, "expected_core_hash": core,
            "isolation": {"scope": "arm_session", "fresh_memory": True},
            "mode": "fresh",
            "declared_initial_baselines": {k: "fresh-empty" for k in
                                           ("L", "W", "P", "C", "S", "TIER4", "R12")},
            "preserve_frozen_artifacts": True}


def teach_item(n, stage="L", track="supervised_form_meaning"):
    return {"evidence_id": "ev-%064x" % n, "type": "paired_annotation",
            "origin": "public_dataset",
            "observable": "toy sentence %d" % n,
            "annotation": {"supervision": "supplied_semantic_annotation",
                           "logical_form": "toy(%d)" % n},
            "stage": stage, "curriculum_track": track, "target": {"concept": "toy%d" % n}}


def observe_item(n, text="A toy observation."):
    return {"evidence_id": "ev-%064x" % n, "type": "context_observation",
            "origin": "interaction", "observation_type": "surface_text", "text": text}


def query_raw(text):
    return {"query_id": "q-raw-%s" % uuid.uuid4().hex[:8], "query_kind": "raw_language_examination",
            "mode": "evaluation", "text": text, "context_refs": [], "evidence_refs": []}


def query_structured(tokens=None):
    return {"query_id": "q-struct-%s" % uuid.uuid4().hex[:8],
            "query_kind": "structured_native_probe", "probe_type": "controlled_tokens",
            "diagnostic_label": "structured_diagnostic_evaluation", "mode": "evaluation",
            "tokens": tokens or ["count", "boxes"]}


def make_client(run_name, fault=None, capabilities=None, request_timeout=5.0,
                on_send=None, profile=PROFILE):
    state_root = tempfile.mkdtemp(prefix="p18-state-%s-" % run_name)
    run_dir = tempfile.mkdtemp(prefix="p18-run-%s-" % run_name)
    cmd = [sys.executable, STUB, "--state-root", state_root]
    if fault:
        cmd += ["--fault", fault]
    if capabilities:
        cmd += ["--capabilities", ",".join(capabilities)]
    c = client_mod.R1R1Client(cmd, run_dir, profile=profile,
                              request_timeout=request_timeout, on_send=on_send)
    c.state_root = state_root
    c.cmd = cmd
    return c


def ns_dir(c, session=SESSION, arm=ARM_A, experiment=EXPERIMENT, learner=LEARNER, run=RUN):
    return os.path.join(c.state_root, experiment, learner, run, session, arm)


def read_ledger(c):
    with open(c.ledger_path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]
