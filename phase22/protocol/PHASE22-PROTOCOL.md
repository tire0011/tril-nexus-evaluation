# Phase 22 — frozen native-learning experiment protocol (pre-registered before runtime)

Status: FROZEN before any runtime. Public development fixtures only, freshly authored
for this phase from declared representations (R12 delta primitives + positional
surface tokens). No upstream sealed exam/answer files read, copied, or paraphrased.
No training, no weight changes, no external LLM, no public push.

Reuses the Phase 20 pre-registration (`phase20/exam-protocol/protocol-plan.json`,
PHASE20-EXAM-PROTOCOL-PRE-REG-v1) and the accepted R2R2-R1 schema/CLI. No new custom
reasoning is introduced by this phase.

## 1. Tested native path

`observe` with `before_after_world_state` observations routes to native
`R12.DiscoveryRuntime.observe_acquire` and then `R12.discover` with the **frozen HRL
Frontier selector** (`frontier126`+`relational128`, checkpoints SHA-256-verified,
`FROZEN_ACTIVE`), exactly as in Phase 21 Tier-4 T4-04. `query` uses structured probes
only (`controlled_tokens` -> `R12.predict_sentence`, `equivalence` -> `R12.equivalent`).
`teach` exercises the supervised L/W/P/S/TIER4 native routes (annotation = supervised
evidence only; R12 is standalone and not fed annotations).

## 2. Fixture construction (declared representations only)

- Training observations: 6 public before/after transfer events, length-5 surface
  tokens `["give", giver, object, receiver, quantity]` with inventory delta
  (giver loses quantity of object, receiver gains the same). Entities/objects/
  quantities drawn from fixed public pools; each observation is a valid single-delta
  inventory pair.
- Held-out queries: 6 structured probes on NEW identities/quantities/combinations
  (H1), a novel surface form `zorg` (H5), a malformed short token list (H6), and two
  equivalence probes (H1 transfer/paraphrase).
- Gold/expected answers are computed evaluator-side from the query tokens by a fixed
  positional rule and stored ONLY in `gold-evaluator-only.json` (evaluator custody).
  They are never placed in learner-visible payloads, the adapter process, or its
  state root. Leakage tripwire: the runner asserts no gold field names/values appear
  in any request sent to the adapter.

## 3. Arms (per Phase 20 pre-registration), isolated resets, no cross-arm state

- `arm-A` cold / no-learning baseline: reset, then queries only. No teach, no observe.
- `arm-B` staged: teach in declared order L,L,L,W,P,S,TIER4; observations in staged
  order (sorted by quantity, then giver).
- `arm-C` shuffled: identical teach/observe exposure multiset, order permuted by the
  arm's seeded RNG (balanced permutations across seeds).
- `arm-D` classical control (evaluator-side only, outside the learner adapter):
  same observation multiset fed to `R12.discover` with `selector=None`
  (`compatibility_select`) in a separate process; isolates the HRL selector's causal
  contribution on identical evidence.

## 4. Seeds and pairing

Pre-registered independent seeds: 20270102, 20270103, 20270104, 20270105, 20270106
(5 seeds). Each seed drives one run per arm A/B/C; item-level pairing across arms
(same 6 queries per arm/seed). Shuffled permutations are derived from the same seeds
(balanced across seeds).

## 5. Budgets (fixed before runtime, identical across arms)

Per request: max_teach_items=16, max_observe_items=16, max_feedback_items=8,
max_query_chars=4000, max_wall_seconds=60, max_steps=100, max_hrl_calls=1000,
max_candidate_evaluations=10000, max_evidence_items=64.

## 6. Persistence

For every arm-B and arm-C run: `save` after education, then a **new adapter process**
performs `reload` (cold process) and re-answers all 6 queries. Outcomes are compared
to the warm process; simulated reload is never declared as persistence.

## 7. Scoring and reporting categories

Per query, evaluator-only scorer assigns: correct / wrong / false_accept /
abstain_expected_met / abstain_unexpected / unsupported / protocol_error /
resource_exhausted. Per-seed paired outcomes across arms; denominators explicit;
zero-denominator rates reported as null. Offered vs consumed evidence reported
separately. `hrl_calls` deltas and discovery reports recorded per event. CPU wall
seconds per arm recorded. No general learning, HRL-superiority, or capability-
promotion claim is made. Raw English remains a separate unsupported arm (not run).
