#!/usr/bin/env python3
"""PHASE22 adversarial / gap tests against NEXUS-172-M1-R1 (independent review).

Spawns the REAL adapter subprocess (same binary as Phase21) and probes the
specific gaps found by code reading:
  A1  independent recomputation of tril-state-v1 from raw snapshot bytes
      (own projection code + rfc8785, NOT m1_wire) vs manifest state_hash
  A2  corrupt on-disk admin ledger between processes -> retry behavior
  A3  max_hrl_calls=0 budget vs observe+HRL (contract expects resource_exhausted)
  A4  external read-only check: inspect state hash before/after a query
  A5  symlinked snapshot file -> reload must fail closed (or UNAVAILABLE if
      the filesystem forbids symlink creation)
  A6  unsupported stage teach -> honest unsupported, state unchanged
  A7  snapshot with one file removed -> reload fail-closed (inventory)
  A8  duplicate snapshot_id save -> rejected (immutability)
  A9  feedback evidence refs accounting semantics (consumed without routing)
  A10 cold-process budget counter reset (budgets_consumed not durable)

Run (system python):  python tests/run_adversarial.py   (from phase22/)
Exit 0 iff no FAIL (INFO/GAP findings are recorded, not counted as FAIL).
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid

import rfc8785

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # phase22/
P21 = os.path.join(os.path.dirname(ROOT), "phase21")
SCHEMAS = os.path.join(P21, "schemas-r2r2r1")
ADAPTER = os.path.join(P21, "upstream-r2r2r1", "NEXUS-172-M1-R1", "m1_adapter.py")
REPO = os.path.join(P21, "upstream-r2r2r1")
CKPT = os.path.join(P21, "hrl-checkpoints")
OVERLAY = os.path.join(P21, "hrl-overlay")
VENV_PY = r"<eval-workspace>\venv\Scripts\python.exe"
PYLIBS = os.path.join(P21, "pylibs311")
OUT = os.path.join(ROOT, "results")
SCRATCH = os.path.join(ROOT, "evidence", "adv-state")

RESULTS = []


def rec(tid, status, detail):
    RESULTS.append({"id": tid, "status": status, "detail": detail})
    print("%s %s :: %s" % (status.upper(), tid, detail[:220]))


def base_req(op, payload, **over):
    req = {
        "protocol": "tril-nexus-educational-contract",
        "version": "0.4-proposed-joint-m1",
        "schema_version": "tril-educational-interface/0.4-proposed-joint-m1",
        "m1_profile": "m1-candidate-r2",
        "op": op,
        "request_id": str(uuid.uuid4()),
        "event_id": "evt-" + uuid.uuid4().hex[:16],
        "session_id": "sess-" + uuid.uuid4().hex[:16],
        "arm_id": "arm-A",
        "experiment_id": "exp-172-m1-phase22-adv",
        "learner_id": "learner-adv",
        "run_id": "run-phase22-adv",
        "seed": 20270102,
        "budgets": {"max_teach_items": 100, "max_observe_items": 100,
                    "max_feedback_items": 100, "max_query_chars": 20000,
                    "max_wall_seconds": 120, "max_steps": 1000,
                    "max_hrl_calls": 1000, "max_candidate_evaluations": 1000,
                    "max_evidence_items": 1000},
        "architecture_baseline": {
            "identifier": "nexus-172-m1-r1-adapter",
            "baseline_ref": "base-" + uuid.uuid4().hex[:16],
            "core_hash": "b" * 64,
            "core_hashes": {"L": "c" * 64, "R12": "d" * 64}},
        "payload": payload,
    }
    req.update(over)
    return req


RESET_PAYLOAD = {
    "baseline_ref": "base-0123456789abcdef",
    "expected_core_hash": "b" * 64,
    "isolation": {"scope": "arm_session", "fresh_memory": True},
    "declared_initial_baselines": {c: "fresh-empty" for c in
                                   ["L", "W", "P", "C", "S", "TIER4", "R12"]},
}


def teach_item(stage, form, target):
    return {"evidence_id": "ev-" + uuid.uuid4().hex[:12],
            "type": "paired_annotation", "origin": "evaluator_fixture",
            "observable": "adv", "stage": stage,
            "curriculum_track": "supervised_form_meaning", "observed_form": form,
            "target": target,
            "annotation": {"supervision": "supplied_semantic_annotation",
                           "logical_form": "adv"}}


OBS = {"evidence_id": "ev-" + uuid.uuid4().hex[:12], "type": "context_observation",
       "origin": "evaluator_fixture", "observation_type": "before_after_world_state",
       "tokens": ["ann", "apple", "bob", "1"],
       "before": {"ann": {"apple": 2}, "bob": {"apple": 0}},
       "after": {"ann": {"apple": 1}, "bob": {"apple": 1}}}


class AdapterProc:
    def __init__(self, state_root):
        os.makedirs(state_root, exist_ok=True)
        env = dict(os.environ)
        env["PYTHONPATH"] = PYLIBS
        self.p = subprocess.Popen(
            [VENV_PY, "-u", "-B", ADAPTER,
             "--state-root", state_root, "--repo-root", REPO,
             "--checkpoints", CKPT, "--hrl-overlay", OVERLAY,
             "--schemas", SCHEMAS, "--device", "cpu"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)

    def send(self, req):
        self.p.stdin.write(json.dumps(req) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("adapter terminated unexpectedly")
        return json.loads(line)

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=15)
        except Exception:
            self.p.kill()


def ns_path(state_root, req):
    return os.path.join(state_root, req["experiment_id"], req["learner_id"],
                        req["run_id"], req["session_id"], req["arm_id"],
                        str(req["seed"]))


def ledger_path(state_root, req):
    return os.path.join(ns_path(state_root, req), "admin", "event_ledger.json")


def trace_of(state_root, req):
    with open(ledger_path(state_root, req), encoding="utf-8") as fh:
        led = json.load(fh)
    ev = led["events"].get(req["event_id"])
    if ev is None:
        return {"_missing": True, "ledger_events": sorted(led["events"].keys())}
    return ev.get("native_trace") or {}


# --- A1: independent tril-state-v1 recomputation from raw snapshot bytes ----
def independent_state_digest(snap_dir):
    """Own re-implementation of the documented tril-state-v1 content-only
    projection, reading ONLY the raw component JSON files (no m1_wire)."""
    def load(f):
        with open(os.path.join(snap_dir, f), encoding="utf-8") as fh:
            return json.load(fh)
    Ls, Lm = load("L_space.json"), load("L_memory.json")
    W, P, C = load("W.json"), load("P.json"), load("C.json")
    S, T4, R12 = load("S.json"), load("TIER4.json"), load("R12.json")
    projection = {
        "L": {"forms": Ls["forms"], "conflicts": Ls["conflicts"],
              "memory_records": Lm.get("records", {})},
        "W": {"entries": W.get("entries", []), "conflicts": W.get("conflicts", [])},
        "P": {"entries": P.get("entries", []), "conflicts": P.get("conflicts", [])},
        "C": {"entries": C.get("entries", []), "conflicts": C.get("conflicts", [])},
        "S": {"entries": S.get("entries", []), "conflicts": S.get("conflicts", []),
              "retractions": S.get("retractions", [])},
        "TIER4": {"entries": T4.get("entries", []), "conflicts": T4.get("conflicts", []),
                  "retractions": T4.get("retractions", [])},
        "R12": {"schemas": R12.get("schemas", []), "acquisitions": R12.get("acquisitions", []),
                "conflicts": R12.get("conflicts", []), "retractions": R12.get("retractions", [])},
    }
    obj = {"state_schema_version": 1, "components": projection}
    return hashlib.sha256(
        b"tril-state-v1\x00" + rfc8785.dumps(obj)).hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    os.makedirs(SCRATCH)

    # ---------- A1: independent digest recomputation on phase21 re-run snapshot
    try:
        base = os.path.join(P21, "evidence", "tier4-state", "main",
                            "exp-172-m1-phase21", "learner-tr1", "run-phase21-tier4")
        # find the session dir dynamically
        sess = None
        for d in os.listdir(os.path.join(base)):
            if d.startswith("sess-"):
                sess = d
        snaps = os.path.join(base, sess, "arm-A", "20270101", "snapshots")
        snap = os.path.join(snaps, os.listdir(snaps)[0])
        with open(os.path.join(snap, "snapshot_manifest.json"), encoding="utf-8") as fh:
            man = json.load(fh)
        indep = independent_state_digest(snap)
        ok = indep == man["state_hash"]
        rec("A1", "pass" if ok else "fail",
            "independent tril-state-v1 recompute from raw bytes %s manifest %s"
            % (indep[:16], man["state_hash"][:16]))
    except Exception as exc:
        rec("A1", "fail", "exception: %s" % exc)

    # ---------- shared scenario: reset+teach+observe+save in one process -----
    root1 = os.path.join(SCRATCH, "adv1")
    ap = AdapterProc(root1)
    req_reset = base_req("reset", RESET_PAYLOAD)
    r = ap.send(req_reset)
    assert r["protocol_status"] == "completed", r["protocol_status"]
    ident = {k: req_reset[k] for k in ("session_id", "arm_id", "experiment_id",
                                       "learner_id", "run_id", "seed")}

    req_teach = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                                   "items": [teach_item("L", "d", {"concept": 3}),
                                             teach_item("W", "dog", {"concept": 7})]})
    req_teach.update(ident)
    r_teach = ap.send(req_teach)
    state_after_teach = r_teach["state_hashes"]["after"]

    req_obs = base_req("observe", {"observations": [OBS]})
    req_obs.update(ident)
    r_obs = ap.send(req_obs)
    tr_obs = trace_of(root1, req_obs)
    state_after_obs = r_obs["state_hashes"]["after"]
    hrl_delta = tr_obs.get("hrl_calls_delta")

    # A4: external read-only check around a query
    req_q = base_req("query", {"query_id": "q-adv", "query_kind": "structured_native_probe",
                               "probe_type": "controlled_tokens",
                               "diagnostic_label": "structured_diagnostic_evaluation",
                               "mode": "evaluation",
                               "tokens": ["ann", "apple", "bob", "1"]})
    req_q.update(ident)
    r_q = ap.send(req_q)
    if r_q["protocol_status"] != "completed":
        rec("A4", "fail", "query itself not completed: %s %s"
            % (r_q["protocol_status"], str(r_q.get("payload"))[:200]))
    req_i = base_req("inspect", {"diagnostic_only": True, "include": ["state_hash"]})
    req_i.update(ident)
    r_i = ap.send(req_i)
    inspected = r_i["payload"]["diagnostics"]["state_hash"]
    ok = (r_q["state_hashes"]["before"] == r_q["state_hashes"]["after"]
          == state_after_obs == inspected)
    rec("A4", "pass" if ok else "fail",
        "query read-only externally verified: before=%s after=%s pre-query=%s inspect=%s "
        "(adapter-side before/after are computed BEFORE routing: vacuous internal check; "
        "external inspect is the real read-only evidence)"
        % ((r_q["state_hashes"]["before"] or "None")[:12],
           (r_q["state_hashes"]["after"] or "None")[:12],
           state_after_obs[:12], (inspected or "None")[:12]))

    # A6: unsupported stage
    req_bad = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                                 "items": [teach_item("X9", "zz", {"concept": 1})]})
    req_bad.update(ident)
    r_bad = ap.send(req_bad)
    req_i2 = base_req("inspect", {"diagnostic_only": True, "include": ["state_hash"]})
    req_i2.update(ident)
    r_i2 = ap.send(req_i2)
    ok = (r_bad["protocol_status"] in ("rejected_invalid_request",)
          and r_bad["learner_outcome"] in ("error", "unsupported")
          and r_i2["payload"]["diagnostics"]["state_hash"] == state_after_obs)
    rec("A6", "pass" if ok else "fail",
        "unknown stage rejected at payload-schema level protocol_status=%s outcome=%s "
        "state_unchanged=%s" % (r_bad["protocol_status"], r_bad["learner_outcome"],
                                r_i2["payload"]["diagnostics"]["state_hash"] == state_after_obs))

    # A8: save, then duplicate snapshot_id
    snap_id = "snap-" + uuid.uuid4().hex[:16]
    req_save = base_req("save", {"snapshot_id": snap_id,
                                 "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]})
    req_save.update(ident)
    r_save = ap.send(req_save)
    req_save2 = base_req("save", {"snapshot_id": snap_id,
                                  "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]})
    req_save2.update(ident)
    r_save2 = ap.send(req_save2)
    ok = r_save["protocol_status"] == "completed" and \
        r_save2["protocol_status"] == "protocol_violation"
    rec("A8", "pass" if ok else "fail",
        "save ok=%s duplicate snapshot_id -> %s" % (r_save["protocol_status"],
                                                    r_save2["protocol_status"]))
    snap_dir = os.path.join(ns_path(root1, req_reset), "snapshots", snap_id)

    # A1b: independent digest on THIS snapshot too
    with open(os.path.join(snap_dir, "snapshot_manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    indep = independent_state_digest(snap_dir)
    ok = indep == man["state_hash"] == r_save["payload"]["state_hash"]
    rec("A1b", "pass" if ok else "fail",
        "independent digest on fresh snapshot: match=%s (%s vs %s)"
        % (ok, indep[:16], man["state_hash"][:16]))

    # A9: feedback refs counted consumed without native routing
    req_fb = base_req("feedback", {"feedbacks": [{
        "feedback_id": "fb-" + uuid.uuid4().hex[:12], "feedback_type": "correction",
        "feedback_kind": "reported_correction", "target_type": "evidence_only",
        "target_evidence_id": OBS["evidence_id"],
        "public_evidence_refs": [{"evidence_id": "ev-" + uuid.uuid4().hex[:12],
                                   "type": "context_observation",
                                   "origin": "evaluator_fixture"}],
        "note": "ref only, no public_observation -> ledger-only route"}]})
    req_fb.update(ident)
    r_fb = ap.send(req_fb)
    tr_fb = trace_of(root1, req_fb)
    acc = r_fb["evidence_accounting"]
    rec("A9", "gap" if r_fb["protocol_status"] == "completed" else "fail",
        "feedback status=%s: public_evidence_refs counted consumed=%d though native "
        "routes were %s (refs are metadata; only public_observation is routed to R12)"
        % (r_fb["protocol_status"], acc["consumed"], tr_fb.get("native_routes")))

    ap.close()

    # ---------- A2: corrupt on-disk ledger, same process ----------------------
    root2 = os.path.join(SCRATCH, "adv2")
    ap = AdapterProc(root2)
    rr = base_req("reset", RESET_PAYLOAD)
    ap.send(rr)
    ident = {k: rr[k] for k in ("session_id", "arm_id", "experiment_id",
                               "learner_id", "run_id", "seed")}
    rt = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                            "items": [teach_item("L", "q", {"concept": 42})]})
    rt.update(ident)
    r1 = ap.send(rt)
    # corrupt the durable ledger on disk while the process keeps running
    lp = ledger_path(root2, rt)
    with open(lp, "w", encoding="utf-8") as fh:
        fh.write("{corrupt json!!")
    rt2 = json.loads(json.dumps(rt))
    rt2["request_id"] = str(uuid.uuid4())   # same event_id, new request
    r2 = ap.send(rt2)
    replayed = r2.get("replayed")
    # note: _load_ledger silently ignores the corrupt file (except: pass), but
    # the in-memory ledger still protects replay in-process; a NEW process must
    # reset first, and reset rewrites the ledger. Residual risk: LOW.
    rec("A2", "pass" if replayed is True else "gap",
        "corrupt on-disk ledger: _load_ledger silently ignores it (misleading "
        "'fail-closed' comment) but in-process replay still works replayed=%s; "
        "cross-process requires reset which rewrites the ledger -> residual LOW"
        % replayed)
    ap.close()

    # ---------- A3: max_hrl_calls=0 vs observe with real HRL ------------------
    root3 = os.path.join(SCRATCH, "adv3")
    ap = AdapterProc(root3)
    rr = base_req("reset", RESET_PAYLOAD)
    ap.send(rr)
    ident = {k: rr[k] for k in ("session_id", "arm_id", "experiment_id",
                               "learner_id", "run_id", "seed")}
    ro = base_req("observe", {"observations": [OBS]})
    ro.update(ident)
    ro["budgets"]["max_hrl_calls"] = 0
    r3 = ap.send(ro)
    tr3 = trace_of(root3, ro)
    rec("A3", "gap" if r3["protocol_status"] == "completed" else "pass",
        "max_hrl_calls=0 NOT enforced: protocol_status=%s hrl_calls_delta=%s "
        "(only item/char budgets pre-checked; max_wall_seconds/max_steps/"
        "max_hrl_calls/max_candidate_evaluations never checked despite "
        "budget_enforcement_status=ENFORCED)"
        % (r3["protocol_status"], tr3.get("hrl_calls_delta")))
    ap.close()

    # ---------- A5: symlinked snapshot file -> reload -------------------------
    root4 = os.path.join(SCRATCH, "adv4")
    ap = AdapterProc(root4)
    rr = base_req("reset", RESET_PAYLOAD)
    ap.send(rr)
    ident = {k: rr[k] for k in ("session_id", "arm_id", "experiment_id",
                               "learner_id", "run_id", "seed")}
    rt = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                            "items": [teach_item("L", "m", {"concept": 5})]})
    rt.update(ident)
    ap.send(rt)
    rs = base_req("save", {"snapshot_id": "snap-aaaa0000bbbb1111",
                           "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]})
    rs.update(ident)
    r_save = ap.send(rs)
    ap.close()
    snap4 = os.path.join(ns_path(root4, rr), "snapshots", "snap-aaaa0000bbbb1111")
    with open(os.path.join(snap4, "snapshot_manifest.json"), encoding="utf-8") as fh:
        man4 = json.load(fh)
    clean = {k: man4[k] for k in ("snapshot_id", "experiment_id", "learner_id",
                                  "run_id", "session_id", "arm_id", "seed",
                                  "state_hash", "core_hash", "component_hashes",
                                  "frozen_component_manifest_sha256",
                                  "mutable_state_manifest_sha256",
                                  "event_ledger_sha256")}
    try:
        r12_path = os.path.join(snap4, "R12.json")
        backup = os.path.join(SCRATCH, "R12.backup.json")
        shutil.copy(r12_path, backup)
        os.remove(r12_path)
        os.symlink(backup, r12_path)   # symlink with IDENTICAL content
        ap = AdapterProc(root4)
        rl = base_req("reload", {"snapshot_id": "snap-aaaa0000bbbb1111", "manifest": clean,
                                 "cold_process": True})
        rl.update(ident)
        r5 = ap.send(rl)
        ap.close()
        ok = r5["protocol_status"] == "execution_failure" and "unsafe path" in \
            r5["payload"].get("error_detail", "")
        rec("A5", "pass" if ok else "fail",
            "symlinked R12.json (identical content) reload -> %s detail=%s"
            % (r5["protocol_status"], r5["payload"].get("error_detail", "")[:100]))
    except OSError as exc:
        rec("A5", "unavailable", "symlink creation not permitted on this FS: %s" % exc)

    # ---------- A7: missing snapshot file -> fail closed ----------------------
    root5 = os.path.join(SCRATCH, "adv5")
    ap = AdapterProc(root5)
    rr = base_req("reset", RESET_PAYLOAD)
    ap.send(rr)
    ident = {k: rr[k] for k in ("session_id", "arm_id", "experiment_id",
                               "learner_id", "run_id", "seed")}
    rt = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                            "items": [teach_item("L", "k", {"concept": 11})]})
    rt.update(ident)
    ap.send(rt)
    rs = base_req("save", {"snapshot_id": "snap-cccc2222dddd3333",
                           "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]})
    rs.update(ident)
    ap.send(rs)
    ap.close()
    snap5 = os.path.join(ns_path(root5, rr), "snapshots", "snap-cccc2222dddd3333")
    with open(os.path.join(snap5, "snapshot_manifest.json"), encoding="utf-8") as fh:
        man5 = json.load(fh)
    clean = {k: man5[k] for k in ("snapshot_id", "experiment_id", "learner_id",
                                  "run_id", "session_id", "arm_id", "seed",
                                  "state_hash", "core_hash", "component_hashes",
                                  "frozen_component_manifest_sha256",
                                  "mutable_state_manifest_sha256",
                                  "event_ledger_sha256")}
    os.remove(os.path.join(snap5, "C.json"))
    ap = AdapterProc(root5)
    rl = base_req("reload", {"snapshot_id": "snap-cccc2222dddd3333", "manifest": clean,
                             "cold_process": True})
    rl.update(ident)
    r7 = ap.send(rl)
    ap.close()
    ok = r7["protocol_status"] == "execution_failure" and "inventory mismatch" in \
        r7["payload"].get("error_detail", "")
    rec("A7", "pass" if ok else "fail",
        "snapshot with C.json removed -> %s detail=%s"
        % (r7["protocol_status"], r7["payload"].get("error_detail", "")[:100]))

    # ---------- A10: budget counter durability across cold process ------------
    root6 = os.path.join(SCRATCH, "adv6")
    ap = AdapterProc(root6)
    rr = base_req("reset", RESET_PAYLOAD)
    ap.send(rr)
    ident = {k: rr[k] for k in ("session_id", "arm_id", "experiment_id",
                               "learner_id", "run_id", "seed")}
    rt = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                            "items": [teach_item("L", "a", {"concept": 1})]})
    rt.update(ident)
    rt["budgets"]["max_teach_items"] = 2   # consume 1 of 2 in this process
    r_t1 = ap.send(rt)
    assert r_t1["protocol_status"] == "completed", r_t1["protocol_status"]
    rs = base_req("save", {"snapshot_id": "snap-eeee4444ffff5555",
                           "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]})
    rs.update(ident)
    ap.send(rs)
    ap.close()
    with open(os.path.join(ns_path(root6, rr), "snapshots", "snap-eeee4444ffff5555",
                           "snapshot_manifest.json"), encoding="utf-8") as fh:
        man6 = json.load(fh)
    clean = {k: man6[k] for k in ("snapshot_id", "experiment_id", "learner_id",
                                  "run_id", "session_id", "arm_id", "seed",
                                  "state_hash", "core_hash", "component_hashes",
                                  "frozen_component_manifest_sha256",
                                  "mutable_state_manifest_sha256",
                                  "event_ledger_sha256")}
    ap = AdapterProc(root6)   # cold process
    rl = base_req("reload", {"snapshot_id": "snap-eeee4444ffff5555", "manifest": clean,
                             "cold_process": True})
    rl.update(ident)
    r_rl = ap.send(rl)
    assert r_rl["protocol_status"] == "completed", r_rl["protocol_status"]
    rt2 = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                             "items": [teach_item("L", "b", {"concept": 2}),
                                       teach_item("L", "c", {"concept": 3})]})
    rt2.update(ident)
    rt2["budgets"]["max_teach_items"] = 2   # 1 already consumed pre-reload: durable => exhausted
    r_t2 = ap.send(rt2)
    ap.close()
    rec("A10", "gap" if r_t2["protocol_status"] == "completed" else "pass",
        "budgets_consumed is in-memory only: after cold reload the teach counter "
        "restarts at 0, so 2 more items under max_teach_items=2 -> %s (a durable "
        "counter would give resource_exhausted). Contract defines budgets as "
        "per-event/per-request, so this is consistent with the contract text; "
        "cumulative arm budgets are evaluator-side." % r_t2["protocol_status"])

    # ---------- native-invocation sanity on this review's own run ------------
    rec("A11", "pass" if (hrl_delta and hrl_delta > 0
                          and tr_obs.get("discovery_status", "").startswith("frozen_hrl"))
          else "fail",
        "native learner genuinely invoked: hrl_calls_delta=%s discovery_status=%s "
        "selector=%s" % (hrl_delta, tr_obs.get("discovery_status"),
                         (tr_obs.get("discovery_report") or {}).get("selector_kind")))

    counts = {}
    for r in RESULTS:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    doc = {"phase": "PHASE22-ADVERSARIAL-REVIEW", "counts": counts, "tests": RESULTS}
    with open(os.path.join(OUT, "phase22-adversarial-results.json"), "w",
              encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    print("counts:", counts)
    return 0 if counts.get("fail", 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
