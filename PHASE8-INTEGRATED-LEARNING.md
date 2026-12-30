# Phase 8 — Integrated Continual Learning and Abstraction Discovery

**Status:** COMPLETE (executed). **Uncommitted — held for review. Not published.**
**Tested upstream revision:** `06fea2940a991c0231ee3426b346e583097cd8bc` (source byte-identical to `9f7b6c4` for the VM/frontier files used).
**Date:** see `results/phase8-results.json`.

## 1. Objective

Determine whether **cvc5 + Stitch + the native TRIL VM** can form a resource-efficient
*continual learning* system that progressively improves its ability to acquire new
competencies — reusing existing implementations (no custom synthesis engine, abstraction
algorithm, or benchmark environment). The scientific centerpiece is the **config B vs C
control**: does the Phase-7B ~800× speedup reflect *genuine automatic library learning*
(Stitch) or merely *expanding the grammar with an obvious hand-supplied primitive* (`double`)?

## 2. Domain and a documented restriction

Tasks are unary integer functions `f_c(x) = c·x` for increasing `c` (composition depth =
difficulty). Two fragments are used:

- **Primary (integrated cycle, configs A–E):** `{x, 0, 1, +}`. This is the fragment the
  native Peano VM can *execute* (it does not represent negative results — Phase 6 finding),
  so config D's native execution is **total** (every synthesized solution is runnable).
- **Scaling (configs A2/B2/C2):** `{x, 0, 1, +, −}` — the Phase-7B fragment — to reproduce
  the ~800× magnitude and run the B-vs-C control at scale with repeated trials.

Excluding `−` from the primary domain is a **documented, principled restriction**
(native-VM representability), not a silent simplification; the scaling arm re-includes `−`.
Note the consequence: removing `−` shrinks the search space dramatically (config A solves
`c=32` in ~0.5 s with `{x,0,1,+}` vs ~31 s with `{x,0,1,+,−}`), so the *absolute* blowup is
milder in the primary domain. The B-vs-C *ratios* are therefore reported from the scaling arm.

## 3. The integrated learning cycle (10 steps) — implementation map

Orchestration and representation conversion only; synthesis (cvc5), abstraction discovery
(Stitch), execution/verification (native VM + independent evaluator), and persistence are
kept as separate responsibilities.

| # | Step | Implementation | Component |
|---|------|----------------|-----------|
| 1 | Receive task + evidence | task `c`; spec `∀u. f(u)=c·u` (standard SyGuS; no solution program leaked) | orchestrator |
| 2 | Retrieve prior competencies | persistent `library` injected into the cvc5 grammar as `define-fun`+`APPLY_UF` productions | orchestrator + cvc5 |
| 3 | Synthesize candidates | `synthFun`/`checkSynth`/`getSynthSolution` | **cvc5 (external)** |
| 4 | Verify independently | parse solution → own Python evaluator on holdout `x∈{5,7,11,13}` | **independent evaluator** |
| 5 | Execute via native VM | solution AST → `nexus015g` AST; run on `x∈{0,1,2,3}` | **native TRIL VM** |
| 6 | Persist with provenance | JSON journal: `discovered_by`/`verified_by`/`executed_by`/sha256 | orchestrator |
| 7 | Discover abstractions | `stitch_core.compress` on solutions solved **so far** only | **Stitch (external)** |
| 8 | Verify semantic equivalence | Stitch `rewrite_check=True` **and** a behavior-preservation fidelity check of each lambda-lifting (grid eval, 0 failures) | Stitch + converter |
| 9 | Make abstractions available | mechanical lambda-lifting → cvc5 `define-fun` + native AST; **no hand-selection** (all convertible, dedup by body) | converter (mechanical) |
| 10 | Repeat | across increasing `c` | orchestrator |

**No abstraction is hand-selected using knowledge of future tasks.** The corpus fed to
Stitch contains only programs solved *so far*; every mechanically-convertible abstraction is
admitted (deduplicated by body), and inadmissible (higher-order/curried) ones are rejected and
logged.

## 4. Configurations

- **A** — cvc5 only, base grammar, no persistent library.
- **B** — cvc5 + **hand-supplied generic primitives** `{double, inc, triple}` (control).
- **C_default** — cvc5 + Stitch auto (default options).
- **C_nocurry** — cvc5 + Stitch auto (`no_curried_bodies=True`, the documented option that
  maximizes first-order convertibility — gives the automatic approach its best chance).
- **D** — C_nocurry **+ native TRIL VM execution/verification + provenance persistence**.
- **E** — native TRIL only (no external synthesis/abstraction).
- **A2/B2/C2** — scaling arm on `{x,0,1,+,−}`, 3 repeated trials, warmup `c∈{2,3,4,6,8}` then hard test `c∈{16,32}`.

All of A–D share equivalent task specs, base grammar, and per-task timeout (25 s).

## 5. Results

### 5.1 Primary integrated cycle (`{x,0,1,+}`)

