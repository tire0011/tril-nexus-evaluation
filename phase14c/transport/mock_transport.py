#!/usr/bin/env python3
"""Phase 14C MOCK TEST TRANSPORT ONLY.

*** THIS IS NOT NATIVE COGNITION AND NOT SIMULATED LEARNING. ***
It is a deterministic in-memory message router used ONLY to exercise the
draft v0.1 protocol schemas and lifecycle invariants (replay detection,
arm isolation, read-only query, save/reload identity, evidence references,
status taxonomy). It stores opaque evidence records and hash counters.
It contains NO learner model, NO learning algorithm, NO weights, and it
performs NO inference about language. Any response_text it emits is a
fixed placeholder, never a learner hypothesis. Do not cite any behavior of
this transport as evidence about native TRIL cognition.
"""

import copy
import hashlib
import json
import re
import uuid

PROTOCOL = "tril-nexus-educational-contract"
VERSION = "0.1-draft"

# Pre-registered fixture constants (public, synthetic, evaluator-authored).
FIXTURE_SESSION = "sess-" + "a" * 16
FIXTURE_ARM_A = "arm-A_cumulative"
FIXTURE_ARM_B = "arm-B_parallel"
FIXTURE_ARM_C = "arm-C_shuffle"
FIXTURE_ARM_D = "arm-D_noteaching"
FIXTURE_SEED = 20261231
FIXTURE_BASELINE = "base-" + "b" * 16
# core_hash pins the immutable baseline; computed from baseline_ref + seed.
def core_hash_for(baseline_ref, seed):
    return hashlib.sha256(
        ("%s|%s|%s" % (PROTOCOL, baseline_ref, seed)).encode()
    ).hexdigest()

FIXTURE_CORE = core_hash_for(FIXTURE_BASELINE, FIXTURE_SEED)

GOLD_LF_PATTERN = re.compile(r"\b(gold|logical form|target role|answer key)\b", re.I)


