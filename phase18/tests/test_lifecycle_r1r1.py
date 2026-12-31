"""R1R1 lifecycle + custody tests with REAL subprocesses and real files.

PROVISIONAL (UNAPPROVED) lifecycle policies exercised here: event-retry
idempotency, fail-closed conflicting duplicates, separate request/event ID
namespaces, state identity/namespace consistency, wrong-hash and
other-learner rejection, frozen component manifest vs mutable state hashes,
independent file hashing + cold reload in a NEW process, evidence accounting
reconciliation, feedback ownership/targeting, read-only examination.
All against the PUBLIC NON-COGNITIVE stub. No native code, no cognition.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from framework import test  # noqa: E402
from helpers_r1r1 import (envelope, reset_payload, make_client, teach_item,  # noqa: E402
                         observe_item, query_raw, query_structured, read_ledger,
                         ns_dir, copy_arch, SESSION, SESSION2, ARM_A, ARM_B,
                         EXPERIMENT, LEARNER, LEARNER2, RUN, SEED, CORE, BASELINE)
from evalproto_r1r1 import client as client_mod  # noqa: E402
from evalproto_r1r1 import lifecycle  # noqa: E402
from evalproto import snapshots, custody  # noqa: E402  (Phase 16 utils, reused)


def _reset(c, **kw):
    return c.request(envelope("reset", reset_payload(), **kw))


def _teach(c, n, **kw):
    req = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                             "items": [teach_item(n)]}, **kw)
    return req, c.request(req)


@test("lifecycle_r1r1.state_identity_and_namespace_consistency", "lifecycle")
def _():
    c = make_client("ns")
    try:
        _reset(c)
        _teach(c, 1)
        d = ns_dir(c)
        assert os.path.isfile(os.path.join(d, "state.json")), "namespaced state file missing"
        # a different learner identity gets its own namespace, not ours
        _reset(c, learner=LEARNER2)
        d2 = ns_dir(c, learner=LEARNER2)
        assert os.path.isdir(d2) and d2 != d
        with open(os.path.join(d2, "state.json"), encoding="utf-8") as fh:
            st2 = json.load(fh)
        assert st2["evidence"] == {}, "cross-learner state contamination"
    finally:
        c.close()


@test("lifecycle_r1r1.wrong_core_hash_rejected", "lifecycle")
def _():
    c = make_client("badhash")
    try:
        bad = envelope("reset", reset_payload(core="f" * 64))
        r = c.request(bad)
        assert r["learner_outcome"] == "error"
        assert r["protocol_status"] == "rejected_invalid_request"
        # and the correct reset still works afterwards
        r = _reset(c)
        assert r["learner_outcome"] == "accepted"
    finally:
        c.close()


@test("lifecycle_r1r1.frozen_manifest_vs_mutable_state_hash", "lifecycle")
def _():
    c = make_client("frozen")
    try:
        r1 = _reset(c)
        _, r2 = _teach(c, 1)
        lifecycle.check_frozen_vs_mutable(r1, r2)  # frozen core_hashes equal, state hash changed
        assert r2["state_hashes"]["before"] == r1["state_hashes"]["after"]
        assert r2["state_hashes"]["after"] != r2["state_hashes"]["before"]
    finally:
        c.close()


@test("lifecycle_r1r1.save_files_independently_hashed_and_cold_reload_new_process", "lifecycle")
def _():
    c = make_client("cold")
    try:
        _reset(c)
        _teach(c, 1)
        _teach(c, 2)
        r = c.request(envelope("save", {"components": ["L", "W", "P", "C", "S", "TIER4", "R12"]}))
        snap = r["payload"]["snapshot_id"]
        d = ns_dir(c)
        snap_path = os.path.join(d, snap + ".snapshot.json")
        man_path = os.path.join(d, snap + ".manifest.json")
        assert os.path.isfile(snap_path) and os.path.isfile(man_path)
        # independent recompute of actual file digests
        man = json.load(open(man_path, encoding="utf-8"))
        assert snapshots.sha256_file(snap_path) == man["file_digests"][os.path.basename(snap_path)]
        snap_data = json.load(open(snap_path, encoding="utf-8"))
        import hashlib
        actual_state_hash = hashlib.sha256(json.dumps(
            snap_data["state"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        assert actual_state_hash == man["state_hash"] == r["payload"]["state_hash"]
        # build the reload request with the schema-required manifest
        manifest = {k: man[k] for k in ("snapshot_id", "experiment_id", "learner_id",
                                         "run_id", "session_id", "arm_id", "seed",
                                         "state_hash", "core_hash", "component_hashes")}
        # COLD reload: brand-new OS process, same state root
        c.restart(c.cmd)
        r2 = c.request(envelope("reload", {"snapshot_id": snap, "manifest": manifest,
                                           "cold_process": True}))
        assert r2["learner_outcome"] == "accepted" and r2["payload"]["identity_match"] is True
        assert r2["payload"]["state_hash"] == man["state_hash"]
        assert r2["cognitive_outcome"]["status"] == "reloaded"
    finally:
        c.close()


@test("lifecycle_r1r1.tampered_snapshot_fails_closed_on_reload", "lifecycle")
def _():
    c = make_client("tamper")
    try:
        _reset(c)
        _teach(c, 1)
        snap = c.request(envelope("save", {}))["payload"]["snapshot_id"]
        snap_path = os.path.join(ns_dir(c), snap + ".snapshot.json")
        with open(snap_path, "ab") as fh:
            fh.write(b"TAMPER")
        man = json.load(open(os.path.join(ns_dir(c), snap + ".manifest.json"), encoding="utf-8"))
        manifest = {k: man[k] for k in ("snapshot_id", "experiment_id", "learner_id",
                                         "run_id", "session_id", "arm_id", "seed",
                                         "state_hash", "core_hash", "component_hashes")}
        r = c.request(envelope("reload", {"snapshot_id": snap, "manifest": manifest}))
        assert r["learner_outcome"] == "error" and r["protocol_status"] == "protocol_violation"
        assert r["payload"]["identity_match"] is False
    finally:
        c.close()


@test("lifecycle_r1r1.other_learner_identity_rejected_on_reload", "lifecycle")
def _():
    c = make_client("ident")
    try:
        _reset(c)
        _teach(c, 1)
        snap = c.request(envelope("save", {}))["payload"]["snapshot_id"]
        man = json.load(open(os.path.join(ns_dir(c), snap + ".manifest.json"), encoding="utf-8"))
        manifest = {k: man[k] for k in ("snapshot_id", "experiment_id", "learner_id",
                                         "run_id", "session_id", "arm_id", "seed",
                                         "state_hash", "core_hash", "component_hashes")}
        # reload attempt under ANOTHER learner identity: fail closed
        r = c.request(envelope("reload", {"snapshot_id": snap, "manifest": manifest},
                               learner=LEARNER2, session=SESSION2))
        assert r["learner_outcome"] == "error" and r["payload"]["identity_match"] is False
    finally:
        c.close()


@test("lifecycle_r1r1.evidence_accounting_reconciled_no_undeclared_ids", "lifecycle")
def _():
    c = make_client("acc")
    try:
        _reset(c)
        req = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                 "items": [teach_item(i) for i in (1, 2, 3, 4)]})
        req["budgets"]["max_teach_items"] = 2
        r = c.request(req)
        lifecycle.reconcile_evidence_accounting(req, r)
        acc = r["evidence_accounting"]
        assert acc["offered"] == 4 and acc["consumed"] == 2 and acc["rejected"] == 2
        assert acc["processed"] == 2
        reasons = {i["evidence_id"]: i.get("reason") for i in acc["items"] if i["status"] == "rejected"}
        assert all(reasons.values()), "rejected items must carry reasons"
        assert r["resource_consumption"]["evidence_items_consumed"] == 2
        # independent recount from the state file, not from the response
        st = json.load(open(os.path.join(ns_dir(c), "state.json"), encoding="utf-8"))
        assert len(st["evidence"]) == 2
        # identical re-offer: rejected as identical repeat, never re-consumed
        req2 = envelope("teach", {"curriculum_track": "supervised_form_meaning",
                                  "items": [teach_item(1), teach_item(5)]})
        r2 = c.request(req2)
        lifecycle.reconcile_evidence_accounting(req2, r2)
        acc2 = r2["evidence_accounting"]
        rep = [i for i in acc2["items"] if i["evidence_id"] == "ev-%064x" % 1][0]
        assert rep["status"] == "rejected" and rep["reason"] == "identical repeat" and rep["repeat_of"]
        assert acc2["consumed"] == 1
        # conflicting duplicate: rejected with reason (fail closed at item level)
        bad = teach_item(2)
        bad["observable"] = "CONFLICTING content"
        req3 = envelope("teach", {"curriculum_track": "supervised_form_meaning", "items": [bad]})
        r3 = c.request(req3)
        lifecycle.reconcile_evidence_accounting(req3, r3)
        it = r3["evidence_accounting"]["items"][0]
        assert it["status"] == "rejected" and it["reason"] == "conflicting duplicate"
    finally:
        c.close()


@test("lifecycle_r1r1.feedback_targets_prior_learner_commitments", "lifecycle")
def _():
    c = make_client("fb")
    try:
        _reset(c)
        _teach(c, 1)
        # learner issues a commitment via a structured probe answer
        qr = c.request(envelope("query", query_structured()))
        cmt = qr["cognitive_outcome"]["commitment_id"]
        lresp = qr["cognitive_outcome"]["learner_response_id"]
        # feedback targeting that commitment, carrying public evidence: accepted
        req = envelope("feedback", {"feedbacks": [{
            "feedback_id": "fb-%064x" % 1, "target_type": "commitment",
            "target_commitment_id": cmt, "previous_learner_response_id": lresp,
            "feedback_type": "correction", "feedback_kind": "reported_correction",
            "note": "public evidence supplied; learner decides",
            "public_evidence_refs": [{"evidence_id": "ev-%064x" % 7,
                                      "type": "feedback_observation", "origin": "interaction",
                                      "kind": "corrective_feedback", "scope": "public_observation"}]}]})
        r = c.request(req)
        lifecycle.reconcile_evidence_accounting(req, r)
        assert r["payload"]["consumed"] == 1
        assert r["evidence_accounting"]["consumed"] == 1
        # feedback targeting an unknown commitment: rejected (fail closed)
        req2 = envelope("feedback", {"feedbacks": [{
            "feedback_id": "fb-%064x" % 2, "target_type": "commitment",
            "target_commitment_id": "cmt-" + "9" * 16,
            "previous_learner_response_id": lresp,
            "feedback_type": "correction",
            "public_evidence_refs": [{"evidence_id": "ev-%064x" % 8,
                                      "type": "feedback_observation", "origin": "interaction",
                                      "kind": "corrective_feedback", "scope": "public_observation"}]}]})
        r2 = c.request(req2)
        lifecycle.reconcile_evidence_accounting(req2, r2)
        assert r2["payload"]["rejected"] == 1
        it = r2["evidence_accounting"]["items"][0]
        assert it["status"] == "rejected" and "commitment" in it["reason"]
        # evidence-only feedback targeting known evidence: accepted
        req3 = envelope("feedback", {"feedbacks": [{
            "feedback_id": "fb-%064x" % 3, "target_type": "evidence_only",
            "target_evidence_id": "ev-%064x" % 1, "feedback_type": "positive",
            "public_evidence_refs": [{"evidence_id": "ev-%064x" % 9,
                                      "type": "context_observation", "origin": "public_dataset",
                                      "kind": "public_reference", "scope": "public_observation"}]}]})
        r3 = c.request(req3)
        lifecycle.reconcile_evidence_accounting(req3, r3)
        assert r3["payload"]["consumed"] == 1
        # tutor supplies evidence only: no recovery/retraction command fields
        # exist in the schema (requested_policy is rejected - see conformance tests)
    finally:
        c.close()


@test("lifecycle_r1r1.exam_query_readonly_no_state_mutation", "lifecycle")
def _():
    c = make_client("exam")
    try:
        _reset(c)
        _teach(c, 1)
        before_files = snapshots.snapshot_dir(ns_dir(c))
        qreq = envelope("query", query_structured())
        r = c.request(qreq)
        lifecycle.check_readonly_query(qreq, r)
        after_files = snapshots.snapshot_dir(ns_dir(c))
        diff = snapshots.diff_snapshots(before_files, after_files)
        assert diff["identical"], "exam query mutated persistent state files: %s" % diff
        # raw vs structured enforced separately
        rr = c.request(envelope("query", query_raw("How many boxes?")))
        assert rr["learner_outcome"] == "unsupported"
        assert rr["cognitive_outcome"]["status"] == "unsupported"
        lifecycle.check_readonly_query(envelope("query", query_raw("x")), rr)
    finally:
        c.close()


@test("custody_r1r1.gold_canary_never_crosses_process_boundary", "custody")
def _():
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    exam = json.load(open(os.path.join(data_dir, "public_exam_r1r1.json"), encoding="utf-8"))
    canary = exam["canary_gold_string"]
    sent = []
    c = make_client("canary", on_send=lambda b: sent.append(b))
    try:
        _reset(c)
        _teach(c, 1)
        item = exam["items"][0]
        # build a raw exam query from the public item text only (allow-list):
        # evaluator-only gold field is never copied into the wire payload
        payload = query_raw(item["text"])
        assert "gold_answer" not in json.dumps(payload)
        r = c.request(envelope("query", payload))
        assert r["learner_outcome"] == "unsupported"  # stub cannot do raw cognition
        assert custody.find_canary(canary, sent) == [], "gold canary leaked to learner process"
        # structured probe path also carries no gold
        c.request(envelope("query", query_structured()))
        assert custody.find_canary(canary, sent) == []
    finally:
        c.close()


@test("custody_r1r1.exam_files_untouched_by_run", "custody")
def _():
    data_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
    before = snapshots.snapshot_dir(data_dir)
    c = make_client("examfiles")
    try:
        _reset(c)
        _teach(c, 1)
        c.request(envelope("query", query_raw("anything")))
        c.request(envelope("query", query_structured()))
    finally:
        c.close()
    after = snapshots.snapshot_dir(data_dir)
    assert snapshots.diff_snapshots(before, after)["identical"], "exam data dir mutated"


@test("lifecycle_r1r1.cross_session_isolation_same_process", "lifecycle")
def _():
    c = make_client("xsess")
    try:
        _reset(c, session=SESSION, arm=ARM_A)
        _teach(c, 1, session=SESSION, arm=ARM_A)
        _reset(c, session=SESSION2, arm=ARM_B)
        # evidence from session A must not be visible in session B
        st_b = json.load(open(os.path.join(ns_dir(c, session=SESSION2, arm=ARM_B), "state.json"),
                              encoding="utf-8"))
        assert st_b["evidence"] == {}, "cross-session contamination"
    finally:
        c.close()