| Config | c=16 | c=24 | c=32 | total | final lib | all solved | holdout | native |
|--------|------|------|------|-------|-----------|------------|---------|--------|
| A (base) | 0.031s | 0.152s | 0.510s | 0.729s | 0 | ✓ | ✓ | n/a |
| B (hand prims) | 0.008s | 0.008s | 0.012s | 0.058s | 3 | ✓ | ✓ | n/a |
| C_default | 0.008s | 0.013s | 0.023s | 0.072s | 1 | ✓ | ✓ | n/a |
| C_nocurry | 0.005s | 0.007s | 0.006s | 0.043s | 3 | ✓ | ✓ | n/a |
| **D (full cycle)** | 0.005s | 0.007s | 0.007s | 0.043s | 3 | ✓ | **✓ all** | **✓ all** |
| E (native only) | — | — | — | — | — | **synthesis FAIL** | — | exec supplied ✓ |

Config D runs the **full cycle end-to-end**: every task synthesized, independently verified on
holdout, executed and confirmed on the native VM, persisted with provenance, and the
Stitch-discovered library grew (`lib_0, lib_1, lib_2`) and accelerated later tasks.

**Discovered library (C_nocurry/D), all fidelity-checked:**
- `lib_0(x) = x + x`  — a clean **double**, auto-discovered from `fn_0() := (+ x x)`.
- `lib_1(x) = lib_0(x)` — a double-alias (hierarchical: built on `lib_0`).
- `lib_2(p0, x) = x + p0` — an add-like 2-arg abstraction (context-capturing).

### 5.2 Scaling arm (`{x,0,1,+,−}`, 3 reps, mean±sd)

| Arm | c=16 | c=32 | speedup vs A2 (c=32) |
|-----|------|------|----------------------|
| A2 base | 0.733±0.29s | 31.43±0.77s | 1× |
| B2 hand `double` | 0.0157±0.0003s | 0.0342±0.0002s | **919×** |
| C2 auto-Stitch | 0.0376±0.0003s | 0.1753±0.0036s | **179×** |

(Absolute times vary ~2× with machine load between runs; the **ratios are stable**: B2 ≈ 920–940×,
C2 ≈ 179–187× across independent runs.)

## 6. The B-vs-C control — central finding

**Question:** does the ~800× reflect genuine automatic library learning or an obvious hand primitive?

**Answer: both, in a nuanced and measurable way.**

1. **The magnitude is mostly the obvious primitive.** Hand-supplying `double` alone (B2) reproduces
   **~919×** — matching the Phase-7B ~800×. So the dramatic speedup is explained by having the
   `double` primitive in the grammar, not by anything specific to "library learning."
2. **Automatic discovery is genuine.** Stitch **autonomously rediscovers `double`** (`lib_0(x)=x+x`)
   from solved-so-far programs with **no hand-selection**, and achieves **~179×** (C2). The speedup
   is therefore *not* merely hand-selection — the automatic pipeline does find the useful primitive.
3. **But automatic discovery is ~5× less efficient than optimal hand-selection** (179× vs 919×),
   because the auto-library carries **redundant add-like abstractions** (`lib_1` alias, `lib_2`)
   that enlarge the search space. Automatic *discovery* without a utility *filter* adds bloat.

**Implication:** the Phase-7B claim "Stitch library learning gives ~800×" should be **tempered**:
the ~800× is mostly *an obvious primitive helping a lot*; Stitch automates *finding* it but less
efficiently than optimal hand-selection. A **utility-based abstraction filter** (keep only
abstractions that are actually used / that reduce cost) is the natural next step to close the
~5× gap between automatic and hand-selected libraries.

## 7. Mechanical conversion is lossy but sound

- **Default Stitch** emits **curried / higher-order** abstractions (e.g. `(+ x)` partial
  application, `(lam (x ...))` returning a function). These do **not** mechanically port to a
  first-order cvc5 grammar — config C_default admitted only **one** add-like abstraction.
- **`no_curried_bodies=True`** yields first-order-convertible abstractions, including the clean
  `double`. This is a documented Stitch option applied uniformly (not task-specific).
- **Free-variable lambda-lifting** (the mechanical conversion) **preserves variable-sharing when a
  variable repeats** (`(+ x x)` → `lib_0(x)=x+x`, correct) but **adds trailing parameters for
  context-capturing abstractions** (`(+ x #0)` → `lib_2(p0,x)=x+p0`), and Stitch's *generalization*
  (replacing a repeated var with an invention var) can destroy the sharing that makes `double`
  useful. Convertibility is therefore **corpus-structure-dependent**.
- **Soundness:** every admitted conversion passes a behavior-preservation **fidelity check**
  (original Stitch body vs lifted body over a grid of inputs; **0 failures**), Stitch's own
  `rewrite_check=True` passes, and — end-to-end — every solution that *uses* a converted
  abstraction passes independent holdout **and** native-VM verification. The conversions are
  behaviorally correct.

## 8. Attribution (discovered-by vs executed/verified-by)

