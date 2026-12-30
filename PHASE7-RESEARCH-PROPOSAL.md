# Phase 7 — Research Proposal

**Based on:** Phase 6 independent evaluation of upstream revision `06fea294`.
**Constraint honored:** Option A and Option B are **evaluated here but NOT implemented** during Phase 6.

---

## 1. The maintainer's two proposed directions — evidence-based assessment

### Option A — Route newer progressive acquisition/induction through the NEXUS-128 candidate-local HRL selection architecture
**Evidence from Phase 6:** In NEXUS-125–128 the frozen `FrozenFrontierEngine` is a genuine neural model, but the **selection is observationally equivalent to deterministic graph algorithms** (125 = Python rank read-back; 126 = direct edge counting per the repo's own 126R1 audit; 127 = Python BFS; 128 = counting B-evidence). In **no reported case did Frontier's output diverge from the deterministic witness and alter a decision.** Routing the 141–143R1 acquisition questions through this architecture would therefore **inherit a selection mechanism that is not causally decisive** — it would add neural *invocation* without adding cognitive *contribution*, and would risk mis-attributing external-Python decisions to the neural core (the exact confusion the maintainer asked us to avoid).

**Verdict:** **Not the priority.** Option A is scientifically premature until the NEXUS-128 selector is shown to make decisions that a deterministic witness **cannot** reproduce. Doing so is itself the smallest meaningful experiment (below).

### Option B — Develop a native, revisable hypothesis-generation mechanism
**Evidence from Phase 6:** The native core **genuinely lacks** hypothesis generation (executed probe E1/E2) and revision (F1). Every "induction"/"discovery"/"retraction" result upstream is external Python. This is the **principal architectural bottleneck** (see §3). A native, revisable hypothesis-generation mechanism addresses the real gap and complements — rather than replaces — the verified native execute/verify/abstain/persist backbone.

**Verdict:** **This is the prioritized direction**, but should be approached via the smallest decisive experiment first (§4), because a native generator is a large undertaking and its value depends on first proving that selection can be made causally meaningful.

---

## 2. Relevant established research (mechanisms that could complement the HRL/Frontier backbone)

- **DreamCoder / library learning** (Ellis et al.): wake/sleep alternation — enumerate-and-verify programs (wake) then **learn a generative model / refactor the library** by anti-unification to discover reusable abstractions (sleep). Complement: a native "sleep" refactor pass over the verified `mem` that **anti-unifies** common sub-ASTs into new primitives — genuine abstraction *discovery*, not whole-root memorization.
- **Typed inductive program synthesis** (e.g. λ²/DeepCoder-style typed grammars): constrains the hypothesis space by **types**, shrinking search. Complement: the native VM's ASTs are already typed by arity; a typed native enumerator would bound search soundly.
- **Counterexample-guided inductive synthesis (CEGIS):** alternate candidate generation and **counterexample search**; the native `Selector`/VM already provides a **verifier that can produce counterexamples** (a failing input). Complement: native CEGIS loop using VM execution as the oracle.
- **Active learning / information gain:** choose the next query that **maximally splits** the remaining hypothesis set (query-by-disagreement). Complement: native query selection over the candidate set — directly addresses the "initially-insufficient → decisive evidence" category that is currently absent natively.
- **Continual learning & abstraction discovery:** retention without interference is **already verified natively** (scalability probe); the missing piece is **revision** (retract/replace an incorrect stored procedure) — a native **tombstone/revision** operation on `mem` analogous to `nexus010`'s Journal tombstones.

These **complement** the HRL/Frontier backbone (which remains the executor/verifier/selector) rather than replacing it.

---

## 3. Principal architectural bottleneck

**The native core can execute, verify, abstain, persist, and transfer — but it cannot generate hypotheses, formulate learning objectives, or revise stored knowledge.** Every cognitively loaded step (candidate generation, evidence interpretation, selection semantics, revision) is currently delegated to external Python. The bottleneck is therefore **native hypothesis generation + revision**, not execution, not memory scaling, and not the neural readout.

---

## 4. Smallest scientifically meaningful next experiment (proposed for Phase 7)

**Title:** *Causal-decisiveness test of the frozen HRL Frontier selector.*

**Rationale:** Before investing in Option A (route acquisition through NEXUS-128) or Option B (native generator), determine whether the existing frozen Frontier selector can **ever** make a selection that a deterministic reference **cannot** reproduce. This is the pivotal uncertainty on which both options depend, and it is small, bounded, and uses only frozen checkpoints.

**Interface (proposed):**
- Input: a family of evidence/relation graphs where the **correct** candidate is known to the evaluator but **not** encoded in graph topology (i.e., remove the host-encoded answer that Phase 6 found in 125–128).
- Native path: `FrozenFrontierEngine.distances()` → selection readout.
- Reference path: deterministic BFS / direct-edge witness on the **same** graph.
- Decision rule: selection is *causally decisive* only if Frontier's chosen candidate **differs** from the deterministic witness **and** is **correct** on a hidden holdout.

**Acceptance criteria:**
1. Construct ≥3 graph families where topology does **not** pre-encode the answer.
2. Frontier selection matches the deterministic witness on **all** → Option A is **not viable** as a cognitive selector (report honestly); Frontier is a reachability readout only.
3. Frontier selection **diverges and is more accurate** on ≥1 family → evidence that the neural selector adds causal value; Option A becomes worth pursuing.

**Ablations / negative controls:**
- Symbol/label permutation invariance (selection must be invariant).
- Candidate-order randomization (selection must not depend on presentation order).
- Direct-edge / BFS witness as audit-only reference (never a production fallback).
- Tie/no-reachability → abstain (no commitment), as in 126–128.
- Label-permutation control to detect leakage.

**Scalability expectations:** graph size ≤16 nodes (Frontier capacity); measure Frontier calls and latency vs. graph density; expect O(pairs × rollout budget). Bounded, CPU-feasible.

**Why this is the smallest meaningful step:** it is a **single decisive comparison** (neural selector vs deterministic witness on answer-free topologies) that determines whether the existing HRL backbone can serve as a genuine selector — the prerequisite for both Option A and for integrating any future native generator. It requires **no new training, no new cognitive adapter, and no upstream modification** — only new evaluation fixtures and a read-only harness, consistent with all constraints.

---

## 5. If the decisiveness test is negative (expected, per Phase 6)

Prioritize **Option B** via a minimal native mechanism: a **native CEGIS-style loop** over the typed VM grammar with the native VM as counterexample oracle, plus a **native mem revision/tombstone** operation. Acceptance: induce a held-out affine rule from examples **using only native components** (no external enumeration), and **revise** it when contradicted — the two capabilities Phase 6 confirmed absent (E1, F1). This would constitute genuine research progress because it moves hypothesis generation and revision **inside** the native core for the first time.
