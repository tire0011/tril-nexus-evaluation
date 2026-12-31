"""Evaluator-side lifecycle checks for the R1R1 candidate profile.

JSON Schema enforces structure only; the checks here are the
lifecycle/evaluator responsibilities the upstream README itself assigns to
the evaluator. ALL of these policies are PROVISIONAL and UNAPPROVED (joint
approval pending) - see ../profiles.json
"unapproved_provisional_lifecycle_policies". They are conformance checks
against the candidate wire profile, not claims about the final contract.
"""

import json


class LifecycleViolation(Exception):
    """Fail-closed lifecycle check failure."""


IDENTITY_FIELDS = ("experiment_id", "learner_id", "run_id", "session_id",
                   "arm_id", "seed")

ECHO_FIELDS = ("protocol", "version", "schema_version", "op", "request_id",
               "event_id") + IDENTITY_FIELDS


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def check_response_correlation(req, resp):
    """Strict request/response/event correlation + identity echo +
    architecture_baseline echo. Raises LifecycleViolation on any mismatch."""
    for f in ECHO_FIELDS:
        if resp.get(f) != req.get(f):
            raise LifecycleViolation(
                "echo mismatch on %r: sent %r, got %r" % (f, req.get(f), resp.get(f)))
    if canonical(resp.get("architecture_baseline")) != canonical(req.get("architecture_baseline")):
        raise LifecycleViolation("architecture_baseline not echoed unchanged")
    if not resp.get("response_id"):
        raise LifecycleViolation("response_id missing")


def offered_evidence_ids(req):
    """Evidence/feedback ids actually declared in the request payload."""
    p = req.get("payload") or {}
    op = req.get("op")
    if op in ("teach",):
        return [it["evidence_id"] for it in p.get("items", [])]
    if op in ("observe",):
        return [it["evidence_id"] for it in p.get("observations", [])]
    if op == "feedback":
        # feedback is accounted by the EVIDENCE it carries (public_evidence_refs),
        # matching the upstream valid response_feedback fixture
        ids = []
        for fb in p.get("feedbacks", []):
            ids.extend(r["evidence_id"] for r in fb.get("public_evidence_refs", []))
        return ids
    return []


def reconcile_evidence_accounting(req, resp):
    """offered/processed/consumed/rejected must reconcile against the actual
    request and the item-level list; no undeclared IDs. Fail closed."""
    op = req.get("op")
    if op not in ("teach", "observe", "feedback"):
        return  # accounting for evidence-bearing ops only
    acc = resp.get("evidence_accounting") or {}
    items = acc.get("items", [])
    offered_ids = offered_evidence_ids(req)
    declared = set(offered_ids)
    listed = [it.get("evidence_id") for it in items]
    undeclared = [i for i in listed if i not in declared]
    if undeclared:
        raise LifecycleViolation("undeclared IDs in evidence_accounting: %s" % undeclared)
    if len(set(listed)) != len(listed):
        raise LifecycleViolation("duplicate IDs in evidence_accounting items")
    n_consumed = n_rejected = 0
    for it in items:
        st = it.get("status")
        if st == "consumed":
            n_consumed += 1
        elif st == "rejected":
            n_rejected += 1
            if not (it.get("reason") or "").strip():
                raise LifecycleViolation("rejected item %s lacks reason" % it.get("evidence_id"))
        elif st not in ("offered", "processed"):
            raise LifecycleViolation("unknown item status: %r" % st)
    if acc.get("offered") != len(offered_ids) or len(items) != len(offered_ids):
        raise LifecycleViolation("offered=%r / %d items != %d ids actually in request"
                                 % (acc.get("offered"), len(items), len(offered_ids)))
    if acc.get("rejected") != n_rejected:
        raise LifecycleViolation("rejected=%r != %d rejected items" % (acc.get("rejected"), n_rejected))
    if acc.get("consumed") != n_consumed:
        raise LifecycleViolation("consumed=%r != %d consumed items" % (acc.get("consumed"), n_consumed))
    if acc.get("processed") != acc.get("offered") - n_rejected:
        raise LifecycleViolation("processed != offered - rejected")
    if n_consumed > acc.get("processed", 0):
        raise LifecycleViolation("consumed > processed")
    rc = resp.get("resource_consumption") or {}
    if rc.get("evidence_items_consumed") != n_consumed:
        raise LifecycleViolation("resource_consumption.evidence_items_consumed != consumed")


def check_readonly_query(req, resp):
    """Exam query must not mutate persistent state: before==after and payload
    hashes equal. (Transient cognition is NOT censored - only persistent
    mutation is checked here.)"""
    if req.get("op") != "query":
        return
    sh = resp.get("state_hashes") or {}
    if sh.get("before") != sh.get("after"):
        raise LifecycleViolation("query mutated persistent state (before != after)")
    p = resp.get("payload") or {}
    if p.get("state_hash_before") != sh.get("before") or p.get("state_hash_after") != sh.get("after"):
        raise LifecycleViolation("query payload state hashes inconsistent with envelope")
    em = resp.get("examination_mode") or {}
    if em.get("is_examination") is not True or em.get("state_mutation_allowed") is not False:
        raise LifecycleViolation("query response examination_mode not read-only")


def check_frozen_vs_mutable(resp_before, resp_after):
    """Frozen component manifest (architecture_baseline.core_hashes) must be
    identical across ops while the mutable persistent state hash changes."""
    fb = (resp_before.get("architecture_baseline") or {}).get("core_hashes")
    fa = (resp_after.get("architecture_baseline") or {}).get("core_hashes")
    if canonical(fb) != canonical(fa):
        raise LifecycleViolation("frozen component manifest changed")
    sb = (resp_before.get("state_hashes") or {}).get("after")
    sa = (resp_after.get("state_hashes") or {}).get("after")
    if sb == sa:
        raise LifecycleViolation("expected mutable state hash to change after a mutating op")
