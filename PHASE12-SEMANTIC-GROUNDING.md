# Phase 12 — Semantic grounding vs formal synthesis (primary)

**Status:** EXECUTED locally on frozen fixtures; **local only, not pushed**.
**Tested revision (read-only pinned clone):** `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (clean).
**Preregistration:** `experiment/PHASE12-SEMANTIC-GROUNDING-R1/PREREGISTRATION.md`, committed as
`0af739b` **before** the held-out run. Dev split used only for harness validation.
**Fixtures:** independently constructed bounded fixtures (44 holdout / 16 dev / 24 train), **not a
general benchmark**, not derived from `nlsynth151.py`, any upstream curriculum, or the exposed
GSM8K diagnostic set. Gold answers computed with an independent Python `Fraction` evaluator;
scoring is outside the runtime.

## 1. A1 — Runtime interface and semantic certification audit (pinned `d4a53b1`)

Per-answer path of the latest language lineage (NEXUS-151, `slotmodel151.evaluate_rows_slot`):

```text
question → guards (empty input | verification149f.detect_conflict | no quantities)
        → char encode → charmodel150 beam candidates (NEURAL, checkpoint LFS-unavailable)
        → slot_runtime151.recover_and_execute
            → verify_slot_program: covered whole-program signature (memorization gate,
              run.py:421 covered_signatures(train+dev)), slot range, >=2 distinct slots,
              fraction invariants (whole match, 0<p<q)   ← NO role/entity/relation/unit predicate
            → bind_slot_program → execute_bound_stepwise (rollback trace)
            → native cross-check math_runtime149b.execute (pinned to NEXUS-149BR1)
        → accept iff ok AND confidence >= 0.8 → status "verified_answer"
        → else abstain with diagnose_slot_failure / active_abstention149d (active/passive,
          fail_closed_no_answer_generation, cues from runtime failures only)
