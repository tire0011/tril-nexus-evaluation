#!/usr/bin/env python3
"""PHASE22 functional native education experiment (Tier-4 lifecycle + R12 discovery).

Freezes protocol/fixtures/gold BEFORE runtime, then runs pre-registered arms
A (cold) / B (staged) / C (shuffled) x 5 seeds through the REAL M1 adapter
subprocess, an evaluator-side classical control (arm-D, selector=None, outside
the learner), and cold-process reload persistence for arms B/C.

Run (system python):  python tests/run_native_learning.py   (from phase22/)
"""

import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import time
import uuid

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
PROTO = os.path.join(ROOT, "protocol")
OUT = os.path.join(ROOT, "results")
SCRATCH = os.path.join(ROOT, "evidence", "learn-state")

SEEDS = [20270102, 20270103, 20270104, 20270105, 20270106]
BUDGETS = {"max_teach_items": 16, "max_observe_items": 16, "max_feedback_items": 8,
           "max_query_chars": 4000, "max_wall_seconds": 60, "max_steps": 100,
           "max_hrl_calls": 1000, "max_candidate_evaluations": 10000,
           "max_evidence_items": 64}

# ---------------- fixtures (public, declared representations only) ------------
def _ev(i):
    return "ev-%08x" % (0x8000 + i)

TRAIN_OBS = [
    (_ev(1), ["give", "ann", "apple", "bob", "1"], {"ann": {"apple": 2}, "bob": {"apple": 0}}, {"ann": {"apple": 1}, "bob": {"apple": 1}}),
    (_ev(2), ["give", "bob", "pear", "cy", "2"], {"bob": {"pear": 3}, "cy": {"pear": 0}}, {"bob": {"pear": 1}, "cy": {"pear": 2}}),
    (_ev(3), ["give", "cy", "plum", "dee", "1"], {"cy": {"plum": 1}, "dee": {"plum": 0}}, {"cy": {"plum": 0}, "dee": {"plum": 1}}),
    (_ev(4), ["give", "dee", "fig", "ev", "3"], {"dee": {"fig": 5}, "ev": {"fig": 0}}, {"dee": {"fig": 2}, "ev": {"fig": 3}}),
    (_ev(5), ["give", "ev", "nut", "fin", "2"], {"ev": {"nut": 4}, "fin": {"nut": 0}}, {"ev": {"nut": 2}, "fin": {"nut": 2}}),
    (_ev(6), ["give", "fin", "berry", "ann", "4"], {"fin": {"berry": 6}, "ann": {"berry": 0}}, {"fin": {"berry": 2}, "ann": {"berry": 4}}),
]

TEACH_ITEMS = [
    ("L", "d", {"concept": 3}), ("L", "o", {"concept": 14}), ("L", "g", {"concept": 6}),
    ("W", "dog", {"concept": 7}), ("W", "runs", {"concept": 9}),
    ("P", ["dog", "runs"], {"concept": [7, 9]}),
    ("S", "dog", {"concept": 7, "atom": "dog", "type": "entity"}),
    ("TIER4", "dog", {"concept": 7, "atom": "dog", "type": "entity"}),
]

QUERIES = [
    ("Q1", "controlled_tokens", {"tokens": ["give", "mia", "pear", "tom", "3"]}),
    ("Q2", "controlled_tokens", {"tokens": ["give", "ann", "plum", "zoe", "5"]}),
    ("Q3", "equivalence", {"tokens_a": ["give", "mia", "pear", "tom", "3"],
                          "tokens_b": ["give", "tom", "pear", "mia", "3"]}),
    ("Q4", "equivalence", {"tokens_a": ["give", "mia", "pear", "tom", "3"],
                          "tokens_b": ["give", "mia", "pear", "tom", "3"]}),
    ("Q5", "controlled_tokens", {"tokens": ["zorg", "mia", "pear", "tom", "3"]}),
    ("Q6", "controlled_tokens", {"tokens": ["give", "mia", "pear"]}),
]


def positional_event(tokens):
    """Evaluator-only gold rule for length-5 'give' surface tokens."""
    if len(tokens) == 5 and tokens[0] == "give":
        return {"status": "ok",
                "event": {"lose": tokens[1], "object": tokens[2],
                          "gain": tokens[3], "quantity": tokens[4]}}
    return {"status": "no_commitment"}


