"""Evaluator-side lifecycle checks for the phase21 R2R2-R1 candidate profile.

JSON Schema enforces structure only; these are the lifecycle/evaluator
responsibilities the R2R2-R1 contract assigns to runtime (IDENTITY_AND_REPLAY_
CONTRACT.md, LIFECYCLE_INTEGRITY_CONTRACT.md, EVIDENCE_ACCOUNTING_CONTRACT.md).
All policies remain PROPOSED / pending joint approval -- conformance checks
against the candidate wire profile, not claims about a final contract.

Digests use TRIL-CJ-1 via the established rfc8785 0.1.4 serializer
(canonical.py), not a homemade canonicalization.
"""

try:
    from . import canonical
except ImportError:  # loaded as top-level module from tests/
    import canonical

IDENTITY_FIELDS = ("experiment_id", "learner_id", "run_id", "session_id",
                   "arm_id", "seed")

# Fields that must never appear in learner-visible requests/responses
# (EXAMINATION_ISOLATION_CONTRACT.md section 3: gold/scoring/evaluator-only
# fields are structurally rejected; this list is the procedural tripwire for
# free-text/semantic leakage on top of schema checks).
FORBIDDEN_LEAK_FIELDS = (
    "gold", "answer_key", "expected_answer", "target_roles", "answer_graph",
    "scoring", "evaluator_score", "correct", "oracle",
)


class LifecycleViolation(Exception):
    """Fail-closed lifecycle check failure."""


def event_semantics(req):
    """The transport-independent part of an event (stable under retry)."""
    return {k: req[k] for k in IDENTITY_FIELDS + ("event_id", "op", "payload")
            if k in req}


def tril_event_digest(event):
    """tril-event-v1 domain digest; excludes request_id / retry_of_request_id."""
    return canonical.domain_digest("tril-event-v1", event)


def tril_request_digest(req):
    return canonical.domain_digest("tril-request-v1", req)


def check_response_correlation(req, resp):
    for f in ("protocol", "version", "schema_version", "m1_profile", "op",
              "request_id", "event_id") + IDENTITY_FIELDS:
        if resp.get(f) != req.get(f):
            raise LifecycleViolation(
                "echo mismatch on %r: sent %r, got %r" % (f, req.get(f), resp.get(f)))
    if not resp.get("response_id"):
        raise LifecycleViolation("response_id missing")
    if resp.get("request_content_sha256"):
        want = tril_request_digest(req)
        if resp["request_content_sha256"] != want:
            raise LifecycleViolation("request_content_sha256 correlation mismatch")


def reconcile_evidence_accounting(req, resp):
    """Item-level offered/processed/consumed/rejected set relations, evaluator-recounted."""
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
        if it.get("status") == "consumed" and it.get("used_in_acquisition_or_reasoning") is not True:
            raise LifecycleViolation("consumed item %s lacks used_in_acquisition_or_reasoning=true"
                                    % it.get("evidence_id"))
    if acc.get("offered") != len(offered) or len(items) != len(offered):
        raise LifecycleViolation("offered/items count mismatch vs request")
    if acc.get("consumed") != n_consumed or acc.get("rejected") != n_rejected:
        raise LifecycleViolation("consumed/rejected counters do not match item ledger")
    if n_consumed + n_rejected != len(items):
        raise LifecycleViolation("offered != consumed + rejected (deferred unsupported must be rejected)")
    rc = resp.get("resource_consumption") or {}
    if rc.get("evidence_items_consumed") != n_consumed:
        raise LifecycleViolation("resource_consumption.evidence_items_consumed != consumed")


class CumulativeExposure:
    """Evaluator-side cumulative evidence ledger: offered vs consumed kept
    separate; identical replays must never double-count consumption."""

    def __init__(self):
        self.offered = {}    # evidence_id -> times offered
        self.consumed = {}   # evidence_id -> times consumed

    def record(self, resp):
        acc = resp.get("evidence_accounting") or {}
        replayed = bool(resp.get("replayed"))
        for it in acc.get("items", []):
            eid = it.get("evidence_id")
            # repeated exposure counts as offered; a replayed response replays the
            # ORIGINAL accounting and must not add a second consumption
            self.offered[eid] = self.offered.get(eid, 0) + 1
            if it.get("status") == "consumed" and not replayed:
                self.consumed[eid] = self.consumed.get(eid, 0) + 1

    def consumed_total(self):
        return sum(self.consumed.values())


def check_readonly_query(req, resp):
    if req.get("op") != "query":
        return
    sh = resp.get("state_hashes") or {}
    if sh.get("before") != sh.get("after"):
        raise LifecycleViolation("query mutated persistent state (before != after)")
    em = resp.get("examination_mode") or {}
    if em.get("is_examination") is not True or em.get("state_mutation_allowed") is not False:
        raise LifecycleViolation("query response examination_mode not read-only")


def check_raw_query_unsupported(req, resp):
    """raw_language_examination is declared unsupported: it must never be
    reported as accepted/answer (structured-diagnostic success only)."""
    if req.get("op") != "query":
        return
    q = req.get("payload") or {}
    if q.get("query_kind") == "raw_language_examination":
        if resp.get("learner_outcome") in ("accepted",):
            raise LifecycleViolation(
                "raw-language query reported as accepted (faux success)")
        co = (resp.get("cognitive_outcome") or {}).get("status")
        if co == "answer":
            raise LifecycleViolation("raw-language query reported cognitive answer")


def check_status_separation(resp):
    """unsupported native capability must not be reported as protocol error
    or cognitive success; accepted != correct."""
    ps = resp.get("protocol_status")
    lo = resp.get("learner_outcome")
    co = (resp.get("cognitive_outcome") or {}).get("status")
    if lo == "unsupported" and ps != "completed":
        raise LifecycleViolation("unsupported learner_outcome with protocol_status=%r" % ps)
    if ps in ("rejected_invalid_request", "profile_not_supported", "protocol_violation",
              "execution_failure", "resource_exhausted") and lo != "error":
        raise LifecycleViolation("protocol failure with learner_outcome=%r" % lo)
    if lo == "accepted" and co in (None, "unknown"):
        raise LifecycleViolation("accepted without cognitive_outcome status")
    if lo == "accepted" and co == "unsupported":
        raise LifecycleViolation("accepted learner_outcome with unsupported cognition")


def scan_forbidden_leak(obj, path="$"):
    """Procedural leakage tripwire over learner-visible payloads: no gold /
    scoring / evaluator-only fields anywhere in the structure."""
    leaks = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in FORBIDDEN_LEAK_FIELDS:
                leaks.append("%s.%s" % (path, k))
            leaks.extend(scan_forbidden_leak(v, "%s.%s" % (path, k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            leaks.extend(scan_forbidden_leak(v, "%s[%d]" % (path, i)))
    elif isinstance(obj, str):
        # free-text scan only for unambiguous leak terms; exact key matches above
        # cover the rest (avoids false positives on legitimate enum values such
        # as feedback_kind="reported_correction")
        low = obj.lower()
        for f in ("gold", "answer_key", "expected_answer", "evaluator_score", "scoring"):
            if f in low and len(obj) < 200:
                leaks.append("%s~text:%s" % (path, f))
    return leaks