| Responsibility | Component | Native? |
|---|---|---|
| Procedure **discovery** (synthesis) | cvc5 | **external** |
| Abstraction **discovery** | Stitch | **external** |
| Abstraction **conversion** | mechanical lambda-lifting (`phase8_lib.py`) | deterministic converter |
| **Execution** | native TRIL VM (`nexus015g`) | **native** |
| **Verification** | independent evaluator + native VM + Stitch `rewrite_check` + fidelity check | hybrid |
| **Persistence** | JSON journal with provenance | orchestrator |
| Native **branch selection** | classical structural matcher (default `Selector`, `solver=None`) | **classical, NOT learned HRL** |
| Native **synthesis** | — | **ABSENT** (config E FAIL) |

No externally synthesized/imported procedure is counted as native discovery. The native VM's
contribution is **execution, verification, and persistence** — not synthesis or abstraction
discovery.

## 9. Does acquired knowledge improve future learning?

**Yes — within the external pipeline.** Configs C/D solve later (harder) tasks faster as the
Stitch-discovered library grows (library-enabled acceleration, §5). But the improvement is
produced by **cvc5 + Stitch**, not by native TRIL learning. The native VM neither synthesizes
nor discovers abstractions (config E).

## 10. Dual-axis taxonomy (summary)

| Result | Capability | Provenance |
|---|---|---|
| Integrated cycle runs end-to-end (D) | PASS | VERIFIED |
| B-vs-C control measured at scale | PASS | VERIFIED |
| Mechanical conversion lossy but sound | PASS | VERIFIED |
| Native VM synthesis | **FAIL** | VERIFIED |
| Library improves future learning (external) | PASS | VERIFIED |

Full records: `results/phase8-results.json`, `results/phase8-evidence.jsonl`.

## 11. Limitations

- **Single task family** (`c·x`). The B-vs-C control is clean here but does not establish that
  automatic discovery matches hand-selection on richer domains (conditionals, multiple variables,
  non-compositional tasks).
- **Absolute times are load-dependent** (~2× variance observed); ratios are the robust metric.
- **Automatic library has no utility filter** — the ~5× gap to hand-selection is expected to close
  with one, but that is not implemented here (would be a Phase 9 direction).
- **Higher-order abstractions are rejected**, not converted — so the automatic pipeline is limited
  to the first-order fragment. Porting higher-order abstractions would require a non-mechanical
  (semantic) conversion, which the constraints forbid doing silently.
- **Native VM execution uses small `x`** (Peano `add` is O(n) steps); large-value native execution
  was not stress-tested here.

## 12. Final assessment

1. **What can the integrated system learn natively?** Execution, verification, persistence — the
   native VM runs and checks procedures and stores them with provenance. Synthesis and abstraction
   discovery remain external (cvc5, Stitch).
2. **Which capabilities depend on externally programmed intelligence?** Procedure synthesis (cvc5)
   and abstraction discovery (Stitch). The native VM contributes no synthesis.
3. **Can it discover new competencies instead of merely selecting/importing them?** The *integrated
   system* can (Stitch discovers `double` autonomously), but the *native TRIL architecture* cannot
   (config E FAIL). Discovery is externally mediated.
4. **Does acquired knowledge improve future learning?** Yes, via the external library
   (library-enabled acceleration), not via native learning.
5. **Does composition generalize beyond predefined families?** Only the compositional `c·x` family
   was tested; generalization beyond it is NOT established.
6. **Can it revise incorrect knowledge reliably?** Not tested here; the native VM has no
   revise/retract (Phase 6 finding) — unchanged.
7. **How do performance/resources evolve as knowledge grows?** Library growth *reduces* synthesis
   time (super-linear search → near-constant with `double`), at the cost of a larger grammar;
   automatic (unfiltered) libraries grow bloat that partly offsets the gain (~5× vs hand-selected).
8. **Principal architectural bottleneck:** the native architecture has **no hypothesis-generation /
   induction** mechanism; and the automatic-abstraction pipeline has a **representation-conversion
   bottleneck** (higher-order/curried Stitch output does not mechanically port to first-order
   grammars) plus a **missing utility filter**.
9. **HRL integration vs native hypothesis generation?** This phase does not change the Phase-7A
   conclusion (learned Frontier is dominated by BFS for reachability). The bottleneck here is
   hypothesis *generation*, not selection — favoring **native hypothesis generation** (Option B)
   over routing more mechanisms through HRL selection (Option A).
10. **Smallest meaningful next experiment:** add a **utility-based abstraction filter** to the
    automatic pipeline (keep only Stitch abstractions that are actually reused in rewrites / that
    reduce held-out synthesis cost) and re-run the B-vs-C control to test whether the ~5× gap to
    hand-selection closes — on a *second*, structurally distinct task family (e.g. conditionals or
    two-variable functions) to test generality.

## 13. Reproducibility

- Harness: `experiment/PHASE8-INTEGRATED-R1/` (`phase8_lib.py`, `phase8_integrated.py`,
  `phase8_scaling.py`, `consolidate_phase8.py`).
- Runner: `scripts/11-run-phase8.ps1`.
- Environment: `venv-engine` (Python 3.11.9; cvc5 1.5.0, stitch-core 0.1.25, psutil).
- Artifact hashes: `results/phase8-results.json` → `artifact_hashes`.
- **No upstream source/checkpoint modified; no integrity gate bypassed; no external LLM at
  cognitive runtime; no commits/pushes made (held for review).**