def gold_for(qid, probe, extra):
    if probe == "controlled_tokens":
        return positional_event(extra["tokens"])
    a = positional_event(extra["tokens_a"])
    b = positional_event(extra["tokens_b"])
    if a["status"] != "ok" or b["status"] != "ok":
        return {"status": "no_commitment"}
    return {"status": "ok", "equivalent": a["event"] == b["event"]}


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------- adapter subprocess ------------------------------------------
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


def base_req(op, payload, seed, arm, **over):
    req = {
        "protocol": "tril-nexus-educational-contract",
        "version": "0.4-proposed-joint-m1",
        "schema_version": "tril-educational-interface/0.4-proposed-joint-m1",
        "m1_profile": "m1-candidate-r2", "op": op,
        "request_id": str(uuid.uuid4()),
        "event_id": "evt-" + uuid.uuid4().hex[:16],
        "session_id": "sess-" + hashlib.md5(("%s-%d" % (arm, seed)).encode()).hexdigest()[:16],
        "arm_id": arm, "experiment_id": "exp-172-m1-phase22-learn",
        "learner_id": "learner-p22", "run_id": "run-p22", "seed": seed,
        "budgets": dict(BUDGETS),
        "architecture_baseline": {"identifier": "nexus-172-m1-r1-adapter",
                                  "baseline_ref": "base-" + "p22".encode().hex()[:16].ljust(16, "0"),
                                  "core_hash": "b" * 64,
                                  "core_hashes": {"L": "c" * 64, "R12": "d" * 64}},
        "payload": payload,
    }
    req.update(over)
    return req


RESET_PAYLOAD = {
    "baseline_ref": "base-0123456789abcdef", "expected_core_hash": "b" * 64,
    "isolation": {"scope": "arm_session", "fresh_memory": True},
    "declared_initial_baselines": {c: "fresh-empty" for c in
                                   ["L", "W", "P", "C", "S", "TIER4", "R12"]},
}


def teach_payload(order):
    items = []
    for i, (stage, form, target) in enumerate(order):
        items.append({"evidence_id": "ev-%08x" % (0x7000 + i), "type": "paired_annotation",
                      "origin": "public_dataset", "observable": "t%d" % i,
                      "stage": stage, "curriculum_track": "supervised_form_meaning",
                      "observed_form": form, "target": target,
                      "annotation": {"supervision": "supplied_semantic_annotation",
                                     "logical_form": "lf%d" % i}})
    return {"curriculum_track": "supervised_form_meaning", "items": items}


def observe_payload(obs_list):
    return {"observations": [
        {"evidence_id": eid, "type": "context_observation",
         "origin": "public_dataset", "observation_type": "before_after_world_state",
         "tokens": tokens, "before": before, "after": after}
        for eid, tokens, before, after in obs_list]}


def query_payload(qid, probe, extra):
    p = {"query_id": "q-p22-" + qid.lower(), "query_kind": "structured_native_probe",
         "probe_type": probe, "diagnostic_label": "structured_diagnostic_evaluation",
         "mode": "evaluation"}
    p.update(extra)
    return p


def ns_path(state_root, req):
    return os.path.join(state_root, req["experiment_id"], req["learner_id"],
                        req["run_id"], req["session_id"], req["arm_id"],
                        str(req["seed"]))


def ledger_trace(state_root, req):
    p = os.path.join(ns_path(state_root, req), "admin", "event_ledger.json")
    if not os.path.isfile(p):
        return {}
    with open(p, encoding="utf-8") as fh:
        led = json.load(fh)
    ev = led["events"].get(req["event_id"])
    return (ev or {}).get("native_trace") or {}


# ---------------- scoring ------------------------------------------------------
def score(qid, probe, extra, resp):
    gold = gold_for(qid, probe, extra)
    ps = resp["protocol_status"]
    if ps != "completed":
        return {"outcome": ps, "gold": gold}
    lo = resp["learner_outcome"]
    co = resp["cognitive_outcome"]
    if gold.get("status") == "ok":
        if lo == "accepted" and co.get("status") == "answer":
            ans = co.get("answer") or {}
            if probe == "equivalence":
                ok = ans.get("equivalent") == gold["equivalent"]
                ev = ans
            else:
                # adapter sets cognitive_outcome.answer = predict_sentence's event dict
                ok = ans == gold["event"]
                ev = ans
            return {"outcome": "correct" if ok else "wrong",
                    "gold": gold, "answer": ev}
        if lo in ("abstain", "unsupported"):
            return {"outcome": "abstain_unexpected", "gold": gold}
        return {"outcome": "protocol_error", "gold": gold}
    else:
        if lo in ("abstain", "unsupported"):
            return {"outcome": "abstain_expected_met", "gold": gold}
        if lo == "accepted":
            return {"outcome": "false_accept", "gold": gold,
                    "answer": co.get("answer")}
        return {"outcome": "protocol_error", "gold": gold}


