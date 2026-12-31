"""Protocol client/runner tests over a REAL external subprocess boundary.

Covers: framed JSON transport, bounded timeout/size, explicit profile
selection with fail-closed unresolved profiles, transport vs cognitive
outcome separation, strict ID correlation, stable ledger, replay/duplicate
rejection (local and server-side), fault injection. All against the TEST-ONLY
fixture endpoint - protocol mechanics only.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from framework import test, NotRun  # noqa: E402
from helpers import (envelope, reset_payload, make_client, teach_item,  # noqa: E402
                     observe_item, ARM_A, ARM_B, SESSION, SESSION2, CORE,
                     PROTOCOL, VERSION)
from evalproto import framing  # noqa: E402
from evalproto import client as client_mod  # noqa: E402


@test("protocol.reset_over_subprocess", "protocol")
def _():
    c = make_client("reset")
    try:
        r = c.request(envelope("reset", reset_payload()))
        assert r["transport_status"] == "ok" and r["learner_outcome"] == "accepted"
        assert r["payload"]["core_hash"] == CORE
        assert r["payload"]["reset_confirmed"] is True
    finally:
        c.close()


@test("protocol.strict_id_correlation_all_ops", "protocol")
def _():
    c = make_client("corr")
    try:
        c.request(envelope("reset", reset_payload()))
        for op, payload in [
            ("teach", {"items": [teach_item(1)]}),
            ("observe", {"observations": [observe_item(2)]}),
            ("query", {"mode": "evaluation", "text": "What does the cat do?"}),
            ("inspect", {"diagnostic_only": True, "include": ["state_hash", "capability_flags"]}),
            ("save", {}),
        ]:
            r = c.request(envelope(op, payload))
            assert r["request_id"] and r["op"] == op
    finally:
        c.close()


@test("protocol.replay_rejected_locally_no_duplicate_execution", "protocol")
def _():
    c = make_client("replay")
    try:
        req = envelope("teach", {"items": [teach_item(1)]})
        c.request(envelope("reset", reset_payload()))
        r1 = c.request(req)
        assert r1["learner_outcome"] == "accepted"
        try:
            c.request(req)  # identical request_id: must raise before sending
            raise AssertionError("replay not rejected")
        except client_mod.ReplayError:
            pass
        # ledger + learner journal must contain exactly one execution
        with open(c.ledger_path, encoding="utf-8") as fh:
            entries = [json.loads(l) for l in fh if l.strip()]
        assert sum(1 for e in entries if e["request_id"] == req["request_id"]) == 1
        jpath = os.path.join(c.state_root, SESSION, ARM_A, "journal.jsonl")
        with open(jpath, encoding="utf-8") as fh:
            jentries = [json.loads(l) for l in fh if l.strip()]
        assert sum(1 for e in jentries if e["request_id"] == req["request_id"]) == 1
    finally:
        c.close()


@test("protocol.server_side_replay_detection_raw_frame", "protocol")
def _():
    c = make_client("sreplay")
    try:
        c.request(envelope("reset", reset_payload()))
        req = envelope("teach", {"items": [teach_item(1)]})
        line1 = c.send_raw(req)
        resp1 = json.loads(line1)
        assert resp1["learner_outcome"] == "accepted"
        line2 = c.send_raw(req)  # same request_id again, raw
        resp2 = json.loads(line2)
        assert resp2["transport_status"] == "transport_error"
        assert "replayed" in resp2["payload"]["error_detail"]
    finally:
        c.close()


@test("protocol.timeout_is_transport_error_and_kills_process", "protocol")
def _():
    c = make_client("hang", fault="hang", request_timeout=1.5)
    try:
        try:
            c.request(envelope("reset", reset_payload()))
            raise AssertionError("timeout not raised")
        except client_mod.TransportError as te:
            assert te.kind == "timeout", te.kind
        assert c.proc.poll() is not None, "hung process must be killed"
        with open(c.ledger_path, encoding="utf-8") as fh:
            entries = [json.loads(l) for l in fh if l.strip()]
        assert entries[-1]["status"] == "transport_error"
        assert entries[-1]["error_kind"] == "timeout"
    finally:
        c.close()


@test("protocol.malformed_response_is_transport_error", "protocol")
def _():
    c = make_client("garbage", fault="garbage")
    try:
        try:
            c.request(envelope("reset", reset_payload()))
            raise AssertionError("malformed response not caught")
        except client_mod.TransportError as te:
            assert te.kind == "malformed_response", te.kind
    finally:
        c.close()


@test("protocol.echo_mismatch_is_transport_error", "protocol")
def _():
    c = make_client("echo", fault="wrong_echo")
    try:
        try:
            c.request(envelope("reset", reset_payload()))
            raise AssertionError("echo mismatch not caught")
        except client_mod.TransportError as te:
            assert te.kind == "echo_mismatch", te.kind
    finally:
        c.close()


@test("protocol.dead_process_next_request_transport_error", "protocol")
def _():
    c = make_client("die")
    try:
        c.request(envelope("reset", reset_payload()))
        c.proc.kill()
        c.proc.wait()
        try:
            c.request(envelope("teach", {"items": [teach_item(1)]}))
            raise AssertionError("dead process not detected")
        except client_mod.TransportError as te:
            assert te.kind in ("dead_process", "eof", "broken_pipe")
    finally:
        c.close()


@test("protocol.oversize_request_refused_before_send", "protocol")
def _():
    c = make_client("big")
    try:
        c.request(envelope("reset", reset_payload()))
        big = envelope("teach", {"items": [teach_item(1, text="x" * (2 * 1024 * 1024))]})
        try:
            c.request(big)
            raise AssertionError("oversize request not refused")
        except (client_mod.TransportError, framing.FramingError):
            pass
        with open(c.ledger_path, encoding="utf-8") as fh:
            entries = [json.loads(l) for l in fh if l.strip()]
        assert all(e["op"] != "teach" or e["status"] == "transport_error" for e in entries)
        assert not any(e.get("op") == "teach" and e.get("status") == "ok" for e in entries), \
            "oversize request must never be sent successfully"
    finally:
        c.close()


@test("protocol.unsupported_vs_abstain_vs_error_distinct", "protocol")
def _():
    c = make_client("tax", capabilities=["reset", "query"])
    try:
        c.request(envelope("reset", reset_payload()))
        r = c.request(envelope("teach", {"items": [teach_item(1)]}))
        assert r["transport_status"] == "ok" and r["learner_outcome"] == "unsupported"
        r = c.request(envelope("query", {"mode": "evaluation", "text": "ABSTAIN please"}))
        assert r["learner_outcome"] == "abstain"
        r = c.request(envelope("query", {"mode": "evaluation",
                                         "text": "ctx", "context_refs": ["ev-" + "0" * 62 + "9"]}))
        assert r["transport_status"] == "transport_error" and r["learner_outcome"] == "error"
    finally:
        c.close()


@test("protocol.profile_selection_explicit_and_fail_closed", "protocol")
def _():
    # unresolved joint profile must fail closed, not silently work
    import tempfile
    from evalproto.client import LearnerClient
    fixture = os.path.join(os.path.dirname(__file__), "..", "fixture", "fixture_learner.py")
    try:
        LearnerClient([sys.executable, fixture, "--state-root", tempfile.mkdtemp()],
                      tempfile.mkdtemp(), profile="0.3-joint-proposed")
        raise AssertionError("unresolved profile accepted")
    except client_mod.ProtocolConfigError as pe:
        assert "UNRESOLVED" in str(pe) or "fail closed" in str(pe)
    try:
        LearnerClient([sys.executable, fixture, "--state-root", tempfile.mkdtemp()],
                      tempfile.mkdtemp(), profile="upstream-0.2-proposed")
        raise AssertionError("incompatible profile accepted")
    except client_mod.ProtocolConfigError:
        pass


@test("protocol.unexpected_response_fields_rejected", "protocol")
def _():
    # fixture always returns schema-valid responses; simulate unexpected field
    # by checking the client validates responses (schema has additionalProperties:false)
    c = make_client("resp")
    try:
        c.request(envelope("reset", reset_payload()))
        r = c.request(envelope("query", {"mode": "evaluation", "text": "hi"}))
        errs = c.schemas.validate_response("query", {**r, "surprise_field": 1})
        assert errs, "unexpected response field must fail schema"
    finally:
        c.close()


@test("protocol.malformed_request_rejected_before_send", "protocol")
def _():
    c = make_client("mal")
    try:
        bad = envelope("teach", {"items": [teach_item(1)], "gold_lf": "(x)"})
        try:
            c.request(bad)
            raise AssertionError("malformed request sent")
        except client_mod.TransportError as te:
            assert te.kind == "local_schema_rejection"
    finally:
        c.close()


@test("protocol.ledger_stable_unique_hashes", "protocol")
def _():
    c = make_client("ledger")
    try:
        c.request(envelope("reset", reset_payload()))
        for i in range(3):
            c.request(envelope("teach", {"items": [teach_item(i + 1)]}))
        with open(c.ledger_path, encoding="utf-8") as fh:
            entries = [json.loads(l) for l in fh if l.strip()]
        ids = [e["request_id"] for e in entries]
        assert len(ids) == len(set(ids)) == 4
        assert all(len(e["request_sha256"]) == 64 for e in entries)
        assert all(e["status"] == "ok" for e in entries)
    finally:
        c.close()


@test("native.learner_integration_tests", "native")
def _():
    raise NotRun("NOT_RUN: requires the owner's native staged learner adapter and "
                 "joint contract agreement (Phase15 section 2, items 1-12 unresolved). "
                 "No native inference run, no owner exam touched, awaiting approval.")