```

Audit findings (evidence tags S=source, E=executed, M=maintainer, NV=not verifiable):

- **Certification point:** acceptance = structural verification + stepwise execution + native
  arithmetic agreement + confidence threshold. **No semantic role/entity/relation grounding
  predicate exists in the runnable interface** (S; consistent with the maintainer's NEXUS-151A
  audit, M, which reports `semantic_role_binding_checked: False` — maintainer numbers not
  independently reproduced here).
- **The covered-signature check is a memorization gate** (S): a program is rejected unless its
  exact whole-program signature appeared in train+dev rows. Unused distractor quantities are
  deliberately allowed (S), unlike NEXUS-149F `verify_program` which has the stronger
  `quantity_coverage_mismatch` predicate (S) — stronger evidence predicates exist in a *different*
  module than the one NEXUS-151 uses.
- **Module pinning is a real provenance mechanism** (S/E): upstream `run.py` excludes
  `NEXUS-149B` and asserts `math_runtime149b` loads from `NEXUS-149BR1` (149B rejects bare
  numeric leaves; 149BR1 accepts them). Phase 12 mirrors this pinning; both module selfchecks
  pass (`quantities151`, `slot_runtime151`: all_ok=true, E).
- **Artifact availability (E):** 108 of 112 files under `NEXUS-151/runs/slot-v1/` are unfetched
  Git LFS pointers, including `models/slot151.pt` (oid `fee0a108…`, 2,850,528 bytes). The neural
  candidate generator and confidence calibration are therefore **BLOCKED/UNKNOWN**; no substitute
  parser is reported as native.
- **Guard probes (E):** `detect_conflict` fires on digit, number-word, and "has both A and B"
  contradictions and stays silent on clean cases; abstention diagnosis returns `active`.

Full machine-readable audit: `experiment/PHASE12-SEMANTIC-GROUNDING-R1/output/runtime_audit.json`.

## 2. A2 — Preregistered fresh evaluation

Frozen before holdout (commit `0af739b`): fixture generator + hashes, candidate set (all slot
programs with ≤2 op nodes, injective bindings, canonical order `(n_ops, signature_name,
slot_tuple)`, budget 20,000 evaluations/case), arms, D1–D4 evidence rules, metrics, thresholds,
and control definitions. Splits: train 24 (defines covered signatures, train only), dev 16
(harness validation), holdout 44 (untouched until freeze). Holdout controls: 8 minimal-pair
cases, 4 distractors, 3 insufficient-evidence, 3 contradictions, 4 novel compositions, 2
scope-ambiguity, 4 order-permutation, 16 fresh family cases. Every fixture question was verified
against the runtime's own extractor and conflict guard before freezing (0 mismatches).

## 3. A3 — Matched arms, holdout results (44 cases)

| arm | correct acc. | wrong acc. | wrong acc. (control) | correct abst. | coverage | semantic precision | spec exact | perturbation equiv. | mean evals | mean evid. queries |
|---|---|---|---|---|---|---|---|---|---|---|
| (a) oracle | 36 | 0 | – | – (8 no-gold) | 0.82* | **1.000** | – | – | 0.82 | 0 |
| (b) structural | 7 | 29 | 5 | 3 | 0.93 | **0.171** | 0.194 | 0.194 | 3.2 | 0 |
| (b2) struct-nocov | 7 | 29 | 5 | 3 | 0.93 | 0.171 | 0.194 | 0.194 | 3.2 | 0 |
| (c) runtime path | 7 | 29 | 2 | 6 | 0.86 | 0.184 | 0.194 | 0.194 | 3.0 | 0 |
| (d) evidence ref. | 32 | 4 | 5 | 3 | 0.93 | **0.780** | 0.833 | 0.889 | 22.4 | 9.4 |

\* oracle coverage is over answerable cases only (8 control cases have no gold spec by design).
Arm (a) cross-checks: 36/36 agree across stepwise execution, independent evaluator, and native
`math_runtime149b` — **execution is reliable conditional on a correct spec**.

Key control outcomes:

- **Order/permutation control (decisive negative):** arm (b)'s accepted answer/outcome **changed
  under candidate-order shuffles in 41 of 44 cases** (seeds 101/202/303, same candidate set).
  The structural arm's "answer" is a candidate-ordering artifact, not a semantic judgment.
- **Minimal pairs:** on add-vs-sub pairs (governor-distinguishable), arms (b)/(c) accepted the
  add reading on both sub members (wrong); arm (d) was correct on all 4. On compare-vs-join
  pairs (governor-indistinguishable, declared blind spot), **all** arms including (d) were wrong
  on both compare members — canonical order decides.
- **Contradictions:** arm (c) abstained correctly 3/3 via `guard_conflict` (active diagnosis);
  arms (b) and (d) wrongly accepted 3/3 (neither has a conflict guard) — the guard and the
  grounding rules are **complementary**, neither suffices alone.
- **Insufficient evidence:** all arms abstained 3/3 (structural gates for b/c; frozen rule D4
  evidence-completeness for d).
- **Distractors:** arm (d) correct 4/4 (D2 context rejection); arm (b) wrong 3/4.
- **Novel compositions** (signatures absent from train): arm (d) correct 4/4 (compositional
  generalization through evidence rules); arms (b)/(c) wrong 4/4 (they accept simpler covered
  1-op candidates first). Arm (b2) == arm (b) on all 44 cases: under first-passing-candidate
  acceptance the memorization gate never binds, because a covered 1-op candidate passes first.
- **Scope ambiguity:** no arm detects it (2/2 wrong-accepted everywhere) — declared in advance;
  no arm has an ambiguity detector.
- **Order-permutation pairs:** arm (d) consistent and correct 4/4; arm (b) wrong 4/4.

Attribution: arms (b)/(c) exercise the actual lineage runtime modules (deterministic Python in
the NEXUS-151 path); candidate enumeration is external because neural generation is blocked.
Arm (d) is an **external transparent classical reference** (frozen D1–D4 rules over a bounded
evidence callback exposing only surface-derivable observations) — explicitly **not** native TRIL
and not evidence of native capability. Arm (a) is an execution upper bound, not a learning arm.

## 4. Interpretation

1. **Formal validity is not semantic justification — independently reproduced on fresh data.**
   The runnable certification path accepted 29 wrong + 5 control-violating answers vs 7 correct
   (precision 0.171), and its answers are order artifacts (41/44 unstable under shuffling). This
   is the same mechanism class as the maintainer-reported 1-correct/29-wrong audit (M), now
   measured on previously unobserved fixtures (E).
2. **What exists and works:** execution conditional on a correct spec (36/36, triple cross-check),
   the contradiction guard (3/3), fail-closed abstention on missing quantities (3/3), active
   abstention diagnosis, rollback, and module pinning/provenance gates.
3. **What is absent in the runnable interface:** any semantic role/entity/relation/unit grounding
   predicate; the covered-signature gate is memorization, not grounding. This is an
   interface-scoped finding, **not** an architecture-wide absence claim.
4. **Evidence-based grounding helps and has measurable limits:** the external reference reached
   0.780 precision, solved all governor-distinguishable pairs, distractors, novel compositions,
   and evidence-gap cases, but remained blind on compare-vs-join, sub direction, contradictions,
   and scope ambiguity — exactly the blind spots declared in the preregistration.
5. **No arm suffices alone:** the joint study direction (guards + grounding + abstention)
   proposed in Discussion #6 is supported by the complementarity measured here.

## 5. Limitations

- Small bounded fixtures in the NEXUS-151 slot domain; not a general benchmark; no open-domain
  claim. Fixture families and the arm-(d) rule table were designed together (rules frozen
  pre-holdout; blind spots declared in advance) — the reference may favor these families.
- Neural candidate generation and confidence calibration untested (LFS checkpoint unavailable);
  arm (c) covers the deterministic path only. Maintainer-reported numbers not reproduced.
- Latencies are single-run wall times (mean 0.02–0.62 ms/case/arm), not benchmarks. Evidence
  query cost: arm (d) mean 9.4 queries/case (budget 3N+3); other arms use no evidence interface.
- cvc5 was not used: no synthesis gap warranted it (the gap measured here is grounding, not
  search).

## 6. Reproducibility

Runner: `scripts/15-run-phase12.ps1`. Scripts: `phase12_fixtures.py`, `phase12_runtime_audit.py`,
`phase12_arms.py`, `phase12_gate0_audit.py`, `phase12_consolidate.py` under
`experiment/PHASE12-SEMANTIC-GROUNDING-R1/`. Outputs: `output/runtime_audit.json`,
`output/arms_dev.json`, `output/arms_holdout_shuffle.json`, `output/gate0_audit.json`;
consolidated: `results/phase12-results.json`, `results/phase12-evidence.jsonl` (8 records,
dual taxonomy). Python: read-only reuse of the local evaluation Python 3.11.9 environment
(absolute local paths redacted; set `PHASE12_TRIL_SRC`, see `scripts/15-run-phase12.ps1`), `-B`
(no bytecode written to the read-only clone). No upstream file modified; no push.
