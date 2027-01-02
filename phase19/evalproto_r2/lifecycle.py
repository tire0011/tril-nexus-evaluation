"""Evaluator-side lifecycle checks for the R2 candidate profile.

JSON Schema enforces structure only; these are the lifecycle/evaluator
responsibilities the R2 contract assigns to runtime (IDENTITY_AND_REPLAY_
CONTRACT.md, LIFECYCLE_INTEGRITY_CONTRACT.md). All policies remain
PROPOSED / pending joint approval - conformance checks against the
candidate wire profile, not claims about a final contract.
"""

import hashlib
import json

IDENTITY_FIELDS = ("experiment_id", "learner_id", "run_id", "session_id",
                   "arm_id", "seed")


class LifecycleViolation(Exception):
    """Fail-closed lifecycle check failure."""


def tril_event_digest(event):
    """tril-event-v1 domain digest: identity tuple + event_id + op + payload.

    Excludes request_id / retry_of_request_id so transport retries map to
    the same event digest (per CANONICAL_SERIALIZATION_SPEC.md section 4).
    """
    canon = json.dumps(event, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(b"tril-event-v1\x00" + canon).hexdigest()


def event_semantics(req):
    """The transport-independent part of an event (stable under retry)."""
    return {k: req[k] for k in IDENTITY_FIELDS + ("event_id", "op", "payload")
            if k in req}


def check_response_correlation(req, resp):
    for f in ("protocol", "version", "schema_version", "m1_profile", "op",
              "request_id", "event_id") + IDENTITY_FIELDS:
        if resp.get(f) != req.get(f):
            raise LifecycleViolation(
                "echo mismatch on %r: sent %r, got %r" % (f, req.get(f), resp.get(f)))
    if not resp.get("response_id"):
        raise LifecycleViolation("response_id missing")
    if resp.get("request_content_sha256"):
        want = hashlib.sha256(
            b"tril-request-v1\x00"
            + json.dumps(req, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if resp["request_content_sha256"] != want:
            raise LifecycleViolation("request_content_sha256 correlation mismatch")


def reconcile_evidence_accounting(req, resp):
    op = req.get("op")
    if op not in ("teach", "observe", "feedback"):
        return
    acc = resp.get("evidence_accounting") or {}
    items = acc.get("items", [])
    p = req.get("payload") or {}
    if op == "teach":
        offered = [it["evidence_id"] for it in p.get("items", [])]
    elif op == "observe":
        offered = [it["evidence_id"] for it in p.get("observations", [])]
    else:
        offered = []
        for fb in p.get("feedbacks", []):
            offered.extend(r["evidence_id"] for r in fb.get("public_evidence_refs", []))
    listed = [it.get("evidence_id") for it in items]
    undeclared = [i for i in listed if i not in set(offered)]
    if undeclared:
        raise LifecycleViolation("undeclared IDs in evidence_accounting: %s" % undeclared)
    n_consumed = sum(1 for it in items if it.get("status") == "consumed")
    n_rejected = sum(1 for it in items if it.get("status") == "rejected")
    for it in items:
        if it.get("status") == "rejected" and not (it.get("reason") or "").strip():
            raise LifecycleViolation("rejected item %s lacks reason" % it.get("evidence_id"))
    if acc.get("offered") != len(offered) or len(items) != len(offered):
        raise LifecycleViolation("offered/items count mismatch vs request")
    if acc.get("consumed") != n_consumed or acc.get("rejected") != n_rejected:
        raise LifecycleViolation("consumed/rejected counters do not match item ledger")
    rc = resp.get("resource_consumption") or {}
    if rc.get("evidence_items_consumed") != n_consumed:
        raise LifecycleViolation("resource_consumption.evidence_items_consumed != consumed")


def check_readonly_query(req, resp):
    if req.get("op") != "query":
        return
    sh = resp.get("state_hashes") or {}
    if sh.get("before") != sh.get("after"):
        raise LifecycleViolation("query mutated persistent state (before != after)")
    em = resp.get("examination_mode") or {}
    if em.get("is_examination") is not True or em.get("state_mutation_allowed") is not False:
        raise LifecycleViolation("query response examination_mode not read-only")


def check_status_separation(resp):
    """unsupported native capability must not be reported as protocol error
    or cognitive success; accepted != correct."""
    ps = resp.get("protocol_status")
    lo = resp.get("learner_outcome")
    co = (resp.get("cognitive_outcome") or {}).get("status")
    if lo == "unsupported" and ps not in ("completed",):
        raise LifecycleViolation("unsupported learner_outcome with protocol_status=%r" % ps)
    if ps in ("rejected_invalid_request", "profile_not_supported", "protocol_violation",
              "execution_failure", "resource_exhausted") and lo not in ("error",):
        raise LifecycleViolation("protocol failure with learner_outcome=%r" % lo)
    if lo == "accepted" and co in (None, "unknown"):
        raise LifecycleViolation("accepted without cognitive_outcome status")
