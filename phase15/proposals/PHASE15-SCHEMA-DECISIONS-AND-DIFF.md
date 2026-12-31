# Phase 15 — Proposed schema decisions and mechanical migration/diff (DRAFT for joint approval)

DESIGN ONLY. Nothing here is agreed or implemented. Both input sets are pinned proposals:
evaluator `0.1-draft` @ `0c8636b` and upstream `0.2-proposed` @ `8af5dcdc`. No adapter is
proposed to paper over semantic differences; only **lossless mechanical field migration** is
listed, and every genuine semantic difference is routed to the owner-decision list.

## 1. Envelope-level decisions (proposal)

| # | Decision | Proposal | Status |
|---|---|---|---|
| D1 | Single versioned envelope vs profiles | One envelope, new joint const `tril-educational-interface/0.3-joint-proposed`, with optional `profiles: ["examination","curriculum","observation"]`; any payload change bumps the version | NEEDS JOINT APPROVAL |
| D2 | Operation field | keep both names out; canonical `operation` with the identical 8-op enum | mechanical rename `op`→`operation` |
| D3 | Event id | canonical `event_id`; format decision: evaluator uuid4 pattern vs upstream `minLength:1` — recommend uuid4 pattern for replay/idempotency correlation | NEEDS JOINT APPROVAL (id format) |
| D4 | Identity tuple | merge into explicit `context{experiment_id, learner_id, run_id, session_id, arm_id}`; isolation scope = (session_id, arm_id) per evaluator + learner/run ids per upstream — NOT lossless, semantics must be fixed jointly | NEEDS JOINT APPROVAL |
| D5 | Budgets | superset object: `max_teach_items, max_observe_items, max_feedback_items, max_query_chars, max_wall_seconds` (eval) + `max_steps, max_wall_ms, max_hrl_calls, max_candidate_evaluations, max_evidence_items` (upstream); offered vs consumed evidence counted separately in responses | NEEDS JOINT APPROVAL (units/accounting) |
| D6 | Architecture baseline | upstream `architecture_baseline{identifier, core_hashes{...}, frozen_artifact_refs?}` + evaluator `expected_core_hash` merged as `core_hashes` entry checked at reset | mechanical merge |
| D7 | Status taxonomy | keep BOTH separations: `transport_status`/`protocol_status` (message-level) separate from learner/cognitive outcome; union outcome enum: `answer, accepted, acquired, consistent, conflict, retracted, reset, saved, reloaded, inspected, abstain, unsupported, unknown, error` with per-op legality matrix | NEEDS JOINT APPROVAL (enum + matrix) |
| D8 | Read-only exam | `examination_mode{is_examination, state_mutation_allowed:false, mutations_observed}` (upstream) + evaluator `mode:"evaluation"` const and `state_hash_before==state_hash_after` (eval) — same invariant, two spellings; canonical: response carries `state_hashes{before,after}` and exam-mode const false | mechanical merge |

## 2. Mechanical (lossless) field migration map

| Evaluator `0.1-draft` field | Upstream `0.2-proposed` field | Migration |
|---|---|---|
| `protocol`+`version` | `schema_version` | concatenate/split at version bump; version const is the expected mismatch |
| `op` | `operation` | rename, same enum |
| `request_id` (uuid4) | `event_id` | rename; id format per D3 |
| `seed` | `seed` | identical |
| `payload` | `payload` | per-op bodies below |
| response `request_id` echo | `request_event_id` | rename, same replay semantics |
| response `learner_outcome` | `cognitive_outcome.status` | union per D7 |
| `budgets` | `resource_budget` | superset per D5 |

## 3. Per-op payload migration (mechanical only where lossless)

