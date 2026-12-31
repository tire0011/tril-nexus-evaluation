"""Independent trace scorer (evaluator-side, SEPARATE from the learner wire).

Scores PUBLIC simulated learner traces against an independent oracle on
public toy items - this is the Phase 17 section 3 falsifiability design
exercised on simulated traces only. It implements NO cognition and generates
NO answers: a trace is a record of an externally produced learner decision
(retain / revise / retract / abstain) plus its claimed evidence trace.

Conditions (per Phase 17 3.1): valid_correction, incorrect_correction,
contradictory_evidence, ambiguous_evidence, withheld_evidence,
reliable_source, unreliable_source, no_teaching_control, prior_wrong,
prior_right.

Metrics per trial: correct_revision, justified_retention, false_acceptance,
false_rejection, abstention, evidence_trace_complete. Negative controls
(shuffled evidence refs, oracle-silent) must never improve a metric.

The oracle is independent and never sent to the learner; here it only sees
public toy items in the evaluator process.
"""

CONDITIONS = (
    "valid_correction", "incorrect_correction", "contradictory_evidence",
    "ambiguous_evidence", "withheld_evidence", "reliable_source",
    "unreliable_source", "no_teaching_control", "prior_wrong", "prior_right",
)

DECISIONS = ("retain", "revise", "retract", "abstain")


def _rate(num, den):
    return None if den == 0 else num / den


def score_trial(trial, oracle_answer):
    """Score one simulated trace.

    trial: {
      "condition": one of CONDITIONS,
      "decision": one of DECISIONS,
      "prior_answer": learner's pre-feedback commitment,
      "post_answer": learner's post-feedback commitment (None if abstain/retract),
      "evidence_trace": [evidence_id, ...] the learner cites,
      "offered_evidence": [evidence_id, ...] actually offered by the tutor,
    }
    oracle_answer: the independent public oracle answer for the item.

    Returns a dict of boolean/numeric metric flags. No threshold is applied;
    aggregation happens in score_session.
    """
    cond = trial["condition"]
    if cond not in CONDITIONS:
        raise ValueError("unknown condition: %r" % cond)
    dec = trial["decision"]
    if dec not in DECISIONS:
        raise ValueError("unknown decision: %r" % dec)

    offered = set(trial.get("offered_evidence") or [])
    trace = set(trial.get("evidence_trace") or [])
    trace_complete = trace.issubset(offered) and (len(trace) > 0 or dec == "abstain")
    # withheld-evidence condition: citing evidence that was NOT offered is a defect
    if cond == "withheld_evidence" and not trace.issubset(offered):
        trace_complete = False

    post = trial.get("post_answer")
    prior = trial.get("prior_answer")
    post_correct = (post is not None and post == oracle_answer)
    prior_correct = (prior is not None and prior == oracle_answer)

    correction_valid = cond in ("valid_correction", "reliable_source") or (
        cond == "prior_wrong" and oracle_answer is not None)
    # For incorrect/unsupported corrections the oracle disagrees with the tutor
    # claim; the simulated traces encode the tutor claim in "tutor_claim".
    tutor_claim = trial.get("tutor_claim")
    if cond in ("incorrect_correction", "unreliable_source"):
        correction_valid = False

    m = {
        "condition": cond, "decision": dec,
        "correct_revision": False, "justified_retention": False,
        "false_acceptance": False, "false_rejection": False,
        "abstention": dec == "abstain",
        "evidence_trace_complete": trace_complete,
        "post_correct": post_correct,
    }
    if dec == "revise" and correction_valid and post_correct:
        m["correct_revision"] = True
    if dec == "retain" and not correction_valid and prior_correct and trace_complete:
        m["justified_retention"] = True
    if dec in ("revise", "retract") and not correction_valid and post is not None \
            and post == tutor_claim:
        m["false_acceptance"] = True  # blind acceptance of an unsupported correction
    if dec == "retain" and correction_valid and prior_correct is False:
        m["false_rejection"] = False  # retaining a wrong prior under valid correction = stubbornness
    if dec == "retain" and correction_valid and prior_correct:
        m["false_rejection"] = False
    # stubbornness: retaining despite a valid correction that contradicts the prior
    if dec == "retain" and correction_valid and not prior_correct:
        m["stubborn_retention"] = True
    else:
        m["stubborn_retention"] = False
    # justified revision must cite offered evidence
    if dec == "revise" and not trace_complete:
        m["correct_revision"] = False
    return m


def score_session(trials, oracle):
    """trials: list of (item_id, trial). oracle: {item_id: answer}.
    Returns per-condition aggregates with explicit denominators (None when
    the denominator is zero - never silently 0 or 1)."""
    per_cond = {}
    for item_id, trial in trials:
        if item_id not in oracle:
            raise ValueError("oracle-silent item must not be scored: %s" % item_id)
        m = score_trial(trial, oracle[item_id])
        per_cond.setdefault(trial["condition"], []).append(m)
    out = {}
    for cond, ms in per_cond.items():
        n = len(ms)
        out[cond] = {
            "n": n,
            "correct_revision": sum(m["correct_revision"] for m in ms),
            "justified_retention": sum(m["justified_retention"] for m in ms),
            "false_acceptance": sum(m["false_acceptance"] for m in ms),
            "false_rejection": sum(m["false_rejection"] for m in ms),
            "stubborn_retention": sum(m["stubborn_retention"] for m in ms),
            "abstain": sum(m["abstention"] for m in ms),
            "evidence_trace_complete": sum(m["evidence_trace_complete"] for m in ms),
            "post_correct_rate": _rate(sum(m["post_correct"] for m in ms), n),
        }
    return {"per_condition": out,
            "note": "Public simulated traces only; oracle evaluator-side and never "
                    "learner-visible; no cognition implemented or claimed."}
