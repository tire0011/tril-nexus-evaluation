"""Result accounting (evaluator side, synthetic public examples only).

Offered and consumed exposure are counted SEPARATELY, in both
request-declared and response-reported form. The correctness oracle is kept
separate (evaluator process only) and there is no hidden/heldout data here.
Zero-denominator rates are reported as None (undefined), never as 0 or 1.
"""


def _rate(num, den):
    return None if den == 0 else num / den


def compute_arm_metrics(arm_name, teach_records, query_records, negative_ids=None):
    """teach_records: list of response payloads with offered/consumed/rejected.
    query_records: list of {'exam_id','outcome','correct'|None,'negative':bool}.
    """
    negative_ids = set(negative_ids or [])
    offered = sum(r.get("offered", 0) for r in teach_records)
    consumed = sum(r.get("consumed", 0) for r in teach_records)
    rejected = sum(r.get("rejected", 0) for r in teach_records)
    total_q = len(query_records)
    answered = [q for q in query_records if q["outcome"] == "accepted"]
    abstained = [q for q in query_records if q["outcome"] == "abstain"]
    unsupported = [q for q in query_records if q["outcome"] == "unsupported"]
    errors = [q for q in query_records if q["outcome"] == "error"]
    correct = [q for q in query_records if q.get("correct") is True]
    neg = [q for q in query_records if q["exam_id"] in negative_ids]
    neg_false_accept = [q for q in neg if q.get("correct") is True]
    return {
        "arm": arm_name,
        "exposure": {"offered": offered, "consumed": consumed, "rejected": rejected,
                     "offered_ne_consumed": offered != consumed},
        "queries": {"total": total_q, "answered": len(answered),
                    "abstain": len(abstained), "unsupported": len(unsupported),
                    "error": len(errors)},
        "coverage": _rate(len(answered), total_q),
        "accuracy_conditional": _rate(len(correct), len(answered)),
        "accuracy_overall": _rate(len(correct), total_q),
        "negative_controls": {"total": len(neg),
                              "false_accept_rate": _rate(len(neg_false_accept), len(neg))},
        "self_reported_counters": False,  # harness-recomputed; learner-reported
                                          # counters are flagged separately by caller
    }


def summarize(per_arm):
    return {
        "arms": per_arm,
        "note": "Synthetic public examples only; correctness oracle evaluator-side; "
                "no hidden/heldout data; protocol mechanics only - no native learning claim.",
    }
