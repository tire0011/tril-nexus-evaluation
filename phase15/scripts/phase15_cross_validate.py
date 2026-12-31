#!/usr/bin/env python3
"""Phase 15 joint contract reconciliation - schema cross-validation harness.

DESIGN/REVIEW ONLY. Uses the standard `jsonschema` Draft 2020-12 validator
(jsonschema 4.25.1 + referencing), the same validator the Phase 14C evaluator
draft used. No custom cognitive implementation. No native TRIL code executed.

Compares:
  EVAL  = tire0011/tril-nexus-evaluation @ 0c8636b  (phase14c/schemas, v0.1-draft)
  UPST  = DragOOneD01/TRIL-Nexus @ 8af5dcd          (NEXUS-170-DESIGN-A/schemas, 0.2-proposed)

Writes evidence/phase15-schema-cross-validation.json and .jsonl next to repo root phase15/.
"""
import json, os, sys, hashlib

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

HERE = os.path.dirname(os.path.abspath(__file__))
P15 = os.path.dirname(HERE)
EVAL = os.path.join(P15, "eval-phase14-contract", "phase14c")
UPST = os.path.join(P15, "upstream-170-design-a", "NEXUS-170-DESIGN-A")
OUT_JSON = os.path.join(P15, "evidence", "phase15-schema-cross-validation.json")
OUT_JSONL = os.path.join(P15, "evidence", "phase15-schema-cross-validation.jsonl")

OPS = ["reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"]

# expected negative-fixture behavior, mirrored from phase14c/tests/run_conformance.py
SYNTAX_FAIL = {
    "unknown_field_teach.json", "query_with_gold_lf_field.json",
    "leakage_nested_context_blob.json", "invalid_request_id.json",
    "observe_with_annotation.json", "unsupported_inspect_internals.json",
    "surface_item_with_annotation.json", "status_misattribution_response.json",
}
LIFECYCLE = {
    "query_text_carries_gold.json", "replay_request_id.json",
    "conflicting_duplicate_evidence.json", "cross_arm_state_leak.json",
    "wrong_seed_reset.json", "save_reload_identity_mismatch.json",
    "missing_evidence_feedback.json",
}

records = []

def rec(part, name, status, detail=""):
    r = {"part": part, "name": name, "status": status, "detail": detail}
    records.append(r)
    print("%-28s %-4s %s %s" % (part, status, name, ("- " + detail[:160]) if detail else ""))
    return r

def load_json(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)

def build_registry(paths):
    reg = Registry()
    for p in paths:
        c = load_json(p)
        reg = reg.with_resource(c["$id"], Resource.from_contents(c, default_specification=DRAFT202012))
    return reg

def val(reg, schema):
    return jsonschema.Draft202012Validator(schema, registry=reg)

