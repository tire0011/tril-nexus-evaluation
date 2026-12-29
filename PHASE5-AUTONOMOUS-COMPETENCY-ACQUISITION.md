# Phase 5 — Autonomous Competency Acquisition & Continual Learning

**Workspace:** `<WORKSPACE>` · **Experiment:** `experiment/PHASE5-ACQUISITION-R1` · **Upstream commit:** `91e14de5a00123b599ab3a6c4228b9351dd6d887`
**Primary question:** *Can TRIL-Nexus autonomously identify a missing competency, acquire it from examples/observations, verify it, retain it, and transfer it to unseen problems — without an external LLM?*
**Nature:** independent research. Read-only inference on SHA-256-verified checkpoints. No retraining, no upstream modification, no external LLM, no integrity-gate bypass. **AI coding assistance (Mistral Vibe) was used during experimental development — disclosed per constraints.**

---

## 1. Mechanism investigation (before building)

The native formal VM (`nexus015g.py`) is the acquisition-relevant component. Its contract:
- `Library` holds a **source of pre-written procedure definitions**; `import_def` **imports** a named definition into `mem` with recursive prerequisite discovery and provenance (`source_sha256`, `definition_sha256`); `study` imports whatever a diagnostic objective needs; `VM.run`/`attempt` **execute** and **abstain** (`Blocked`→None) under budget/stack bounds; `Selector` verifies match-branch selection.
- **There is no native induction.** A search for `induce|synthesize|hypothesize|example|learn` across the native code returns **zero** definitions. Native "acquisition" = *importing manually programmed procedures* — precisely what this phase set out to move beyond.
- Numbers are plain ints; `S` (+1) is the only arithmetic primitive; all else must be acquired. Procedures are `mem[name]={params, ast, …}`; the VM executes an AST directly.

**Established approaches reviewed:** enumerate-and-test program synthesis, inductive logic programming, active learning (query-by-disagreement), continual learning. The minimal complement adopted: an **adapter that only generates candidate hypotheses and orchestrates search**, while the **native VM executes/verifies/abstains** and the **native `mem` persists with provenance**. This complements rather than replaces the cognitive backbone.

## 2. The learning cycle — native vs adapter

| # | Cycle step | Native TRIL | Adapter |
|---|---|---|---|
| 1 | Receive unfamiliar task | ✅ `attempt`/`objective` | — |
| 2 | Attempt with existing competencies | ✅ `VM.run` | — |
| 3 | Identify missing knowledge | ◐ `Missing`/`Blocked` signal only | ✅ full gap analysis from examples |
| 4 | Formulate learning objective | ❌ | ✅ |
| 5 | Request/discover evidence | ◐ web fetch exists but owner-run/blocked | ✅ active-learning query |
| 6 | Generate candidate hypotheses | ❌ **none native** | ✅ enumerate-and-test |
| 7 | Test candidates vs observations | ✅ native VM executes | orchestrates |
| 8 | Verify on unseen examples | ◐ VM executes holdout | orchestrates + scores |
| 9 | Persist acquired competency | ✅ native `mem` + provenance | calls `acquire_into_mem` |
| 10 | Reuse / compose / correct / revoke | ✅ reuse; ◐ compose-exec | ✅ compose-discovery, correct; ❌ revoke (not implemented) |

## 3. Experimental results (`phase5-results.json`, `phase5-evidence.jsonl`)

Controlled comparison — **A** native only · **B** native+adapter · **C** pure-Python reference (no TRIL) · **D** ablations. Hidden holdouts; negative controls; no leakage.

### Scenario A — Rule induction (5 targets: succ, add2, double, mul3, const2)
| System | Acquisition | Holdout generalization |
|---|---|---|
| **A_induce** (native, examples only) | **0/5 — cannot induce** | abstains (Missing) |
| **A_import** (native, pre-written source) | imports `dub` ✅ | 1.0 — but this is **import, not induction** |
| **B** (native+adapter) | **5/5 correct** | **1.0** |
| **C** (reference, no TRIL) | 5/5 correct | 1.0 |
| Negative control (n², unsupported) | **abstains** ✅ | — |

### Scenario C — Competency composition
Target `2n+1`: **no single base hypothesis fits** (`base_hypotheses_that_fit: []` → composition *required*); the unique depth-2 composition **`succ∘double`** is discovered and generalizes (holdout **1.0**). Negative control (`3n`, not a depth-2 composition of the available primitives) **abstains**.

