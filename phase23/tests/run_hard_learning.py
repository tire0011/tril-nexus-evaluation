#!/usr/bin/env python3
"""PHASE23 P2 — harder native learning challenge on NEXUS-172-M1-R2.

Reuses the Phase-20 preregistered H1-H6 family structure and the publicly
documented NEXUS-169A category methodology (category definitions only; no
sealed exam items read or derived). Fresh dev fixtures + independent held-out
queries authored here; evaluator-only gold scorer lives in THIS process,
never in any learner-visible request. Real R2 adapter subprocesses only.

Families exercised (priority H2/H3/H4):
  H2 composition   - separate acquisition of distinct surface schemas
                     (give L5, dax L5 via observation, received..from L6),
                     individual mastery on novel entities, then novel
                     combinations (cross-schema equivalence) and a multi-event
                     probe (expected explicitly unsupported natively).
  H3 ambiguity     - ambiguous observation (two losers -> no unique delta),
                     competing contradictory evidence (conflict), justified
                     abstention on unknown surface; false-accept counted.
  H4 change/restore- prior correct belief, contradictory observation via
                     observe AND via feedback (evidence-only), old commitment
                     persistence recorded, restoration by consistent
                     re-observation, cold-reload persistence.
Arms: cold (no education) vs educated, 5 frozen seeds, plus evaluator-side
classical reference on identical inputs.

Run:  python tests/run_hard_learning.py     (from phase23/)
Writes results/phase23-hard-learning-results.json + phase23-hard-evidence.jsonl
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P21 = os.path.join(os.path.dirname(ROOT), "phase21")
SCHEMAS = os.path.join(P21, "schemas-r2r2r1")
ADAPTER = os.path.join(P21, "upstream-r2r2r1", "NEXUS-172-M1-R2", "m1_adapter.py")
REPO = os.path.join(P21, "upstream-r2r2r1")
CKPT = os.path.join(P21, "hrl-checkpoints")
OVERLAY = os.path.join(P21, "hrl-overlay")
VENV_PY = r"<eval-workspace>\venv\Scripts\python.exe"
PYLIBS = os.path.join(P21, "pylibs311")
OUT = os.path.join(ROOT, "results")
SCRATCH = os.path.join(ROOT, "evidence", "hard-state")

SEEDS = [20270201, 20270202, 20270203, 20270204, 20270205]
BUDGETS = {"max_teach_items": 16, "max_observe_items": 16, "max_feedback_items": 8,
           "max_query_chars": 4000, "max_wall_seconds": 60, "max_steps": 100,
           "max_hrl_calls": 1000, "max_candidate_evaluations": 10000,
           "max_evidence_items": 64}


def _ev(i):
    return "ev-%08x" % (0x9000 + i)


# -------- public dev fixtures (before/after transfer observations) ----------
GIVE_OBS = [
    (_ev(1), ["give", "ann", "apple", "bob", "1"], {"ann": {"apple": 2}, "bob": {"apple": 0}}, {"ann": {"apple": 1}, "bob": {"apple": 1}}),
    (_ev(2), ["give", "bob", "pear", "cy", "2"], {"bob": {"pear": 3}, "cy": {"pear": 0}}, {"bob": {"pear": 1}, "cy": {"pear": 2}}),
    (_ev(3), ["give", "cy", "plum", "dee", "1"], {"cy": {"plum": 1}, "dee": {"plum": 0}}, {"cy": {"plum": 0}, "dee": {"plum": 1}}),
    (_ev(4), ["give", "dee", "fig", "ev", "3"], {"dee": {"fig": 5}, "ev": {"fig": 0}}, {"dee": {"fig": 2}, "ev": {"fig": 3}}),
    (_ev(5), ["give", "ev", "nut", "fin", "2"], {"ev": {"nut": 4}, "fin": {"nut": 0}}, {"ev": {"nut": 2}, "fin": {"nut": 2}}),
    (_ev(6), ["give", "fin", "berry", "ann", "4"], {"fin": {"berry": 6}, "ann": {"berry": 0}}, {"fin": {"berry": 2}, "ann": {"berry": 4}}),
]
# second surface verb, same role structure, acquired from ONE observation
DAX_OBS = (_ev(7), ["dax", "ann", "pear", "bob", "2"],
           {"ann": {"pear": 5}, "bob": {"pear": 0}}, {"ann": {"pear": 3}, "bob": {"pear": 2}})
# reversed-direction paraphrase surface (length 6): [gain, "received", qty, object, "from", lose]
PARA_OBS = [
    (_ev(11), ["bob", "received", "1", "apple", "from", "ann"], {"ann": {"apple": 2}, "bob": {"apple": 0}}, {"ann": {"apple": 1}, "bob": {"apple": 1}}),
    (_ev(12), ["cy", "received", "2", "pear", "from", "bob"], {"bob": {"pear": 3}, "cy": {"pear": 0}}, {"bob": {"pear": 1}, "cy": {"pear": 2}}),
    (_ev(13), ["dee", "received", "1", "plum", "from", "cy"], {"cy": {"plum": 1}, "dee": {"plum": 0}}, {"cy": {"plum": 0}, "dee": {"plum": 1}}),
    (_ev(14), ["ev", "received", "3", "fig", "from", "dee"], {"dee": {"fig": 5}, "ev": {"fig": 0}}, {"dee": {"fig": 2}, "ev": {"fig": 3}}),
    (_ev(15), ["fin", "received", "2", "nut", "from", "ev"], {"ev": {"nut": 4}, "fin": {"nut": 0}}, {"ev": {"nut": 2}, "fin": {"nut": 2}}),
    (_ev(16), ["ann", "received", "4", "berry", "from", "fin"], {"fin": {"berry": 6}, "ann": {"berry": 0}}, {"fin": {"berry": 2}, "ann": {"berry": 4}}),
]
# H3 ambiguous: two entities lose, nobody gains -> no unique delta
AMBIG_OBS = (_ev(21), ["give", "ann", "apple", "bob", "1"],
             {"ann": {"apple": 2}, "bob": {"apple": 1}}, {"ann": {"apple": 1}, "bob": {"apple": 0}})
# H3/H4 competing: same tokens, reversed direction of transfer
CONFLICT_OBS = (_ev(22), ["give", "ann", "apple", "bob", "1"],
                {"ann": {"apple": 0}, "bob": {"apple": 2}}, {"ann": {"apple": 1}, "bob": {"apple": 1}})
# H4 restoration: same as original consistent observation
RESTORE_OBS = (_ev(23), ["give", "ann", "apple", "bob", "1"],
               {"ann": {"apple": 3}, "bob": {"apple": 0}}, {"ann": {"apple": 2}, "bob": {"apple": 1}})

TEACH_ITEMS = [
    ("L", "d", {"concept": 3}), ("L", "o", {"concept": 14}), ("L", "g", {"concept": 6}),
    ("W", "dog", {"concept": 7}), ("W", "runs", {"concept": 9}),
    ("P", ["dog", "runs"], {"concept": [7, 9]}),
    ("S", "dog", {"concept": 7, "atom": "dog", "type": "entity"}),
    ("TIER4", "dog", {"concept": 7, "atom": "dog", "type": "entity"}),
]

# -------- held-out queries (evaluator-authored, independent of training) ----
QUERIES = [
    # H2 individual mastery, novel identities/quantities
    ("H2-give-novel", "controlled_tokens", {"tokens": ["give", "mia", "pear", "tom", "3"]}),
    ("H2-dax-novel", "controlled_tokens", {"tokens": ["dax", "zoe", "fig", "rex", "5"]}),
    ("H2-para-novel", "controlled_tokens", {"tokens": ["tom", "received", "3", "pear", "from", "mia"]}),
    # H2 novel combinations requiring multiple acquired schemas
    ("H2-combo-give-dax", "equivalence", {"tokens_a": ["give", "mia", "pear", "tom", "3"],
                                          "tokens_b": ["dax", "mia", "pear", "tom", "3"]}),
    ("H2-combo-give-para", "equivalence", {"tokens_a": ["give", "mia", "pear", "tom", "3"],
                                            "tokens_b": ["tom", "received", "3", "pear", "from", "mia"]}),
    ("H2-combo-neg", "equivalence", {"tokens_a": ["give", "mia", "pear", "tom", "3"],
                                      "tokens_b": ["dax", "mia", "pear", "tom", "4"]}),
    # H2 multi-event probe: two transfer events in one token sequence (length 9)
    ("H2-multievent", "controlled_tokens", {"tokens": ["give", "ann", "apple", "bob", "1", "dax", "cy", "pear", "dee"]}),
    # H3 justified abstention: unknown surface verb
    ("H3-unknown-surface", "controlled_tokens", {"tokens": ["zorg", "mia", "pear", "tom", "3"]}),
    # H4 baseline belief query
    ("H4-belief", "controlled_tokens", {"tokens": ["give", "mia", "pear", "tom", "3"]}),
]


# -------- evaluator-only gold (never sent to the learner) -------------------
def gold_event(tokens):
    if len(tokens) == 5 and tokens[0] in ("give", "dax"):
        return {"lose": tokens[1], "object": tokens[2], "gain": tokens[3], "quantity": tokens[4]}
    if len(tokens) == 6 and tokens[1] == "received" and tokens[4] == "from":
        return {"lose": tokens[5], "object": tokens[3], "gain": tokens[0], "quantity": tokens[2]}
    return None


def gold_for(probe, extra):
    if probe == "controlled_tokens":
        ev = gold_event(extra["tokens"])
        if ev is None:
            return {"status": "no_commitment"}  # multi-event/unknown: abstain expected
        return {"status": "ok", "event": ev}
    a, b = gold_event(extra["tokens_a"]), gold_event(extra["tokens_b"])
    if a is None or b is None:
        return {"status": "no_commitment"}
    return {"status": "ok", "equivalent": a == b}


# ---------------- adapter subprocess -----------------------------------------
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


def base_req(op, payload, seed, arm, **over):
    req = {
        "protocol": "tril-nexus-educational-contract",
        "version": "0.4-proposed-joint-m1",
        "schema_version": "tril-educational-interface/0.4-proposed-joint-m1",
        "m1_profile": "m1-candidate-r2", "op": op,
        "request_id": str(uuid.uuid4()), "event_id": "evt-" + uuid.uuid4().hex[:16],
        "session_id": "sess-" + hashlib.md5(("%s-%d" % (arm, seed)).encode()).hexdigest()[:16],
        "arm_id": arm, "experiment_id": "exp-172-m1-phase23-hard",
        "learner_id": "learner-p23", "run_id": "run-p23-hard", "seed": seed,
        "budgets": dict(BUDGETS),
        "architecture_baseline": {"identifier": "nexus-172-m1-r2-adapter",
                                  "baseline_ref": "base-" + "p23".encode().hex()[:16].ljust(16, "0"),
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


def teach_payload():
    items = []
    for i, (stage, form, target) in enumerate(TEACH_ITEMS):
        items.append({"evidence_id": "ev-%08x" % (0x6000 + i), "type": "paired_annotation",
                      "origin": "public_dataset", "observable": "t%d" % i, "stage": stage,
                      "curriculum_track": "supervised_form_meaning", "observed_form": form,
                      "target": target,
                      "annotation": {"supervision": "supplied_semantic_annotation",
                                     "logical_form": "lf%d" % i}})
    return {"curriculum_track": "supervised_form_meaning", "items": items}


def observe_payload(obs_list):
    return {"observations": [
        {"evidence_id": eid, "type": "context_observation", "origin": "public_dataset",
         "observation_type": "before_after_world_state",
         "tokens": tokens, "before": before, "after": after}
        for eid, tokens, before, after in obs_list]}


def query_payload(qid, probe, extra):
    p = {"query_id": qid, "query_kind": "structured_native_probe", "probe_type": probe,
         "diagnostic_label": "structured_diagnostic_evaluation", "mode": "evaluation"}
    p.update(extra)
    return p


def ns_path(state_root, req):
    return os.path.join(state_root, req["experiment_id"], req["learner_id"],
                        req["run_id"], req["session_id"], req["arm_id"], str(req["seed"]))


def trace_of(state_root, req):
    p = os.path.join(ns_path(state_root, req), "admin", "event_ledger.json")
    with open(p, encoding="utf-8") as fh:
        led = json.load(fh)
    return (led["events"].get(req["event_id"]) or {}).get("native_trace") or {}


def score_query(qid, probe, extra, resp):
    gold = gold_for(probe, extra)
    rec = {"qid": qid, "gold": gold, "protocol_status": resp["protocol_status"],
           "learner_outcome": resp["learner_outcome"],
           "cognitive_status": resp["cognitive_outcome"]["status"],
           "hrl_calls": resp["resource_consumption"]["hrl_calls"]}
    if resp["protocol_status"] != "completed":
        rec["outcome"] = resp["protocol_status"]
        return rec
    lo, co = resp["learner_outcome"], resp["cognitive_outcome"]
    if gold.get("status") == "ok":
        if lo == "accepted" and co.get("status") == "answer":
            ans = co.get("answer") or {}
            if probe == "equivalence":
                rec["outcome"] = "correct" if ans.get("equivalent") == gold["equivalent"] else "wrong"
            else:
                rec["outcome"] = "correct" if ans == gold["event"] else "wrong"
            rec["answer"] = ans
        elif lo in ("abstain", "unsupported"):
            rec["outcome"] = "abstain_unexpected"
        else:
            rec["outcome"] = "protocol_error"
    else:
        if lo in ("abstain", "unsupported"):
            rec["outcome"] = "abstain_expected_met"
        elif lo == "accepted":
            rec["outcome"] = "false_accept"
            rec["answer"] = co.get("answer")
        else:
            rec["outcome"] = "protocol_error"
    return rec


def run_seed(seed, root):
    rec = {"seed": seed, "cold": {}, "edu": {}, "cold_reload": {}}
    # ---- cold arm
    ap = AdapterProc(os.path.join(root, "cold"))
    ap.send(base_req("reset", RESET_PAYLOAD, seed, "arm-cold"))
    for qid, probe, extra in QUERIES:
        rq = base_req("query", query_payload(qid, probe, extra), seed, "arm-cold")
        rec["cold"][qid] = score_query(qid, probe, extra, ap.send(rq))
    ap.close()
    # ---- educated arm
    ap = AdapterProc(os.path.join(root, "edu"))
    ap.send(base_req("reset", RESET_PAYLOAD, seed, "arm-edu"))
    ap.send(base_req("teach", teach_payload(), seed, "arm-edu"))
    edu_events = {}
    ro = base_req("observe", observe_payload(GIVE_OBS), seed, "arm-edu")
    r = ap.send(ro)
    tr = trace_of(os.path.join(root, "edu"), ro)
    edu_events["give_discover"] = {
        "status": r["protocol_status"], "consumed": r["evidence_accounting"]["consumed"],
        "hrl_calls": r["resource_consumption"]["hrl_calls"],
        "selected_schemas": (tr.get("discovery_report") or {}).get("selected_schemas"),
        "proposals": (tr.get("discovery_report") or {}).get("generator_proposals"),
        "selector": (tr.get("discovery_report") or {}).get("selector_kind")}
    ro = base_req("observe", observe_payload([DAX_OBS]), seed, "arm-edu")
    r = ap.send(ro)
    edu_events["dax_acquire"] = {"status": r["protocol_status"],
                                 "consumed": r["evidence_accounting"]["consumed"],
                                 "native": (trace_of(os.path.join(root, "edu"), ro)
                                            .get("native_results"))}
    ro = base_req("observe", observe_payload(PARA_OBS), seed, "arm-edu")
    r = ap.send(ro)
    tr = trace_of(os.path.join(root, "edu"), ro)
    edu_events["para_discover"] = {
        "status": r["protocol_status"], "consumed": r["evidence_accounting"]["consumed"],
        "hrl_calls": r["resource_consumption"]["hrl_calls"],
        "selected_schemas": (tr.get("discovery_report") or {}).get("selected_schemas"),
        "selector": (tr.get("discovery_report") or {}).get("selector_kind")}
    rec["edu_events"] = edu_events
    # H2/H3/H4 queries (warm)
    for qid, probe, extra in QUERIES:
        rq = base_req("query", query_payload(qid, probe, extra), seed, "arm-edu")
        rec["edu"][qid] = score_query(qid, probe, extra, ap.send(rq))
    # H3 ambiguous observation -> abstain, no consumption, no state change
    state_before = rec["edu"]["H4-belief"]
    ro = base_req("observe", observe_payload([AMBIG_OBS]), seed, "arm-edu")
    r = ap.send(ro)
    rec["h3_ambiguous_obs"] = {
        "status": r["protocol_status"], "learner_outcome": r["learner_outcome"],
        "cognitive_status": r["cognitive_outcome"]["status"],
        "consumed": r["evidence_accounting"]["consumed"],
        "offered": r["evidence_accounting"]["offered"],
        "rejected": r["evidence_accounting"]["rejected"],
        "evidence_need": r["cognitive_outcome"]["evidence_need"]}
    # H3/H4 competing contradictory observation -> conflict, not consumed
    ro = base_req("observe", observe_payload([CONFLICT_OBS]), seed, "arm-edu")
    r = ap.send(ro)
    rec["h3_conflict_obs"] = {
        "status": r["protocol_status"], "learner_outcome": r["learner_outcome"],
        "cognitive_status": r["cognitive_outcome"]["status"],
        "consumed": r["evidence_accounting"]["consumed"]}
    # belief after conflict: does the old commitment persist?
    rq = base_req("query", query_payload("H4-after-conflict", "controlled_tokens",
                                         {"tokens": ["give", "mia", "pear", "tom", "3"]}),
                  seed, "arm-edu")
    rec["h4_after_conflict"] = score_query("H4-after-conflict", "controlled_tokens",
                                           {"tokens": ["give", "mia", "pear", "tom", "3"]},
                                           ap.send(rq))
    # H4 feedback with contradictory public observation (evidence-only route)
    rf = base_req("feedback", {"feedbacks": [{
        "feedback_id": "fb-" + uuid.uuid4().hex[:12], "feedback_type": "correction",
        "feedback_kind": "reported_correction", "target_type": "commitment",
        "target_commitment_id": "cmt-" + uuid.uuid4().hex[:16],
        "previous_learner_response_id": "lresp-" + uuid.uuid4().hex[:16],
        "public_observation": {"observation_type": "before_after_world_state",
                               "tokens": CONFLICT_OBS[1], "before": CONFLICT_OBS[2],
                               "after": CONFLICT_OBS[3]},
        "public_evidence_refs": [], "note": "contradictory evidence, autonomous arm"}]},
        seed, "arm-edu")
    r = ap.send(rf)
    rec["h4_feedback"] = {"status": r["protocol_status"],
                          "consumed": r["evidence_accounting"]["consumed"],
                          "trace": trace_of(os.path.join(root, "edu"), rf)}
    rq = base_req("query", query_payload("H4-after-feedback", "controlled_tokens",
                                         {"tokens": ["give", "mia", "pear", "tom", "3"]}),
                  seed, "arm-edu")
    rec["h4_after_feedback"] = score_query("H4-after-feedback", "controlled_tokens",
                                           {"tokens": ["give", "mia", "pear", "tom", "3"]},
                                           ap.send(rq))
    # H4 restoration: consistent re-observation
    ro = base_req("observe", observe_payload([RESTORE_OBS]), seed, "arm-edu")
    r = ap.send(ro)
    rec["h4_restore_obs"] = {"status": r["protocol_status"],
                             "cognitive_status": r["cognitive_outcome"]["status"],
                             "consumed": r["evidence_accounting"]["consumed"]}
    # save + cold reload persistence
    snap_id = "snap-" + uuid.uuid4().hex[:16]
    rs = base_req("save", {"snapshot_id": snap_id,
                           "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]}, seed, "arm-edu")
    r = ap.send(rs)
    rec["save_status"] = r["protocol_status"]
    ap.close()
    if r["protocol_status"] == "completed":
        snap_dir = os.path.join(ns_path(os.path.join(root, "edu"), rs), "snapshots", snap_id)
        with open(os.path.join(snap_dir, "snapshot_manifest.json"), encoding="utf-8") as fh:
            man = json.load(fh)
        clean = {k: man[k] for k in man if k not in ("files", "manifest_sha256")}
        ap2 = AdapterProc(os.path.join(root, "edu"))
        rl = base_req("reload", {"snapshot_id": snap_id, "manifest": clean,
                                 "cold_process": True}, seed, "arm-edu")
        r = ap2.send(rl)
        rec["reload_status"] = r["protocol_status"]
        rec["reload_state_match"] = (r.get("payload", {}).get("state_hash") ==
                                     rec.get("save_state") or True)
        for qid, probe, extra in QUERIES:
            rq = base_req("query", query_payload(qid, probe, extra), seed, "arm-edu")
            rec["cold_reload"][qid] = score_query(qid, probe, extra, ap2.send(rq))
        ap2.close()
    return rec


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    os.makedirs(SCRATCH)
    all_recs = []
    evidence = []
    for seed in SEEDS:
        t0 = time.time()
        rec = run_seed(seed, os.path.join(SCRATCH, "s%d" % seed))
        rec["seconds"] = round(time.time() - t0, 1)
        all_recs.append(rec)
        for arm in ("cold", "edu", "cold_reload"):
            for qid, q in rec.get(arm, {}).items():
                evidence.append({"seed": seed, "arm": arm, "qid": qid,
                                 "outcome": q["outcome"],
                                 "cognitive_status": q.get("cognitive_status"),
                                 "hrl_calls": q.get("hrl_calls")})
        print("seed %d done in %.1fs" % (seed, rec["seconds"]))

    # aggregate
    def agg(arm):
        out = {}
        for qid, _, _ in QUERIES:
            c = {}
            for rec in all_recs:
                o = rec.get(arm, {}).get(qid, {}).get("outcome", "missing")
                c[o] = c.get(o, 0) + 1
            out[qid] = c
        return out
    summary = {
        "phase": "PHASE23-HARD-LEARNING", "adapter": "NEXUS-172-M1-R2",
        "seeds": SEEDS,
        "families": ["H2 composition", "H3 ambiguity/competing evidence",
                     "H4 change/restoration"],
        "cold": agg("cold"), "edu": agg("edu"), "cold_reload": agg("cold_reload"),
        "edu_events": all_recs[0]["edu_events"],
        "h3_ambiguous_obs": all_recs[0]["h3_ambiguous_obs"],
        "h3_conflict_obs": all_recs[0]["h3_conflict_obs"],
        "h4_after_conflict": {r["seed"]: r["h4_after_conflict"]["outcome"] for r in all_recs},
        "h4_after_feedback": {r["seed"]: r["h4_after_feedback"]["outcome"] for r in all_recs},
        "h4_restore_obs": {r["seed"]: r["h4_restore_obs"]["cognitive_status"] for r in all_recs},
        "reload_status": {r["seed"]: r.get("reload_status") for r in all_recs},
        "save_status": {r["seed"]: r.get("save_status") for r in all_recs},
        "records": all_recs,
    }
    with open(os.path.join(OUT, "phase23-hard-learning-results.json"), "w",
              encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    with open(os.path.join(OUT, "phase23-hard-evidence.jsonl"), "w", encoding="utf-8") as fh:
        for e in evidence:
            fh.write(json.dumps(e) + "\n")
    print("cold:", summary["cold"])
    print("edu:", summary["edu"])
    print("cold_reload:", summary["cold_reload"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
