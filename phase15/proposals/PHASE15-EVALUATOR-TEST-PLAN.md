# Phase 15 — Narrowly scoped evaluator test plan (synthetic protocol conformance only)

DESIGN ONLY. Scope: evaluator-side protocol validation with **public synthetic examples
only** — no held-out COGS gen/test, no exam gold, no owner-only data, no native run, no
mock-as-native claims. Synthetic protocol conformance is reported separately from actual
behavioral experiments; neither order effects nor model improvement are established.

Environment: Python 3.14 + `jsonschema` 4.25.1 + `referencing` (existing validator; no new
cognitive implementation). Fixtures: existing `phase14c/fixtures/` plus new synthetic ones
under `phase15/`.

## T1. Schema validation matrix (done in Phase 15, evidence recorded)

- [x] Both schema sets self-check as Draft 2020-12 — 12/12 PASS.
- [x] Evaluator fixtures re-validated: 23/23 tier-1 PASS (exact errors in evidence JSON).
- [x] Cross-set validation: 17/17 expected envelope-level mismatches, 0 unexpected.
- [ ] After joint version decision: regenerate one fixture set per op against the agreed
      `0.3-joint-proposed` envelope and re-run this matrix (planned, not started).

## T2. Lifecycle invariants on synthetic requests (mock transport, TEST TRANSPORT ONLY)

- [ ] Replay/duplicate: same `request_id` twice → second rejected as replay (evaluator
      behavior verified in 14C; re-verify on the joint envelope).
- [ ] Cross-learner isolation: session/arm B referencing arm A evidence → rejected
      ("not legitimately available"); no state leak across `(session_id, arm_id)`.
- [ ] Unsupported vs malformed: unknown field / gold LF field / annotation in observe →
      schema rejection; known-but-unimplemented op → `unsupported` outcome with
      transport ok (distinct statuses, never conflated).
- [ ] Read-only exam: query in evaluation mode → `state_hash_before == state_hash_after`,
      independently recomputed by the harness (not trusted from the response), inspect
      `state_hash_unchanged:true` and hash equality re-verified.
- [ ] Counters: offered vs consumed vs rejected reported separately for
      teach/observe/feedback; fabricated status/coverage misattribution rejected by the
      response schema.
- [ ] Save/reload identity: match → restored; (session, arm, seed, core) mismatch → error,
      no silent partial restore.

## T3. Experiment-design controls (design only, no runs)

- [ ] Matched effective exposures per arm: identical offered multiset where the comparison
      requires it; **coverage/unsupported counted separately**; offered vs consumed reported
      separately; prerequisite-legal order enforced for shuffle controls, unfair matches
      disclosed (not hidden).
- [ ] Matched budgets (joint unit decision pending) and paired seeds.
- [ ] No-teaching control (query-only, zero exposure) and legal-order controls defined
      before any native run.
- [ ] Metrics with explicit denominators: end-to-end accuracy, answered-only accuracy,
      coverage, false-accept rate and justified abstention/rejection rate on declared
      negative controls; zero-denominator rates reported as undefined.

## T4. Native milestone acceptance (only AFTER joint contract agreement — not started)

Smallest meaningful milestone: isolated `reset/teach/observe/query/inspect/save/reload` +
`feedback` as applicable, with explicit capability flags, honest abstention
(unsupported/abstain/unknown ≠ protocol error), cold restore with identity-verified hashes,
independent observation, and no evaluator inference in the learner. Acceptance evidence:
replay/duplicate, cross-learner isolation, unsupported-malformed handling, immutable exam
state with independently checked hashes, and offered/consumed counters executed against the
native adapter. Native hypotheses attributed only when independently evidenced. Not all
capabilities demanded at once.

Explicitly out of scope: no gold/scores/hidden answers, no external LLM, no
synthesis/repair or task-specific candidate generation in the learner, no changes to native
TRIL code, no training, no gates bypassed, no touching COGS gen/test/hidden data, no retry of
denied Babel execution.
