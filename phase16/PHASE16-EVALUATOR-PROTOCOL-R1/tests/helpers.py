"""Shared helpers for Phase16 tests: envelope builder + client factory."""

import hashlib
import json
import os
import sys
import tempfile
import uuid

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, ROOT)

from evalproto import client as client_mod  # noqa: E402

FIXTURE = os.path.join(ROOT, "fixture", "fixture_learner.py")
PROTOCOL = "tril-nexus-educational-contract"
VERSION = "0.1-draft"

SESSION = "sess-" + "a" * 16
SESSION2 = "sess-" + "c" * 16
ARM_A = "arm-A_cumulative"
ARM_B = "arm-B_parallel"
SEED = 20261231
BASELINE = "base-" + "b" * 16
CORE = hashlib.sha256(
    json.dumps({"protocol": PROTOCOL, "baseline_ref": BASELINE, "seed": SEED},
               sort_keys=True, separators=(",", ":")).encode()).hexdigest()

DEFAULT_BUDGETS = {"max_teach_items": 3, "max_observe_items": 3,
                   "max_feedback_items": 3, "max_query_chars": 20000,
                   "max_wall_seconds": 30}


def envelope(op, payload, session=SESSION, arm=ARM_A, seed=SEED, budgets=None,
             request_id=None):
    return {
        "protocol": PROTOCOL, "version": VERSION, "op": op,
        "request_id": request_id or str(uuid.uuid4()),
        "session_id": session, "arm_id": arm, "seed": seed,
        "budgets": budgets or dict(DEFAULT_BUDGETS), "payload": payload,
    }


def reset_payload():
    return {"baseline_ref": BASELINE, "expected_core_hash": CORE,
            "isolation": {"scope": "arm_session", "fresh_memory": True}}


def make_client(run_name, fault=None, capabilities=None, request_timeout=5.0,
                on_send=None):
    """Start a real fixture-learner subprocess in a fresh temp state root."""
    state_root = tempfile.mkdtemp(prefix="p16-state-%s-" % run_name)
    run_dir = tempfile.mkdtemp(prefix="p16-run-%s-" % run_name)
    cmd = [sys.executable, FIXTURE, "--state-root", state_root]
    if fault:
        cmd += ["--fault", fault]
    if capabilities:
        cmd += ["--capabilities", ",".join(capabilities)]
    c = client_mod.LearnerClient(cmd, run_dir, request_timeout=request_timeout,
                                on_send=on_send)
    c.state_root = state_root
    return c


def teach_item(n, text="The cat sleeps.", itype="surface_utterance"):
    return {"evidence_id": "ev-%064x" % n, "type": itype, "origin": "public_dataset",
            "observable": text}


def observe_item(n, text="A dog barks."):
    return {"evidence_id": "ev-%064x" % n, "type": "context_observation",
            "origin": "interaction", "text": text}
