"""Evaluator experiment scheduler (synthetic PUBLIC examples only).

Prerequisite-legal ordering per Phase15 reconciliation section 2 item 6:
L -> W -> P -> C -> S/Tier4 dependency chain; R12 independent. Encoded here as
a configurable map so the policy stays explicit and versioned rather than
hard-coded silently. No teaching controls are generated (a query-only arm is
the no-teaching control). No tasks are generated and no parser is involved.
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# Default prerequisite map (Phase15 reconciliation, item 6 - joint decision
# pending on exact stage semantics; kept explicit and configurable).
DEFAULT_PREREQS = {
    "L": [],
    "W": ["L"],
    "P": ["W"],
    "C": ["P"],
    "S": ["C"],
    "TIER4": ["C"],
    "R12": [],  # independent
}


class OrderViolation(Exception):
    pass


def validate_order(stages, prereqs=None):
    """True iff every stage appears only after all its prerequisites."""
    prereqs = prereqs or DEFAULT_PREREQS
    seen = set()
    for s in stages:
        if s not in prereqs:
            raise OrderViolation("unknown stage: %s" % s)
        missing = [p for p in prereqs[s] if p not in seen]
        if missing:
            raise OrderViolation(
                "stage %s taught before prerequisites %s" % (s, missing))
        seen.add(s)
    return True


def load_public_curriculum(path):
    """Small transparent synthetic PUBLIC curriculum: [{stage, items:[...]}]"""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    if doc.get("origin") != "public_synthetic":
        raise OrderViolation("curriculum must be public_synthetic, got %r"
                             % doc.get("origin"))
    return doc["arms"]


def build_plan(arms, exam, prereqs=None):
    """arms: [{'name':..., 'stages':[...], 'no_teaching':bool}].

    Returns a legal execution plan; raises OrderViolation on illegal order.
    Each plan step: {'arm', 'kind': teach|query, 'stage'? , 'items'/'exam'?}.
    """
    plan = []
    for arm in arms:
        stages = arm.get("stages", [])
        validate_order(stages, prereqs)
        if not arm.get("no_teaching"):
            for s in stages:
                plan.append({"arm": arm["name"], "kind": "teach", "stage": s})
        for q in exam:
            plan.append({"arm": arm["name"], "kind": "query", "exam_id": q["exam_id"]})
    return plan
