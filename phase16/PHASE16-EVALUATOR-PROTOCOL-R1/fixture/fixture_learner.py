#!/usr/bin/env python3
"""TEST-ONLY fixture learner endpoint (PHASE16-EVALUATOR-PROTOCOL-R1).

*** THIS IS NOT A NATIVE LEARNER, NOT NATIVE COGNITION, NOT SIMULATED
LEARNING, AND CANNOT ANSWER GENERAL TASKS. ***

It is a deliberately trivial, instrumented subprocess endpoint used only to
demonstrate the process boundary and exercise the evaluator protocol client
(framing, timeouts, correlation, ledger, custody, lifecycle, persistence,
fault injection). It stores opaque evidence records and hash counters and
emits a fixed placeholder for queries. Any "success" of this fixture is
protocol mechanics only and is never evidence about native TRIL cognition.

Transport: newline-delimited JSON on stdin/stdout (JSON Lines).
Protocol: tril-nexus-educational-contract 0.1-draft (pinned evaluator draft
0c8636b0fd1715235963206beb5262ac98781ff6), validated by the client against
the pinned Phase14C Draft 2020-12 schemas.

Fault injection (test-only): --fault hang|garbage|wrong_echo|oversize|
corrupt_save. Capability limiting: --capabilities reset,teach,...
"""

import argparse
import copy
import hashlib
import json
import os
import sys
import time
import uuid

PROTOCOL = "tril-nexus-educational-contract"
VERSION = "0.1-draft"
MAX_FRAME = 1 * 1024 * 1024

ALL_OPS = ["reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"]


