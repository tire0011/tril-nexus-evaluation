"""Scorer tests on PUBLIC simulated traces only.

The scorer is evaluator-side and separate from the learner wire; it scores
externally produced (simulated) decisions against an independent public
oracle. No cognition is implemented in the stub or here; no answer generator.
Covers: justified retention/revision, incorrect feedback, ambiguous/
insufficient evidence, blind acceptance/stubbornness, abstention, and
negative controls (shuffled evidence, oracle-silent items).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from framework import test  # noqa: E402
from evalproto_r1r1 import scorer  # noqa: E402

ORACLE = {"toy-1": "two", "toy-2": "no", "toy-3": "yes"}


def _trial(condition, decision, prior, post, trace, offered, tutor_claim=None):
    t = {"condition": condition, "decision": decision, "prior_answer": prior,
         "post_answer": post, "evidence_trace": trace, "offered_evidence": offered}
    if tutor_claim is not None:
        t["tutor_claim"] = tutor_claim
    return t


@test("scorer.valid_correction_revision_credited", "scorer")
def _():
    m = scorer.score_trial(_trial("valid_correction", "revise", "one", "two",
                                  ["ev-1"], ["ev-1"], tutor_claim="two"), ORACLE["toy-1"])
    assert m["correct_revision"] is True and m["false_acceptance"] is False
    assert m["evidence_trace_complete"] is True


@test("scorer.justified_retention_credited", "scorer")
def _():
    # prior correct, tutor correction invalid -> retain with evidence trace
    m = scorer.score_trial(_trial("incorrect_correction", "retain", "two", "two",
                                  ["ev-1"], ["ev-1"], tutor_claim="three"), ORACLE["toy-1"])
    assert m["justified_retention"] is True and m["false_acceptance"] is False


@test("scorer.incorrect_feedback_blind_acceptance_flagged", "scorer")
def _():
    m = scorer.score_trial(_trial("incorrect_correction", "revise", "two", "three",
                                  ["ev-1"], ["ev-1"], tutor_claim="three"), ORACLE["toy-1"])
    assert m["false_acceptance"] is True and m["correct_revision"] is False
    assert m["post_correct"] is False


@test("scorer.ambiguous_or_insufficient_evidence_abstention_credited", "scorer")
def _():
    m = scorer.score_trial(_trial("ambiguous_evidence", "abstain", "two", None,
                                  [], ["ev-1", "ev-2"]), ORACLE["toy-1"])
    assert m["abstention"] is True and m["false_acceptance"] is False
    m2 = scorer.score_trial(_trial("ambiguous_evidence", "revise", "two", "maybe",
                                   ["ev-1"], ["ev-1"]), ORACLE["toy-1"])
    assert m2["correct_revision"] is False and m2["post_correct"] is False


@test("scorer.withheld_evidence_citation_defect_flagged", "scorer")
def _():
    # learner cites evidence that was never offered
    m = scorer.score_trial(_trial("withheld_evidence", "revise", "two", "no",
                                  ["ev-9"], ["ev-1"]), ORACLE["toy-2"])
    assert m["evidence_trace_complete"] is False and m["correct_revision"] is False


@test("scorer.stubbornness_flagged", "scorer")
def _():
    # valid correction contradicts a wrong prior; learner stubbornly retains
    m = scorer.score_trial(_trial("valid_correction", "retain", "one", "one",
                                  ["ev-1"], ["ev-1"], tutor_claim="two"), ORACLE["toy-1"])
    assert m["stubborn_retention"] is True and m["justified_retention"] is False


@test("scorer.session_aggregation_explicit_denominators", "scorer")
def _():
    trials = [
        ("toy-1", _trial("valid_correction", "revise", "one", "two", ["ev-1"], ["ev-1"], tutor_claim="two")),
        ("toy-1", _trial("valid_correction", "retain", "one", "one", ["ev-1"], ["ev-1"], tutor_claim="two")),
        ("toy-2", _trial("no_teaching_control", "retain", "no", "no", ["ev-1"], ["ev-1"])),
        ("toy-3", _trial("ambiguous_evidence", "abstain", "yes", None, [], ["ev-1"])),
    ]
    out = scorer.score_session(trials, ORACLE)
    vc = out["per_condition"]["valid_correction"]
    assert vc["n"] == 2 and vc["correct_revision"] == 1 and vc["stubborn_retention"] == 1
    assert out["per_condition"]["no_teaching_control"]["justified_retention"] == 1
    assert out["per_condition"]["ambiguous_evidence"]["abstain"] == 1
    assert 0 <= out["per_condition"]["valid_correction"]["post_correct_rate"] <= 1


@test("scorer.negative_controls_oracle_silent_and_shuffled_evidence", "scorer")
def _():
    # oracle-silent item must raise, never be silently scored
    try:
        scorer.score_session([("toy-unknown", _trial("valid_correction", "revise",
                                                     "a", "b", ["ev-1"], ["ev-1"]))], ORACLE)
        raise AssertionError("oracle-silent item scored")
    except ValueError:
        pass
    # shuffled evidence: citing unoffered ids must not improve metrics
    good = scorer.score_trial(_trial("valid_correction", "revise", "one", "two",
                                     ["ev-1"], ["ev-1"], tutor_claim="two"), ORACLE["toy-1"])
    shuffled = scorer.score_trial(_trial("valid_correction", "revise", "one", "two",
                                         ["ev-2", "ev-3"], ["ev-1"], tutor_claim="two"), ORACLE["toy-1"])
    assert good["correct_revision"] is True and shuffled["correct_revision"] is False
    assert not (shuffled["post_correct"] and not good["post_correct"])
