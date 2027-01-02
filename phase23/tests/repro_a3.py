#!/usr/bin/env python3
"""PHASE23 step 1 (BEFORE fix): reproduce Phase22 gap A3 against NEXUS-172-M1-R1.

Spawns the REAL R1 adapter subprocess and demonstrates that
max_hrl_calls / max_wall_seconds / max_steps / max_candidate_evaluations
are never enforced even though every response claims
budget_enforcement_status=ENFORCED.

Run:  python tests/repro_a3.py     (from phase23/)
Writes: results/phase23-repro-a3-before.json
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
ADAPTER = os.path.join(P21, "upstream-r2r2r1", "NEXUS-172-M1-R1", "m1_adapter.py")
REPO = os.path.join(P21, "upstream-r2r2r1")
CKPT = os.path.join(P21, "hrl-checkpoints")
OVERLAY = os.path.join(P21, "hrl-overlay")
VENV_PY = r"<eval-workspace>\venv\Scripts\python.exe"
PYLIBS = os.path.join(P21, "pylibs311")
OUT = os.path.join(ROOT, "results")
SCRATCH = os.path.join(ROOT, "evidence", "repro-state")

OBS = {"evidence_id": "ev-" + uuid.uuid4().hex[:12], "type": "context_observation",
       "origin": "evaluator_fixture", "observation_type": "before_after_world_state",
       "tokens": ["give", "ann", "apple", "bob", "1"],
       "before": {"ann": {"apple": 2}, "bob": {"apple": 0}},
       "after": {"ann": {"apple": 1}, "bob": {"apple": 1}}}


def base_req(op, payload, **over):
    req = {
        "protocol": "tril-nexus-educational-contract",
        "version": "0.4-proposed-joint-m1",
        "schema_version": "tril-educational-interface/0.4-proposed-joint-m1",
        "m1_profile": "m1-candidate-r2",
        "op": op, "request_id": str(uuid.uuid4()),
        "event_id": "evt-" + uuid.uuid4().hex[:16],
        "session_id": "sess-" + uuid.uuid4().hex[:16],
        "arm_id": "arm-A", "experiment_id": "exp-172-m1-phase23-repro",
        "learner_id": "learner-repro", "run_id": "run-p23-repro", "seed": 20270301,
        "budgets": {"max_teach_items": 100, "max_observe_items": 100,
                    "max_feedback_items": 100, "max_query_chars": 20000,
                    "max_wall_seconds": 120, "max_steps": 1000,
                    "max_hrl_calls": 1000, "max_candidate_evaluations": 1000,
                    "max_evidence_items": 1000},
        "architecture_baseline": {"identifier": "nexus-172-m1-r1-adapter",
                                  "baseline_ref": "base-" + uuid.uuid4().hex[:16],
                                  "core_hash": "b" * 64,
                                  "core_hashes": {"L": "c" * 64, "R12": "d" * 64}},
        "payload": payload,
    }
    req.update(over)
    return req


RESET_PAYLOAD = {"baseline_ref": "base-0123456789abcdef", "expected_core_hash": "b" * 64,
                 "isolation": {"scope": "arm_session", "fresh_memory": True},
                 "declared_initial_baselines": {c: "fresh-empty" for c in
                                                ["L", "W", "P", "C", "S", "TIER4", "R12"]}}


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


def ledger_trace(state_root, req):
    p = os.path.join(state_root, req["experiment_id"], req["learner_id"],
                     req["run_id"], req["session_id"], req["arm_id"],
                     str(req["seed"]), "admin", "event_ledger.json")
    with open(p, encoding="utf-8") as fh:
        led = json.load(fh)
    return (led["events"].get(req["event_id"]) or {}).get("native_trace") or {}


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    findings = []

    root = os.path.join(SCRATCH, "repro")
    ap = AdapterProc(root)
    rr = base_req("reset", RESET_PAYLOAD)
    r = ap.send(rr)
    assert r["protocol_status"] == "completed", r
    ident = {k: rr[k] for k in ("session_id", "arm_id", "experiment_id",
                               "learner_id", "run_id", "seed")}

    # A3 core: max_hrl_calls=0, observe with before/after triggers real HRL discovery
    ro = base_req("observe", {"observations": [OBS]})
    ro.update(ident)
    ro["budgets"]["max_hrl_calls"] = 0
    r_obs = ap.send(ro)
    tr = ledger_trace(root, ro)
    hrl_delta = tr.get("hrl_calls_delta")
    acc = r_obs["resource_consumption"]["accounting"]
    findings.append({
        "id": "A3-hrl", "protocol_status": r_obs["protocol_status"],
        "claimed_enforcement": acc.get("budget_enforcement_status"),
        "hrl_calls_delta_actual": hrl_delta,
        "max_hrl_calls": 0,
        "verdict": "GAP-REPRODUCED" if (r_obs["protocol_status"] == "completed"
                                          and hrl_delta and hrl_delta > 0) else "not-reproduced"})

    # max_steps=0 with a teach of 2 items
    rt = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                            "items": [
                                {"evidence_id": "ev-aaaa0001", "type": "paired_annotation",
                                 "origin": "evaluator_fixture", "observable": "t1",
                                 "stage": "L", "curriculum_track": "supervised_form_meaning",
                                 "observed_form": "x", "target": {"concept": 1},
                                 "annotation": {"supervision": "supplied_semantic_annotation", "logical_form": "l"}},
                                {"evidence_id": "ev-aaaa0002", "type": "paired_annotation",
                                 "origin": "evaluator_fixture", "observable": "t2",
                                 "stage": "L", "curriculum_track": "supervised_form_meaning",
                                 "observed_form": "y", "target": {"concept": 2},
                                 "annotation": {"supervision": "supplied_semantic_annotation", "logical_form": "l"}}]})
    rt.update(ident)
    rt["budgets"]["max_steps"] = 0
    r_t = ap.send(rt)
    findings.append({
        "id": "A3-steps", "protocol_status": r_t["protocol_status"],
        "claimed_enforcement": r_t["resource_consumption"]["accounting"].get("budget_enforcement_status"),
        "steps_reported": r_t["resource_consumption"]["steps"], "max_steps": 0,
        "verdict": "GAP-REPRODUCED" if r_t["protocol_status"] == "completed" else "not-reproduced"})

    # max_wall_seconds tiny but positive: a completed response with wall > limit
    ro2 = base_req("observe", {"observations": [dict(OBS, evidence_id="ev-bbbb0001")]})
    ro2.update(ident)
    ro2["budgets"]["max_wall_seconds"] = 0.000001  # 1 microsecond: impossible to satisfy
    r_w = ap.send(ro2)
    wall = r_w["resource_consumption"]["wall_seconds"]
    findings.append({
        "id": "A3-wall", "protocol_status": r_w["protocol_status"],
        "wall_seconds_actual": wall, "max_wall_seconds": 0.000001,
        "claimed_enforcement": r_w["resource_consumption"]["accounting"].get("budget_enforcement_status"),
        "verdict": "GAP-REPRODUCED" if (r_w["protocol_status"] == "completed"
                                          and wall > 0.000001) else "not-reproduced"})

    # max_candidate_evaluations=0 with discovery (generator_proposals >= 1)
    ro3 = base_req("observe", {"observations": [dict(OBS, evidence_id="ev-cccc0001")]})
    ro3.update(ident)
    ro3["budgets"]["max_candidate_evaluations"] = 0
    r_c = ap.send(ro3)
    tr3 = ledger_trace(root, ro3)
    props = (tr3.get("discovery_report") or {}).get("generator_proposals")
    findings.append({
        "id": "A3-candidates", "protocol_status": r_c["protocol_status"],
        "candidate_evaluations_reported": r_c["resource_consumption"]["candidate_evaluations"],
        "generator_proposals_actual": props, "max_candidate_evaluations": 0,
        "verdict": "GAP-REPRODUCED" if (r_c["protocol_status"] == "completed"
                                          and (props or 0) > 0) else "not-reproduced"})

    # max_wall_ms alias mismatch is silently accepted (should be invalid request)
    ro4 = base_req("observe", {"observations": [dict(OBS, evidence_id="ev-dddd0001")]})
    ro4.update(ident)
    ro4["budgets"]["max_wall_ms"] = 999999999  # != max_wall_seconds*1000
    r_m = ap.send(ro4)
    findings.append({
        "id": "A3-wallms-alias", "protocol_status": r_m["protocol_status"],
        "max_wall_ms_sent": 999999999, "max_wall_seconds": 120,
        "verdict": "GAP-REPRODUCED (alias mismatch accepted)" if r_m["protocol_status"] == "completed"
                   else "rejected as expected"})

    ap.close()
    doc = {"phase": "PHASE23-A3-REPRODUCTION-BEFORE-FIX", "adapter": "NEXUS-172-M1-R1 @ 35df5e8a",
           "findings": findings,
           "reproduced": sum(1 for f in findings if f["verdict"].startswith("GAP"))}
    with open(os.path.join(OUT, "phase23-repro-a3-before.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    for f in findings:
        print(f["id"], "->", f["verdict"], f.get("protocol_status"))
    print("reproduced gaps:", doc["reproduced"], "of", len(findings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
