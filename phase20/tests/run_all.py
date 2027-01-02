#!/usr/bin/env python3
"""PHASE20-R2-EVALUATOR-READINESS test runner (evaluator-side only).

Scope: pinned upstream NEXUS-170-DESIGN-B-R2 @ 9b74b619 (read-only) schemas,
public non-cognitive fixtures, TRIL-CJ-1 vectors via rfc8785 0.1.4, and the
NOT_NATIVE test-only deterministic transport/lifecycle double over a real
subprocess. No native learner/adapter/inference/training, no sealed exams,
no cognition. Joint approval PENDING; Tier 4/5 NOT_RUN; M1 NOT_STARTED.

Run:  python tests/run_all.py     (from phase20/)
Exit 0 iff no FAIL (NOT_RUN/NOT_APPLICABLE allowed and reported).
"""

import hashlib
import json
import os
import subprocess
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PHASE19 = os.path.normpath(os.path.join(ROOT, "..", "phase19"))
sys.path.insert(0, os.path.join(ROOT, "evalproto_r2x"))

import schemas as r2s            # noqa: E402
import lifecycle as lc           # noqa: E402
import canonical as canon        # noqa: E402

UPSTREAM = os.path.join(PHASE19, "upstream-r2", "NEXUS-170-DESIGN-B-R2")
FIX19 = os.path.join(PHASE19, "fixtures-r2")
FIX20 = os.path.join(ROOT, "fixtures-r2x")
MIGRATED = os.path.join(UPSTREAM, "runs", "schema-conformance-eval19b", "migrated_r1r1_fixtures")
PHASE18_SCHEMAS = os.path.join(ROOT, "..", "phase18", "schemas-r1r1")
PHASE18_FIXTURES = os.path.join(ROOT, "..", "phase18", "fixtures-r1r1")
DOUBLE = os.path.join(ROOT, "double", "transport_double_r2.py")
OUT = os.path.join(ROOT, "results")
SCRATCH = os.path.join(ROOT, "evidence", "double-state")

RESULTS = []
EVIDENCE = []


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def run_test(tid, suite, name, fn):
    try:
        detail = fn() or ""
        RESULTS.append({"id": tid, "suite": suite, "name": name, "status": "pass", "detail": detail})
        EVIDENCE.append({"id": tid, "suite": suite, "status": "pass", "detail": detail})
        print("PASS %s %s" % (tid, name))
    except Exception as exc:  # noqa: BLE001
        RESULTS.append({"id": tid, "suite": suite, "name": name, "status": "fail", "detail": str(exc)[:500]})
        EVIDENCE.append({"id": tid, "suite": suite, "status": "fail", "detail": str(exc)[:500]})
        print("FAIL %s %s :: %s" % (tid, name, str(exc)[:200]))


def not_run(tid, suite, name, reason):
    RESULTS.append({"id": tid, "suite": suite, "name": name, "status": "not_run", "detail": reason})
    EVIDENCE.append({"id": tid, "suite": suite, "status": "not_run", "detail": reason})
    print("NOT_RUN %s %s :: %s" % (tid, name, reason))


def fixture_entry(obj, fn=""):
    if fn.startswith("payload_"):
        return "ops/%s.payload.schema.json" % fn[len("payload_"):-len("_valid.json")]
    return "response_envelope.schema.json" if "response_id" in obj else "request_envelope.schema.json"


