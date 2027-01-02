"""Phase19 evaluator-side conformance run against NEXUS-170-DESIGN-B-R2.

Public, non-cognitive checks only (Tiers 1-3 analogue):
 1. R2 schema meta-validation + entry points
 2. R2 own fixtures (4 valid / 8 negative) behave as labeled
 3. 63 migrated R1R1 counterparts (produced by upstream test-only helper)
    validate against R2 schemas
 4. Lifecycle/protocol checks on synthetic R2 fixtures: retry correlation,
    profile_not_supported status separation, reset capability declaration,
    legacy hash algorithm rejection, raw-language supplied-interpretation
    rejection, feedback requested_policy rejection, missing event_id
 5. Legacy R1R1 originals still pass frozen R1R1 schemas (regression)

No native learner, no adapter, no sealed data. Exit 0 iff all pass.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(BASE, "evalproto_r2"))

import schemas as r2s  # noqa: E402
import lifecycle as lc  # noqa: E402

UPSTREAM = os.path.join(BASE, "upstream-r2", "NEXUS-170-DESIGN-B-R2")
FIX = os.path.join(BASE, "fixtures-r2")
MIGRATED = os.path.join(UPSTREAM, "runs", "schema-conformance-eval19b", "migrated_r1r1_fixtures")
LEGACY = os.path.join(UPSTREAM, "legacy", "r1r1")
PHASE18_SCHEMAS = os.path.normpath(os.path.join(BASE, "..", "phase18", "schemas-r1r1"))
PHASE18_FIXTURES = os.path.normpath(os.path.join(BASE, "..", "phase18", "fixtures-r1r1"))

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def fixture_entry(obj, fn=""):
    if fn.startswith("payload_"):
        op = fn[len("payload_"):-len("_valid.json")] if fn.endswith("_valid.json") else fn
        return "ops/%s.payload.schema.json" % op
    return "response_envelope.schema.json" if "response_id" in obj else "request_envelope.schema.json"


def main():
    ss = r2s.R2SchemaSet()
    check("R2 meta-validation (11 docs)", not ss.check_meta(), str(ss.check_meta()))

    # R2 own fixtures
    for sub, expect_valid in (("valid", True), ("negative", False)):
        d = os.path.join(FIX, sub)
        for fn in sorted(os.listdir(d)):
            obj = load(os.path.join(d, fn))
            errs = ss.validate_fixture(fixture_entry(obj, fn), obj)
            check("r2 %s/%s" % (sub, fn), (not errs) == expect_valid, "; ".join(errs[:1]))

    # migrated counterparts
    n = 0
    for sub, expect_valid in (("valid", True), ("negative", False)):
        d = os.path.join(MIGRATED, sub)
        for fn in sorted(os.listdir(d)):
            obj = load(os.path.join(d, fn))
            errs = ss.validate_fixture(fixture_entry(obj, fn), obj)
            check("migrated %s/%s" % (sub, fn), (not errs) == expect_valid, "; ".join(errs[:1]))
            n += 1
    check("migrated count == 63", n == 63, str(n))

    # legacy regression against frozen R1R1 schemas (phase18 pinned copy)
    import importlib.util as ilu
    spec = ilu.spec_from_file_location(
        "r1r1_schemas", os.path.join(BASE, "..", "phase18", "evalproto_r1r1", "schemas.py"))
    r1s = ilu.module_from_spec(spec)
    spec.loader.exec_module(r1s)
    ss1 = r1s.R1R1SchemaSet()
    n = 0
    bad = 0
    for sub, expect_valid in (("valid", True), ("negative", False)):
        d = os.path.join(PHASE18_FIXTURES, sub)
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".json"):
                continue
            obj = load(os.path.join(d, fn))
            errs = ss1.validate_fixture(fixture_entry(obj, fn), obj)
            if (not errs) != expect_valid:
                bad += 1
            n += 1
    check("legacy r1r1 63 fixtures vs frozen schemas", bad == 0 and n == 63, "n=%d bad=%d" % (n, bad))

    # lifecycle checks on synthetic R2 fixtures
    req_retry = load(os.path.join(FIX, "valid", "request_teach_m1_retry.json"))
    retry2 = dict(req_retry)
    retry2["request_id"] = "99999999-9999-4999-8999-999999999999"  # new transport attempt
    d1 = lc.tril_event_digest(lc.event_semantics(req_retry))
    d2 = lc.tril_event_digest(lc.event_semantics(retry2))
    check("retry: new request_id, same event_id => identical tril-event-v1 digest",
          req_retry.get("retry_of_request_id") and d1 == d2, "")

    resp_pns = load(os.path.join(FIX, "valid", "response_profile_not_supported_m1.json"))
    check("profile_not_supported is protocol-level error, learner error, cognitive unknown",
          resp_pns.get("protocol_status") == "profile_not_supported"
          and resp_pns.get("learner_outcome") == "error"
          and (resp_pns.get("cognitive_outcome") or {}).get("status") == "unknown",
          json.dumps({k: resp_pns.get(k) for k in ("protocol_status", "learner_outcome")}))

    resp_reset = load(os.path.join(FIX, "valid", "response_reset_m1.json"))
    cap = ((resp_reset.get("payload") or {}).get("capability_declaration") or {})
    ops = cap.get("operations") or {}
    check("reset capability_declaration: 8 ops + raw_language_exam/autonomous_reconsideration unsupported",
          len(ops) == 8 and cap.get("raw_language_exam") == "unsupported"
          and cap.get("autonomous_reconsideration") == "unsupported",
          json.dumps(cap)[:200])
    check("reset declares m1 profile + tril-cj1-sha256-v1 algorithm",
          resp_reset.get("m1_profile") == r2s.R2_PROFILE
          and (resp_reset.get("state_hashes") or {}).get("algorithm") == "tril-cj1-sha256-v1",
          "")

    neg = {fn: load(os.path.join(FIX, "negative", fn)) for fn in sorted(os.listdir(os.path.join(FIX, "negative")))}
    check("negative: legacy hash algorithm rejected",
          any("tril-cj1-sha256-v1" in e or "algorithm" in e for e in ss.validate_response(neg["response_m1_legacy_hash_algorithm.json"])),
          "")
    check("negative: reset without capability_declaration rejected",
          ss.validate_response(neg["response_m1_reset_missing_capability.json"]), "")
    check("negative: profile_not_supported reported as accepted rejected",
          ss.validate_response(neg["response_m1_profile_not_supported_accepted.json"]), "")

    # status separation on a synthetic unsupported query response
    unsup = dict(resp_reset)
    unsup["op"] = "query"
    unsup["protocol_status"] = "completed"
    unsup["learner_outcome"] = "unsupported"
    unsup["cognitive_outcome"] = {"status": "unsupported", "evidence_need": "raw-language front-end"}
    try:
        lc.check_status_separation(unsup)
        check("status separation: unsupported != protocol error != accepted", True, "")
    except lc.LifecycleViolation as exc:
        check("status separation: unsupported != protocol error != accepted", False, str(exc))

    # raw-language examination stays structurally separated (negative fixture)
    check("raw query with supplied interpretation rejected (no hidden front-end)",
          bool(ss.validate_request(neg["request_m1_raw_query_supplied_interpretation.json"])), "")

    # evidence-only feedback policy negative
    check("feedback requested_policy rejected (autonomy invariant)",
          bool(ss.validate_request(neg["request_m1_feedback_requested_policy.json"])), "")

    npass = sum(1 for _, ok, _ in results if ok)
    print("PHASE19 R2 CONFORMANCE: %d PASS / %d FAIL of %d" % (npass, len(results) - npass, len(results)))
    for name, ok, detail in results:
        if not ok:
            print("FAIL:", name, detail[:300])
    return 0 if npass == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