# ---------------- arm runners --------------------------------------------------
def run_arm(seed, arm, state_root):
    t0 = time.time()
    ap = AdapterProc(state_root)
    rec = {"seed": seed, "arm": arm, "events": [], "queries": {}, "seconds": 0.0}
    try:
        r = ap.send(base_req("reset", RESET_PAYLOAD, seed, arm))
        assert r["protocol_status"] == "completed", (r["protocol_status"], str(r.get("payload"))[:300])
        rec["state0"] = r["state_hashes"]["after"]
        rec["hrl_status"] = None
        lp = os.path.join(ns_path(state_root, base_req("reset", RESET_PAYLOAD, seed, arm)),
                          "admin", "event_ledger.json")
        if arm in ("arm-B", "arm-C"):
            rng = random.Random(seed if arm == "arm-C" else 0)
            teach_order = list(TEACH_ITEMS)
            obs = list(TRAIN_OBS)
            if arm == "arm-B":
                obs = sorted(obs, key=lambda o: (int(o[1][4]), o[1][1]))  # staged
            else:
                rng.shuffle(teach_order)
                rng.shuffle(obs)
            rt = base_req("teach", teach_payload(teach_order), seed, arm)
            r = ap.send(rt)
            assert r["protocol_status"] == "completed", (r["protocol_status"], str(r.get("payload"))[:300])
            rec["events"].append({"op": "teach", "status": r["protocol_status"],
                                  "consumed": r["evidence_accounting"]["consumed"],
                                  "state": r["state_hashes"]["after"][:16]})
            ro = base_req("observe", observe_payload(obs), seed, arm)
            r = ap.send(ro)
            assert r["protocol_status"] == "completed", r["protocol_status"]
            tr = ledger_trace(state_root, ro)
            rec["events"].append({
                "op": "observe", "status": r["protocol_status"],
                "consumed": r["evidence_accounting"]["consumed"],
                "hrl_calls": r["resource_consumption"]["hrl_calls"],
                "discovery_status": tr.get("discovery_status"),
                "selected_schemas": (tr.get("discovery_report") or {}).get("selected_schemas"),
                "generator_proposals": (tr.get("discovery_report") or {}).get("generator_proposals"),
                "state": r["state_hashes"]["after"][:16]})
            rec["state_after_edu"] = r["state_hashes"]["after"]
        # queries (warm)
        for qid, probe, extra in QUERIES:
            rq = base_req("query", query_payload(qid, probe, extra), seed, arm)
            r = ap.send(rq)
            rec["queries"][qid] = score(qid, probe, extra, r)
            rec["queries"][qid]["learner_outcome"] = r["learner_outcome"]
            rec["queries"][qid]["hrl_calls"] = r["resource_consumption"]["hrl_calls"]
        # save + cold reload persistence for B/C
        if arm in ("arm-B", "arm-C"):
            snap_id = "snap-" + uuid.uuid4().hex[:16]
            rs = base_req("save", {"snapshot_id": snap_id,
                                   "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]},
                          seed, arm)
            r = ap.send(rs)
            rec["save_status"] = r["protocol_status"]
            rec["save_detail"] = str(r.get("payload"))[:200]
            assert r["protocol_status"] == "completed", (r["protocol_status"], rec["save_detail"])
            rec["snapshot_id"] = snap_id
            rec["saved_state"] = r["payload"]["state_hash"]
        ap.close()
        if arm in ("arm-B", "arm-C"):
            ap2 = AdapterProc(state_root)   # NEW process = real cold reload
            try:
                with open(os.path.join(ns_path(state_root, rs), "snapshots", snap_id,
                                       "snapshot_manifest.json"), encoding="utf-8") as fh:
                    man = json.load(fh)
                clean = {k: man[k] for k in man if k != "files" and k != "manifest_sha256"}
                rl = base_req("reload", {"snapshot_id": snap_id, "manifest": clean,
                                         "cold_process": True}, seed, arm)
                r = ap2.send(rl)
                rec["reload_status"] = r["protocol_status"]
                rec["reload_detail"] = str(r.get("payload"))[:200]
                rec["reload_state_match"] = (r["payload"].get("state_hash") ==
                                             rec.get("saved_state"))
                rec["cold_queries"] = {}
                for qid, probe, extra in QUERIES:
                    rq = base_req("query", query_payload(qid, probe, extra), seed, arm)
                    r = ap2.send(rq)
                    rec["cold_queries"][qid] = score(qid, probe, extra, r)
            finally:
                ap2.close()
    finally:
        rec["seconds"] = round(time.time() - t0, 2)
    return rec


CLASSICAL_CONTROL = r'''
import json, sys
sys.path.insert(0, %r)
import importlib.util
spec = importlib.util.spec_from_file_location("hyp", %r)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
obs = json.loads(sys.stdin.read())
rt = m.DiscoveryRuntime()
exps = [dict(id=o["id"], tokens=o["tokens"], before=o["before"], after=o["after"]) for o in obs]
rep = rt.discover(exps, selector=None, selector_name="compatibility_only_control", case_id="arm-D")
out = {"report": rep, "predictions": {}}
for q in json.loads(open(%r, encoding="utf-8").read()):
    if q["probe"] == "controlled_tokens":
        out["predictions"][q["qid"]] = rt.predict_sentence(q["tokens"])
    else:
        out["predictions"][q["qid"]] = rt.equivalent(q["tokens_a"], q["tokens_b"])
print(json.dumps(out))
'''


def run_classical_control(state_root):
    script = os.path.join(ROOT, "tests", "_armD_control.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(CLASSICAL_CONTROL % (os.path.join(REPO, "NEXUS-167R12"),
                                       os.path.join(REPO, "NEXUS-167R12", "hypothesis_runtime.py"),
                                       os.path.join(PROTO, "_armD_queries.json")))
    obs = [{"id": eid, "tokens": t, "before": b, "after": a}
           for eid, t, b, a in TRAIN_OBS]
    qfile = os.path.join(PROTO, "_armD_queries.json")
    with open(qfile, "w", encoding="utf-8") as fh:
        json.dump([{"qid": qid, "probe": probe, **extra}
                   for qid, probe, extra in QUERIES], fh)
    env = dict(os.environ)
    env["PYTHONPATH"] = PYLIBS
    r = subprocess.run([VENV_PY, "-u", "-B", script], input=json.dumps(obs),
                       capture_output=True, text=True, env=env)
    if r.returncode != 0:
        return {"error": r.stderr[-500:]}
    out = json.loads(r.stdout.strip().splitlines()[-1])
    scored = {}
    for qid, probe, extra in QUERIES:
        pred = out["predictions"][qid]
        if probe == "equivalence":
            gold = gold_for(qid, probe, extra)
            ok = pred.get("status") == "ok" and pred.get("equivalent") == gold["equivalent"]
            scored[qid] = "correct" if ok else ("abstain" if pred.get("status") != "ok" else "wrong")
        else:
            gold = gold_for(qid, probe, extra)
            if gold.get("status") == "ok":
                ok = pred.get("status") == "ok" and pred.get("event") == gold["event"]
                scored[qid] = "correct" if ok else ("abstain" if pred.get("status") != "ok" else "wrong")
            else:
                scored[qid] = "abstain" if pred.get("status") != "ok" else "false_accept"
    return {"report": {"selected_schemas": out["report"].get("selected_schemas"),
                       "generator_proposals": out["report"].get("generator_proposals"),
                       "selector_kind": out["report"].get("selector_kind")},
            "predictions": scored}