- **reset**: eval `{baseline_ref, expected_core_hash, isolation{scope,fresh_memory}}` ↔
  upstream `{mode, baseline_id, declared_initial_baselines{L..R12}, preserve_frozen_artifacts:true}`.
  Mechanical: `baseline_ref`→`baseline_id`; `expected_core_hash`→`core_hashes` entry.
  NOT lossless: per-component baseline manifest + `from_declared_baseline` mode (D-list #2).
- **teach**: eval `items[{evidence_id,type,origin,observable,annotation?}]` ↔ upstream
  `examples[{example_id,stage,observed_form,target,evidence_refs}]` + `curriculum_track`.
  Mechanical: `evidence_id`→`example_id`, `observable`→`observed_form`,
  `annotation.logical_form`→`target`. NOT lossless: stage field and curriculum track
  (annotation vs situated grounding must stay distinct — owner decision #4).
- **observe**: eval `observations[{evidence_id,type,origin,text}]` ↔ upstream
  `observations[{observation_id,tokens?,before,after,evidence_refs}]`. NOT lossless:
  text vs structured before/after delta — requires a jointly fixed public
  tokenization/inventory schema (owner decision #8).
- **feedback**: eval `feedbacks[{feedback_id,target_evidence_id,feedback_type,note?}]` ↔
  upstream `{feedback_id, previous_commitment{previous_event_id,commitment_ref},
  feedback_kind, public_evidence_refs, requested_policy}`. Mechanical: id + kind enums
  overlap partially (`correction` shared). NOT lossless: previous-commitment link and
  conflict/retain/retract/abstain/reconsider policy — owner decision #9, no repair dictated.
- **query**: eval `{mode:"evaluation", text, context_refs?}` ↔ upstream `{query_id,
  query_kind, mode, utterance?, tokens?..., legitimately_available_context?, evidence_refs?}`.
  Mechanical: `text`→`utterance`, `context_refs`→`evidence_refs` (of exam-context kind).
  NOT lossless: query_kind/mode vocab (owner decision #7/#8); both keep raw text free of
  hidden structural annotations.
- **save**: eval `{}` → `{snapshot_id,state_hash,core_hash,arm_id,session_id,seed}` ↔
  upstream `{snapshot_id, components[], journal_root_ref?}`. Mechanical: `snapshot_id`.
  NOT lossless: component manifest (owner decision #11).
- **reload**: eval `{snapshot_id}` → identity-match response ↔ upstream `{snapshot_id,
  verify_hashes, cold_process, manifest?, components?}`. Mechanical: `snapshot_id`,
  identity fields. Upstream-only extensions: `verify_hashes`, `cold_process`, `manifest`.
- **inspect**: eval `{diagnostic_only:true, include[...]}` ↔ upstream `{scope,
  diagnostic_only:true, include_hashes?, component?}`. Mechanical: `diagnostic_only` const.
  NOT lossless: include-allow-list vs scope enum — pick one (recommend scope enum +
  include allow-list combined, both diagnostic-only, no gold/weights/scoring fields).

## 4. Validation evidence (exact results)

Executed with the existing `jsonschema` 4.25.1 Draft 2020-12 validator
(`scripts/phase15_cross_validate.py`; full records in
`evidence/phase15-schema-cross-validation.json` / `.jsonl`):

- 12/12 schema self-checks PASS (both sets are valid Draft 2020-12 schemas).
- Evaluator tier-1 reproduction: 23/23 PASS (8 valid accepted; 8 syntax-negative rejected
  with exact messages recorded, e.g. `gold_logical_form` rejected by
  `additionalProperties:false`; 7 lifecycle-negative syntax-valid as expected).
- Cross: 8/8 evaluator valid fixtures FAIL upstream `0.2-proposed` request envelope — first
  error always `Additional properties are not allowed (...)` at envelope level = **expected
  version/profile mismatch**, not payload incompatibility.
- Cross: 8/8 synthetic upstream-valid requests PASS upstream and FAIL evaluator op schemas
  (same envelope-level cause). 1 upstream response PASS upstream / FAIL evaluator. **0
  unexpected passes, 0 unexpected fails.**
- Evaluator full conformance re-run in scratch copy: **41 pass / 0 fail / 1 skipped of 42**
  (reproduces published result; tier-3 native learner-integrity remains SKIPPED).
