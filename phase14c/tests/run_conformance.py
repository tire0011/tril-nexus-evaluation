#!/usr/bin/env python3
"""Phase 14C v0.1-draft protocol conformance runner (evaluator-side, local-only).

Tiers are kept strictly separate:
  TIER 1 syntax    - JSON Schema validation of fixtures (valid pass, negative
                     controls must fail). Uses the `jsonschema` standard
                     validator (Draft 2020-12). No custom learning algorithm.
  TIER 2 lifecycle - mock-transport invariants: replay, conflicting duplicates,
                     cross-arm isolation, wrong baseline/seed, save/reload
                     identity, read-only query hash, missing evidence,
                     unsupported capability, status taxonomy. The mock is a
                     TEST TRANSPORT ONLY - not native cognition, not simulated
                     learning.
  TIER 3 learner integrity - NOT RUN here: requires the native staged learner
                     adapter (not yet supplied by the maintainer). Listed as
                     proposed tests only; nothing is simulated.

Run:  python run_conformance.py     (writes ../results.json, ../evidence.jsonl)
"""
import json
import os
import sys

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMAS = os.path.join(ROOT, "schemas")
FIXVALID = os.path.join(ROOT, "fixtures", "valid")
FIXNEG = os.path.join(ROOT, "fixtures", "negative")
sys.path.insert(0, os.path.join(ROOT, "transport"))
from mock_transport import (MockContractTransport, FIXTURE_SESSION, FIXTURE_ARM_A,
                            FIXTURE_ARM_B, FIXTURE_SEED, FIXTURE_BASELINE,
                            FIXTURE_CORE, core_hash_for, PROTOCOL, VERSION)

OPS = ["reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"]

# negative fixture -> expected failure tier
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

results = []
evidence = []


def record(tier, name, status, detail=""):
    results.append({"tier": tier, "name": name, "status": status, "detail": detail})
    evidence.append({"tier": tier, "test": name, "status": status, "detail": detail})
    print("%-7s %-4s %s %s" % (tier, status, name, ("- " + detail) if detail else ""))


def load_registry():
    reg = Registry()
    for dirpath, _, files in os.walk(SCHEMAS):
        for f in files:
            if f.endswith(".json"):
                with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                    contents = json.load(fh)
                res = Resource.from_contents(contents, default_specification=DRAFT202012)
                reg = reg.with_resource(contents["$id"], res)
    return reg


def validator_for(reg, schema):
    return jsonschema.Draft202012Validator(schema, registry=reg)


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def env_fixture(name, **over):
    """Build a request envelope for lifecycle scenarios."""
    import uuid
    base = {
        "protocol": PROTOCOL, "version": VERSION,
        "request_id": uuid.uuid4().__str__().replace("-", "-"),
        "session_id": FIXTURE_SESSION, "arm_id": FIXTURE_ARM_A,
        "seed": FIXTURE_SEED,
        "budgets": {"max_teach_items": 280, "max_observe_items": 280,
                    "max_feedback_items": 280, "max_query_chars": 20000,
                    "max_wall_seconds": 3600},
    }
    base.update(over)
    return base


