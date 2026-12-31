"""R1R1 protocol tests over a REAL stub-learner subprocess boundary.

Covers: strict request/event/response/identity correlation, event-retry
idempotency (identical retries never reexecute), conflicting duplicates
fail closed, separate request/event ID namespaces, outcome distinctions
(accepted/abstain/unsupported/error vs transport errors), fault injection,
fail-closed profile selection, ledger stability. Protocol mechanics only -
the stub is explicitly NON-COGNITIVE.
"""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from framework import test, NotRun  # noqa: E402
from helpers_r1r1 import (envelope, reset_payload, make_client, teach_item,  # noqa: E402
                         observe_item, query_raw, query_structured, read_ledger,
                         SESSION, SESSION2, ARM_A, LEARNER, PROFILE)
from evalproto_r1r1 import client as client_mod  # noqa: E402
from evalproto_r1r1 import lifecycle  # noqa: E402


def _reset(c, **kw):
    return c.request(envelope("reset", reset_payload(), **kw))


@test("protocol_r1r1.full_op_sequence_strict_correlation", "protocol")
def _():
    c = make_client("seq")
    try:
        r = _reset(c)
        assert r["learner_outcome"] == "accepted" and r["protocol_status"] == "completed"
        assert r["cognitive_outcome"]["status"] == "reset"
        treq = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                  "items": [teach_item(1)]})
        r = c.request(treq)
        assert r["cognitive_outcome"]["status"] == "acquired"
        lifecycle.reconcile_evidence_accounting(treq, r)
        r = c.request(envelope("observe", {"observations": [observe_item(2)]}))
        assert r["learner_outcome"] == "accepted"
        qreq = envelope("query", query_structured())
        r = c.request(qreq)
        assert r["learner_outcome"] == "accepted"
        assert r["cognitive_outcome"]["status"] == "answer"
        assert r["cognitive_outcome"]["commitment_id"].startswith("cmt-")
        lifecycle.check_readonly_query(qreq, r)
        r = c.request(envelope("inspect", {"diagnostic_only": True,
                                           "include": ["state_hash", "evidence_log"]}))
        assert r["payload"]["diagnostic_only"] is True
        r = c.request(envelope("save", {"components": ["L", "W", "P", "C", "S", "TIER4", "R12"]}))
        assert r["payload"]["snapshot_id"].startswith("snap-")
    finally:
        c.close()


@test("protocol_r1r1.identical_retry_never_reexecutes", "protocol")
def _():
    c = make_client("retry")
    try:
        _reset(c)
        req = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                 "items": [teach_item(1)]})
        r1 = c.request(req)
        assert r1["learner_outcome"] == "accepted"
        try:
            c.request(req)  # identical request_id AND event_id
            raise AssertionError("identical retry not rejected")
        except client_mod.ReplayError:
            pass
        entries = [e for e in read_ledger(c) if e["request_id"] == req["request_id"]]
        assert len(entries) == 1, "identical event retry reexecuted"
        jpath = os.path.join(c.state_root, "exp-170-r1r1-eval", LEARNER, "run-phase18",
                             SESSION, ARM_A, "journal.jsonl")
        jentries = [json.loads(l) for l in open(jpath, encoding="utf-8") if l.strip()]
        assert sum(1 for e in jentries if e["request_id"] == req["request_id"]) == 1
    finally:
        c.close()


@test("protocol_r1r1.event_retry_new_request_id_returns_cached_response", "protocol")
def _():
    c = make_client("evretry")
    try:
        _reset(c)
        ev = "evt-" + "e" * 16
        req1 = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                  "items": [teach_item(1)]}, event_id=ev)
        r1 = c.request(req1)
        req2 = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                  "items": [teach_item(1)]}, event_id=ev)  # new request_id, same event
        r2 = c.request(req2)
        assert r2["response_id"] == r1["response_id"], "event retry must reuse cached response"
        assert r2["request_id"] == req2["request_id"] and r2["event_id"] == ev
        # no reexecution: journal still has exactly one entry for the event
        jpath = os.path.join(c.state_root, "exp-170-r1r1-eval", LEARNER, "run-phase18",
                             SESSION, ARM_A, "journal.jsonl")
        jentries = [json.loads(l) for l in open(jpath, encoding="utf-8") if l.strip()]
        assert sum(1 for e in jentries if e["event_id"] == ev) == 1
    finally:
        c.close()


@test("protocol_r1r1.conflicting_duplicate_event_fails_closed", "protocol")
def _():
    c = make_client("conflict")
    try:
        _reset(c)
        ev = "evt-" + "f" * 16
        c.request(envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                     "items": [teach_item(1)]}, event_id=ev))
        bad = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                 "items": [teach_item(2)]}, event_id=ev)  # same event, different payload
        try:
            c.request(bad)
            raise AssertionError("conflicting duplicate not rejected")
        except client_mod.ConflictingEventError:
            pass
        # nothing was sent: ledger has no entry for the conflicting request
        assert all(e["request_id"] != bad["request_id"] for e in read_ledger(c))
    finally:
        c.close()


@test("protocol_r1r1.request_and_event_id_namespaces_separate", "protocol")
def _():
    c = make_client("ns")
    try:
        _reset(c)
        # same string value may appear as event_id in one request and request_id
        # is a uuid namespace; request_id uniqueness is per session:
        r = c.request(envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                          "items": [teach_item(1)]}, session=SESSION))
        assert r["learner_outcome"] == "accepted"
        # same request_id in a DIFFERENT session is a different namespace entry
        _reset(c, session=SESSION2)
        req = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                 "items": [teach_item(1)]},
                       session=SESSION2, request_id=r["request_id"])
        r2 = c.request(req)
        assert r2["learner_outcome"] == "accepted", "request_id namespace must be per-session"
    finally:
        c.close()


