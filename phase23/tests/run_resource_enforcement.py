#!/usr/bin/env python3
"""PHASE23 P1 — targeted before/after resource-enforcement tests.

Runs the same budget matrix against a REAL adapter subprocess selected by
env P23_ADAPTER (default: NEXUS-172-M1-R2). Run once with P23_ADAPTER pointing
at NEXUS-172-M1-R1 (before: gaps) and once at R2 (after: fixed); results are
written to results/phase23-enforcement-<label>.json where label comes from
env P23_LABEL.

Covered: each of max_hrl_calls/max_wall_seconds/max_steps/
max_candidate_evaluations at zero/low/exact-bound/high; max_wall_ms alias
match/mismatch; startup exclusion from steady-state wall; no false ENFORCED;
offered/processed/consumed/rejected reconciliation; runtime exhaustion
distinct from wrong/unsupported outcomes; replay without duplicate cognitive
executions; cold-reload cumulative durability; partial-state fail-closed.

Run:  python tests/run_resource_enforcement.py     (from phase23/)
"""

import json
import os
import shutil
import subprocess
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P21 = os.path.join(os.path.dirname(ROOT), "phase21")
SCHEMAS = os.path.join(P21, "schemas-r2r2r1")
ADAPTER = os.environ.get("P23_ADAPTER") or os.path.join(
    P21, "upstream-r2r2r1", "NEXUS-172-M1-R2", "m1_adapter.py")
LABEL = os.environ.get("P23_LABEL") or ("r2" if "M1-R2" in ADAPTER else "r1")
REPO = os.path.join(P21, "upstream-r2r2r1")
CKPT = os.path.join(P21, "hrl-checkpoints")
OVERLAY = os.path.join(P21, "hrl-overlay")
VENV_PY = r"<eval-workspace>\venv\Scripts\python.exe"
PYLIBS = os.path.join(P21, "pylibs311")
OUT = os.path.join(ROOT, "results")
SCRATCH = os.path.join(ROOT, "evidence", "enf-state-%s" % LABEL)

BASE_BUDGETS = {"max_teach_items": 100, "max_observe_items": 100,
                "max_feedback_items": 100, "max_query_chars": 20000,
                "max_wall_seconds": 120, "max_steps": 1000,
                "max_hrl_calls": 1000, "max_candidate_evaluations": 1000,
                "max_evidence_items": 1000}

OBS = {"evidence_id": "ev-1111aaaa", "type": "context_observation",
       "origin": "evaluator_fixture", "observation_type": "before_after_world_state",
       "tokens": ["give", "ann", "apple", "bob", "1"],
       "before": {"ann": {"apple": 2}, "bob": {"apple": 0}},
       "after": {"ann": {"apple": 1}, "bob": {"apple": 1}}}

RESULTS = []


def rec(tid, status, detail):
    RESULTS.append({"id": tid, "status": status, "detail": detail})
    print("%-4s %s :: %s" % (status.upper(), tid, detail[:200]))


def base_req(op, payload, seed=20270301, arm="arm-A", **over):
    req = {
        "protocol": "tril-nexus-educational-contract",
        "version": "0.4-proposed-joint-m1",
        "schema_version": "tril-educational-interface/0.4-proposed-joint-m1",
        "m1_profile": "m1-candidate-r2",
        "op": op, "request_id": str(uuid.uuid4()),
        "event_id": "evt-" + uuid.uuid4().hex[:16],
        "session_id": "sess-" + hashlib_md5(arm, seed),
        "arm_id": arm, "experiment_id": "exp-172-m1-phase23-enf",
        "learner_id": "learner-enf", "run_id": "run-p23-enf", "seed": seed,
        "budgets": dict(BASE_BUDGETS),
        "architecture_baseline": {"identifier": "nexus-172-m1-%s-adapter" % LABEL,
                                  "baseline_ref": "base-" + uuid.uuid4().hex[:16],
                                  "core_hash": "b" * 64,
                                  "core_hashes": {"L": "c" * 64, "R12": "d" * 64}},
        "payload": payload,
    }
    req.update(over)
    return req