def main():
    reg = load_registry()
    op_schemas = {}
    for op in OPS:
        op_schemas[op] = load_json(os.path.join(SCHEMAS, "ops", op + ".schema.json"))

    # ---------------- TIER 1: syntax ----------------
    for f in sorted(os.listdir(FIXVALID)):
        req = load_json(os.path.join(FIXVALID, f))
        op = req["op"]
        errs = sorted(validator_for(reg, op_schemas[op]["request"]).iter_errors(req),
                      key=lambda e: e.path)
        record("syntax", "valid/" + f, "PASS" if not errs else "FAIL",
               "" if not errs else errs[0].message)

    for f in sorted(os.listdir(FIXNEG)):
        path = os.path.join(FIXNEG, f)
        obj = load_json(path)
        if f == "status_misattribution_response.json":
            errs = sorted(validator_for(reg, op_schemas["query"]["response"]).iter_errors(obj),
                          key=lambda e: e.path)
            ok = bool(errs)  # must FAIL validation
            record("syntax", "negative/" + f, "PASS" if ok else "FAIL",
                   "response-schema rejected misattributed status" if ok else "NOT rejected")
        else:
            op = obj["op"]
            errs = list(validator_for(reg, op_schemas[op]["request"]).iter_errors(obj))
            if f in SYNTAX_FAIL:
                ok = bool(errs)
                record("syntax", "negative/" + f, "PASS" if ok else "FAIL",
                       "rejected: " + errs[0].message if ok else "NOT rejected")
            else:
                ok = not errs
                record("syntax", "negative/" + f, "PASS" if ok else "FAIL",
                       "syntax-valid (leakage must be caught at lifecycle tier)"
                       if ok else errs[0].message)

    # ---------------- TIER 2: lifecycle (mock transport) ----------------
    t = MockContractTransport()

    def send(req):
        return t.handle(req)

    def check(name, cond, detail=""):
        record("lifecycle", name, "PASS" if cond else "FAIL", detail)

    # setup: reset + teach + observe in arm A
    r = send(load_json(os.path.join(FIXVALID, "reset.json")))
    check("reset_arm_A", r["transport_status"] == "ok" and r["learner_outcome"] == "accepted"
          and r["payload"]["core_hash"] == FIXTURE_CORE)
    r = send(load_json(os.path.join(FIXVALID, "teach.json")))
    check("teach_accepted_counts", r["learner_outcome"] == "accepted"
          and r["payload"]["offered"] == 2 and r["payload"]["consumed"] == 2,
          json.dumps(r["payload"]))
    r = send(load_json(os.path.join(FIXVALID, "observe.json")))
    check("observe_accepted", r["learner_outcome"] == "accepted" and r["payload"]["consumed"] == 1)

    # conflicting duplicate evidence
    r = send(load_json(os.path.join(FIXNEG, "conflicting_duplicate_evidence.json")))
    check("conflicting_duplicate_evidence", r["transport_status"] == "transport_error"
          and "conflicting duplicate" in r["payload"]["error_detail"])

    # feedback: valid + missing evidence
    r = send(load_json(os.path.join(FIXVALID, "feedback.json")))
    check("feedback_valid_linked", r["payload"]["consumed"] == 2 and r["payload"]["rejected"] == 0)
    r = send(load_json(os.path.join(FIXNEG, "missing_evidence_feedback.json")))
    check("missing_evidence_feedback", r["payload"]["consumed"] == 0
          and r["payload"]["rejected"] == 1)

    # query: read-only hash invariant
    q = load_json(os.path.join(FIXVALID, "query.json"))
    before = t._state_hash(FIXTURE_SESSION, FIXTURE_ARM_A)
    r = send(q)
    after = t._state_hash(FIXTURE_SESSION, FIXTURE_ARM_A)
    check("query_read_only_hash", r["learner_outcome"] == "accepted"
          and r["payload"]["read_only_confirmed"] is True
          and r["payload"]["state_hash_before"] == r["payload"]["state_hash_after"]
          and before == after,
          "state hash unchanged across query")

    # response schema conformance of a real response
    errs = list(validator_for(reg, op_schemas["query"]["response"]).iter_errors(r))
    check("query_response_schema", not errs, errs[0].message if errs else "")

    # semantic leakage in free text (schema-valid, lifecycle tripwire)
    r = send(load_json(os.path.join(FIXNEG, "query_text_carries_gold.json")))
    check("query_text_gold_tripwire", r["transport_status"] == "transport_error"
          and "gold" in r["payload"]["error_detail"])

    # replay detection
    rep = load_json(os.path.join(FIXNEG, "replay_request_id.json"))
    r1 = send(rep)
    r2 = send(load_json(os.path.join(FIXNEG, "replay_request_id.json")))
    check("replay_detected", r1["transport_status"] == "ok"
          and r2["transport_status"] == "transport_error"
          and "replayed" in r2["payload"]["error_detail"])

    # cross-arm isolation: arm B cannot reference arm A evidence
    r = send(load_json(os.path.join(FIXNEG, "cross_arm_state_leak.json")))
    check("cross_arm_isolation", r["transport_status"] == "transport_error"
          and "not legitimately available" in r["payload"]["error_detail"])

    # wrong baseline/seed
    r = send(load_json(os.path.join(FIXNEG, "wrong_seed_reset.json")))
    check("wrong_baseline_or_seed", r["transport_status"] == "transport_error"
          and "core hash mismatch" in r["payload"]["error_detail"])

    # save/reload identity
    r = send(load_json(os.path.join(FIXVALID, "save.json")))
    check("save_ok", r["learner_outcome"] == "accepted")
    snap = r["payload"]["snapshot_id"]
    rl = load_json(os.path.join(FIXVALID, "reload.json"))
    rl["payload"]["snapshot_id"] = snap
    r = send(rl)
    check("reload_same_arm_identity", r["learner_outcome"] == "accepted"
          and r["payload"]["identity_match"] is True)
    bad = load_json(os.path.join(FIXNEG, "save_reload_identity_mismatch.json"))
    bad["payload"]["snapshot_id"] = snap
    r = send(bad)
    check("reload_identity_mismatch", r["learner_outcome"] == "error"
          and r["payload"]["identity_match"] is False)

    # unsupported capability: separate transport without 'save'
    t2 = MockContractTransport(supported_ops={"reset", "query"})
    r = t2.handle(load_json(os.path.join(FIXVALID, "save.json")))
    check("unsupported_capability", r["transport_status"] == "ok"
          and r["learner_outcome"] == "unsupported")

    # status taxonomy separation: transport vs learner outcome are distinct fields
    ok = ("transport_status" in r and "learner_outcome" in r
          and r["transport_status"] == "ok" and r["learner_outcome"] == "unsupported")
    check("status_taxonomy_separate", ok)

    # inspect is diagnostic-only and non-mutating
    ins = load_json(os.path.join(FIXVALID, "inspect.json"))
    before = t._state_hash(FIXTURE_SESSION, FIXTURE_ARM_A)
    r = send(ins)
    after = t._state_hash(FIXTURE_SESSION, FIXTURE_ARM_A)
    check("inspect_diagnostic_only", r["payload"]["diagnostic_only"] is True
          and r["payload"]["state_hash_unchanged"] is True and before == after)

    # ---------------- TIER 3: learner integrity (proposed, NOT RUN) --------
    record("learner-integrity", "native_learner_integrity_tests", "SKIPPED",
           "Requires the native staged learner adapter requested from the maintainer "
           "(Discussion #6 #20951199/#20951927); not supplied, not simulated. Proposed: "
           "held-out transfer, false-accept on negative controls, justified abstention, "
           "contradictory-feedback revision, cold-restart retention, causal ablation.")

    # ---------------- write machine-readable outputs ----------------
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    skipped = sum(1 for r in results if r["status"] == "SKIPPED")
    out = {
        "phase": "14C",
        "protocol": PROTOCOL,
        "protocol_version": VERSION,
        "date_utc": "2026-12-31",
        "scope": "Evaluator-side draft protocol + conformance only. Mock transport is TEST "
                 "TRANSPORT ONLY (not native cognition, not simulated learning). No held-out "
                 "COGS gen/test, no exam gold, no upstream secrets accessed. Schemas are a "
                 "negotiable draft, not a final API.",
        "tiers": {
            "syntax": "JSON Schema (Draft 2020-12, jsonschema lib) validation of fixtures",
            "lifecycle": "mock-transport invariants (replay/isolation/read-only/identity/status)",
            "learner-integrity": "SKIPPED - needs native adapter; not simulated",
        },
        "counts": {"pass": passed, "fail": failed, "skipped": skipped,
                   "total": len(results)},
        "results": results,
        "caveat": "Schema validation enforces syntax/field structure only; it CANNOT detect "
                  "semantic leakage inside allowed free-text fields. One such case "
                  "(query_text_carries_gold) is syntax-valid and is caught only by the "
                  "lifecycle tripwire - documented as a procedural control.",
    }
    with open(os.path.join(ROOT, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    with open(os.path.join(ROOT, "evidence.jsonl"), "w", encoding="utf-8") as fh:
        for e in evidence:
            fh.write(json.dumps(e) + "\n")
    print("TOTAL: %d pass, %d fail, %d skipped of %d" % (passed, failed, skipped, len(results)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
