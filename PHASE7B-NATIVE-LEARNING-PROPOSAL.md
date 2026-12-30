# Phase 7B — Native-Learning Research Proposal

**Inputs:** Phase 6 (native core verified; induction/revision absent in `nexus015g`; upstream "learning" externally driven) + Phase 7A Task 3 (learned Frontier = genuine reasoner but ~1000× slower than BFS and 16-node-capped) + Task 4 (integration feasibility).
**Constraint honored:** no implementation here; no external LLM; CPU-friendly; proposals only.

---

## Task 4 — Integration feasibility: could NEXUS-141–143R1 benefit from the NEXUS-128 selection architecture?

**Conclusion: not on efficiency/accuracy grounds for reachability-based selection.**

- **What 141–143R1 actually do:** external Python enumerates a hand-bounded hypothesis space (4 actions / 4 attributes / 6 items), substitutes candidate words into utterances, the frozen LM parses the *substituted* text, and the native VM executes/verifies against supplied structured observations. Hypothesis-set update and retraction are external Python.
- **What NEXUS-128 selection adds:** a frozen Frontier that scores candidate procedures by graph reachability. Phase 7A shows this reachability computation is **equally accurate but ~1000× slower than BFS** and **capped at 16 nodes**.
- **Required evidence representation:** 141–143R1 evidence is *structured world dicts + observed quantities*, not graphs. Routing it through 128 would require **building an evidence/relation graph per candidate** — and Phase 6 showed that graph construction is exactly where answer-encoding crept in (topology pre-computing the winner).
- **Responsibility boundary risk:** integration would place *selection* in the neural Frontier while *candidate generation and evidence meaning* remain external Python — reproducing the Phase-6 attribution problem (neural readout of host-encoded structure) rather than solving it.
- **Potential duplication:** any reachability-based selection the Frontier performs is **duplicated more cheaply and exactly by BFS** (Phase 7A). Integration would duplicate a classical algorithm inside a slower neural wrapper.
- **Could HRL reduce search cost / improve generalization?** Only if the learned selector generalizes to evidence types where no classical algorithm exists. For the reachability/quantity evidence in 141–143R1, a classical exact method exists and dominates. **No demonstrated benefit.**

**Verdict:** integrating 141–143R1 through the 128 HRL selection is **not scientifically justified now**. It would add cost and a capacity ceiling without measurable gain, and would blur attribution. Revisit only if a future selector demonstrates causal decisiveness on answer-free, non-reachability evidence (the Phase 7A decisiveness criterion).

---

## Task 5 — Alternatives for future native learning (compatibility review)

Evaluated for compatibility with TRIL-Nexus under **CPU-friendly** constraints and **no external LLM**, distinguishing genuinely-missing capabilities from existing ones.

| Approach | Core idea | Compat with TRIL-Nexus | Missing natively? |
|---|---|---|---|
| **DreamCoder / library learning** | wake/sleep: enumerate-and-verify, then **anti-unify** the library to discover reusable abstractions | **High** — native `mem` stores ASTs with provenance; a "sleep" refactor pass could anti-unify common sub-ASTs into new primitives | **Yes** — no abstraction-discovery/refactor pass (120–124 only memorize whole roots) |
| **CEGIS** (counterexample-guided) | alternate candidate generation and counterexample search using a verifier as oracle | **High** — native `Selector`/VM already **verify and can yield counterexamples** (a failing input); a native CEGIS loop is a small addition | **Yes** — no native generate-and-verify loop |
| **Enumerative / typed program synthesis** | bound search with a typed grammar | **High** — VM ASTs are arity-typed; upstream 120–124 already enumerate (externally) | Partially — enumeration exists but is **external**; a native typed enumerator is missing |
| **Neural-guided symbolic search** | learned model prioritizes candidates | **Medium** — the frozen Frontier/LM could rank candidates, but Phase 7A shows neural reachability is slower than classical; guidance must beat the classical baseline to be worth it | Yes — but must prove advantage over classical heuristics first |
| **Active learning / information gain** | pick the query that maximally splits the hypothesis set | **High** — directly addresses the "insufficient→decisive evidence" gap; native VM can execute candidate-discriminating queries | **Yes** — no native query-selection |
| **Belief revision / truth-maintenance (TMS)** | maintain justifications; retract dependents when a belief is contradicted | **High** — `nexus010` Journal already has **tombstones/revisions**; a native `mem` revision op is analogous | **Yes** — no native revise/retract on `mem` (Phase 6 F1) |
| **Meta-learning via competency libraries** | reuse acquired competencies to speed new learning | **Medium** — native store scales well (Phase 6), but there is no native *learning* to accelerate | Yes — depends on a native learner existing first |