def errs_of(v, inst):
    return sorted(v.iter_errors(inst), key=lambda e: list(e.absolute_path))

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    # ---------- load schema sets ----------
    eval_defs = load_json(os.path.join(EVAL, "schemas", "common.defs.json"))
    eval_ops = {op: load_json(os.path.join(EVAL, "schemas", "ops", op + ".schema.json")) for op in OPS}
    up_req = load_json(os.path.join(UPST, "schemas", "request_envelope.schema.json"))
    up_resp = load_json(os.path.join(UPST, "schemas", "response_envelope.schema.json"))
    up_pay = load_json(os.path.join(UPST, "schemas", "payloads.schema.json"))

    eval_reg = build_registry([os.path.join(EVAL, "schemas", "common.defs.json")] +
                              [os.path.join(EVAL, "schemas", "ops", op + ".schema.json") for op in OPS])
    up_reg = build_registry([os.path.join(UPST, "schemas", "request_envelope.schema.json"),
                             os.path.join(UPST, "schemas", "response_envelope.schema.json"),
                             os.path.join(UPST, "schemas", "payloads.schema.json")])

    # ---------- 0. schema self-validation + provenance ----------
    for label, schema in [("eval/common.defs", eval_defs)] + [("eval/ops/" + op, eval_ops[op]) for op in OPS] + \
                          [("up/request_envelope", up_req), ("up/response_envelope", up_resp), ("up/payloads", up_pay)]:
        try:
            jsonschema.Draft202012Validator.check_schema(schema)
            rec("schema-selfcheck", label, "PASS", "valid Draft 2020-12 schema, $id=" + schema.get("$id", "?"))
        except Exception as e:
            rec("schema-selfcheck", label, "FAIL", str(e)[:200])

    src = {
        "eval_commit": "0c8636b0fd1715235963206beb5262ac98781ff6",
        "eval_branch": "research/phase14-contract-review (tip == pinned commit, no subsequent changes)",
        "up_commit": "8af5dcdc5e014924b52a9889bb3df8b45495b65d",
        "up_branch": "main (tip == pinned commit as of ls-remote; local tracking ref was stale at 06fea294)",
        "eval_schema_files_sha256": {os.path.relpath(os.path.join(dp, f), EVAL): sha256_file(os.path.join(dp, f))
                                     for dp, _, fs in os.walk(os.path.join(EVAL, "schemas")) for f in fs},
        "up_schema_files_sha256": {os.path.relpath(os.path.join(dp, f), UPST): sha256_file(os.path.join(dp, f))
                                   for dp, _, fs in os.walk(os.path.join(UPST, "schemas")) for f in fs},
    }

    # ---------- 1. reproduce evaluator tier-1 syntax results ----------
    fixv = os.path.join(EVAL, "fixtures", "valid")
    fixn = os.path.join(EVAL, "fixtures", "negative")
    for f in sorted(os.listdir(fixv)):
        req = load_json(os.path.join(fixv, f))
        op = req["op"]
        errs = errs_of(val(eval_reg, eval_ops[op]["request"]), req)
        rec("tier1-eval-self", "valid/" + f, "PASS" if not errs else "FAIL",
            "" if not errs else errs[0].message)
    for f in sorted(os.listdir(fixn)):
        obj = load_json(os.path.join(fixn, f))
        if f == "status_misattribution_response.json":
            errs = errs_of(val(eval_reg, eval_ops["query"]["response"]), obj)
            rec("tier1-eval-self", "negative/" + f, "PASS" if errs else "FAIL",
                "rejected by response schema" if errs else "NOT rejected: " + (errs[0].message if errs else ""))
            continue
        op = obj["op"]
        errs = errs_of(val(eval_reg, eval_ops[op]["request"]), obj)
        if f in SYNTAX_FAIL:
            rec("tier1-eval-self", "negative/" + f, "PASS" if errs else "FAIL",
                ("rejected: " + errs[0].message) if errs else "NOT rejected")
        else:
            rec("tier1-eval-self", "negative/" + f, "PASS" if not errs else "FAIL",
                "syntax-valid (lifecycle-tier control)" if not errs else errs[0].message)

    # ---------- 2. cross: evaluator fixtures vs upstream 0.2-proposed request envelope ----------
    for f in sorted(os.listdir(fixv)):
        req = load_json(os.path.join(fixv, f))
        errs = errs_of(val(up_reg, up_req), req)
        rec("cross-eval-req-vs-upstream", "valid/" + f, "FAIL-AS-EXPECTED" if errs else "UNEXPECTED-PASS",
            ("first error: " + errs[0].message[:180] + " @ " + "/".join(map(str, errs[0].absolute_path)))
            if errs else "evaluator fixture unexpectedly validates against upstream 0.2-proposed")

    # ---------- 3. synthesize upstream-valid requests per op; check both sets ----------
    H = "ab" * 32
    def up_envelope(op, payload):
        return {
            "schema_version": "tril-educational-interface/0.2-proposed",
            "event_id": "evt-" + op + "-0001",
            "operation": op,
            "architecture_baseline": {"identifier": "TRIL-Nexus-post-math-baseline",
                                      "core_hashes": {"hrl_checkpoint": H, "nexus010_core": H}},
            "experiment_id": "exp-phase15-synthetic",
            "learner_id": "learner-synthetic-01",
            "run_id": "run-synthetic-01",
            "seed": 20261231,
            "resource_budget": {"max_steps": 1000, "max_wall_ms": 60000, "max_hrl_calls": 100,
                                "max_candidate_evaluations": 100, "max_evidence_items": 280},
            "payload": payload,
        }
    evref = {"evidence_id": "ev-synthetic-1", "kind": "public_reference", "scope": "public_curriculum",
             "content_sha256": H, "offered_event_id": "evt-x"}
    up_payloads = {
        "reset": {"mode": "fresh", "preserve_frozen_artifacts": True,
                  "declared_initial_baselines": {k: H for k in ["L", "W", "P", "C", "S", "TIER4", "R12"]}},
        "teach": {"curriculum_track": "supervised_form_meaning",
                  "examples": [{"example_id": "ex-1", "stage": "W", "observed_form": "cat",
                                "target": {"concept": "CAT"}, "evidence_refs": [evref]}]},
        "observe": {"observations": [{"observation_id": "ob-1", "before": {"a": 1}, "after": {"a": 2}}],
                    "offered_evidence_refs": [evref]},
        "feedback": {"feedback_id": "fb-1",
                     "previous_commitment": {"previous_event_id": "evt-ob-0001", "commitment_ref": "schema:1"},
                     "feedback_kind": "correction",
                     "public_evidence_refs": [dict(evref, kind="corrective_feedback", scope="public_observation")]},
        "query": {"query_id": "q-1", "query_kind": "raw_english_examination", "mode": "examination",
                  "utterance": "What does the cat do?", "evidence_refs": []},
        "save": {"snapshot_id": "snap-synthetic-1", "components": ["L", "W", "P", "C", "S", "TIER4", "R12"]},
        "reload": {"snapshot_id": "snap-synthetic-1", "verify_hashes": True, "cold_process": True},
        "inspect": {"scope": "state_summary", "diagnostic_only": True, "include_hashes": True},
    }
    for op in OPS:
        req = up_envelope(op, up_payloads[op])
        errs = errs_of(val(up_reg, up_req), req)
        rec("upstream-synthetic-self", op, "PASS" if not errs else "FAIL",
            "" if not errs else errs[0].message[:200])
        # same document against the evaluator op schema
        errs2 = errs_of(val(eval_reg, eval_ops[op]["request"]), req)
        rec("cross-upstream-req-vs-eval", op, "FAIL-AS-EXPECTED" if errs2 else "UNEXPECTED-PASS",
            ("first error: " + errs2[0].message[:180] + " @ " + "/".join(map(str, errs2[0].absolute_path)))
            if errs2 else "upstream-shaped request unexpectedly validates against evaluator 0.1-draft")

    # ---------- 4. response envelopes ----------
    up_response = {
        "schema_version": "tril-educational-interface/0.2-proposed",
        "response_id": "resp-1", "request_event_id": "evt-query-0001", "operation": "query",
        "architecture_baseline": {"identifier": "TRIL-Nexus-post-math-baseline", "core_hashes": {"hrl": H}},
        "experiment_id": "exp-phase15-synthetic", "learner_id": "learner-synthetic-01", "run_id": "run-synthetic-01",
        "protocol_status": "completed",
        "cognitive_outcome": {"status": "answer", "answer": "synthetic placeholder", "evidence_need": [],
                              "evidence_refs": [], "uncertainty": {"level": "none", "notes": None}},
        "state_hashes": {"algorithm": "sha256-canonical-json-proposed", "before": H, "after": H},
        "consumed_evidence_refs": [],
        "resource_consumption": {"steps": 1, "hrl_calls": 0, "candidate_evaluations": 0,
                                 "wall_ms": 1.0, "evidence_items_consumed": 0},
        "examination_mode": {"is_examination": True, "state_mutation_allowed": False, "mutations_observed": False},
    }
    errs = errs_of(val(up_reg, up_resp), up_response)
    rec("upstream-response-self", "query-answer", "PASS" if not errs else "FAIL",
        "" if not errs else errs[0].message[:200])
    errs2 = errs_of(val(eval_reg, eval_ops["query"]["response"]), up_response)
    rec("cross-upstream-resp-vs-eval", "query-answer", "FAIL-AS-EXPECTED" if errs2 else "UNEXPECTED-PASS",
        ("first error: " + errs2[0].message[:180]) if errs2 else "unexpectedly validates")

    # ---------- 5. per-op envelope/payload required-field matrix (mechanical, from schemas) ----------
    def req_fields_eval(op):
        s = eval_ops[op]["request"]
        base = s["allOf"][0]["$ref"].split("#")[0]
        env_req = eval_defs["$defs"]["request_envelope"]["required"]
        pay_req = s["allOf"][1]["properties"]["payload"].get("required", [])
        return {"envelope_required": env_req, "payload_required": pay_req}
    def req_fields_up(op):
        pay = up_pay["$defs"][op + "Payload"]
        return {"envelope_required": up_req["required"], "payload_required": pay.get("required", [])}
    matrix = {}
    for op in OPS:
        matrix[op] = {"eval": req_fields_eval(op), "upstream": req_fields_up(op)}
    rec("field-matrix", "per-op required fields extracted", "DONE",
        "see compatibility-map section; machine-readable copy in JSON output")

    # ---------- write outputs ----------
    counts = {}
    for r in records:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    out = {
        "phase": "15-joint-contract-reconciliation",
        "purpose": "DESIGN ONLY cross-validation of two proposed educational-interface schema sets with the existing jsonschema Draft 2020-12 validator. No native code executed; no conformance of any implementation claimed; mock behavior is not native capability.",
        "validator": {"library": "jsonschema", "version": jsonschema.__version__ if hasattr(jsonschema, "__version__") else "4.25.1",
                      "spec": "Draft 2020-12", "python": sys.version.split()[0]},
        "pinned_sources": src,
        "counts": counts,
        "records": records,
        "field_matrix": matrix,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    with open(OUT_JSONL, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")
    print("WROTE", OUT_JSON)
    print("WROTE", OUT_JSONL)
    print("COUNTS", counts)

if __name__ == "__main__":
    main()
