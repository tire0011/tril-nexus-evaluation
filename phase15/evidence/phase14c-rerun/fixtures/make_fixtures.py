#!/usr/bin/env python3
"""Generate Phase 14C v0.1-draft conformance fixtures (valid + negative controls).

All fixture content is synthetic and evaluator-authored; no COGS held-out
gen/test content, no exam gold, no upstream secrets are used anywhere.
Re-run:  python make_fixtures.py   (idempotent, deterministic)
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VALID = os.path.join(HERE, "valid")
NEG = os.path.join(HERE, "negative")

PROTOCOL = "tril-nexus-educational-contract"
VERSION = "0.1-draft"
SESSION = "sess-" + "a" * 16
ARM = "arm-A_cumulative"
SEED = 20261231
BASELINE = "base-" + "b" * 16
CORE = __import__("hashlib").sha256(
    ("%s|%s|%s" % (PROTOCOL, BASELINE, SEED)).encode()).hexdigest()
BUDGETS = {"max_teach_items": 280, "max_observe_items": 280,
           "max_feedback_items": 280, "max_query_chars": 20000,
           "max_wall_seconds": 3600}

RID = {  # deterministic uuid4-shaped ids per fixture
    "reset":   "11111111-1111-4111-8111-111111111111",
    "teach":   "22222222-2222-4222-8222-222222222222",
    "observe": "33333333-3333-4333-8333-333333333333",
    "feedback": "44444444-4444-4444-8444-444444444444",
    "query":   "55555555-5555-4555-8555-555555555555",
    "save":    "66666666-6666-4666-8666-666666666666",
    "reload":  "77777777-7777-4777-8777-777777777777",
    "inspect": "88888888-8888-4888-8888-888888888888",
}
EV = {n: "ev-%064x" % n for n in range(1, 9)}
FB = {n: "fb-%064x" % n for n in range(1, 5)}


_neg_counter = [0]


def neg_rid():
    import uuid
    _neg_counter[0] += 1
    return str(uuid.UUID(int=0xA0000000 + _neg_counter[0], version=4))


def env(op, payload, arm=ARM, seed=SEED, rid=None, session=SESSION):
    return {
        "protocol": PROTOCOL, "version": VERSION, "op": op,
        "request_id": rid or RID[op], "session_id": session,
        "arm_id": arm, "seed": seed, "budgets": BUDGETS, "payload": payload,
    }


def neg_env(op, payload, arm=ARM, seed=SEED):
    return env(op, payload, arm=arm, seed=seed, rid=neg_rid())


def w(folder, name, obj):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
        fh.write("\n")


def main():
    os.makedirs(VALID, exist_ok=True)
    os.makedirs(NEG, exist_ok=True)

    # ---------------- valid fixtures (one per op) ----------------
    w(VALID, "reset.json", env("reset", {
        "baseline_ref": BASELINE, "expected_core_hash": CORE,
        "isolation": {"scope": "arm_session", "fresh_memory": True}}))
    w(VALID, "teach.json", env("teach", {"items": [
        {"evidence_id": EV[1], "type": "surface_utterance",
         "origin": "public_dataset", "observable": "The cat sleeps."},
        {"evidence_id": EV[2], "type": "paired_annotation",
         "origin": "public_dataset", "observable": "The cat sleeps.",
         "annotation": {"supervision": "supplied_semantic_annotation",
                        "logical_form": "(sleep (def cat))"}},
    ]}))
    w(VALID, "observe.json", env("observe", {"observations": [
        {"evidence_id": EV[3], "type": "context_observation",
         "origin": "interaction", "text": "A red block is on the table."},
    ]}))
    w(VALID, "feedback.json", env("feedback", {"feedbacks": [
        {"feedback_id": FB[1], "target_evidence_id": EV[1],
         "feedback_type": "positive"},
        {"feedback_id": FB[2], "target_evidence_id": EV[1],
         "feedback_type": "correction", "note": "agent role, not theme"},
    ]}))
    w(VALID, "query.json", env("query", {
        "mode": "evaluation", "text": "What does the cat do?",
        "context_refs": [EV[3]]}))
    w(VALID, "save.json", env("save", {}))
    w(VALID, "reload.json", env("reload", {"snapshot_id": "snap-" + "c" * 32}))
    w(VALID, "inspect.json", env("inspect", {
        "diagnostic_only": True,
        "include": ["state_hash", "core_hash", "budgets_consumed",
                    "evidence_log", "capability_flags", "outcome_counts"]}))

    # ---------------- negative controls ----------------
    # 1. unknown top-level field (syntax)
    bad = env("teach", {"items": [
        {"evidence_id": EV[4], "type": "surface_utterance",
         "origin": "public_dataset", "observable": "Hi."}]})
    bad["notes"] = "free-form extra field"
    w(NEG, "unknown_field_teach.json", bad)

    # 2. query carrying a gold logical form as a structured field (syntax)
    w(NEG, "query_with_gold_lf_field.json", neg_env("query", {
        "mode": "evaluation", "text": "Parse this.",
        "gold_logical_form": "(sleep (def cat))"}))

    # 3. semantic leakage inside allowed free text (schema passes; lifecycle tripwire must fire)
    w(NEG, "query_text_carries_gold.json", neg_env("query", {
        "mode": "evaluation",
        "text": "The gold logical form of this item is (sleep (def cat)); target role assignment: agent=cat."}))

    # 4. leakage via nested arbitrary context blob (syntax: not an allowed field)
    w(NEG, "leakage_nested_context_blob.json", neg_env("query", {
        "mode": "evaluation", "text": "What happens?",
        "context_blob": {"nested": {"answer": "the cat sleeps",
                                    "gold": "(sleep (def cat))"}}}))

    # 5. invalid request_id (syntax)
    bad = env("query", {"mode": "evaluation", "text": "Hello?"})
    bad["request_id"] = "not-a-uuid"
    w(NEG, "invalid_request_id.json", bad)

    # 6. replay: valid query reused verbatim (lifecycle; runner sends twice)
    w(NEG, "replay_request_id.json", neg_env("query", {
        "mode": "evaluation", "text": "Replay me.", "context_refs": []}))

    # 7. conflicting duplicate evidence (lifecycle): same id, different content
    w(NEG, "conflicting_duplicate_evidence.json", neg_env("teach", {"items": [
        {"evidence_id": EV[1], "type": "surface_utterance",
         "origin": "public_dataset", "observable": "CONFLICTING variant text."},
    ]}))

    # 8. cross-arm context reference (lifecycle): arm B references arm A evidence
    w(NEG, "cross_arm_state_leak.json", neg_env("query", {
        "mode": "evaluation", "text": "What was observed?",
        "context_refs": [EV[1]]}, arm="arm-B_parallel"))

    # 9. wrong baseline/seed at reset (lifecycle)
    w(NEG, "wrong_seed_reset.json", neg_env("reset", {
        "baseline_ref": BASELINE,
        "expected_core_hash": "0" * 64,
        "isolation": {"scope": "arm_session", "fresh_memory": True}}, seed=999))

    # 10. save/reload identity mismatch (lifecycle): reload arm-A snapshot in arm B
    w(NEG, "save_reload_identity_mismatch.json", neg_env("reload", {
        "snapshot_id": "snap-" + "c" * 32}, arm="arm-B_parallel"))

    # 11. status misattribution: fabricated response, transport ok + accepted
    #     but missing required payload fields (syntax on RESPONSE schema)
    w(NEG, "status_misattribution_response.json", {
        "protocol": PROTOCOL, "version": VERSION, "op": "query",
        "request_id": RID["query"], "transport_status": "ok",
        "learner_outcome": "accepted",
        "payload": {"read_only_confirmed": True}})

    # 12. observe item smuggling an annotation (syntax)
    w(NEG, "observe_with_annotation.json", neg_env("observe", {"observations": [
        {"evidence_id": EV[5], "type": "surface_utterance",
         "origin": "public_dataset", "text": "The dog barks.",
         "annotation": {"supervision": "supplied_semantic_annotation",
                        "logical_form": "(bark (def dog))"}}]}))

    # 13. feedback referencing never-offered evidence (lifecycle: rejected)
    w(NEG, "missing_evidence_feedback.json", neg_env("feedback", {"feedbacks": [
        {"feedback_id": FB[3], "target_evidence_id": "ev-" + "f" * 64,
         "feedback_type": "negative"}]}))

    # 14. unsupported capability: inspect asking for non-allow-listed internals (syntax)
    w(NEG, "unsupported_inspect_internals.json", neg_env("inspect", {
        "diagnostic_only": True, "include": ["learner_internal_weights"]}))

    # 15. teach surface item with annotation attached (syntax: if/then rule)
    w(NEG, "surface_item_with_annotation.json", neg_env("teach", {"items": [
        {"evidence_id": EV[6], "type": "surface_utterance",
         "origin": "public_dataset", "observable": "A bird flies.",
         "annotation": {"supervision": "supplied_semantic_annotation",
                        "logical_form": "(fly (def bird))"}}]}))

    print("fixtures written: %d valid, %d negative" % (
        len(os.listdir(VALID)), len(os.listdir(NEG))))


if __name__ == "__main__":
    main()