**Genuinely missing architectural capabilities (consistent across Phase 6 + 7A):** (1) native **hypothesis generation**, (2) native **revision/retraction**, (3) native **objective formulation / query selection**. Everything else (execution, verification, abstention, persistence, prerequisite discovery, transfer, exact-key scaling) **already exists and is verified**.

---

## Minimal Phase 7B experimental proposal

**Title:** *Native CEGIS-style induction + revision over the typed formal-VM grammar.*

**Rationale:** targets the two capabilities Phase 6 confirmed absent (induction E1, revision F1) using only **native** components, complementing (not replacing) the verified execute/verify/abstain/persist backbone. It is the smallest step that would constitute **genuine** progress toward autonomous competency acquisition, because it moves hypothesis generation and revision **inside** the native core for the first time.

**Proposed native interfaces (additions to `nexus015g`-style VM, no upstream modification — implemented in our isolated harness first):**
- `propose_candidates(examples, grammar, budget)` — typed enumerative generator over the VM's arity-typed AST grammar (native symbolic).
- `verify_candidate(candidate, examples)` → `ok` or `counterexample` — reuses native `VM.run`/`Selector` (native).
- `revise(mem, name, new_ast, justification)` — native revision/tombstone op on `mem` analogous to `nexus010` Journal revisions (native).

**Experiment:**
1. **Induction:** present input/output examples for a held-out affine rule; the **native** propose→verify loop must induce it **without any external enumeration**. Acceptance: induced rule generalizes to a hidden holdout (accuracy ≥ baseline), and an out-of-space target (e.g. n²) **abstains**.
2. **Revision:** after induction, present a contradicting observation; the native `revise` must **retract/replace** the incorrect rule and re-verify. Acceptance: retracted rule no longer answers; corrected rule answers holdout; unrelated knowledge preserved.
3. **Ablations / negative controls:** (a) no-verify ablation (generator alone) must fail holdout; (b) broken-selector ablation must abstain; (c) random-candidate control at chance; (d) candidate-order randomization must not change the outcome.

**Acceptance criteria (measurable):**
- Induction holdout accuracy ≥ the Phase-5 adapter baseline on the same fixtures, **using only native propose/verify** (no external Python enumeration).
- Revision correctly retracts on contradiction and preserves unrelated procedures (retention check).
- Out-of-space and contradictory-evidence cases **abstain** (no fabrication).
- CPU-only; bounded budgets; document timeouts.

**Scalability expectation:** candidate count grows with grammar size × example count; measure acquisition latency vs. hypothesis-space size (bounded, CPU-feasible at the Phase-6 grammar scale of ~308 ASTs).

**Why this is the smallest meaningful step:** it is the minimal native mechanism that converts the verified execute/verify/persist backbone into a genuine (if bounded) learning loop, and it directly tests the two confirmed-absent capabilities. A positive result would be the first evidence of **native** hypothesis generation and revision; a negative result would precisely localize the remaining gap.

---

**Status:** proposal only. No integration (Task 4) and no new native mechanism (Task 5) implemented. No upstream contact.
