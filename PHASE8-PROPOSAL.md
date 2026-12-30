# Phase 8 — Proposal: Native Hypothesis Generation & Revision (the remaining gap)

**Basis:** Phases 6, 7A, 7B (corrected). **Status:** proposal only; uncommitted; no upstream modification.

## What Phases 6–7B established (evidence summary)
- **Native TRIL VM** genuinely **executes, verifies, abstains, persists, discovers prerequisites, transfers** (Phase 6, executed; Phase 7B arm C, executed).
- **Native TRIL cannot synthesize** hypotheses from examples and **cannot revise** stored knowledge (Phase 6 E1/F1; Phase 7B A-synth FAIL) — confirmed on established SyGuS benchmarks.
- **Established external tools work and are reusable:** cvc5 (synthesis, Python API confirmed) and Stitch (abstraction discovery / library learning, MIT, Windows wheel, confirmed) — and a Stitch-learned library gives **~800× subsequent-synthesis speedup** on compositional tasks (Phase 7B comparative).
- **Learned HRL Frontier** is a genuine reasoner but **computationally dominated by BFS** for reachability (Phase 7A: equal accuracy, ~1000× slower, 16-node cap).

## The concrete, experimentally-established gap
Only two capabilities remain missing natively, and both are now precisely localized:
1. **Native hypothesis generation** (produce a candidate procedure from examples/observations).
2. **Native revision** (retract/replace an incorrect stored procedure when contradicted).

Everything else can be **reused** (cvc5, Stitch) or is **already present** (execution/verification/persistence).

## Recommended Phase 8 experiment (smallest meaningful step)
**Title:** *Native CEGIS-style induction + revision over the typed formal-VM grammar, with cvc5/Stitch as reference baselines.*

**Design:** implement, in our **isolated harness** (no upstream modification), a minimal native propose→verify→revise loop over the `nexus015g` typed AST grammar, and compare against the now-working external baselines.

**Native interfaces to add (harness-side first):**
- `propose_candidates(examples, grammar, budget)` — typed enumerative generator (native symbolic).
- `verify_candidate(cand, examples)` → ok / counterexample — reuses native `VM.run`/`Selector`.
- `revise(mem, name, new_ast, justification)` — native revision/tombstone op (analogous to `nexus010` Journal revisions).

**Arms:**
- **A. Native-only** propose/verify/revise loop.
- **B. cvc5** (reference synthesis) on the same tasks.
- **C. cvc5 + Stitch library** (reference; expected fastest on compositional tasks per Phase 7B).
- **D. Native execute/verify of A/B/C solutions** (attribution control).

**Tasks:** established SyGuS-derived PBE tasks of increasing complexity (constant → affine → compositional → conditional), with independent holdouts.

**Acceptance criteria (measurable):**
1. Native loop induces a held-out rule **using only native propose/verify** (no external enumeration); holdout accuracy ≥ a pre-registered threshold.
2. Native `revise` correctly retracts on a contradicting observation and **preserves unrelated** procedures (retention check).
3. Out-of-space / contradictory-evidence cases **abstain** (no fabrication).
4. Attribution recorded per result: discovered-by vs executed/verified-by; external discovery never counted as native.
5. CPU-only, bounded budgets, documented timeouts; report search effort (nodes) and wall-clock.

**Ablations / negative controls:** no-verify ablation (generator alone) must fail holdout; broken-selector ablation must abstain; random-candidate control at chance; candidate-order randomization must not change outcome.

**Why this is the smallest meaningful step:** it is the minimal native mechanism that converts the verified execute/verify/persist backbone into a genuine (bounded) learning loop, directly testing the two confirmed-absent capabilities against now-working external baselines (cvc5, Stitch). A positive result is the first evidence of **native** hypothesis generation + revision; a negative result precisely localizes the remaining gap.

## What NOT to do
- Do **not** route acquisition through the HRL Frontier selector (Phase 7A: dominated by BFS).
- Do **not** reimplement cvc5 or Stitch (reuse them as baselines/components).
- Do **not** count externally synthesized/imported procedures as native discovery.
