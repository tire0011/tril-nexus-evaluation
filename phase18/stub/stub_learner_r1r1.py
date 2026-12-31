#!/usr/bin/env python3
"""PUBLIC NON-COGNITIVE stub learner endpoint for the R1R1 candidate profile.

*** THIS IS NOT A NATIVE LEARNER, NOT NATIVE COGNITION, NOT SIMULATED
LEARNING, AND CANNOT ANSWER GENERAL TASKS. It is explicitly UNSUPPORTED for
cognition: raw-language examination queries are answered with
learner_outcome=unsupported (honest), and structured diagnostic probes get a
fixed placeholder string only. It exists to exercise ACTUAL transport and
file effects (namespaced state files, journals, snapshot+manifest files with
SHA-256 digests, event-idempotent retries, fail-closed reload) against the
evaluator-side R1R1 client. Any "success" is protocol mechanics only.

Wire profile: tril-nexus-educational-contract 0.3-proposed-joint-r1 /
tril-educational-interface/0.3-proposed-joint-r1 (upstream
NEXUS-170-DESIGN-B-R1R1, pinned 5334647c, PROPOSAL PENDING JOINT APPROVAL -
implemented here evaluator-side only for conformance testing).

Transport: newline-delimited JSON on stdin/stdout.

Test-only fault injection: --fault hang|garbage|wrong_echo|oversize|corrupt_save
Capability limiting: --capabilities reset,teach,...

The mock core-hash formula (sha256 over canonical {protocol, baseline_ref,
seed}) is TEST-ONLY and is NOT the joint canonical state-hash formula (JRQ C1
remains OPEN).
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
VERSION = "0.3-proposed-joint-r1"
SCHEMA_VERSION = "tril-educational-interface/0.3-proposed-joint-r1"
HASH_ALGO = "sha256-canonical-json-proposed"  # label only; canonicalization formula OPEN (JRQ C1)
MAX_FRAME = 1 * 1024 * 1024

ALL_OPS = ["reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"]


def _h(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _h_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def core_hash_for(baseline_ref, seed):
    """TEST-ONLY mock core hash. Not the joint canonical formula."""
    return _h({"protocol": PROTOCOL, "baseline_ref": baseline_ref, "seed": seed})


ZERO = "0" * 64


class StubLearner:
    def __init__(self, state_root, fault="none", capabilities=None):
        self.root = state_root
        os.makedirs(self.root, exist_ok=True)
        self.fault = fault
        self.supported = set(capabilities) if capabilities else set(ALL_OPS)
        self._seen_requests = set()          # (session_id, request_id)
        self._events = {}                    # (session_id, event_id) -> event record
        self._commitments = {}               # cmt-id -> lresp-id (TRANSIENT, in-memory only: query is read-only)

    # -- persistence (namespaced by full identity) -------------------------
    def _ns_dir(self, req):
        d = os.path.join(self.root, req["experiment_id"], req["learner_id"],
                         req["run_id"], req["session_id"], req["arm_id"])
        os.makedirs(d, exist_ok=True)
        return d

    def _state_path(self, req):
        return os.path.join(self._ns_dir(req), "state.json")

    def _journal_path(self, req):
        return os.path.join(self._ns_dir(req), "journal.jsonl")

    def _load_state(self, req):
        p = self._state_path(req)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                return json.load(fh)
        return {"evidence": {}, "feedback_dispositions": [], "counters":
                {"teach": 0, "observe": 0, "feedback": 0, "query": 0}, "core": None}

    def _save_state(self, req, st):
        with open(self._state_path(req), "w", encoding="utf-8") as fh:
            json.dump(st, fh, sort_keys=True, separators=(",", ":"))
            fh.write("\n")

    @staticmethod
    def _state_hash(st):
        return _h(st)

    def _journal(self, req, entry):
        with open(self._journal_path(req), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")

    # -- response builder ----------------------------------------------------
    def _resp(self, req, transport_status, protocol_status, learner_outcome,
              cog_status, payload, evidence_need=None, evidence_refs=None,
              answer=None, lresp=None, cmt=None, before=None, after=None,
              acc=None, rc=None, exam=False, detail=None):
        cog = {"status": cog_status,
               "evidence_need": evidence_need or [],
               "evidence_refs": evidence_refs or [],
               "uncertainty": {"level": "unknown"}}
        if answer is not None:
            cog["answer"] = answer
        if lresp is not None:
            cog["learner_response_id"] = lresp
        if cmt is not None:
            cog["commitment_id"] = cmt
        resp = {
            "protocol": PROTOCOL, "version": VERSION, "schema_version": SCHEMA_VERSION,
            "response_id": "rsp-" + uuid.uuid4().hex[:16],
            "request_id": req.get("request_id") or "00000000-0000-4000-8000-000000000000",
            "event_id": req.get("event_id") or "evt-" + "0" * 16,
            "op": req.get("op") if req.get("op") in ALL_OPS else "inspect",
            "architecture_baseline": req.get("architecture_baseline") or {
                "identifier": "stub", "core_hash": ZERO,
                "core_hashes": {"L": ZERO}},
            "experiment_id": req.get("experiment_id", "unknown"),
            "learner_id": req.get("learner_id", "unknown"),
            "run_id": req.get("run_id", "unknown"),
            "session_id": req.get("session_id", "sess-" + "0" * 16),
            "arm_id": req.get("arm_id", "arm-x"),
            "seed": req.get("seed", 0),
            "transport_status": transport_status,
            "protocol_status": protocol_status,
            "learner_outcome": learner_outcome,
            "cognitive_outcome": cog,
            "state_hashes": {"algorithm": HASH_ALGO, "before": before, "after": after},
            "evidence_accounting": acc or {"offered": 0, "processed": 0, "consumed": 0,
                                            "rejected": 0, "items": []},
            "resource_consumption": rc or {"steps": 0, "hrl_calls": 0,
                                           "candidate_evaluations": 0, "wall_seconds": 0.0,
                                           "evidence_items_consumed": 0},
            "payload": payload,
        }
        if detail is not None:
            resp["protocol_detail"] = detail
        if exam or resp["op"] == "query":
            resp["examination_mode"] = {"is_examination": True,
                                        "state_mutation_allowed": False,
                                        "mutations_observed": False}
        return resp

    def _err(self, req, protocol_status, detail, payload=None):
        op = req.get("op") if isinstance(req, dict) else None
        if payload is None:
            payload = self._zero_payload(op)
        return self._resp(req, "ok", protocol_status, "error", "unknown",
                          payload, detail=detail)

    def _zero_payload(self, op):
        return self._minimal_payload(op, {}, None)

    def _minimal_payload(self, op, req, st, sid=None):
        z = ZERO
        if op in ("teach", "observe"):
            return {"offered": 0, "consumed": 0, "rejected": 0,
                    "rejected_evidence_ids": [], "state_hash": z, "core_hash": z}
        if op == "feedback":
            return {"offered": 0, "consumed": 0, "rejected": 0,
                    "rejected_feedback_ids": [], "state_hash": z, "core_hash": z}
        if op == "query":
            return {"read_only_confirmed": True, "state_hash_before": z, "state_hash_after": z}
        if op == "reset":
            return {"state_hash": z, "core_hash": z,
                    "arm_id": (req or {}).get("arm_id", "arm-x"),
                    "session_id": (req or {}).get("session_id", "sess-" + "0" * 16),
                    "reset_confirmed": True}
        if op == "save":
            return {"snapshot_id": "snap-" + "0" * 32, "state_hash": z, "core_hash": z,
                    "arm_id": (req or {}).get("arm_id", "arm-x"),
                    "session_id": (req or {}).get("session_id", "sess-" + "0" * 16),
                    "seed": (req or {}).get("seed", 0)}
        if op == "reload":
            return {"identity_match": False, "state_hash": None, "core_hash": None,
                    "arm_id": (req or {}).get("arm_id", "arm-x"),
                    "session_id": (req or {}).get("session_id", "sess-" + "0" * 16),
                    "error_detail": "not executed"}
        if op == "inspect":
            return {"diagnostic_only": True, "state_hash_unchanged": True, "diagnostics": {}}
        return {}

    # -- main --------------------------------------------------------------
    def handle(self, req):
        if not isinstance(req, dict):
            return None  # unparseable/non-object: raw garbage line emitted by caller
        op = req.get("op")
        if op not in ALL_OPS:
            return self._err(req, "rejected_invalid_request", "unknown op")
        for k in ("protocol", "version", "schema_version", "request_id", "event_id",
                  "session_id", "arm_id", "experiment_id", "learner_id", "run_id",
                  "seed", "budgets", "architecture_baseline", "payload"):
            if k not in req:
                return self._err(req, "rejected_invalid_request", "missing field: " + k)
        if req["protocol"] != PROTOCOL or req["version"] != VERSION \
                or req["schema_version"] != SCHEMA_VERSION:
            return self._err(req, "rejected_invalid_request", "protocol/version/schema_version mismatch")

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

        # request-level replay (same session + request_id)
        rkey = (req["session_id"], req["request_id"])
        if rkey in self._seen_requests:
            return self._err(req, "rejected_invalid_request", "replayed request_id")

        # event-level idempotency: identical event retry must NOT reexecute
        ekey = (req["session_id"], req["event_id"])
        payload_hash = _h(req["payload"])
        if ekey in self._events:
            ev = self._events[ekey]
            if ev["payload_sha256"] != payload_hash:
                return self._err(req, "protocol_violation",
                                 "conflicting duplicate event_id (payload hash differs) - fail closed")
            cached = copy.deepcopy(ev["response"])
            cached["request_id"] = req["request_id"]  # transport retry; same event, same response_id
            return cached

        self._seen_requests.add(rkey)
        if op != "query":
            # query is read-only: NO persistent journal write during examination
            self._journal(req, {"request_id": req["request_id"], "event_id": req["event_id"],
                                "op": op, "at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})

        if op not in self.supported:
            resp = self._resp(req, "ok", "completed", "unsupported", "unsupported",
                              self._minimal_payload(op, req, None),
                              evidence_need=["capability_not_claimed"])
        else:
            resp = getattr(self, "_op_" + op)(req)
        if self.fault == "wrong_echo" and isinstance(resp, dict):
            resp = dict(resp)
            resp["request_id"] = str(uuid.uuid4())
        if resp is not None and ekey not in self._events:
            self._events[ekey] = {"payload_sha256": payload_hash,
                                  "response": copy.deepcopy(resp)}
        return resp

    # -- ops ---------------------------------------------------------------
    def _op_reset(self, req):
        p = req["payload"]
        core = core_hash_for(p["baseline_ref"], req["seed"])
        before = None
        st_old = self._load_state(req)
        if st_old.get("core"):
            before = self._state_hash(st_old)
        if p.get("expected_core_hash") and p["expected_core_hash"] != core:
            return self._err(req, "rejected_invalid_request",
                             "wrong baseline or seed: core hash mismatch (test-only mock formula)")
        st = {"evidence": {}, "feedback_dispositions": [],
              "counters": {"teach": 0, "observe": 0, "feedback": 0, "query": 0},
              "core": core}
        self._save_state(req, st)
        after = self._state_hash(st)
        return self._resp(req, "ok", "completed", "accepted", "reset",
                          {"state_hash": after, "core_hash": core, "arm_id": req["arm_id"],
                           "session_id": req["session_id"], "reset_confirmed": True},
                          before=before, after=after)

    def _teach_or_observe(self, req):
        p = req["payload"]
        items = p.get("items") or p.get("observations")
        op = req["op"]
        limit = req["budgets"]["max_teach_items"] if op == "teach" else req["budgets"]["max_observe_items"]
        st = self._load_state(req)
        before = self._state_hash(st)
        offered = len(items)
        acc_items, rejected_ids, consumed = [], [], 0
        for it in items:
            eid = it["evidence_id"]
            canon = _h(it)
            if eid in st["evidence"] and st["evidence"][eid] != canon:
                acc_items.append({"evidence_id": eid, "status": "rejected",
                                  "reason": "conflicting duplicate"})
                rejected_ids.append(eid)
            elif eid in st["evidence"]:
                acc_items.append({"evidence_id": eid, "status": "rejected",
                                  "reason": "identical repeat", "repeat_of": eid})
                rejected_ids.append(eid)
            elif consumed >= limit:
                acc_items.append({"evidence_id": eid, "status": "rejected",
                                  "reason": "budget exceeded"})
                rejected_ids.append(eid)
            else:
                st["evidence"][eid] = canon
                consumed += 1
                acc_items.append({"evidence_id": eid, "status": "consumed",
                                  "used_in_acquisition_or_reasoning": True})
        st["counters"][op] += 1
        self._save_state(req, st)
        after = self._state_hash(st)
        acc = {"offered": offered, "processed": offered - len(rejected_ids),
               "consumed": consumed, "rejected": len(rejected_ids), "items": acc_items}
        rc = {"steps": 1, "hrl_calls": 0, "candidate_evaluations": 0, "wall_seconds": 0.01,
              "evidence_items_consumed": consumed}
        payload = {"offered": offered, "consumed": consumed, "rejected": len(rejected_ids),
                   "rejected_evidence_ids": rejected_ids, "state_hash": after, "core_hash": st["core"] or ZERO}
        return self._resp(req, "ok", "completed", "accepted", "acquired", payload,
                          evidence_refs=[i["evidence_id"] for i in acc_items if i["status"] == "consumed"],
                          before=before, after=after, acc=acc, rc=rc)

    _op_teach = _teach_or_observe
    _op_observe = _teach_or_observe

    def _op_feedback(self, req):
        p = req["payload"]
        limit = req["budgets"]["max_feedback_items"]
        st = self._load_state(req)
        before = self._state_hash(st)
        offered = len(p["feedbacks"])
        acc_items, rejected_ids, consumed = [], [], 0
        for fb in p["feedbacks"]:
            fid = fb["feedback_id"]
            ok = False
            reason = "missing target"
            if fb.get("target_type") == "evidence_only":
                if fb.get("target_evidence_id") in st["evidence"]:
                    ok, reason = True, None
            elif fb.get("target_type") == "commitment":
                cmt = fb.get("target_commitment_id")
                if cmt in self._commitments and \
                        self._commitments[cmt] == fb.get("previous_learner_response_id"):
                    ok, reason = True, None
                else:
                    reason = "target is not a prior learner-generated commitment"
            if not ok:
                rejected_ids.append(fid)
            elif consumed >= limit:
                rejected_ids.append(fid)
            else:
                consumed += 1
                st["feedback_dispositions"].append(
                    {"feedback_id": fid, "target_type": fb["target_type"],
                     "feedback_type": fb["feedback_type"]})
            # evidence accounting tracks the EVIDENCE carried by the feedback
            # (public_evidence_refs), matching the upstream valid fixture
            refs = fb.get("public_evidence_refs", [])
            for ref in refs:
                if not ok or consumed > limit:
                    acc_items.append({"evidence_id": ref["evidence_id"], "status": "rejected",
                                      "reason": reason or "budget exceeded"})
                else:
                    acc_items.append({"evidence_id": ref["evidence_id"], "status": "consumed",
                                      "used_in_acquisition_or_reasoning": True})
        st["counters"]["feedback"] += 1
        self._save_state(req, st)
        after = self._state_hash(st)
        n_acc_rejected = sum(1 for i in acc_items if i["status"] == "rejected")
        n_acc_consumed = sum(1 for i in acc_items if i["status"] == "consumed")
        acc = {"offered": len(acc_items), "processed": len(acc_items) - n_acc_rejected,
               "consumed": n_acc_consumed, "rejected": n_acc_rejected, "items": acc_items}
        rc = {"steps": 1, "hrl_calls": 0, "candidate_evaluations": 0, "wall_seconds": 0.01,
              "evidence_items_consumed": acc["consumed"]}
        payload = {"offered": offered, "consumed": consumed, "rejected": len(rejected_ids),
                   "rejected_feedback_ids": rejected_ids, "state_hash": after,
                   "core_hash": st["core"] or ZERO}
        return self._resp(req, "ok", "completed", "accepted", "consistent", payload,
                          before=before, after=after, acc=acc, rc=rc)

    def _op_query(self, req):
        p = req["payload"]
        st = self._load_state(req)
        st["counters"]["query"] += 0  # counter kept in-memory only: query is READ-ONLY
        before = self._state_hash(st)
        acc = {"offered": 0, "processed": 0, "consumed": 0, "rejected": 0, "items": []}
        rc = {"steps": 1, "hrl_calls": 0, "candidate_evaluations": 0, "wall_seconds": 0.01,
              "evidence_items_consumed": 0}
        if p.get("query_kind") == "raw_language_examination":
            # Honest: raw-English examination is UNSUPPORTED by this stub (and
            # by the current native chain per upstream docs). No cognition.
            return self._resp(req, "ok", "completed", "unsupported", "unsupported",
                              {"read_only_confirmed": True, "state_hash_before": before,
                               "state_hash_after": before},
                              evidence_need=["approved_raw_language_frontend"],
                              before=before, after=before, acc=acc, rc=rc, exam=True)
        # structured native probe: fixed NON-COGNITIVE placeholder answer
        tokens = p.get("tokens") or p.get("tokens_a") or []
        if any("ABSTAIN" in t for t in tokens):
            return self._resp(req, "ok", "completed", "abstain",
                              "abstain_insufficient_evidence",
                              {"read_only_confirmed": True, "state_hash_before": before,
                               "state_hash_after": before},
                              evidence_need=["additional_public_evidence"],
                              before=before, after=before, acc=acc, rc=rc, exam=True)
        lresp = "lresp-" + uuid.uuid4().hex[:16]
        cmt = "cmt-" + uuid.uuid4().hex[:16]
        self._commitments[cmt] = lresp  # transient: never persisted during examination
        payload = {"response_text": "[R1R1 NON-COGNITIVE STUB PLACEHOLDER - test endpoint only, not a learner answer]",
                   "read_only_confirmed": True, "state_hash_before": before, "state_hash_after": before}
        return self._resp(req, "ok", "completed", "accepted", "answer", payload,
                          answer={"placeholder": True}, lresp=lresp, cmt=cmt,
                          before=before, after=before, acc=acc, rc=rc, exam=True)

    def _op_save(self, req):
        st = self._load_state(req)
        before = self._state_hash(st)
        snap = "snap-" + uuid.uuid4().hex[:32]
        d = self._ns_dir(req)
        snap_path = os.path.join(d, snap + ".snapshot.json")
        manifest_path = os.path.join(d, snap + ".manifest.json")
        ab = req["architecture_baseline"]
        payload = {"snapshot_id": snap, "experiment_id": req["experiment_id"],
                   "learner_id": req["learner_id"], "run_id": req["run_id"],
                   "session_id": req["session_id"], "arm_id": req["arm_id"],
                   "seed": req["seed"], "core_hash": st["core"] or ZERO,
                   "state_hash": before, "state": st,
                   "component_hashes": ab.get("core_hashes", {})}
        with open(snap_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, sort_keys=True, separators=(",", ":"))
            fh.write("\n")
        if self.fault == "corrupt_save":
            with open(snap_path, "ab") as fh:
                fh.write(b"CORRUPTION")
        manifest = {
            "snapshot_id": snap, "experiment_id": req["experiment_id"],
            "learner_id": req["learner_id"], "run_id": req["run_id"],
            "session_id": req["session_id"], "arm_id": req["arm_id"],
            "seed": req["seed"], "state_hash": before, "core_hash": st["core"] or ZERO,
            "component_hashes": ab.get("core_hashes", {}),
            "file_digests": {os.path.basename(snap_path): _h_file(snap_path)},
        }
        with open(manifest_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, sort_keys=True, separators=(",", ":"))
            fh.write("\n")
        return self._resp(req, "ok", "completed", "accepted", "saved",
                          {"snapshot_id": snap, "state_hash": before, "core_hash": st["core"] or ZERO,
                           "arm_id": req["arm_id"], "session_id": req["session_id"],
                           "seed": req["seed"]},
                          before=before, after=before)

    def _locate_snapshot(self, snap):
        for dirpath, _, filenames in os.walk(self.root):
            if snap + ".snapshot.json" in filenames and snap + ".manifest.json" in filenames:
                return dirpath, os.path.join(dirpath, snap + ".snapshot.json"), \
                    os.path.join(dirpath, snap + ".manifest.json")
        return None, None, None

    def _op_reload(self, req):
        p = req["payload"]
        snap = p["snapshot_id"]
        manifest_req = p["manifest"]
        d, snap_path, manifest_path = self._locate_snapshot(snap)
        if snap_path is None:
            return self._err(req, "rejected_invalid_request", "unknown snapshot_id")
        with open(manifest_path, encoding="utf-8") as fh:
            disk_manifest = json.load(fh)
        # fail closed: independently recompute actual file digests (tamper control)
        for rel, digest in disk_manifest.get("file_digests", {}).items():
            fp = os.path.join(d, rel)
            if os.path.islink(fp) or not os.path.isfile(fp) or _h_file(fp) != digest:
                return self._resp(req, "ok", "protocol_violation", "error", "unknown",
                                  {"identity_match": False, "state_hash": None, "core_hash": None,
                                   "arm_id": req["arm_id"], "session_id": req["session_id"],
                                   "error_detail": "snapshot file digest mismatch (tamper/corruption) - fail closed"},
                                  detail="snapshot file digest mismatch")
        with open(snap_path, encoding="utf-8") as fh:
            snap_data = json.load(fh)
        # frozen component manifest vs mutable state hash: both verified
        if _h(snap_data["state"]) != disk_manifest.get("state_hash"):
            return self._resp(req, "ok", "protocol_violation", "error", "unknown",
                              {"identity_match": False, "state_hash": None, "core_hash": None,
                               "arm_id": req["arm_id"], "session_id": req["session_id"],
                               "error_detail": "state hash does not match snapshot content"},
                              detail="state hash mismatch")
        # identity: request tuple AND request-carried manifest must match the snapshot
        ident = ("experiment_id", "learner_id", "run_id", "session_id", "arm_id", "seed")
        req_match = all(manifest_req.get(k) == snap_data.get(k) for k in ident)
        self_match = all(req.get(k) == snap_data.get(k) for k in ident)
        if not (req_match and self_match):
            return self._resp(req, "ok", "execution_failure", "error", "unknown",
                              {"identity_match": False, "state_hash": snap_data["state_hash"],
                               "core_hash": snap_data["core_hash"],
                               "arm_id": req["arm_id"], "session_id": req["session_id"],
                               "error_detail": "identity mismatch (another learner/session/arm/seed) - fail closed"},
                              detail="identity mismatch")
        if manifest_req.get("state_hash") != snap_data["state_hash"] or \
                manifest_req.get("core_hash") != snap_data["core_hash"]:
            return self._resp(req, "ok", "rejected_invalid_request", "error", "unknown",
                              {"identity_match": False, "state_hash": snap_data["state_hash"],
                               "core_hash": snap_data["core_hash"],
                               "arm_id": req["arm_id"], "session_id": req["session_id"],
                               "error_detail": "manifest hash fields inconsistent with snapshot"},
                              detail="manifest hash mismatch")
        before = self._state_hash(self._load_state(req))
        self._save_state(req, copy.deepcopy(snap_data["state"]))
        after = self._state_hash(snap_data["state"])
        return self._resp(req, "ok", "completed", "accepted", "reloaded",
                          {"identity_match": True, "state_hash": after, "core_hash": snap_data["core_hash"],
                           "arm_id": req["arm_id"], "session_id": req["session_id"]},
                          before=before, after=after)

    def _op_inspect(self, req):
        p = req["payload"]
        st = self._load_state(req)
        before = self._state_hash(st)
        diag = {
            "state_hash": before,
            "core_hash": st["core"] or ZERO,
            "budgets_consumed": dict(st["counters"]),
            "evidence_log": sorted(st["evidence"]),
            "capability_flags": sorted(self.supported),
            "outcome_counts": {"accepted": 0, "abstain": 0, "unsupported": 0, "error": 0},
            "conflicts": [], "retractions": [], "evidence_scope": "public_only",
        }
        payload = {"diagnostic_only": True, "state_hash_unchanged": True,
                   "diagnostics": {k: v for k, v in diag.items() if k in p.get("include", [])}}
        return self._resp(req, "ok", "completed", "accepted", "inspected", payload,
                          before=before, after=before)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state-root", required=True)
    ap.add_argument("--fault", default="none",
                    choices=["none", "hang", "garbage", "wrong_echo", "oversize", "corrupt_save"])
    ap.add_argument("--capabilities", default=None)
    args = ap.parse_args()
    caps = args.capabilities.split(",") if args.capabilities else None
    stub = StubLearner(args.state_root, fault=args.fault, capabilities=caps)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            sys.stdout.write("NOT-JSON\n")
            sys.stdout.flush()
            continue
        resp = stub.handle(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, separators=(",", ":")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