def _h(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def core_hash_for(baseline_ref, seed):
    return _h({"protocol": PROTOCOL, "baseline_ref": baseline_ref, "seed": seed})


class FixtureLearner:
    def __init__(self, state_root, fault="none", capabilities=None):
        self.root = state_root
        os.makedirs(self.root, exist_ok=True)
        self.fault = fault
        self.supported = set(capabilities) if capabilities else set(ALL_OPS)
        self._seen = {}       # (session_id, request_id) -> True
        self._snapshots = {}  # snapshot_id -> dict (in-memory index; disk is authoritative)

    # -- persistence -------------------------------------------------------
    def _arm_dir(self, session_id, arm_id):
        d = os.path.join(self.root, session_id, arm_id)
        os.makedirs(d, exist_ok=True)
        return d

    def _state_path(self, session_id, arm_id):
        return os.path.join(self._arm_dir(session_id, arm_id), "state.json")

    def _journal_path(self, session_id, arm_id):
        return os.path.join(self._arm_dir(session_id, arm_id), "journal.jsonl")

    def _load_state(self, session_id, arm_id):
        p = self._state_path(session_id, arm_id)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                return json.load(fh)
        return {"evidence": {}, "queries": 0, "teach_calls": 0, "observe_calls": 0,
                "feedback_calls": 0, "core": None}

    def _save_state(self, session_id, arm_id, st):
        with open(self._state_path(session_id, arm_id), "w", encoding="utf-8") as fh:
            json.dump(st, fh, sort_keys=True, separators=(",", ":"))
            fh.write("\n")

    def _journal(self, session_id, arm_id, entry):
        with open(self._journal_path(session_id, arm_id), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")

    @staticmethod
    def _state_hash(st):
        return _h(st)

    # -- responses ---------------------------------------------------------
    def _resp(self, req, transport_status, outcome, payload):
        return {"protocol": PROTOCOL, "version": VERSION, "op": req.get("op"),
                "request_id": req.get("request_id"), "transport_status": transport_status,
                "learner_outcome": outcome, "payload": payload}

    def _err(self, req, detail):
        return self._resp(req, "transport_error", "error", {"error_detail": detail})

    # -- main --------------------------------------------------------------
    def handle(self, req):
        if not isinstance(req, dict):
            return self._err({}, "non-object request")
        for k in ("protocol", "version", "op", "request_id", "session_id",
                  "arm_id", "seed", "budgets", "payload"):
            if k not in req:
                return self._err(req, "missing field: " + k)
        if req["protocol"] != PROTOCOL or req["version"] != VERSION:
            return self._err(req, "protocol/version mismatch")

        # fault injection (test-only), applied per request
        if self.fault == "hang":
            time.sleep(3600)
        if self.fault == "garbage":
            sys.stdout.write("THIS IS NOT JSON\n")
            sys.stdout.flush()
            return None
        if self.fault == "oversize":
            sys.stdout.write(json.dumps({"big": "x" * (MAX_FRAME + 10)}) + "\n")
            sys.stdout.flush()
            return None

        key = (req["session_id"], req["request_id"])
        if key in self._seen:
            return self._err(req, "replayed request_id")
        self._seen[key] = True
        self._journal(req["session_id"], req["arm_id"],
                      {"request_id": req["request_id"], "op": req["op"],
                       "at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})

        if req["op"] not in self.supported:
            return self._resp(req, "ok", "unsupported", self._unsupported_payload(req))

        resp = getattr(self, "_op_" + req["op"])(req)
        if self.fault == "wrong_echo" and isinstance(resp, dict):
            resp = dict(resp)
            resp["request_id"] = str(uuid.uuid4())  # correlation violation
        return resp

    # -- ops ---------------------------------------------------------------
    def _unsupported_payload(self, req):
        """Schema-valid zero/placeholder payload for an unsupported op
        (transport ok, learner_outcome=unsupported - never an error)."""
        op, sid, arm = req["op"], req["session_id"], req["arm_id"]
        z = "0" * 64
        if op in ("teach", "observe", "feedback"):
            return {"offered": 0, "consumed": 0, "rejected": 0,
                    "state_hash": z, "core_hash": z}
        if op == "query":
            return {"read_only_confirmed": True, "state_hash_before": z,
                    "state_hash_after": z}
        if op == "reset":
            return {"state_hash": z, "core_hash": z, "arm_id": arm,
                    "session_id": sid, "reset_confirmed": True}
        if op == "save":
            return {"snapshot_id": "snap-" + "0" * 32, "state_hash": z,
                    "core_hash": z, "arm_id": arm, "session_id": sid,
                    "seed": req["seed"]}
        if op == "reload":
            return {"identity_match": False, "state_hash": z, "core_hash": z,
                    "arm_id": arm, "session_id": sid}
        if op == "inspect":
            return {"diagnostic_only": True, "state_hash_unchanged": True,
                    "diagnostics": {}}
        return {}

    def _op_reset(self, req):
        p = req["payload"]
        core = core_hash_for(p["baseline_ref"], req["seed"])
        if p.get("expected_core_hash") and p["expected_core_hash"] != core:
            return self._err(req, "wrong baseline or seed: core hash mismatch")
        st = {"evidence": {}, "queries": 0, "teach_calls": 0, "observe_calls": 0,
              "feedback_calls": 0, "core": core}
        self._save_state(req["session_id"], req["arm_id"], st)
        return self._resp(req, "ok", "accepted", {
            "state_hash": self._state_hash(st), "core_hash": core,
            "arm_id": req["arm_id"], "session_id": req["session_id"],
            "reset_confirmed": True})

    def _teach_or_observe(self, req):
        p = req["payload"]
        items = p.get("items") or p.get("observations")
        sid, arm = req["session_id"], req["arm_id"]
        st = self._load_state(sid, arm)
        limit = req["budgets"]["max_teach_items"] if req["op"] == "teach" \
            else req["budgets"]["max_observe_items"]
        offered = len(items)
        consumed, rejected_ids = 0, []
        for it in items:
            if consumed >= limit:
                rejected_ids.append(it["evidence_id"])
                continue
            canon = _h(it)
            eid = it["evidence_id"]
            if eid in st["evidence"] and st["evidence"][eid] != canon:
                return self._err(req, "conflicting duplicate evidence_id: " + eid)
            if eid not in st["evidence"]:
                st["evidence"][eid] = canon
                consumed += 1
            else:
                rejected_ids.append(eid)  # identical re-offer: not double-counted
        if req["op"] == "teach":
            st["teach_calls"] += 1
        else:
            st["observe_calls"] += 1
        self._save_state(sid, arm, st)
        return self._resp(req, "ok", "accepted", {
            "offered": offered, "consumed": consumed, "rejected": offered - consumed,
            "rejected_evidence_ids": rejected_ids,
            "state_hash": self._state_hash(st), "core_hash": st["core"]})

    _op_teach = _teach_or_observe
    _op_observe = _teach_or_observe

    def _op_feedback(self, req):
        p = req["payload"]
        sid, arm = req["session_id"], req["arm_id"]
        st = self._load_state(sid, arm)
        offered = len(p["feedbacks"])
        consumed, rejected = 0, []
        for fb in p["feedbacks"][: req["budgets"]["max_feedback_items"]]:
            if fb["target_evidence_id"] not in st["evidence"]:
                rejected.append(fb["feedback_id"])
            else:
                consumed += 1
                st.setdefault("feedback_dispositions", []).append(
                    {"feedback_id": fb["feedback_id"],
                     "target_evidence_id": fb["target_evidence_id"],
                     "feedback_type": fb["feedback_type"]})
        st["feedback_calls"] += 1
        self._save_state(sid, arm, st)
        return self._resp(req, "ok", "accepted", {
            "offered": offered, "consumed": consumed, "rejected": offered - consumed,
            "rejected_feedback_ids": rejected,
            "state_hash": self._state_hash(st), "core_hash": st["core"]})

    def _op_query(self, req):
        p = req["payload"]
        if p.get("mode") != "evaluation":
            return self._err(req, "query mode must be evaluation (read-only)")
        sid, arm = req["session_id"], req["arm_id"]
        st = self._load_state(sid, arm)
        for ref in p.get("context_refs", []):
            if ref not in st["evidence"]:
                return self._err(req, "context_ref not legitimately available: " + ref)
        # READ-ONLY: state is never written in this op.
        before = self._state_hash(st)
        if "ABSTAIN" in p.get("text", ""):
            return self._resp(req, "ok", "abstain", {
                "read_only_confirmed": True,
                "state_hash_before": before, "state_hash_after": before})
        return self._resp(req, "ok", "accepted", {
            "response_text": "[FIXTURE PLACEHOLDER - test endpoint only, not a learner answer]",
            "read_only_confirmed": True,
            "state_hash_before": before, "state_hash_after": before})

    def _op_save(self, req):
        sid, arm = req["session_id"], req["arm_id"]
        st = self._load_state(sid, arm)
        snap = "snap-" + uuid.uuid4().hex[:32]
        d = self._arm_dir(sid, arm)
        snap_path = os.path.join(d, snap + ".snapshot.json")
        manifest_path = os.path.join(d, snap + ".manifest.json")
        payload = {"snapshot_id": snap, "session_id": sid, "arm_id": arm,
                   "seed": req["seed"], "core": st["core"],
                   "state_hash": self._state_hash(st), "state": st}
        with open(snap_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, sort_keys=True, separators=(",", ":"))
            fh.write("\n")
        if self.fault == "corrupt_save":
            with open(snap_path, "ab") as fh:
                fh.write(b"CORRUPTION")
        manifest = {"snapshot_id": snap, "expect_exact": False, "files": {}}
        manifest["files"][os.path.basename(snap_path)] = _h_file(snap_path)
        manifest["files"]["journal.jsonl"] = _h_file(self._journal_path(sid, arm)) \
            if os.path.exists(self._journal_path(sid, arm)) else None
        manifest["files"] = {k: v for k, v in manifest["files"].items() if v}
        with open(manifest_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, sort_keys=True, separators=(",", ":"))
            fh.write("\n")
        self._snapshots[snap] = payload
        return self._resp(req, "ok", "accepted", {
            "snapshot_id": snap, "state_hash": payload["state_hash"],
            "core_hash": st["core"], "arm_id": arm, "session_id": sid,
            "seed": req["seed"]})

    def _locate_snapshot(self, snap):
        """Find a snapshot + manifest anywhere under the state root (snapshots
        are root-global; identity is enforced by the reload check itself)."""
        for dirpath, dirnames, filenames in os.walk(self.root):
            if snap + ".snapshot.json" in filenames and snap + ".manifest.json" in filenames:
                return dirpath, os.path.join(dirpath, snap + ".snapshot.json"), \
                    os.path.join(dirpath, snap + ".manifest.json")
        return None, None, None

    def _op_reload(self, req):
        sid, arm = req["session_id"], req["arm_id"]
        snap = req["payload"]["snapshot_id"]
        d, snap_path, manifest_path = self._locate_snapshot(snap)
        if snap_path is None:
            return self._err(req, "unknown snapshot_id")
        with open(manifest_path, encoding="utf-8") as fh:
            manifest = json.load(fh)
        # fail closed on snapshot-file digest mismatch / corruption (independent
        # recompute). The journal is append-only and is NOT part of the frozen
        # snapshot, so it is excluded from reload-time verification.
        for rel, digest in manifest.get("files", {}).items():
            if not rel.endswith(".snapshot.json"):
                continue
            p = os.path.join(d, rel)
            if os.path.islink(p) or not os.path.isfile(p) or _h_file(p) != digest:
                return self._resp(req, "ok", "error", {
                    "identity_match": False, "error_detail":
                    "snapshot manifest verification failed (corruption/traversal)",
                    "state_hash": "0" * 64, "core_hash": "0" * 64,
                    "arm_id": arm, "session_id": sid})
        with open(snap_path, encoding="utf-8") as fh:
            payload = json.load(fh)
        match = (payload["session_id"] == sid and payload["arm_id"] == arm
                 and payload["seed"] == req["seed"])
        if not match:
            return self._resp(req, "ok", "error", {
                "identity_match": False,
                "state_hash": payload["state_hash"], "core_hash": payload["core"],
                "arm_id": payload["arm_id"], "session_id": payload["session_id"],
                "error_detail": "save/reload identity mismatch (session/arm/seed)"})
        self._save_state(sid, arm, copy.deepcopy(payload["state"]))
        return self._resp(req, "ok", "accepted", {
            "identity_match": True, "state_hash": payload["state_hash"],
            "core_hash": payload["core"], "arm_id": arm, "session_id": sid})

    def _op_inspect(self, req):
        sid, arm = req["session_id"], req["arm_id"]
        st = self._load_state(sid, arm)
        before = self._state_hash(st)
        diag = {
            "state_hash": before,
            "core_hash": st["core"],
            "budgets_consumed": {"teach_calls": st["teach_calls"],
                                 "queries": st["queries"]},
            "evidence_log": sorted(st["evidence"]),
            "capability_flags": sorted(self.supported),
            "outcome_counts": {"accepted": 0, "abstain": 0, "unsupported": 0,
                               "error": 0},  # self-reported placeholder counters
        }
        return self._resp(req, "ok", "accepted", {
            "diagnostic_only": True, "state_hash_unchanged": before == self._state_hash(st),
            "diagnostics": {k: v for k, v in diag.items()
                            if k in req["payload"]["include"] or k == "state_hash"}})


def _h_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state-root", required=True)
    ap.add_argument("--fault", default="none",
                    choices=["none", "hang", "garbage", "wrong_echo", "oversize", "corrupt_save"])
    ap.add_argument("--capabilities", default=None,
                    help="comma-separated subset of ops the endpoint claims to support")
    args = ap.parse_args()
    caps = args.capabilities.split(",") if args.capabilities else None
    learner = FixtureLearner(args.state_root, fault=args.fault, capabilities=caps)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            resp = {"protocol": PROTOCOL, "version": VERSION, "op": None,
                    "request_id": None, "transport_status": "transport_error",
                    "learner_outcome": "error", "payload": {"error_detail": "malformed JSON"}}
        else:
            resp = learner.handle(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, separators=(",", ":")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
