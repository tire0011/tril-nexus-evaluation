"""Scheduler + result accounting tests on small transparent synthetic PUBLIC
examples only. Correctness oracle stays evaluator-side; no hidden/heldout
data; no task generation; no parser."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from framework import test  # noqa: E402
from helpers import envelope, reset_payload, make_client, teach_item, ARM_A  # noqa: E402
from evalproto import scheduler, accounting  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def _curriculum():
    with open(os.path.join(DATA, "public_curriculum.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _exam():
    with open(os.path.join(DATA, "public_exam.json"), encoding="utf-8") as fh:
        return json.load(fh)


@test("scheduler.legal_order_accepted", "scheduler")
def _():
    arms = [{"name": "arm-A_cumulative", "stages": ["L", "W", "P"], "no_teaching": False},
            {"name": "arm-C_noteaching", "stages": [], "no_teaching": True}]
    plan = scheduler.build_plan(arms, _exam()["items"])
    kinds = [s["kind"] for s in plan]
    assert kinds.count("teach") == 3 and kinds.count("query") == 6
    assert plan[-1]["arm"] == "arm-C_noteaching"


@test("scheduler.illegal_prereq_order_rejected", "scheduler")
def _():
    cur = _curriculum()
    illegal = next(a for a in cur["arms"] if a["name"] == "arm-B_shuffle_illegal")
    try:
        scheduler.build_plan([illegal], _exam()["items"])
        raise AssertionError("illegal order accepted")
    except scheduler.OrderViolation as ov:
        assert "P" in str(ov)


@test("scheduler.no_teaching_control_has_zero_exposure", "scheduler")
def _():
    plan = scheduler.build_plan(
        [{"name": "arm-C_noteaching", "stages": [], "no_teaching": True}],
        _exam()["items"])
    assert all(s["kind"] == "query" for s in plan)


@test("scheduler.end_to_end_offered_vs_consumed_unequal_exposure", "scheduler")
def _():
    c = make_client("sched")
    try:
        cur = _curriculum()
        exam = _exam()
        items = cur["items"]
        records = {}
        for arm in cur["arms"]:
            if arm["name"] == "arm-B_shuffle_illegal":
                continue  # illegal arm rejected separately
            teach_records, query_records = [], []
            c.request(envelope("reset", reset_payload(), arm=arm["name"]))
            if not arm["no_teaching"]:
                for stage in arm["stages"]:
                    r = c.request(envelope("teach", {"items": items[stage]},
                                           arm=arm["name"]))
                    teach_records.append(r["payload"])
            for q in exam["items"]:
                r = c.request(envelope("query", {"mode": "evaluation", "text": q["text"]},
                                       arm=arm["name"]))
                query_records.append({
                    "exam_id": q["exam_id"], "outcome": r["learner_outcome"],
                    # evaluator-side oracle (fixture placeholder never "correct"):
                    "correct": False, "negative": q["negative"]})
            records[arm["name"]] = accounting.compute_arm_metrics(
                arm["name"], teach_records, query_records,
                negative_ids=[q["exam_id"] for q in exam["items"] if q["negative"]])
        a = records["arm-A_cumulative"]
        assert a["exposure"]["offered"] == 3 and a["exposure"]["consumed"] == 3
        assert a["exposure"]["offered_ne_consumed"] is False
        nt = records["arm-C_noteaching"]
        assert nt["exposure"]["offered"] == 0 and nt["exposure"]["consumed"] == 0
        # unequal consumed exposure between arms is reported, not hidden
        assert a["exposure"]["consumed"] != nt["exposure"]["consumed"]
        summary = accounting.summarize(list(records.values()))
        assert "arms" in summary
    finally:
        c.close()


@test("accounting.metrics_denominators_and_zero_denominator", "accounting")
def _():
    q = [{"exam_id": "ex-01", "outcome": "accepted", "correct": True, "negative": False},
         {"exam_id": "ex-02", "outcome": "accepted", "correct": False, "negative": False},
         {"exam_id": "ex-03", "outcome": "abstain", "correct": None, "negative": False},
         {"exam_id": "ex-neg-01", "outcome": "accepted", "correct": True, "negative": True}]
    m = accounting.compute_arm_metrics("arm-X", [], q, negative_ids=["ex-neg-01"])
    # answered = ex-01, ex-02, ex-neg-01 (3 of 4); abstain not answered
    assert m["coverage"] == 3 / 4
    assert m["accuracy_conditional"] == 2 / 3
    assert m["accuracy_overall"] == 2 / 4
    assert m["negative_controls"]["false_accept_rate"] == 1.0
    # zero-denominator: no answered queries -> conditional accuracy undefined
    m2 = accounting.compute_arm_metrics("arm-Y", [], [
        {"exam_id": "ex-03", "outcome": "abstain", "correct": None, "negative": False}])
    assert m2["accuracy_conditional"] is None and m2["coverage"] == 0.0
    assert m2["queries"]["abstain"] == 1