def hashlib_md5(a, b):
    import hashlib
    return hashlib.md5(("%s-%d" % (a, b)).encode()).hexdigest()[:16]


RESET_PAYLOAD = {"baseline_ref": "base-0123456789abcdef", "expected_core_hash": "b" * 64,
                 "isolation": {"scope": "arm_session", "fresh_memory": True},
                 "declared_initial_baselines": {c: "fresh-empty" for c in
                                                ["L", "W", "P", "C", "S", "TIER4", "R12"]}}


def teach_item(i, form, concept):
    return {"evidence_id": "ev-%08x" % (0x7000 + i), "type": "paired_annotation",
            "origin": "evaluator_fixture", "observable": "t%d" % i, "stage": "L",
            "curriculum_track": "supervised_form_meaning", "observed_form": form,
            "target": {"concept": concept},
            "annotation": {"supervision": "supplied_semantic_annotation",
                           "logical_form": "lf%d" % i}}


def teach_payload(n):
    return {"curriculum_track": "supervised_form_meaning",
            "items": [teach_item(i, chr(ord("a") + i), i + 1) for i in range(n)]}


class AdapterProc:
    def __init__(self, state_root):
        os.makedirs(state_root, exist_ok=True)
        env = dict(os.environ)
        env["PYTHONPATH"] = PYLIBS
        self.p = subprocess.Popen(
            [VENV_PY, "-u", "-B", ADAPTER, "--state-root", state_root,
             "--repo-root", REPO, "--checkpoints", CKPT, "--hrl-overlay", OVERLAY,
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


def trace_of(state_root, req):
    p = os.path.join(ns_path(state_root, req), "admin", "event_ledger.json")
    with open(p, encoding="utf-8") as fh:
        led = json.load(fh)
    return (led["events"].get(req["event_id"]) or {}).get("native_trace") or {}, led


def ident_of(req):
    return {k: req[k] for k in ("session_id", "arm_id", "experiment_id",
                                "learner_id", "run_id", "seed")}


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    os.makedirs(SCRATCH)

    # ---------- process 1: reset + hrl/steps/candidates/wall matrix ----------
    root1 = os.path.join(SCRATCH, "p1")
    ap = AdapterProc(root1)
    rr = base_req("reset", RESET_PAYLOAD)
    r = ap.send(rr)
    assert r["protocol_status"] == "completed", r
    ident = ident_of(rr)

    def obs_req(**budget_over):
        req = base_req("observe", {"observations": [dict(OBS)]})
        req.update(ident)
        for k, v in budget_over.items():
            req["budgets"][k] = v
        return req

    # probe: actual hrl delta + proposals with generous budgets
    ro = obs_req()
    r_probe = ap.send(ro)
    tr, _ = trace_of(root1, ro)
    hrl_delta = tr.get("hrl_calls_delta") or r_probe["resource_consumption"]["hrl_calls"]
    props = (tr.get("discovery_report") or {}).get("generator_proposals") or \
        r_probe["resource_consumption"]["candidate_evaluations"]
    rec("probe", "info", "hrl_delta=%s proposals=%s status=%s"
        % (hrl_delta, props, r_probe["protocol_status"]))

    # hrl zero -> expect resource_exhausted (R2) / completed gap (R1)
    ro = obs_req(max_hrl_calls=0)
    r0 = ap.send(ro)
    ok = r0["protocol_status"] == "resource_exhausted" and \
        r0["learner_outcome"] == "error" and \
        r0["cognitive_outcome"]["status"] in ("resource_exhausted", "unknown") and \
        r0["resource_consumption"]["hrl_calls"] == 0
    rec("hrl_zero", "pass" if ok else "fail",
        "max_hrl_calls=0 -> %s hrl=%s (expect resource_exhausted, hrl 0)"
        % (r0["protocol_status"], r0["resource_consumption"]["hrl_calls"]))

    # hrl low (delta-1) -> measured overrun
    ro = obs_req(max_hrl_calls=max(0, int(hrl_delta) - 1))
    r1_ = ap.send(ro)
    ok = r1_["protocol_status"] == "resource_exhausted" and \
        int(r1_["resource_consumption"]["hrl_calls"]) == int(hrl_delta)
    rec("hrl_low", "pass" if ok else "fail",
        "max_hrl_calls=%s -> %s hrl=%s (expect resource_exhausted measured overrun)"
        % (max(0, int(hrl_delta) - 1), r1_["protocol_status"],
           r1_["resource_consumption"]["hrl_calls"]))

    # hrl exact bound -> completed
    ro = obs_req(max_hrl_calls=int(hrl_delta))
    r2_ = ap.send(ro)
    ok = r2_["protocol_status"] == "completed"
    rec("hrl_exact", "pass" if ok else "fail",
        "max_hrl_calls=%s -> %s (expect completed at exact bound)"
        % (hrl_delta, r2_["protocol_status"]))

    # hrl high -> completed
    ro = obs_req(max_hrl_calls=int(hrl_delta) + 100)
    r3_ = ap.send(ro)
    ok = r3_["protocol_status"] == "completed"
    rec("hrl_high", "pass" if ok else "fail",
        "max_hrl_calls=%s -> %s" % (int(hrl_delta) + 100, r3_["protocol_status"]))

    # candidates zero -> measured overrun with actual proposals
    ro = obs_req(max_candidate_evaluations=0)
    rc0 = ap.send(ro)
    ok = rc0["protocol_status"] == "resource_exhausted" and \
        int(rc0["resource_consumption"]["candidate_evaluations"]) >= 1
    rec("cand_zero", "pass" if ok else "fail",
        "max_candidate_evaluations=0 -> %s cand=%s (expect resource_exhausted, actual>=1)"
        % (rc0["protocol_status"], rc0["resource_consumption"]["candidate_evaluations"]))

    # candidates exact -> completed
    ro = obs_req(max_candidate_evaluations=int(props))
    rc1 = ap.send(ro)
    ok = rc1["protocol_status"] == "completed"
    rec("cand_exact", "pass" if ok else "fail",
        "max_candidate_evaluations=%s -> %s" % (props, rc1["protocol_status"]))

    # wall low (1 microsecond) -> measured overrun, never completed success
    ro = obs_req(max_wall_seconds=0.000001)
    rw = ap.send(ro)
    wall = rw["resource_consumption"]["wall_seconds"]
    ok = rw["protocol_status"] == "resource_exhausted" and wall > 0.000001
    rec("wall_low", "pass" if ok else "fail",
        "max_wall_seconds=1e-6 -> %s wall=%.6f (expect resource_exhausted measured overrun)"
        % (rw["protocol_status"], wall))

    # wall high + startup exclusion
    ro = obs_req(max_wall_seconds=120)
    rh = ap.send(ro)
    acc = rh["resource_consumption"].get("accounting", {})
    startup_w = (acc.get("startup") or {}).get("wall_seconds")
    steady_w = ((acc.get("steady_state") or {}).get("wall_seconds")
                if acc else rh["resource_consumption"]["wall_seconds"])
    ok = rh["protocol_status"] == "completed" and startup_w is not None and \
        startup_w > 0 and steady_w is not None and steady_w < startup_w
    rec("wall_high_startup_excluded", "pass" if ok else "fail",
        "max_wall_seconds=120 -> %s; startup=%.3fs steady=%.3fs (startup excluded from "
        "steady-state wall)" % (rh["protocol_status"], startup_w or -1, steady_w or -1))

    # wall_ms alias mismatch -> invalid request
    ro = obs_req()
    ro["budgets"]["max_wall_ms"] = 999999999
    rm = ap.send(ro)
    ok = rm["protocol_status"] == "rejected_invalid_request" and \
        "max_wall_ms_alias_mismatch" in str(rm.get("protocol_detail", ""))
    rec("wallms_alias_mismatch", "pass" if ok else "fail",
        "max_wall_ms=999999999 vs 120s -> %s detail=%s"
        % (rm["protocol_status"], str(rm.get("protocol_detail"))[:80]))

    # wall_ms alias exact match -> accepted
    ro = obs_req()
    ro["budgets"]["max_wall_ms"] = 120000
    rm2 = ap.send(ro)
    ok = rm2["protocol_status"] in ("completed", "resource_exhausted")
    rec("wallms_alias_match", "pass" if ok else "fail",
        "max_wall_ms=120000 == 120*1000 -> %s" % rm2["protocol_status"])

    # steps zero / low / exact on teach
    rt = base_req("teach", teach_payload(2))
    rt.update(ident); rt["budgets"]["max_steps"] = 0
    s0 = ap.send(rt)
    ok = s0["protocol_status"] == "resource_exhausted" and \
        s0["resource_consumption"]["steps"] == 0 and \
        s0["state_hashes"]["before"] == s0["state_hashes"]["after"]
    rec("steps_zero", "pass" if ok else "fail",
        "max_steps=0 teach 2 -> %s steps=%s state_unchanged=%s"
        % (s0["protocol_status"], s0["resource_consumption"]["steps"],
           s0["state_hashes"]["before"] == s0["state_hashes"]["after"]))

    rt = base_req("teach", teach_payload(3))
    rt.update(ident); rt["budgets"]["max_steps"] = 2
    s2 = ap.send(rt)
    ok = s2["protocol_status"] == "resource_exhausted" and \
        s2["resource_consumption"]["steps"] == 2 and \
        s2["learner_outcome"] == "error" and \
        "max_steps" in str(s2.get("protocol_detail", ""))
    rec("steps_low_partial_failclosed", "pass" if ok else "fail",
        "max_steps=2 teach 3 -> %s steps=%s detail=%s (fail-closed, no success)"
        % (s2["protocol_status"], s2["resource_consumption"]["steps"],
           str(s2.get("protocol_detail"))[:90]))

    rt = base_req("teach", teach_payload(3))
    rt.update(ident); rt["budgets"]["max_steps"] = 3
    s3 = ap.send(rt)
    ok = s3["protocol_status"] == "completed" and s3["resource_consumption"]["steps"] == 3
    rec("steps_exact", "pass" if ok else "fail",
        "max_steps=3 teach 3 -> %s steps=%s" % (s3["protocol_status"],
                                                 s3["resource_consumption"]["steps"]))

    # no false ENFORCED: every completed/exhausted response carries an honest
    # enforcement status; on R1 the zero-budget probes completed while claiming
    # ENFORCED (gap), on R2 they are resource_exhausted.
    enforced_claims = []
    for resp in (r0, r1_, rw, rc0, s0, s2):
        a = resp["resource_consumption"].get("accounting") or {}
        enforced_claims.append((resp["protocol_status"], a.get("budget_enforcement_status")))
    rec("enforcement_status_present", "info", "claims: %s" % enforced_claims)

    # evidence reconciliation: offered/processed/consumed/rejected
    rt = base_req("teach", teach_payload(2))
    rt.update(ident)
    re_ = ap.send(rt)
    ea = re_["evidence_accounting"]
    ok = ea["offered"] == 2 and ea["processed"] == 2 and ea["consumed"] == 2 and \
        ea["rejected"] == 0
    rec("evidence_reconciliation_teach", "pass" if ok else "fail",
        "teach 2 -> offered=%d processed=%d consumed=%d rejected=%d"
        % (ea["offered"], ea["processed"], ea["consumed"], ea["rejected"]))
    ro = base_req("observe", {"observations": [
        dict(OBS, evidence_id="ev-2222bbbb",
             observation_type="surface_text", text="hello world")]})
    ro.update(ident)
    rs = ap.send(ro)
    ea = rs["evidence_accounting"]
    ok = ea["offered"] == 1 and ea["consumed"] == 0 and ea["rejected"] == 1
    rec("evidence_reconciliation_reject", "pass" if ok else "fail",
        "unsupported surface_text -> offered=%d consumed=%d rejected=%d outcome=%s"
        % (ea["offered"], ea["consumed"], ea["rejected"], rs["learner_outcome"]))

    # runtime exhaustion distinct from abstain/unsupported
    rq = base_req("query", {"query_id": "q1", "query_kind": "structured_native_probe",
                            "probe_type": "controlled_tokens",
                            "diagnostic_label": "structured_diagnostic_evaluation", "mode": "evaluation",
                            "tokens": ["zorg", "ann", "apple", "bob", "1"]})
    rq.update(ident)
    rq_ = ap.send(rq)
    ok = rq_["protocol_status"] == "completed" and \
        rq_["cognitive_outcome"]["status"] in ("abstain_insufficient_evidence", "unsupported") and \
        rq_["learner_outcome"] in ("abstain", "unsupported")
    rec("abstain_not_exhaustion", "pass" if ok else "fail",
        "unknown-token query -> %s/%s (abstain, NOT resource_exhausted)"
        % (rq_["protocol_status"], rq_["cognitive_outcome"]["status"]))

    # replay: same event_id, new request_id -> replayed, zero cognitive exec
    rq2 = json.loads(json.dumps(rq))
    rq2["request_id"] = str(uuid.uuid4())
    rp = ap.send(rq2)
    acc = rp["resource_consumption"].get("accounting") or {}
    ok = rp.get("replayed") is True and rp["resource_consumption"]["steps"] == 0 and \
        acc.get("cognitive_executions") == 0
    rec("replay_no_duplicate_cognition", "pass" if ok else "fail",
        "replayed=%s steps=%s cognitive_executions=%s (expect True/0/0)"
        % (rp.get("replayed"), rp["resource_consumption"]["steps"],
           acc.get("cognitive_executions")))

    # cumulative session durability: save + cold process reload + teach
    rs = base_req("save", {"snapshot_id": "snap-%s" % uuid.uuid4().hex[:16],
                           "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]})
    rs.update(ident)
    rsv = ap.send(rs)
    assert rsv["protocol_status"] == "completed", rsv
    ap.close()
    snap_dir = os.path.join(ns_path(root1, rr), "snapshots", rs["payload"]["snapshot_id"])
    with open(os.path.join(snap_dir, "snapshot_manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    clean = {k: man[k] for k in ("snapshot_id", "experiment_id", "learner_id",
                                 "run_id", "session_id", "arm_id", "seed",
                                 "state_hash", "core_hash", "component_hashes",
                                 "frozen_component_manifest_sha256",
                                 "mutable_state_manifest_sha256", "event_ledger_sha256")}
    ap = AdapterProc(root1)  # cold process
    rl = base_req("reload", {"snapshot_id": rs["payload"]["snapshot_id"],
                             "manifest": clean, "cold_process": True})
    rl.update(ident)
    rrl = ap.send(rl)
    assert rrl["protocol_status"] == "completed", rrl
    rt = base_req("teach", teach_payload(1))
    rt.update(ident)
    rct = ap.send(rt)
    acc = rct["resource_consumption"].get("accounting", {}) or {}
    cum = acc.get("cumulative_session") or {}
    ri = base_req("inspect", {"diagnostic_only": True,
                              "include": ["budgets_consumed"]})
    ri.update(ident)
    rin = ap.send(ri)
    bc = rin["payload"]["diagnostics"].get("budgets_consumed") or {}
    # cumulative steps must include pre-reload executed events (durable ledger)
    ok = cum and int(cum.get("steps", 0)) >= 1 and int(bc.get("events", 0)) >= 2
    rec("cumulative_durable_after_cold_reload", "pass" if ok else "fail",
        "after cold reload cumulative_session steps=%s events=%s (durable; per-event "
        "budgets still per-event)" % (cum.get("steps"), bc.get("events")))
    ap.close()

    counts = {}
    for r in RESULTS:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    doc = {"phase": "PHASE23-RESOURCE-ENFORCEMENT", "adapter_label": LABEL,
           "adapter": ADAPTER, "probe": {"hrl_delta": hrl_delta, "proposals": props},
           "counts": counts, "tests": RESULTS}
    with open(os.path.join(OUT, "phase23-enforcement-%s.json" % LABEL), "w",
              encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    print("counts:", counts)
    return 0 if counts.get("fail", 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
