# Phase 9 — Knowledge Revision (Dependency-Tracking / Truth Maintenance)

**Status:** EXECUTED. **Committed locally (no push).** Tested revision `06fea294`.
**Evidence:** `results/phase9-results.json` (§5); **experiment:** `experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_revision.py`.

## Framing and attribution

Native TRIL has **no revise/retract** mechanism (confirmed absent, Phase 6/8). This phase implements a
**minimal justification-based truth-maintenance layer at the competency-library (orchestration) level**,
inspired by **Doyle's JTMS / de Kleer's ATMS** and the pure-Python **LTMS** (Sec 1 research). It is
**explicitly NOT a native TRIL capability** — it tests whether principled revision is *achievable* and
what it requires, without claiming it as native intelligence.

Beliefs carry **justifications** (premise dependencies + optional context assumptions). Contradiction
triggers **dependency-directed retraction** of the minimal culprit assumption, cascading to dependents
that lose well-founded support; retracted beliefs are **archived, never overwritten**.

## Scenario 1 — Empirical-hypothesis correction  [ALL CHECKS PASS]

A generalization `f(x)=2x` learned from examples `{(1,2),(2,4)}` is contradicted by a new observation
`f(3)=7` (the real `f` is `2x + (x mod 2)`).

| Check | Result |
|---|---|
| Contradiction detected (predicted 6 ≠ observed 7) | ✓ |
| Hypothesis `H_f2x` **retracted** | ✓ |
| Retracted hypothesis **archived, not deleted** | ✓ |
| Dependent `D_f5` (derived `f(5)=10`) **cascaded to OUT** (lost support) | ✓ |
| Unrelated verified `P_double` **preserved (IN)** | ✓ |
| Unrelated verified `P_inc` **preserved (IN)** | ✓ |

The culprit retracted is the **empirical hypothesis** (the unjustified generalization), **not** the
well-founded verified procedure (`P_double`) it rests on — dependency-directed backtracking.

## Scenario 2 — Verified-procedure invalidation by context change  [ALL CHECKS PASS]

A **formally verified** procedure `half(x)=x/2` (precondition: `x` even) is queried on an **odd** input.

| Check | Result |
|---|---|
| Precondition violation detected | ✓ |
| Procedure **retained, not deleted** (still valid for even inputs) | ✓ |
| **Context-scoped** invalidation logged | ✓ |
| Even-input dependent `D_half6` **preserved** | ✓ |

This **distinguishes** correcting a wrong empirical hypothesis (Scen 1) from invalidating a formally
verified procedure whose **assumptions/context changed** (Scen 2) — the procedure was correct; only its
precondition stopped holding, so the invalidation is **context-scoped**, not a deletion.

## Conclusion

Principled revision — **detection, retraction-with-archive, dependent identification, reverification,
and preservation of unrelated knowledge** — is achievable at the orchestration level using established
TMS concepts, and the two revision types are cleanly distinguishable. The gap that remains is a **native**
revision mechanism inside TRIL (currently absent), which would need to maintain justifications over the
native competency store.