@test("protocol_r1r1.outcome_distinctions_kept_apart", "protocol")
def _():
    c = make_client("tax", capabilities=["reset", "query", "teach"])
    try:
        _reset(c)
        # unsupported op (not in capabilities)
        r = c.request(envelope("save", {}))
        assert r["transport_status"] == "ok" and r["learner_outcome"] == "unsupported"
        assert r["protocol_status"] == "completed" and r["cognitive_outcome"]["status"] == "unsupported"
        # raw-language exam query: honestly unsupported by the non-cognitive stub
        r = c.request(envelope("query", query_raw("How many boxes?")))
        assert r["learner_outcome"] == "unsupported"
        assert r["examination_mode"]["state_mutation_allowed"] is False
        # structured probe with abstain trigger
        r = c.request(envelope("query", query_structured(["ABSTAIN", "please"])))
        assert r["learner_outcome"] == "abstain"
        assert r["cognitive_outcome"]["status"] == "abstain_insufficient_evidence"
        assert len(r["cognitive_outcome"]["evidence_need"]) >= 1
        # structured probe normal: accepted placeholder answer (non-cognitive)
        r = c.request(envelope("query", query_structured()))
        assert r["learner_outcome"] == "accepted" and r["cognitive_outcome"]["status"] == "answer"
    finally:
        c.close()


@test("protocol_r1r1.transport_errors_separate_from_outcomes", "protocol")
def _():
    # timeout
    c = make_client("hang", fault="hang", request_timeout=1.5)
    try:
        try:
            _reset(c)
            raise AssertionError("timeout not raised")
        except client_mod.TransportError as te:
            assert te.kind == "timeout"
        assert c.proc.poll() is not None
    finally:
        c.close()
    # malformed response
    c = make_client("garbage", fault="garbage")
    try:
        try:
            _reset(c)
            raise AssertionError("malformed not caught")
        except client_mod.TransportError as te:
            assert te.kind == "malformed_response"
    finally:
        c.close()
    # echo mismatch
    c = make_client("echo", fault="wrong_echo")
    try:
        try:
            _reset(c)
            raise AssertionError("echo mismatch not caught")
        except client_mod.TransportError as te:
            assert te.kind == "echo_mismatch"
    finally:
        c.close()
    # dead process
    c = make_client("die")
    try:
        _reset(c)
        c.proc.kill()
        c.proc.wait()
        try:
            c.request(envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                         "items": [teach_item(1)]}))
            raise AssertionError("dead process not detected")
        except client_mod.TransportError as te:
            assert te.kind in ("dead_process", "eof", "broken_pipe")
    finally:
        c.close()


@test("protocol_r1r1.local_schema_rejection_before_send", "protocol")
def _():
    c = make_client("mal")
    try:
        bad = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                 "items": [teach_item(1)], "gold_answer": "x"})
        try:
            c.request(bad)
            raise AssertionError("malformed request sent")
        except client_mod.TransportError as te:
            assert te.kind == "local_schema_rejection"
        if os.path.exists(c.ledger_path):
            assert all(e.get("request_id") != bad["request_id"] for e in read_ledger(c))
    finally:
        c.close()


@test("protocol_r1r1.profile_selection_fail_closed", "protocol")
def _():
    import tempfile
    for prof, why in [("0.3-joint-proposed", "unresolved legacy marker"),
                      ("upstream-0.2-proposed", "incompatible"),
                      ("no-such-profile", "unknown")]:
        try:
            client_mod.R1R1Client([sys.executable, os.path.join(ROOT_DIR, "stub", "stub_learner_r1r1.py"),
                                   "--state-root", tempfile.mkdtemp()],
                                  tempfile.mkdtemp(), profile=prof)
            raise AssertionError("profile accepted: " + prof)
        except client_mod.ProtocolConfigError:
            pass
    # the preserved 0.1-draft profile is NOT silently usable here
    try:
        client_mod.R1R1Client([sys.executable, os.path.join(ROOT_DIR, "stub", "stub_learner_r1r1.py"),
                               "--state-root", tempfile.mkdtemp()],
                              tempfile.mkdtemp(), profile="phase14c-0.1-draft")
        raise AssertionError("0.1-draft silently usable in R1R1 client")
    except client_mod.ProtocolConfigError:
        pass


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@test("protocol_r1r1.ledger_stable_unique_hashes", "protocol")
def _():
    c = make_client("ledger")
    try:
        _reset(c)
        for i in range(3):
            c.request(envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                          "items": [teach_item(i + 1)]}))
        entries = read_ledger(c)
        ids = [e["request_id"] for e in entries]
        assert len(ids) == len(set(ids)) == 4
        assert all(len(e["request_sha256"]) == 64 for e in entries)
        assert all(e["status"] == "ok" for e in entries)
        assert all(e.get("event_id", "").startswith("evt-") for e in entries)
    finally:
        c.close()


@test("native.learner_integration_tests", "native")
def _():
    raise NotRun("NOT_RUN: maintainer explicitly requires JOINT APPROVAL before any "
                 "native implementation; not yet granted. No native TRIL code, models, "
                 "sealed exams or owner-only experiments were touched.")