### Scenario D — Active learning & correction
- **D1 ambiguity:** initial `[(1,1)]` fits both `id` and `const1` → **ambiguity detected**; system **queries a disagreeing input** (x=0: id→0 vs const1→1); the answer resolves it (**id** or **const1**, both correct) — resolution is answer-dependent.
- **D1 ablation (no ambiguity check):** picks the first consistent candidate (`const1`, wrong) → holdout **0.0** — shows ambiguity handling is necessary and holdout verification catches the error.
- **D2 correction:** initial `double` → contradictory evidence → **revises to `mul3`** (correct, holdout 1.0).
- **D3 conflicting evidence:** **abstains** (no consistent hypothesis) — no fabrication.
- **Broken-selector ablation:** native VM **abstains** on the recursive target — the native verification gate prevents fabrication.

### Scenario E — Continual learning & scalability
| N procedures | mem bytes | retrieval ms | acquisition ms | retention |
|---|---|---|---|---|
| 10 | 1,270 | 0.0022 | 0.06 | ✅ |
| 100 | 12,880 | 0.0022 | 0.06 | ✅ |
| 1000 | 130,780 | 0.0024 | 0.07 | ✅ |

Memory grows **O(N)**; retrieval and acquisition stay **~O(1)**; earliest competencies retained.

### Persistence
Acquired rule survives a **real subprocess restart** and re-verifies on holdout (**correct**).

**Resources:** peak RSS ~189 MiB, total runtime ~2.5 s, CPU, 0 VRAM.

---

## 4. Final assessment (evidence-based)

1. **Which parts of the learning cycle does native TRIL actually support?**
   Native supports *receiving a task, attempting it, detecting a missing procedure (Missing/Blocked), executing and verifying candidates, abstaining, and persisting procedures with provenance, and reusing them.* It does **not** natively support gap-analysis-from-examples, objective formulation, evidence request, or hypothesis generation.
2. **Can it discover new competencies instead of merely importing them?**
   **No — not natively.** Native acquisition is import-based (`A_import` works; `A_induce` is 0/5). Discovery of new competencies from examples appears **only** when the adapter adds hypothesis generation (`B` 5/5).
3. **Which capabilities depend on externally implemented mechanisms?**
   Hypothesis generation, search orchestration, active-learning query selection, ambiguity handling, holdout scoring, and composition *discovery* are **adapter-provided**. Execution, branch verification, abstention, and persistence format are **native**.
4. **Does learning generalize beyond the supplied examples?**
   **Yes, within the hypothesis space** — induced rules generalize to hidden holdouts (B mean holdout accuracy **1.0**), and composition generalizes (1.0). This is bounded by the (adapter-defined) hypothesis space; out-of-space targets (n², 3n-as-composition) correctly **abstain** rather than fabricate.
5. **Does competency accumulation remain computationally efficient?**
   **Yes** at tested scale — memory O(N), retrieval and acquisition ~O(1) up to N=1000, with retention intact. (10 000 not reached within budget; expected linear memory.)
6. **What architectural changes would be required for genuinely autonomous learning?**
   A **native hypothesis-generation / program-synthesis component** (currently absent), a native **objective-formulation and evidence-request** loop, native **composition discovery**, and **revoke** support — integrated with the existing VM/Selector/memory rather than replacing them. The integrated Engine would also need the Phase 2 blockers resolved (provenance + undeclared deps).
7. **Is the approach scientifically promising vs established alternatives?**
   **Yes, as a complement.** The enumerate-and-test/ILP-style adapter is a established, interpretable method and it slots into TRIL's verify-abstain-persist backbone cleanly. But the result also shows the backbone alone is insufficient: the *intelligence* of acquisition (hypothesis generation) is exactly the part TRIL lacks natively. Promising as a hybrid; not evidence of native autonomous learning.

## 5. Limitations & blocked work
- **No native induction** — the central negative result; all induction here is adapter-provided.
- Hypothesis space is small and adapter-defined; real open-ended synthesis is out of scope.
- **Revoke** (step 10) not implemented; **Scenario B** (multi-step procedure derivation) is partially covered by recursive-rule induction (`double`/`mul3`); **10 000**-scale not reached.
- Full integrated Engine remains **blocked** (Phase 2); playground is **component-level**.
- Contradiction handling **abstains** on unresolvable conflict rather than always revising to a new rule.

## 6. Reproduce
```powershell
.\scripts\06-run-phase5.ps1
# or: .\venv\Scripts\python.exe -B .\experiment\PHASE5-ACQUISITION-R1\run_phase5.py
```
Deliverables: this report · `phase5-results.json` · `phase5-evidence.jsonl` · `experiment/PHASE5-ACQUISITION-R1/` · `scripts/06-run-phase5.ps1` · consolidated report §15 · playground induction mode.

*All quantitative claims are backed by `phase5-evidence.jsonl` and `phase5-results.json`. Negative results (native cannot induce; ablations) are reported as observed.*
