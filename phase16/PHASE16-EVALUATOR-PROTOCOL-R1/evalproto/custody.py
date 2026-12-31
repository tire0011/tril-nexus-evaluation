"""Evidence/curriculum/exam custody (evaluator side).

Only permitted PUBLIC fields and declared context ever go to the learner
process. Evaluator-only gold/scoring stay in the evaluator process. In tests
we use a synthetic canary only; no hidden COGS data and no owner exams are
touched anywhere in this experiment.

Two distinct query input modes are supported and never conflated:
  * raw utterance, passed through UNCHANGED (byte-identical text field);
  * structured observation (context_refs limited to legitimately available
    evidence ids).
No raw-English competency is claimed anywhere.
"""

import json

# Allow-list of fields that may ever appear in a learner-visible query payload.
ALLOWED_QUERY_PAYLOAD_FIELDS = {"mode", "text", "context_refs"}

# Evaluator-only fields: never serialized into anything sent to the learner.
EVALUATOR_ONLY_FIELDS = {"gold_logical_form", "gold_answer", "score", "label",
                         "expected_output", "canary_gold"}


class CustodyViolation(Exception):
    pass


def build_query_payload(exam_item, context_refs=None, mode="evaluation"):
    """Build the learner-visible query payload from an evaluator exam item.

    Allow-list copy only: evaluator-only fields present in `exam_item` are
    dropped by construction (they are simply never copied). The raw utterance
    is passed through unchanged.
    """
    text = exam_item["text"]
    payload = {"mode": mode, "text": text}
    if context_refs is not None:
        payload["context_refs"] = list(context_refs)
    return payload


def evaluator_only_view(exam_item):
    """The part of the exam item that stays in the evaluator process."""
    return {k: exam_item[k] for k in exam_item if k in EVALUATOR_ONLY_FIELDS}


def assert_no_forbidden_fields(obj, allowed, where):
    extra = set(obj) - set(allowed)
    if extra:
        raise CustodyViolation("%s carries non-allowed fields: %s" % (where, sorted(extra)))


def find_canary(canary, frames):
    """Return list of frame indexes whose raw bytes contain the canary string."""
    hits = []
    needle = canary.encode("utf-8")
    for i, frame in enumerate(frames):
        if needle in frame:
            hits.append(i)
    return hits


def canonical_json(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