# ---------------- main ---------------------------------------------------------
def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PROTO, exist_ok=True)
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    os.makedirs(SCRATCH)

    # ---- freeze protocol + fixtures + gold BEFORE runtime --------------------
    fixtures = {"train_observations": [
        {"evidence_id": eid, "tokens": t, "before": b, "after": a}
        for eid, t, b, a in TRAIN_OBS],
        "teach_items": [{"stage": s, "observed_form": f, "target": tg}
                        for s, f, tg in TEACH_ITEMS],
        "queries": [{"qid": q, "probe": p, **e} for q, p, e in QUERIES]}
    with open(os.path.join(PROTO, "fixtures-public.jsonl"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(fixtures, sort_keys=True) + "\n")
    gold = {qid: gold_for(qid, probe, extra) for qid, probe, extra in QUERIES}
    with open(os.path.join(PROTO, "gold-evaluator-only.json"), "w", encoding="utf-8") as fh:
        json.dump({"custody": "EVALUATOR-ONLY; never learner-visible; public dev fixtures only",
                   "gold": gold}, fh, indent=1)
    fx_hash = sha256_file(os.path.join(PROTO, "fixtures-public.jsonl"))
    gold_hash = sha256_file(os.path.join(PROTO, "gold-evaluator-only.json"))
    protocol = {
        "plan_id": "PHASE22-NATIVE-LEARNING-PRE-REG-v1",
        "frozen_before_runtime": True,
        "reuses": "phase20/exam-protocol/protocol-plan.json (PHASE20-EXAM-PROTOCOL-PRE-REG-v1)",
        "adapter": "NEXUS-172-M1-R1 @ 35df5e8ab0ec80e53499e4a99c648ff8e41ba86e",
        "seeds": SEEDS, "arms": ["arm-A", "arm-B", "arm-C", "arm-D(control, evaluator-side)"],
        "budgets": BUDGETS,
        "fixtures_public_sha256": fx_hash,
        "gold_evaluator_only_sha256": gold_hash,
        "train_observations": len(TRAIN_OBS), "queries": len(QUERIES),
        "no_sealed_items": True, "no_training": True,
    }
    with open(os.path.join(PROTO, "phase22-protocol.json"), "w", encoding="utf-8") as fh:
        json.dump(protocol, fh, indent=1)
    with open(os.path.join(PROTO, "custody.json"), "w", encoding="utf-8") as fh:
        json.dump({"fixtures_public_sha256": fx_hash,
                   "gold_evaluator_only_sha256": gold_hash,
                   "note": "gold file never sent to adapter; learner-visible requests contain "
                           "only public fixtures. No upstream sealed exam/answer items used."},
                  fh, indent=1)

    # leakage tripwire: no gold strings in any request payload built below
    gold_blob = json.dumps(gold)
    for qid, probe, extra in QUERIES:
        payload_str = json.dumps(query_payload(qid, probe, extra))
        for gk in ("expected", "equivalent\": true", "equivalent\": false"):
            assert gk not in payload_str
    assert "gold" not in json.dumps(fixtures).lower()

    # ---- run arms -------------------------------------------------------------
    runs = []
    for arm in ("arm-A", "arm-B", "arm-C"):
        for seed in SEEDS:
            rec = run_arm(seed, arm, os.path.join(SCRATCH, arm))
            runs.append(rec)
            print("ran %s seed=%d queries=%s" % (arm, seed, {k: v["outcome"] for k, v in rec["queries"].items()}))
    control = run_classical_control(SCRATCH)

    # ---- aggregate ------------------------------------------------------------
    def agg(arm):
        out = {}
        for qid, _, _ in QUERIES:
            counts = {}
            for rec in runs:
                if rec["arm"] == arm:
                    o = rec["queries"][qid]["outcome"]
                    counts[o] = counts.get(o, 0) + 1
            out[qid] = counts
        return out

    summary = {"per_arm_per_query": {a: agg(a) for a in ("arm-A", "arm-B", "arm-C")},
               "classical_control_armD": control,
               "cold_reload": {rec["arm"] + ":" + str(rec["seed"]): {
                   "reload_status": rec.get("reload_status"),
                   "state_match": rec.get("reload_state_match"),
                   "cold": {k: v["outcome"] for k, v in rec.get("cold_queries", {}).items()}}
                   for rec in runs if rec["arm"] in ("arm-B", "arm-C")}}

    doc = {"phase": "PHASE22-M1-REVIEW-AND-NATIVE-LEARNING",
           "protocol": protocol,
           "runs": runs, "summary": summary}
    with open(os.path.join(OUT, "phase22-learning-results.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    with open(os.path.join(OUT, "phase22-evidence.jsonl"), "w", encoding="utf-8") as fh:
        for rec in runs:
            for qid, q in rec["queries"].items():
                fh.write(json.dumps({"arm": rec["arm"], "seed": rec["seed"], "qid": qid,
                                     **q}) + "\n")
            for qid, q in rec.get("cold_queries", {}).items():
                fh.write(json.dumps({"arm": rec["arm"], "seed": rec["seed"], "qid": qid,
                                     "cold": True, **q}) + "\n")
    print(json.dumps(summary["per_arm_per_query"], indent=1))
    print("armD:", json.dumps(control.get("predictions", control), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
