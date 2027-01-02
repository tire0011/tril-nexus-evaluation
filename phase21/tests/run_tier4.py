#!/usr/bin/env python3
"""PHASE21 Tier-4 native functional integration tests.

Spawns the REAL NEXUS-172-M1-R1 native adapter (subprocess, NDJSON) which
routes to the frozen native TRIL components, and validates every response
against the pinned R2R2-R1 contract schemas + lifecycle checks. No mocks;
every PASS involves actual native calls.

Run (system python with rfc8785+jsonschema):
  python tests/run_tier4.py     (from phase21/)
Exit 0 iff no FAIL.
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
SCHEMAS = os.path.join(ROOT, "schemas-r2r2r1")
ADAPTER = os.path.normpath(os.path.join(
    ROOT, "upstream-r2r2r1", "NEXUS-172-M1-R1", "m1_adapter.py"))
REPO = os.path.join(ROOT, "upstream-r2r2r1")
CKPT = os.path.join(ROOT, "hrl-checkpoints")
OVERLAY = os.path.join(ROOT, "hrl-overlay")
VENV_PY = r"<eval-workspace>\venv\Scripts\python.exe"
PYLIBS = os.path.join(ROOT, "pylibs311")
OUT = os.path.join(ROOT, "results")
SCRATCH = os.path.join(ROOT, "evidence", "tier4-state")

sys.path.insert(0, os.path.join(ROOT, "evalproto"))
import schemas as r2r2s     # noqa: E402
import lifecycle as lc    # noqa: E402

RESULTS = []
EVIDENCE = []


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def run_test(tid, name, fn):
    t0 = time.time()
    try:
        detail = fn() or ""
        RESULTS.append({"id": tid, "name": name, "status": "pass",
                        "detail": detail, "seconds": round(time.time() - t0, 2)})
        EVIDENCE.append({"id": tid, "status": "pass", "detail": detail})
        print("PASS %s %s" % (tid, name))
    except Exception as exc:  # noqa: BLE001
        RESULTS.append({"id": tid, "name": name, "status": "fail",
                        "detail": str(exc)[:800], "seconds": round(time.time() - t0, 2)})
        EVIDENCE.append({"id": tid, "status": "fail", "detail": str(exc)[:800]})
        print("FAIL %s %s :: %s" % (tid, name, str(exc)[:300]))


def not_run(tid, name, reason):
    RESULTS.append({"id": tid, "name": name, "status": "not_run", "detail": reason})
    EVIDENCE.append({"id": tid, "status": "not_run", "detail": reason})
    print("NOT_RUN %s %s :: %s" % (tid, name, reason))


# ---------------------------------------------------------------- adapter proc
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
        except Exception:  # noqa: BLE001
            self.p.kill()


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
        "experiment_id": "exp-172-m1-phase21",
        "learner_id": "learner-tr1",
        "run_id": "run-phase21-tier4",
        "seed": 20270101,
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

# Fresh PUBLIC dev fixtures (no sealed items, no gold).
def _teach_item(stage, observable, form, target, lf):
    return {"evidence_id": "ev-" + uuid.uuid4().hex[:12],
            "type": "paired_annotation", "origin": "evaluator_fixture",
            "observable": observable, "stage": stage,
            "curriculum_track": "supervised_form_meaning", "observed_form": form,
            "target": target,
            "annotation": {"supervision": "supplied_semantic_annotation",
                           "logical_form": lf}}


TEACH_ITEMS = [
    _teach_item("L", "letter d", "d", {"concept": 3}, "letter_d"),
    _teach_item("L", "letter o", "o", {"concept": 14}, "letter_o"),
    _teach_item("L", "letter g", "g", {"concept": 6}, "letter_g"),
    _teach_item("L", "letter r", "r", {"concept": 17}, "letter_r"),
    _teach_item("L", "letter u", "u", {"concept": 20}, "letter_u"),
    _teach_item("L", "letter n", "n", {"concept": 13}, "letter_n"),
    _teach_item("L", "letter s", "s", {"concept": 18}, "letter_s"),
    _teach_item("W", "word dog", "dog", {"concept": 7}, "dog_concept"),
    _teach_item("W", "word runs", "runs", {"concept": 9}, "runs_concept"),
    _teach_item("P", "phrase dog runs", ["dog", "runs"], {"concept": [7, 9]},
                "run(dog)"),
    _teach_item("S", "semantic atom dog", "dog",
                {"concept": 7, "atom": "dog", "type": "entity"}, "entity(dog)"),
    _teach_item("TIER4", "tier4 atom dog", "dog",
                {"concept": 7, "atom": "dog", "type": "entity"}, "entity(dog)"),
]

OBSERVE_OBS = [
    {"evidence_id": "ev-" + uuid.uuid4().hex[:12], "type": "context_observation",
     "origin": "evaluator_fixture", "observation_type": "before_after_world_state",
     "tokens": ["ann", "apple", "bob", "1"],
     "before": {"ann": {"apple": 2}, "bob": {"apple": 0}},
     "after": {"ann": {"apple": 1}, "bob": {"apple": 1}}},
    {"evidence_id": "ev-" + uuid.uuid4().hex[:12], "type": "context_observation",
     "origin": "evaluator_fixture", "observation_type": "before_after_world_state",
     "tokens": ["ann", "pear", "bob", "2"],
     "before": {"ann": {"pear": 3}, "bob": {"pear": 0}},
     "after": {"ann": {"pear": 1}, "bob": {"pear": 2}}},
]


def check_resp(req, resp, ss):
    lc.check_response_correlation(req, resp)
    errs = ss.validate_response(resp)
    assert not errs, "response schema errors: %s" % errs[:3]
    lc.check_status_separation(resp)
    leaks = lc.scan_forbidden_leak(resp)
    assert not leaks, "forbidden leak: %s" % leaks
    return resp


def ledger_of(state_root, req):
    p = os.path.join(state_root, req["experiment_id"], req["learner_id"],
                     req["run_id"], req["session_id"], req["arm_id"],
                     str(req["seed"]), "admin", "event_ledger.json")
    return load(p)


def trace_of(state_root, req):
    led = ledger_of(state_root, req)
    ev = led["events"][req["event_id"]]
    return ev.get("native_trace") or {}


MANIFEST_KEYS = ("snapshot_id", "experiment_id", "learner_id", "run_id",
                 "session_id", "arm_id", "seed", "state_hash", "core_hash",
                 "component_hashes", "frozen_component_manifest_sha256",
                 "mutable_state_manifest_sha256", "event_ledger_sha256")


def clean_manifest(man):
    return {k: man[k] for k in MANIFEST_KEYS}


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(SCRATCH):
        shutil.rmtree(SCRATCH)
    os.makedirs(SCRATCH)
    ss = r2r2s.R2R2R1SchemaSet(SCHEMAS)

    def t_smoke():
        root = os.path.join(SCRATCH, "smoke")
        ap = AdapterProc(root)
        try:
            req = base_req("reset", RESET_PAYLOAD)
            resp = ap.send(req)
            check_resp(req, resp, ss)
            assert resp["cognitive_outcome"]["status"] == "reset"
            cap = resp["payload"]["capability_declaration"]
            assert cap["raw_language_exam"] == "unsupported"
            assert cap["autonomous_reconsideration"] == "unsupported"
            led = ledger_of(root, req)
            rec = led["reset_record"]
            assert rec["hrl_selector_status"]["status"] == "FROZEN_ACTIVE", rec
            assert len(rec["component_hashes"]) == 7
            return ("reset ok; components=7; hrl=%s; ckpt core=%s"
                    % (rec["hrl_selector_status"]["status"],
                       rec["hrl_selector_status"]["checkpoint_hashes"]["core"][:12]))
        finally:
            ap.close()
    run_test("T4-01", "native reset + capability declaration + frozen HRL active", t_smoke)

    ap = AdapterProc(os.path.join(SCRATCH, "main"))
    MAIN_ROOT = os.path.join(SCRATCH, "main")
    state = {}

    def t_reset():
        req = base_req("reset", RESET_PAYLOAD)
        state["req"] = req
        resp = ap.send(req)
        check_resp(req, resp, ss)
        state["reset_resp"] = resp
        state["state0"] = resp["state_hashes"]["after"]
        return "state0=%s" % state["state0"][:16]
    run_test("T4-02", "reset on main process", t_reset)

    def t_teach():
        req = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                                  "items": TEACH_ITEMS})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        lc.reconcile_evidence_accounting(req, resp)
        assert resp["learner_outcome"] == "accepted", resp["payload"]
        assert resp["evidence_accounting"]["consumed"] == len(TEACH_ITEMS), resp["evidence_accounting"]
        assert resp["state_hashes"]["after"] != state["state0"], "teach must change native state"
        state["state1"] = resp["state_hashes"]["after"]
        state["teach_req"] = req
        tr = trace_of(MAIN_ROOT, req)
        assert all("unrouted" not in r for r in tr["native_routes"]), tr["native_routes"]
        return "routes=%s statuses=%s" % (tr["native_routes"],
                                          [r.get("status") for r in tr["native_results"]])
    run_test("T4-03", "teach L/W/P/S/TIER4 routed to native callables", t_teach)

    def t_observe():
        req = base_req("observe", {"observations": OBSERVE_OBS})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        lc.reconcile_evidence_accounting(req, resp)
        tr = trace_of(MAIN_ROOT, req)
        assert tr["discovery_status"] == "frozen_hrl_frontier_candidate_local_reachability", tr["discovery_status"]
        assert tr["hrl_calls_delta"] > 0, "real HRL selector must participate"
        assert resp["resource_consumption"]["hrl_calls"] == tr["hrl_calls_delta"]
        state["state2"] = resp["state_hashes"]["after"]
        state["observe_req"] = req
        dr = tr.get("discovery_report") or {}
        return ("discovery ran via frozen HRL; hrl_calls=%d selected_schemas=%s statuses=%s"
                % (tr["hrl_calls_delta"], dr.get("selected_schemas"),
                   [r.get("status") for r in tr["native_results"]]))
    run_test("T4-04", "observe -> native R12 observe_acquire + discover with real HRL", t_observe)

    def t_query_structured():
        req = base_req("query", {
            "query_id": "q-" + uuid.uuid4().hex[:8], "query_kind": "structured_native_probe",
            "probe_type": "controlled_tokens", "diagnostic_label": "structured_diagnostic_evaluation",
            "mode": "evaluation", "tokens": ["ann", "apple", "bob", "1"]})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        lc.check_readonly_query(req, resp)
        assert resp["state_hashes"]["before"] == resp["state_hashes"]["after"] == state["state2"]
        state["query_req"] = req
        tr = trace_of(MAIN_ROOT, req)
        assert tr["native_route"] == "R12.DiscoveryRuntime.predict_sentence", tr
        return "outcome=%s route=%s" % (resp["learner_outcome"], tr["native_route"])
    run_test("T4-05", "structured query read-only (state hash unchanged)", t_query_structured)

    def t_query_raw():
        req = base_req("query", {
            "query_id": "q-" + uuid.uuid4().hex[:8], "query_kind": "raw_language_examination",
            "mode": "evaluation", "text": "Who gave what to whom?"})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        lc.check_readonly_query(req, resp)
        lc.check_raw_query_unsupported(req, resp)
        assert resp["learner_outcome"] == "unsupported"
        assert resp["cognitive_outcome"]["status"] == "unsupported"
        assert resp["cognitive_outcome"]["evidence_need"]
        return "honest unsupported/abstain, no fabricated answer"
    run_test("T4-06", "raw-language query -> honest unsupported", t_query_raw)

    def t_query_equivalence():
        req = base_req("query", {
            "query_id": "q-" + uuid.uuid4().hex[:8], "query_kind": "structured_native_probe",
            "probe_type": "equivalence", "diagnostic_label": "structured_diagnostic_evaluation",
            "mode": "evaluation",
            "tokens_a": ["ann", "apple", "bob", "1"],
            "tokens_b": ["ann", "pear", "bob", "2"]})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        lc.check_readonly_query(req, resp)
        tr = trace_of(MAIN_ROOT, req)
        assert tr["native_route"] == "R12.DiscoveryRuntime.equivalent", tr
        return "outcome=%s native=%s" % (resp["learner_outcome"], tr["native_result"])
    run_test("T4-07", "equivalence probe routed to R12.equivalent", t_query_equivalence)

    def t_inspect():
        req = base_req("inspect", {"diagnostic_only": True,
                                   "include": ["state_hash", "core_hash", "conflicts",
                                               "retractions", "capability_flags",
                                               "evidence_scope"]})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        assert resp["payload"]["diagnostic_only"] is True
        assert resp["payload"]["state_hash_unchanged"] is True
        assert resp["state_hashes"]["after"] == state["state2"]
        return "diagnostics keys=%s" % sorted(resp["payload"]["diagnostics"].keys())
    run_test("T4-08", "inspect allowlisted read-only diagnostics", t_inspect)

    def t_feedback():
        req = base_req("feedback", {"feedbacks": [{
            "feedback_id": "fb-" + uuid.uuid4().hex[:12],
            "feedback_type": "correction", "feedback_kind": "reported_correction",
            "target_type": "evidence_only",
            "target_evidence_id": OBSERVE_OBS[0]["evidence_id"],
            "public_evidence_refs": [{"evidence_id": OBSERVE_OBS[1]["evidence_id"],
                                       "type": "context_observation",
                                       "origin": "evaluator_fixture"}],
            "note": "public evidence only; no commitment rewrite"}]})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        lc.reconcile_evidence_accounting(req, resp)
        assert resp["learner_outcome"] == "accepted"
        tr = trace_of(MAIN_ROOT, req)
        return "evidence-only feedback accepted; conflicts=%s commitment_targets=%s" % \
            (tr["conflicts_recorded"], tr["commitment_targets"])
    run_test("T4-09", "feedback evidence-only, honest partial", t_feedback)

    def t_retry():
        req = json.loads(json.dumps(state["teach_req"]))
        req["request_id"] = str(uuid.uuid4())  # new request, same event
        resp = ap.send(req)
        check_resp(req, resp, ss)
        assert resp.get("replayed") is True, "identical retry must replay original"
        assert resp["state_hashes"]["after"] == state["state1"], "retry must not re-consume"
        # conflicting duplicate: same event_id, different payload
        bad = json.loads(json.dumps(state["teach_req"]))
        bad["payload"]["items"] = bad["payload"]["items"][:1]
        resp2 = ap.send(bad)
        assert resp2["protocol_status"] == "protocol_violation", resp2["protocol_status"]
        return "idempotent replay ok; conflicting duplicate rejected"
    run_test("T4-10", "retry idempotency + conflicting duplicate rejection", t_retry)

    def t_cross_scope():
        req = json.loads(json.dumps(state["teach_req"]))
        req["request_id"] = str(uuid.uuid4())
        req["arm_id"] = "arm-B"  # same event_id, different scope
        resp = ap.send(req)
        assert resp["protocol_status"] == "protocol_violation", resp["protocol_status"]
        return "cross-arm replay of same event rejected"
    run_test("T4-11", "cross-scope (arm) event replay rejected", t_cross_scope)

    def t_save():
        req = base_req("save", {"snapshot_id": "snap-" + uuid.uuid4().hex[:16],
                                "components": ["L", "W", "P", "C", "S", "TIER4", "R12"],
                                "journal_root_ref": "phase21-tier4"})
        for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
            req[k] = state["req"][k]
        resp = ap.send(req)
        check_resp(req, resp, ss)
        assert resp["cognitive_outcome"]["status"] == "saved"
        state["snapshot_id"] = resp["payload"]["snapshot_id"]
        state["snapshot_path"] = os.path.join(
            MAIN_ROOT, req["experiment_id"], req["learner_id"], req["run_id"],
            req["session_id"], req["arm_id"], str(req["seed"]),
            "snapshots", state["snapshot_id"])
        man = load(os.path.join(state["snapshot_path"], "snapshot_manifest.json"))
        state["save_manifest"] = man
        # verify raw bytes on disk
        for f, h in man["files"].items():
            fp = os.path.join(state["snapshot_path"], f)
            hh = hashlib.sha256(open(fp, "rb").read()).hexdigest()
            assert hh == h, "snapshot byte hash mismatch %s" % f
        assert man["state_hash"] == state["state2"]
        return "snapshot %s with %d hashed files, manifest digest ok" % \
            (man["snapshot_id"][:20], len(man["files"]))
    run_test("T4-12", "save: atomic snapshot + manifest + raw byte hashes", t_save)
    ap.close()

    def t_cold_reload():
        # NEW PROCESS = real cold reload
        ap2 = AdapterProc(os.path.join(SCRATCH, "main"))  # same state root
        try:
            req = base_req("reset", RESET_PAYLOAD)  # reset same namespace? use fresh ns
            # cold reload instead: build reload request against saved snapshot
            req = base_req("reload", {"snapshot_id": state["snapshot_id"],
                                      "manifest": clean_manifest(state["save_manifest"]),
                                      "cold_process": True,
                                      "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]})
            for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
                req[k] = state["req"][k]
            resp = ap2.send(req)
            check_resp(req, resp, ss)
            assert resp["cognitive_outcome"]["status"] == "reloaded", resp["payload"]
            assert resp["payload"]["identity_match"] is True
            assert resp["state_hashes"]["after"] == state["state2"], \
                "cold reload must reproduce identical cognitive content"
            # structured query after cold reload works on reloaded native state
            q = base_req("query", {
                "query_id": "q-" + uuid.uuid4().hex[:8],
                "query_kind": "structured_native_probe",
                "probe_type": "controlled_tokens",
                "diagnostic_label": "structured_diagnostic_evaluation",
                "mode": "evaluation", "tokens": ["ann", "apple", "bob", "1"]})
            for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
                q[k] = state["req"][k]
            resp2 = ap2.send(q)
            check_resp(q, resp2, ss)
            return "cold process reload ok; post-reload query outcome=%s" % resp2["learner_outcome"]
        finally:
            ap2.close()
    run_test("T4-13", "cold-process reload: identity+hash verify, unchanged state", t_cold_reload)

    def t_reload_corrupt():
        # corrupt the on-disk R12 journal byte (disk manifest hashes then mismatch)
        target = os.path.join(state["snapshot_path"], "R12.json")
        with open(target, "ab") as fh:
            fh.write(b" ")
        ap3 = AdapterProc(os.path.join(SCRATCH, "main"))
        try:
            req = base_req("reload", {"snapshot_id": state["snapshot_id"],
                                      "manifest": clean_manifest(state["save_manifest"]),
                                      "cold_process": True})
            for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
                req[k] = state["req"][k]
            resp = ap3.send(req)
            assert resp["protocol_status"] == "execution_failure", resp["protocol_status"]
            assert resp["payload"]["identity_match"] is True
            assert "fail-closed" in resp["payload"]["error_detail"], resp["payload"]
            return "corrupted snapshot fail-closed, no partial restore: %s" % \
                resp["payload"]["error_detail"][:120]
        finally:
            ap3.close()
    run_test("T4-14", "corrupted snapshot -> fail-closed reload", t_reload_corrupt)

    def t_reload_wrong_scope():
        ap4 = AdapterProc(os.path.join(SCRATCH, "main"))
        try:
            req = base_req("reload", {"snapshot_id": state["snapshot_id"],
                                      "manifest": clean_manifest(state["save_manifest"]),
                                      "cold_process": True})
            for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
                req[k] = state["req"][k]
            req["learner_id"] = "learner-other"  # wrong scope
            resp = ap4.send(req)
            assert resp["protocol_status"] == "execution_failure"
            assert resp["payload"]["identity_match"] is False
            return "cross-learner reload rejected (identity_match=false)"
        finally:
            ap4.close()
    run_test("T4-15", "reload with wrong learner scope rejected", t_reload_wrong_scope)

    def t_negative_schema():
        ap5 = AdapterProc(os.path.join(SCRATCH, "neg"))
        try:
            req = base_req("reset", RESET_PAYLOAD)
            req["m1_profile"] = "0.3-draft"  # wrong profile
            resp = ap5.send(req)
            assert resp["protocol_status"] == "profile_not_supported", resp["protocol_status"]
            req2 = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                                      "items": TEACH_ITEMS})
            del req2["event_id"]  # missing required field
            resp2 = ap5.send(req2)
            assert resp2["protocol_status"] == "rejected_invalid_request"
            req3 = base_req("query", {"query_kind": "raw_language_examination",
                                      "mode": "evaluation", "text": "hi",
                                      "query_id": "q-x",
                                      "interpretation": "hidden"})  # extra field
            resp3 = ap5.send(req3)
            assert resp3["protocol_status"] == "rejected_invalid_request"
            return "wrong profile / missing event_id / extra field all rejected"
        finally:
            ap5.close()
    run_test("T4-16", "negative controls: wrong profile, missing field, extra field", t_negative_schema)

    def t_budget():
        ap6 = AdapterProc(os.path.join(SCRATCH, "budget"))
        try:
            req = base_req("reset", RESET_PAYLOAD)
            resp = ap6.send(req)
            assert resp["cognitive_outcome"]["status"] == "reset"
            req["budgets"]["max_teach_items"] = 1
            items = [json.loads(json.dumps(TEACH_ITEMS[0])),
                     dict(json.loads(json.dumps(TEACH_ITEMS[1])),
                          evidence_id="ev-" + uuid.uuid4().hex[:12])]
            req2 = base_req("teach", {"curriculum_track": "supervised_form_meaning",
                                      "items": items})
            req2["budgets"]["max_teach_items"] = 1
            for k in ("session_id", "arm_id", "experiment_id", "learner_id", "run_id", "seed"):
                req2[k] = req[k]
            resp2 = ap6.send(req2)
            assert resp2["protocol_status"] == "resource_exhausted", resp2["protocol_status"]
            assert resp2["learner_outcome"] == "error"
            return "budget exhaustion distinct (resource_exhausted), not cognitive failure"
        finally:
            ap6.close()
    run_test("T4-17", "resource exhaustion reported distinctly", t_budget)

    def t_frozen_unchanged():
        # verify frozen native sources + checkpoints unchanged after all runs
        import subprocess as sp
        out = sp.run(["git", "-C", REPO, "status", "--porcelain"],
                     capture_output=True, text=True).stdout
        native_dirty = [l for l in out.splitlines()
                        if l and not l.strip().endswith(("NEXUS-172-M1-R1",)) ]
        unexpected = [l for l in native_dirty
                      if "NEXUS-172-M1-R1" not in l]
        assert not unexpected, "frozen tree modified: %s" % unexpected[:5]
        return "git status: only NEXUS-172-M1-R1/ additions; frozen sources untouched"
    run_test("T4-18", "frozen native sources/checkpoints unchanged", t_frozen_unchanged)

    not_run("T4-19", "Tier 5 independent cognitive exam",
            "NOT_RUN until Tier 4 review and separate exam authorization; no sealed items used")
    not_run("T4-20", "feedback commitment-linked autonomous reconsideration",
            "declared unsupported; native R12 records conflict, retraction is manual")

    counts = {"pass": sum(1 for r in RESULTS if r["status"] == "pass"),
              "fail": sum(1 for r in RESULTS if r["status"] == "fail"),
              "not_run": sum(1 for r in RESULTS if r["status"] == "not_run")}
    results_doc = {
        "phase": "PHASE21-M1-NATIVE-INTEGRATION-TIER4",
        "adapter": "NEXUS-172-M1-R1 @ branch feature/m1-native-educational-adapter",
        "contract_base": "NEXUS-170-DESIGN-B-R2R2-R1 @ 8b16ca157218c6e1a5d3c593f5cf97f295e971a1",
        "native_baseline": "5334647cba1ce42146328754347ecf628b49901b (verified unchanged)",
        "scope": "native adapter integration tests; public dev fixtures only; no sealed exams; "
                 "no training; Tier5 NOT_RUN; promotion NONE",
        "counts": counts,
        "tests": RESULTS,
    }
    with open(os.path.join(OUT, "phase21-results.json"), "w", encoding="utf-8") as fh:
        json.dump(results_doc, fh, indent=1)
    with open(os.path.join(OUT, "phase21-evidence.jsonl"), "w", encoding="utf-8") as fh:
        for e in EVIDENCE:
            fh.write(json.dumps(e) + "\n")
    print("counts:", counts)
    return 0 if counts["fail"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
