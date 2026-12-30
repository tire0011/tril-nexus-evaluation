# Phase 9 — Adaptive Knowledge Selection, Continual Learning & TRIL Contribution

**Status:** EXECUTED. **Committed locally (no push).** Tested revision `06fea294`.
**Evidence:** `results/phase9-results.json`, `results/phase9-evidence.jsonl`;
**experiment:** `experiment/PHASE9-ADAPTIVE-LEARNING-R1/`; **repro:** `scripts/12-run-phase9.ps1`.

## 1. Existing solutions researched (Sec 1)

| Mechanism | Existing implementation | Relevance |
|---|---|---|
| Abstraction selection / library pruning | **Stitch** compression objective + per-abstraction **utility** (cost before−after rewriting); subsumption/dominance/force-multiuse pruning (mlb2251/stitch) | Utility signal reused for selection |
| Learned probabilistic grammars | **DreamCoder** wake-sleep; **PCFG** prior over library (weights = production probabilities) (arxiv 2006.08381) | Model for outcome-weighted selection |
| Type-directed synthesis | **SyGuS typed nonterminals**; cvc5 grammar API | Type-filter control |
| Belief revision / TMS | **Doyle JTMS / de Kleer ATMS**; pure-Python **LTMS** | Model for Sec 5 revision |

No new mechanism was implemented without a demonstrated gap: selection reuses Stitch's utility +
DreamCoder-style outcome weighting; revision reuses JTMS concepts (native revision is confirmed absent).

## 2. Adaptive abstraction selection (Sec 2)

**Design.** A two-phase protocol. *Phase 1 (learning):* solve mul & add tasks with the complete
library, tracking per-abstraction **utility from real past outcomes** (`uses` × observed speedup vs
base grammar) — no expected solution is used. *Phase 2 (eval):* freeze library+utilities; compare
selection strategies on **large held-out probes** with hard per-synthesis subprocess timeouts.

**Library** = accumulated competencies with a known mix: mul-helpful log-depth (`double`, `quad`)
and add-helpful linear (`inc`, `add2`, `add3`, …) which are **true distractors for mul** (linear
functions cannot build `c·x`).

**Configs:** A base · B hand · C complete · **D adaptive top-k (utility)** · Drnd random-k ·
Dtype type-only · E adaptive+native TRIL.

### Results (large held-out probes; hard timeout 25 s)

| Probe | A base | B hand | C complete | **D adaptive** | Drnd random | Dtype type-only |
|---|---|---|---|---|---|---|
| mul_48 | 3.05 s | 0.010 s | 0.023 s | **0.010 s** | 0.010 s | 0.023 s |
| mul_64 | 11.64 s | 0.010 s | 0.009 s | **0.005 s** | **TIMEOUT (25 s)** | 0.009 s |
| add_40 | 1.53 s | 0.021 s | 0.026 s | **0.019 s** | 0.021 s | 0.026 s |

**Findings:**
- **Base grammar blows up exponentially** on large tasks (mul_64 = 11.6 s); a library gives ~1000× speedup.
- **Random selection can catastrophically fail** — Drnd on mul_64 **timed out (25 s)** because it picked
  only linear distractors that cannot build `c·x`. Adaptive selection solved it in 0.005 s.
- **Type-only filtering == complete library** (non-discriminating within a single Int sort) →
  **type compatibility ≠ predictive utility**; only the utility ranking prunes effectively.
- Adaptive selection is **fast and robust**; global utility is "good enough" here but not perfectly
  relevance-aware (a spec-conditioned selector is future work).

## 4. Continual learning & scalability (Sec 4)

**Scalability (mul_48 probe time vs library size):**

| library size | C complete | D adaptive (top-2) |
|---|---|---|
| 2 | 0.007 s | 0.007 s |
| 4 | 0.011 s | 0.007 s |
| 8 | 0.024 s | 0.010 s |
| 20 | **0.106 s** | **0.010 s** |

**Finding: adaptive selection prevents degradation.** The complete library degrades **15×** (0.007→0.106 s)
as it grows 2→20, while adaptive top-k stays **flat** (0.007→0.010 s). Learning-phase wall time and RSS
were recorded (`phase9_adaptive_results.json`); retention (holdout re-verification) passed on all probes;
persistence across a real process restart was verified (library+utilities reloaded in a fresh subprocess
and re-probed correctly). Times are single-run; ratios are the robust metric (no asymptotic claim).

## 6. TRIL architectural contribution (Sec 6) — objective

Same procedure (`double^5(x)=32x`) verified three ways:

| Engine | Correct | Time | Notes |
|---|---|---|---|
| native TRIL VM (`nexus015g`) | ✓ all | 0.0035 s | 5328 Peano steps; persists across restart ✓ |
| independent Python evaluator | ✓ all | **0.000038 s** | **~92× faster** than native VM; persists across restart ✓ |
| cvc5 simplify | ✓ all | 0.0001 s | fast |

**Objective conclusion:** TRIL contributes **correct execution/verification and persistence**, but for
this fragment a **plain Python evaluator is ~92× faster** (Peano `add` is O(n) steps) — reported
objectively, not spun. **Synthesis/induction and revision/retraction remain natively absent**; graph
reasoning is dominated by BFS (Phase 7A). External synthesis (cvc5) and abstraction learning (Stitch)
are **not** claimed as native TRIL intelligence.

## Final assessment (Sec 2/4/6)
- **Does the system get better at selecting/acquiring through experience?** Yes for *selection*: utility
  learned from past outcomes lets adaptive selection match hand-picked primitives and avoid the bloat
  degradation that hurts the complete library and the catastrophic failures of random selection.
- **Remaining bottleneck:** native **hypothesis generation** (induction) and **revision** — still absent
  natively; selection/revision here are orchestration-level.
- **Smallest next experiment:** a **spec-conditioned utility selector** (weight utility by task-spec
  similarity, not just global) to test whether relevance-aware selection beats global-utility selection
  on cross-family probes.