def _h(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


class MockContractTransport:
    """Test-only transport. Enforces lifecycle invariants; performs no learning."""

    def __init__(self, supported_ops=None):
        # session_id -> arm_id -> state dict
        self._states = {}
        self._snapshots = {}
        self._seen_request_ids = {}  # (session_id, request_id) -> True
        self._evidence = {}          # (session_id, arm_id) -> {evidence_id: canonical json}
        # ops the "learner" claims to support; anything else -> unsupported
        self.supported_ops = set(supported_ops) if supported_ops else {
            "reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"
        }

    # -- helpers -----------------------------------------------------------
    def _state(self, session_id, arm_id):
        return self._states.setdefault(session_id, {}).setdefault(
            arm_id, {"evidence": [], "queries": 0, "teach_calls": 0, "core": None}
        )

    def _state_hash(self, session_id, arm_id):
        return _h(self._states.get(session_id, {}).get(arm_id, {}))

    def _resp(self, req, transport_status, outcome, payload):
        return {
            "protocol": PROTOCOL,
            "version": VERSION,
            "op": req["op"],
            "request_id": req["request_id"],
            "transport_status": transport_status,
            "learner_outcome": outcome,
            "payload": payload,
        }

    def _err(self, req, detail):
        return self._resp(req, "transport_error", "error", {"error_detail": detail})

    # -- main entry --------------------------------------------------------
    def handle(self, req):
        # envelope-level checks (defense in depth; schemas are checked separately)
        for k in ("protocol", "version", "op", "request_id", "session_id",
                  "arm_id", "seed", "budgets", "payload"):
            if k not in req:
                return self._err(req if isinstance(req, dict) else {}, "missing field: " + k)
        if req["protocol"] != PROTOCOL or req["version"] != VERSION:
            return self._err(req, "protocol/version mismatch")
        key = (req["session_id"], req["request_id"])
        if key in self._seen_request_ids:
            return self._err(req, "replayed request_id")
        self._seen_request_ids[key] = True

        if req["op"] not in self.supported_ops:
            return self._resp(req, "ok", "unsupported",
                              {"note": "op not in supported capability set"})

        handler = getattr(self, "_op_" + req["op"])
        return handler(req)

    # -- ops ---------------------------------------------------------------
    def _op_reset(self, req):
        p = req["payload"]
        core = core_hash_for(p["baseline_ref"], req["seed"])
        if p.get("expected_core_hash") and p["expected_core_hash"] != core:
            return self._err(req, "wrong baseline or seed: core hash mismatch")
        st = self._state(req["session_id"], req["arm_id"])
        st.clear()
        st.update({"evidence": [], "queries": 0, "teach_calls": 0, "core": core})
        self._evidence[(req["session_id"], req["arm_id"])] = {}
        return self._resp(req, "ok", "accepted", {
            "state_hash": self._state_hash(req["session_id"], req["arm_id"]),
            "core_hash": core,
            "arm_id": req["arm_id"],
            "session_id": req["session_id"],
            "reset_confirmed": True,
        })

    def _teach_or_observe(self, req):
        p = req["payload"]
        items = p.get("items") or p.get("observations")
        key = (req["session_id"], req["arm_id"])
        ev = self._evidence.setdefault(key, {})
        st = self._state(req["session_id"], req["arm_id"])
        limit = req["budgets"]["max_teach_items"] if req["op"] == "teach" \
            else req["budgets"]["max_observe_items"]
        offered = len(items)
        consumed, rejected_ids = 0, []
        for it in items[:limit]:
            canon = _h(it)
            eid = it["evidence_id"]
            if eid in ev and ev[eid] != canon:
                return self._err(req, "conflicting duplicate evidence_id: " + eid)
            if eid not in ev:
                ev[eid] = canon
                st["evidence"].append(eid)
                consumed += 1
            else:
                rejected_ids.append(eid)  # identical re-offer: not double-counted
        rejected = offered - consumed
        if req["op"] == "teach":
            st["teach_calls"] += 1
        return self._resp(req, "ok", "accepted", {
            "offered": offered, "consumed": consumed, "rejected": rejected,
            "rejected_evidence_ids": rejected_ids,
            "state_hash": self._state_hash(req["session_id"], req["arm_id"]),
            "core_hash": st.get("core") or core_hash_for(FIXTURE_BASELINE, req["seed"]),
        })

    _op_teach = _teach_or_observe
    _op_observe = _teach_or_observe

    def _op_feedback(self, req):
        p = req["payload"]
        key = (req["session_id"], req["arm_id"])
        ev = self._evidence.get(key, {})
        st = self._state(req["session_id"], req["arm_id"])
        offered = len(p["feedbacks"])
        consumed, rejected = 0, []
        for fb in p["feedbacks"][: req["budgets"]["max_feedback_items"]]:
            if fb["target_evidence_id"] not in ev:
                rejected.append(fb["feedback_id"])  # missing evidence reference
            else:
                consumed += 1
        return self._resp(req, "ok", "accepted", {
            "offered": offered, "consumed": consumed,
            "rejected": offered - consumed, "rejected_feedback_ids": rejected,
            "state_hash": self._state_hash(req["session_id"], req["arm_id"]),
            "core_hash": st.get("core") or core_hash_for(FIXTURE_BASELINE, req["seed"]),
        })

    def _op_query(self, req):
        p = req["payload"]
        if p.get("mode") != "evaluation":
            return self._err(req, "query mode must be evaluation (read-only)")
        # semantic-leakage tripwire: gold/answer content inside the raw text
        if GOLD_LF_PATTERN.search(p.get("text", "")):
            return self._err(req, "query text contains gold/answer-like content")
        key = (req["session_id"], req["arm_id"])
        ev = self._evidence.get(key, {})
        for ref in p.get("context_refs", []):
            if ref not in ev:
                return self._err(req, "context_ref not legitimately available: " + ref)
        st = self._state(req["session_id"], req["arm_id"])
        # READ-ONLY: a query must not mutate learner state at all. The mock
        # deliberately does NOT touch `st`; the harness re-hashes after the call
        # and requires state_hash_after == state_hash_before.
        before = self._state_hash(req["session_id"], req["arm_id"])
        after = self._state_hash(req["session_id"], req["arm_id"])
        return self._resp(req, "ok", "accepted", {
            "response_text": "[MOCK PLACEHOLDER - test transport only, not a learner answer]",
            "read_only_confirmed": before == after,
            "state_hash_before": before,
            "state_hash_after": after,
        })

    def _op_save(self, req):
        key = (req["session_id"], req["arm_id"])
        st = self._state(req["session_id"], req["arm_id"])
        snap = "snap-" + uuid.uuid4().hex[:32]
        self._snapshots[snap] = {
            "session_id": req["session_id"], "arm_id": req["arm_id"],
            "seed": req["seed"], "core": st.get("core"),
            "state_hash": self._state_hash(req["session_id"], req["arm_id"]),
            "state": copy.deepcopy(st),
        }
        return self._resp(req, "ok", "accepted", {
            "snapshot_id": snap,
            "state_hash": self._snapshots[snap]["state_hash"],
            "core_hash": st.get("core") or core_hash_for(FIXTURE_BASELINE, req["seed"]),
            "arm_id": req["arm_id"], "session_id": req["session_id"],
            "seed": req["seed"],
        })

    def _op_reload(self, req):
        snap = self._snapshots.get(req["payload"]["snapshot_id"])
        if snap is None:
            return self._err(req, "unknown snapshot_id")
        match = (
            snap["session_id"] == req["session_id"]
            and snap["arm_id"] == req["arm_id"]
            and snap["seed"] == req["seed"]
            and snap["core"] == core_hash_for(FIXTURE_BASELINE, req["seed"])
        )
        if not match:
            return self._resp(req, "ok", "error", {
                "identity_match": False,
                "state_hash": snap["state_hash"],
                "core_hash": snap["core"],
                "arm_id": snap["arm_id"], "session_id": snap["session_id"],
                "error_detail": "save/reload identity mismatch (session/arm/seed/core)",
            })
        self._states[req["session_id"]][req["arm_id"]] = copy.deepcopy(snap["state"])
        return self._resp(req, "ok", "accepted", {
            "identity_match": True,
            "state_hash": snap["state_hash"], "core_hash": snap["core"],
            "arm_id": snap["arm_id"], "session_id": snap["session_id"],
        })

    def _op_inspect(self, req):
        st = self._state(req["session_id"], req["arm_id"])
        before = self._state_hash(req["session_id"], req["arm_id"])
        diag = {
            "state_hash": before,
            "core_hash": st.get("core"),
            "budgets_consumed": {"teach_calls": st["teach_calls"], "queries": st["queries"]},
            "evidence_log": list(st["evidence"]),
            "capability_flags": sorted(self.supported_ops),
            "outcome_counts": {"accepted": 0, "abstain": 0, "unsupported": 0, "error": 0},
        }
        after = self._state_hash(req["session_id"], req["arm_id"])
        return self._resp(req, "ok", "accepted", {
            "diagnostic_only": True,
            "state_hash_unchanged": before == after,
            "diagnostics": {k: v for k, v in diag.items()
                            if k in req["payload"]["include"] or k == "state_hash"},
        })