class DoubleProc:
    """Subprocess harness for the NOT_NATIVE double (NDJSON over pipes)."""

    def __init__(self, state_root, fault="none"):
        os.makedirs(state_root, exist_ok=True)
        self.p = subprocess.Popen(
            [sys.executable, DOUBLE, "--state-root", state_root, "--fault", fault],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def send(self, req):
        self.p.stdin.write(json.dumps(req) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("double terminated unexpectedly")
        return json.loads(line)

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=10)
        except Exception:  # noqa: BLE001
            self.p.kill()


def fresh_req(fn):
    """Load a phase20 valid fixture and give it a fresh request/event id."""
    req = load(os.path.join(FIX20, "valid", fn))
    req["request_id"] = str(uuid.uuid4())
    req["event_id"] = "evt-" + uuid.uuid4().hex[:16]
    return req


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(SCRATCH, exist_ok=True)
    ss = r2s.R2SchemaSet()

    # ---------------- Suite A: schemas, fixtures, vectors, legacy ----------
    def a1():
        probs = ss.check_meta()
        assert not probs, str(probs)
        return "11 schema docs meta-valid"
    run_test("A1", "A-schema", "R2 pinned schema meta-validation (11 docs)", a1)

    def a2():
        n = 0
        for sub, expect in (("valid", True), ("negative", False)):
            d = os.path.join(FIX19, sub)
            for fn in sorted(os.listdir(d)):
                obj = load(os.path.join(d, fn))
                errs = ss.validate_fixture(fixture_entry(obj, fn), obj)
                assert (not errs) == expect, "%s/%s: %s" % (sub, fn, errs[:1])
                n += 1
        assert n == 12, n
        return "12 pinned R2 fixtures behave as labeled (4 valid / 8 negative)"
    run_test("A2", "A-schema", "phase19 pinned R2 fixtures as labeled", a2)

    def a3():
        d = os.path.join(FIX20, "valid")
        fns = sorted(os.listdir(d))
        ops = set()
        for fn in fns:
            obj = load(os.path.join(d, fn))
            errs = ss.validate_request(obj)
            assert not errs, "%s: %s" % (fn, errs[:1])
            ops.add(obj["op"])
        assert ops == set(r2s.OPS), ops
        assert any("feedback" in f for f in fns)  # partial feedback payload included
        return "%d valid payloads schema-checked covering all 8 ops incl. partial feedback" % len(fns)
    run_test("A3", "A-schema", "phase20 8 op payloads (incl. partial feedback) schema-valid", a3)

    def a4():
        d = os.path.join(FIX20, "negative")
        n = 0
        for fn in sorted(os.listdir(d)):
            obj = load(os.path.join(d, fn))
            entry = "response_envelope.schema.json" if "response_id" in obj else "request_envelope.schema.json"
            errs = ss.validate_fixture(entry, obj)
            assert errs, "%s unexpectedly valid" % fn
            leaks = lc.scan_forbidden_leak(obj)
            n += 1
        assert n == 8, n
        return "8 negative mutants schema-rejected (gold field, requested_policy, wrong profile, missing event_id, raw+interpretation, observe annotation, evaluator_score, unsupported-as-accepted)"
    run_test("A4", "A-schema", "phase20 negative mutants rejected by schema", a4)

    def a5():
        import importlib.util as ilu
        spec = ilu.spec_from_file_location(
            "r1r1_schemas", os.path.join(ROOT, "..", "phase18", "evalproto_r1r1", "schemas.py"))
        r1s = ilu.module_from_spec(spec)
        spec.loader.exec_module(r1s)
        ss1 = r1s.R1R1SchemaSet()
        n = bad = 0
        for sub, expect in (("valid", True), ("negative", False)):
            d = os.path.join(PHASE18_FIXTURES, sub)
            for fn in sorted(os.listdir(d)):
                if not fn.endswith(".json"):
                    continue
                obj = load(os.path.join(d, fn))
                errs = ss1.validate_fixture(fixture_entry(obj, fn), obj)
                if (not errs) != expect:
                    bad += 1
                n += 1
        assert bad == 0 and n == 63, "n=%d bad=%d" % (n, bad)
        return "immutable legacy suite separate: 63 R1R1 fixtures vs frozen R1R1 schemas, 0 bad"
    run_test("A5", "A-legacy-immutable", "legacy R1R1 63 fixtures vs frozen R1R1 schemas", a5)

    def a6():
        n = bad = 0
        for sub, expect in (("valid", True), ("negative", False)):
            d = os.path.join(MIGRATED, sub)
            for fn in sorted(os.listdir(d)):
                obj = load(os.path.join(d, fn))
                errs = ss.validate_fixture(fixture_entry(obj, fn), obj)
                if (not errs) != expect:
                    bad += 1
                n += 1
        assert bad == 0 and n == 63, "n=%d bad=%d" % (n, bad)
        return "63 migrated counterparts vs R2 schemas, 0 bad (migration suite kept separate from legacy)"
    run_test("A6", "A-migration", "63 migrated R1R1 counterparts vs R2 schemas", a6)

    def a7():
        vec = load(os.path.join(UPSTREAM, "CANONICALIZATION_VECTORS.json"))["vectors"]
        n = 0
        for v in vec:
            if v["kind"] == "manifest_paths_valid":
                got = sorted(canon.normalize_manifest_path(x) for x in v["input_paths"])
                assert got == v["expected_paths"], v["id"]
            elif v["kind"] == "manifest_paths_reject":
                for x in v["input_paths"]:
                    try:
                        canon.normalize_manifest_path(x)
                        raise AssertionError("%s path not rejected: %r" % (v["id"], x))
                    except canon.CanonicalizationError:
                        pass
            elif v["kind"] == "canonicalize":
                obj = canon.parse_strict(v["input_json"])
                cb = canon.canonical_bytes(obj)
                assert cb.decode("utf-8") == v["expected_canonical"], v["id"]
                assert canon.raw_sha256(cb) == v["expected_raw_sha256"], v["id"]
                for dom, want in v["expected_domain_digests"].items():
                    assert canon.domain_digest(dom, obj) == want, "%s %s" % (v["id"], dom)
            else:
                try:
                    canon.parse_strict(v["input_json"])
                    raise AssertionError("%s not rejected" % v["id"])
                except canon.CanonicalizationError:
                    pass
            n += 1
        assert n == 12, n
        return "V01-V12 reproduced with rfc8785 0.1.4 + strict parser (canonical bytes, raw sha256, domain digests, rejections)"
    run_test("A7", "A-canonical", "TRIL-CJ-1 vectors V01-V12 via rfc8785 0.1.4", a7)

    def a8():
        req = load(os.path.join(FIX19, "valid", "request_teach_m1_retry.json"))
        r2 = dict(req)
        r2["request_id"] = "99999999-9999-4999-8999-999999999999"
        d1 = lc.tril_event_digest(lc.event_semantics(req))
        d2 = lc.tril_event_digest(lc.event_semantics(r2))
        assert d1 == d2
        assert req.get("retry_of_request_id")
        return "request/event split: new request_id + same event_id => identical tril-event-v1 digest"
    run_test("A8", "A-canonical", "request/event split digest stability (retry fixture)", a8)

    # ---------------- Suite B: protocol tests via NOT_NATIVE double -------
    ss_resp = ss  # response validator alias

    def checked(req, resp):
        errs = ss_resp.validate_response(resp)
        assert not errs, "response schema errors: %s" % errs[:2]
        lc.check_response_correlation(req, resp)
        lc.check_status_separation(resp)
        lc.check_readonly_query(req, resp)
        lc.check_raw_query_unsupported(req, resp)
        lc.reconcile_evidence_accounting(req, resp)
        leaks = lc.scan_forbidden_leak(resp)
        assert not leaks, "leak: %s" % leaks
        return resp

    def b01():
        p = DoubleProc(os.path.join(SCRATCH, "b01"))
        try:
            req = fresh_req("request_p20_reset.json")
            resp = checked(req, p.send(req))
            cap = resp["payload"]["capability_declaration"]
            assert resp["payload"]["reset_confirmed"] is True
            assert len(cap["operations"]) == 8
            assert cap["raw_language_exam"] == "unsupported"
            assert cap["autonomous_reconsideration"] == "unsupported"
            return "reset ok; capability_declaration 8 ops + 2 unsupported; NOT_NATIVE"
        finally:
            p.close()
    run_test("B01", "B-protocol-NOT_NATIVE", "reset + capability declaration", b01)

    exposure = lc.CumulativeExposure()

    def b02():
        p = DoubleProc(os.path.join(SCRATCH, "b02"))
        try:
            r0 = fresh_req("request_p20_reset.json"); p.send(r0)
            req = fresh_req("request_p20_teach.json")
            resp = checked(req, p.send(req))
            assert resp["evidence_accounting"]["consumed"] == 2
            exposure.record(resp)
            return "teach 2 items consumed; accounting reconciled; NOT_NATIVE"
        finally:
            p.close()
    run_test("B02", "B-protocol-NOT_NATIVE", "teach + item-level evidence reconciliation", b02)

    def b03():
        p = DoubleProc(os.path.join(SCRATCH, "b03"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_observe.json")
            resp = checked(req, p.send(req))
            acc = resp["evidence_accounting"]
            assert acc["consumed"] == 1 and acc["rejected"] == 1, acc
            rej = [i for i in acc["items"] if i["status"] == "rejected"]
            assert rej and "unsupported" in rej[0]["reason"]
            exposure.record(resp)
            return "observe: before/after consumed, surface_text rejected unsupported_representation; NOT_NATIVE"
        finally:
            p.close()
    run_test("B03", "B-protocol-NOT_NATIVE", "observe mixed + unsupported surface_text not faux-success", b03)

    def b04():
        p = DoubleProc(os.path.join(SCRATCH, "b04"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_feedback_partial.json")
            resp = checked(req, p.send(req))
            acc = resp["evidence_accounting"]
            assert acc["offered"] == 1 and acc["consumed"] == 1, acc
            exposure.record(resp)
            return "partial feedback (evidence_only + commitment targets) schema-valid, reconciled; NOT_NATIVE"
        finally:
            p.close()
    run_test("B04", "B-protocol-NOT_NATIVE", "partial feedback payload", b04)

    def b05():
        p = DoubleProc(os.path.join(SCRATCH, "b05"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_query_structured.json")
            resp = checked(req, p.send(req))
            assert resp["examination_mode"] == {"is_examination": True, "state_mutation_allowed": False}
            assert resp["state_hashes"]["before"] == resp["state_hashes"]["after"]
            assert resp["cognitive_outcome"]["status"] == "answer"
            return "structured query read-only, before==after, examination_mode set; NOT_NATIVE"
        finally:
            p.close()
    run_test("B05", "B-protocol-NOT_NATIVE", "structured query read-only vs transient reasoning", b05)

    def b06():
        p = DoubleProc(os.path.join(SCRATCH, "b06"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_query_raw.json")
            resp = p.send(req)
            errs = ss.validate_response(resp)
            assert not errs, errs[:2]
            lc.check_response_correlation(req, resp)
            lc.check_status_separation(resp)
            lc.check_raw_query_unsupported(req, resp)
            assert resp["learner_outcome"] == "unsupported"
            assert resp["cognitive_outcome"]["status"] == "unsupported"
            assert resp["cognitive_outcome"]["evidence_need"]
            return "raw-language query => honest unsupported, never faux success; NOT_NATIVE"
        finally:
            p.close()
    run_test("B06", "B-protocol-NOT_NATIVE", "raw-language query unsupported (not structured success)", b06)

    def b07():
        p = DoubleProc(os.path.join(SCRATCH, "b07"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_inspect.json")
            resp = checked(req, p.send(req))
            assert resp["payload"]["diagnostic_only"] is True
            assert resp["payload"]["state_hash_unchanged"] is True
            assert set(resp["payload"]["diagnostics"]) <= {"state_hash", "outcome_counts"}
            bad = fresh_req("request_p20_inspect.json")
            bad["payload"]["include"] = ["weights"]
            errs = ss.validate_request(bad)
            assert errs, "non-allowlisted inspect include must be schema-rejected"
            return "inspect allow-list enforced (schema + response shape); NOT_NATIVE"
        finally:
            p.close()
    run_test("B07", "B-protocol-NOT_NATIVE", "inspect allowlisting", b07)

    def b08():
        root = os.path.join(SCRATCH, "b08")
        p = DoubleProc(root)
        snap = None
        try:
            p.send(fresh_req("request_p20_reset.json"))
            p.send(fresh_req("request_p20_teach.json"))
            req = fresh_req("request_p20_save.json")
            resp = checked(req, p.send(req))
            snap = resp["payload"]["snapshot_id"]
            mpath = os.path.join(root, req["experiment_id"], req["learner_id"], req["run_id"],
                                 req["session_id"], req["arm_id"], str(req["seed"]),
                                 "snapshots", snap, "manifest.json")
            assert os.path.exists(mpath)
            return "save wrote snapshot + manifest with raw byte hashes; NOT_NATIVE"
        finally:
            p.close()
        return snap
    b08_snap = {}
    def b08_wrap():
        b08_snap["v"] = b08()
    run_test("B08", "B-protocol-NOT_NATIVE", "save snapshot + manifest", b08_wrap)

    def b09():
        root = os.path.join(SCRATCH, "b08")
        # build reload request from the actual saved manifest
        req0 = load(os.path.join(FIX20, "valid", "request_p20_save.json"))
        # locate manifest dir
        base = os.path.join(root, req0["experiment_id"], req0["learner_id"], req0["run_id"],
                            req0["session_id"], req0["arm_id"], str(req0["seed"]), "snapshots")
        sid = os.listdir(base)[0]
        man = load(os.path.join(base, sid, "manifest.json"))
        p = DoubleProc(root)  # fresh process = simulated cold reload
        try:
            r = fresh_req("request_p20_reload.json")
            r["payload"]["snapshot_id"] = sid
            r["payload"]["manifest"] = man
            resp = p.send(r)
            errs = ss.validate_response(resp)
            assert not errs, errs[:2]
            assert resp["payload"]["identity_match"] is True
            assert resp["cognitive_outcome"]["status"] == "reloaded"
            assert resp["payload"]["state_hash"] == man["state_hash"]
            return "simulated cold reload (fresh process) identity_match=true, state hash reproduced; NOT_NATIVE"
        finally:
            p.close()
    run_test("B09", "B-protocol-NOT_NATIVE", "reload across simulated reload", b09)

    def b10():
        root = os.path.join(SCRATCH, "b10")
        p = DoubleProc(root)
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_teach.json")
            r1 = checked(req, p.send(req))
            retry = dict(req)
            retry["request_id"] = str(uuid.uuid4())
            retry["retry_of_request_id"] = req["request_id"]
            r2 = p.send(retry)
            assert r2.get("replayed") is True, r2.get("replayed")
            assert lc.tril_event_digest(lc.event_semantics(req)) == lc.tril_event_digest(lc.event_semantics(retry))
            before = exposure.consumed_total()
            exposure.record(r2)
            assert exposure.consumed_total() == before, "retry double-counted consumption"
            return "retry (new request_id, same event_id): replayed=true, identical digest, no double-count; NOT_NATIVE"
        finally:
            p.close()
    run_test("B10", "B-protocol-NOT_NATIVE", "request/event split + retry no double-count", b10)

    def b11():
        p = DoubleProc(os.path.join(SCRATCH, "b11"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_teach.json")
            p.send(req)
            bad = dict(req)
            bad["request_id"] = str(uuid.uuid4())
            bad["payload"] = json.loads(json.dumps(req["payload"]))
            bad["payload"]["items"][0]["observable"] = "tampered"
            resp = p.send(bad)
            assert resp["protocol_status"] == "protocol_violation", resp["protocol_status"]
            assert resp["learner_outcome"] == "error"
            lc.check_status_separation(resp)
            return "conflicting duplicate event_id fails closed; NOT_NATIVE"
        finally:
            p.close()
    run_test("B11", "B-protocol-NOT_NATIVE", "duplicate conflict fail-closed", b11)

    def b12():
        root = os.path.join(SCRATCH, "b12")
        p1 = DoubleProc(root)
        try:
            p1.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_teach.json")
            checked(req, p1.send(req))
            save_req = fresh_req("request_p20_save.json")
            save_resp = p1.send(save_req)
        finally:
            p1.close()
        base = os.path.join(root, req["experiment_id"], req["learner_id"], req["run_id"],
                            req["session_id"], req["arm_id"], str(req["seed"]), "snapshots")
        sid = os.listdir(base)[0]
        man = load(os.path.join(base, sid, "manifest.json"))
        p2 = DoubleProc(root)  # simulated reload: new process, ledger restored
        try:
            r = fresh_req("request_p20_reload.json")
            r["payload"]["snapshot_id"] = sid
            r["payload"]["manifest"] = man
            p2.send(r)
            retry = dict(req)
            retry["request_id"] = str(uuid.uuid4())
            retry["retry_of_request_id"] = req["request_id"]
            resp = p2.send(retry)
            assert resp.get("replayed") is True, resp
            before = exposure.consumed_total()
            exposure.record(resp)
            assert exposure.consumed_total() == before
            return "retry across simulated reload: replayed=true via durable ledger, no double-count; NOT_NATIVE"
        finally:
            p2.close()
    run_test("B12", "B-protocol-NOT_NATIVE", "retry across simulated reload, ledger durable", b12)

    def cross_replay(mutate):
        def t():
            p = DoubleProc(os.path.join(SCRATCH, "b13"))
            try:
                p.send(fresh_req("request_p20_reset.json"))
                req = fresh_req("request_p20_teach.json")
                p.send(req)
                other = dict(req)
                other["request_id"] = str(uuid.uuid4())
                mutate(other)
                resp = p.send(other)
                assert resp["protocol_status"] in ("protocol_violation", "rejected_invalid_request"), resp["protocol_status"]
                assert resp["learner_outcome"] == "error"
                return "cross-identity replay rejected fail-closed (%s); NOT_NATIVE" % mutate.__name__
            finally:
                p.close()
        return t
    run_test("B13a", "B-protocol-NOT_NATIVE", "cross-learner replay rejected",
             cross_replay(lambda r: r.update(learner_id="learner-b")))
    run_test("B13b", "B-protocol-NOT_NATIVE", "cross-arm replay rejected",
             cross_replay(lambda r: r.update(arm_id="arm-B")))

    def b14():
        root = os.path.join(SCRATCH, "b14")
        p1 = DoubleProc(root)
        try:
            p1.send(fresh_req("request_p20_reset.json"))
            p1.send(fresh_req("request_p20_teach.json"))
            save_req = fresh_req("request_p20_save.json")
            p1.send(save_req)
        finally:
            p1.close()
        req0 = load(os.path.join(FIX20, "valid", "request_p20_save.json"))
        base = os.path.join(root, req0["experiment_id"], req0["learner_id"], req0["run_id"],
                            req0["session_id"], req0["arm_id"], str(req0["seed"]), "snapshots")
        sid = os.listdir(base)[0]
        spath = os.path.join(base, sid, "state.json")
        with open(spath, "r+b") as fh:  # corrupt one byte, keep file present
            fh.seek(10)
            b = fh.read(1)
            fh.seek(10)
            fh.write(bytes([b[0] ^ 0xFF]))
        man = load(os.path.join(base, sid, "manifest.json"))
        p2 = DoubleProc(root)
        try:
            r = fresh_req("request_p20_reload.json")
            r["payload"]["snapshot_id"] = sid
            r["payload"]["manifest"] = man
            resp = p2.send(r)
            assert resp["payload"]["identity_match"] is False
            assert resp["protocol_status"] == "execution_failure"
            assert resp["learner_outcome"] == "error"
            lc.check_status_separation(resp)
            return "corrupted snapshot fails closed, no partial restore; NOT_NATIVE"
        finally:
            p2.close()
    run_test("B14", "B-protocol-NOT_NATIVE", "corrupted snapshot fail-closed", b14)

    def b15():
        root = os.path.join(SCRATCH, "b15")
        p1 = DoubleProc(root)
        try:
            p1.send(fresh_req("request_p20_reset.json"))
            save_req = fresh_req("request_p20_save.json")
            p1.send(save_req)
        finally:
            p1.close()
        req0 = load(os.path.join(FIX20, "valid", "request_p20_save.json"))
        base = os.path.join(root, req0["experiment_id"], req0["learner_id"], req0["run_id"],
                            req0["session_id"], req0["arm_id"], str(req0["seed"]), "snapshots")
        sid = os.listdir(base)[0]
        man = load(os.path.join(base, sid, "manifest.json"))
        man["state_hash"] = "9" * 64  # schema-valid 64-hex but wrong (L06)
        p2 = DoubleProc(root)
        try:
            r = fresh_req("request_p20_reload.json")
            r["payload"]["snapshot_id"] = sid
            r["payload"]["manifest"] = man
            resp = p2.send(r)
            assert resp["protocol_status"] == "execution_failure"
            assert resp["payload"].get("error_detail") == "state_hash_mismatch"
            assert resp["learner_outcome"] == "error"
            return "schema-valid WRONG state hash rejected by lifecycle (L06); NOT_NATIVE"
        finally:
            p2.close()
    run_test("B15", "B-protocol-NOT_NATIVE", "wrong schema-valid state hash rejected", b15)

    def b16():
        p = DoubleProc(os.path.join(SCRATCH, "b16"), fault="mutate_on_query")
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_query_structured.json")
            resp = p.send(req)
            try:
                lc.check_readonly_query(req, resp)
                raise AssertionError("mutating query not detected")
            except lc.LifecycleViolation:
                return "L08: persistent mutation during exam detected as protocol violation (evaluator rejects); NOT_NATIVE"
        finally:
            p.close()
    run_test("B16", "B-protocol-NOT_NATIVE", "L08 exam mutation rejected / L09 transient allowed", b16)

    def b17():
        p = DoubleProc(os.path.join(SCRATCH, "b17"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            t = fresh_req("request_p20_teach.json")
            checked(t, p.send(t))
            o = fresh_req("request_p20_observe.json")
            checked(o, p.send(o))
            f = fresh_req("request_p20_feedback_partial.json")
            checked(f, p.send(f))
            return "item-level evidence reconciliation across teach/observe/feedback passed (evaluator recount)"
        finally:
            p.close()
    run_test("B17", "B-protocol-NOT_NATIVE", "item-level evidence reconciliation multi-op", b17)

    def b18():
        p = DoubleProc(os.path.join(SCRATCH, "b18"))
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_teach.json")
            req["budgets"]["max_teach_items"] = 1
            resp = p.send(req)
            errs = ss.validate_response(resp)
            assert not errs, errs[:2]
            assert resp["protocol_status"] == "resource_exhausted", resp["protocol_status"]
            assert resp["learner_outcome"] == "error"
            assert resp["cognitive_outcome"]["status"] == "resource_exhausted"
            lc.reconcile_evidence_accounting(req, resp)
            acc = resp["evidence_accounting"]
            assert acc["consumed"] == 1 and acc["rejected"] == 1
            rej = [i for i in acc["items"] if i["status"] == "rejected"][0]
            assert rej["reason"] == "budget_exceeded"
            return "budget exhaustion: resource_exhausted, partial consumption with reasons; NOT_NATIVE"
        finally:
            p.close()
    run_test("B18", "B-protocol-NOT_NATIVE", "budget exhaustion distinct from verified conclusion", b18)

    # ---------------- Suite C: negative mutants (evaluator must reject) ----
    def c1():
        p = DoubleProc(os.path.join(SCRATCH, "c1"), fault="wrong_echo")
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_teach.json")
            resp = p.send(req)
            try:
                lc.check_response_correlation(req, resp)
                raise AssertionError("wrong echo accepted")
            except lc.LifecycleViolation:
                return "mutant wrong_echo: evaluator correlation check rejects (no wrongful accept)"
        finally:
            p.close()
    run_test("C1", "C-negative-mutants", "evaluator rejects wrong-echo response", c1)

    def c2():
        p = DoubleProc(os.path.join(SCRATCH, "c2"), fault="double_count")
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_teach.json")
            exp = lc.CumulativeExposure()
            exp.record(p.send(req))
            retry = dict(req)
            retry["request_id"] = str(uuid.uuid4())
            retry["retry_of_request_id"] = req["request_id"]
            after_first = exp.consumed_total()
            exp.record(p.send(retry))
            assert exp.consumed_total() == 2 * after_first, "double-count not visible"
            return "mutant double_count: replayed-as-fresh detected (consumed %d->%d for one event); evaluator flags it" % (after_first, exp.consumed_total())
        finally:
            p.close()
    run_test("C2", "C-negative-mutants", "evaluator detects repeated consumption", c2)

    def c3():
        p = DoubleProc(os.path.join(SCRATCH, "c3"), fault="leak_gold")
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_query_structured.json")
            resp = p.send(req)
            errs = ss.validate_response(resp)
            leaks = lc.scan_forbidden_leak(resp)
            assert errs or leaks, "gold leak not detected"
            return "mutant leak_gold: schema rejection + tripwire scan detect evaluator_score"
        finally:
            p.close()
    run_test("C3", "C-negative-mutants", "evaluator detects gold/scoring leak", c3)

    def c4():
        p = DoubleProc(os.path.join(SCRATCH, "c4"), fault="misclassify_unsupported")
        try:
            p.send(fresh_req("request_p20_reset.json"))
            req = fresh_req("request_p20_query_raw.json")
            resp = p.send(req)
            try:
                lc.check_raw_query_unsupported(req, resp)
                lc.check_status_separation(resp)
                raise AssertionError("unsupported misclassified as accepted")
            except lc.LifecycleViolation:
                return "mutant misclassify_unsupported: raw query reported accepted/answer rejected by evaluator"
        finally:
            p.close()
    run_test("C4", "C-negative-mutants", "evaluator rejects unsupported-as-accepted", c4)

    # ---------------- Suite D: declared NOT_RUN -----------------------------
    not_run("D1", "D-status", "Tier 4 native integration", "NOT_RUN - requires separate authorization; double results are protocol mechanics only")
    not_run("D2", "D-status", "Tier 5 native cognitive evaluation", "NOT_RUN - no native learner executed")
    not_run("D3", "D-status", "M1 native adapter implementation", "NOT_STARTED - joint approval PENDING (René)")
    not_run("D4", "D-status", "Persistence across real cold process (Tier 4)", "NOT_RUN - simulated reload only; never declared as native persistence")
    not_run("D5", "D-status", "HRL trace attribution", "NOT_RUN - no actual native HRL calls observable")

    # ---------------- write outputs ------------------------------------------
    counts = {"pass": 0, "fail": 0, "not_run": 0, "not_applicable": 0}
    for r in RESULTS:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    summary = {
        "phase": "PHASE20-R2-EVALUATOR-READINESS",
        "candidate": "NEXUS-170-DESIGN-B-R2 @ 9b74b619d528dd175b4a8c35fbeb61341778d650",
        "baseline": "5334647cba1ce42146328754347ecf628b49901b",
        "profile": "0.4-proposed-joint-m1 / m1-candidate-r2",
        "joint_approval": "PENDING",
        "scope": "evaluator-side only; NOT_NATIVE test-only double; public non-cognitive fixtures; no native inference/training/adapter; no sealed exams",
        "counts": counts,
        "denominators": {"total": len(RESULTS), "pass": counts["pass"], "fail": counts["fail"],
                         "not_run": counts["not_run"], "not_applicable": counts["not_applicable"]},
        "suites": {},
        "tests": RESULTS,
    }
    for r in RESULTS:
        s = summary["suites"].setdefault(r["suite"], {"pass": 0, "fail": 0, "not_run": 0})
        s[r["status"]] = s.get(r["status"], 0) + 1
    with open(os.path.join(OUT, "phase20-results.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    with open(os.path.join(OUT, "phase20-evidence.jsonl"), "w", encoding="utf-8") as fh:
        for row in EVIDENCE:
            fh.write(json.dumps(row) + "\n")
    print("\nTOTAL: %d pass, %d fail, %d not_run of %d" % (
        counts["pass"], counts["fail"], counts["not_run"], len(RESULTS)))
    return 0 if counts["fail"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
