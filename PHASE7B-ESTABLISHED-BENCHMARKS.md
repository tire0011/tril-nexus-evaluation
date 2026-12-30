# Phase 7B — Established Benchmarks & Existing Technology Reuse (CORRECTED)

**Correction notice:** An earlier draft of Phase 7B declared cvc5 and DreamCoder "blocked/impractical" prematurely. Reassessment with the **official APIs** shows cvc5's Python synthesis interface **works**, and **Stitch** (a dedicated library-learning tool) installs from a Windows wheel and **discovers hierarchical abstractions**. This report supersedes the premature blocker claims. All changes remain **uncommitted for review**. No upstream modification; no data deleted; no external LLM.

---

## 1. Reassessment of premature blockers

### 1.1 cvc5 Python synthesis API — **WORKS** (was wrongly called blocked)
The official API is usable; no standalone executable is required. Correct invocation pattern (cvc5 1.5.0):
- Constructor: `solver = cvc5.Solver(cvc5.TermManager())` (1.5.0 requires an explicit TermManager).
- Enable synthesis: `solver.setOption("sygus", "true")`.
- Grammar: `g = tm.mkGrammar(boundVars, [nonterminal])` then `g.addRules(nt, [productions])`.
- Declare: `solver.synthFun(name, boundVars, sort, g)`; universal vars via `solver.declareSygusVar(name, sort)` (note **name-first** order).
- Constrain + solve: `solver.addSygusConstraint(term)`; `solver.checkSynth()`; `solver.getSynthSolution(f)`.
- **Executed result:** synthesized `constant(x) = 0` for the real SyGuS `constant.sl`, and all comparative tasks (§3).

### 1.2 WSL2 / Docker for DreamCoder
- **WSL2:** Ubuntu distribution present (WSL version 2, currently Stopped).
- **Docker:** 29.10.2 installed (daemon currently stopped).
- DreamCoder *could* run under WSL2/Docker with its legacy dependency set; this was **not pursued** because it requires OCaml/opam + legacy-Python environment construction. The blocker is **environment setup effort**, not a fundamental incompatibility. (Classification revised from "impractical" to "feasible via WSL2/Docker with significant setup".)

### 1.3 Interactive benchmark — **MiniGrid smoke test PASSES**
`MiniGrid-Empty-5x5-v0` (Farama, Apache-2.0, `pip install minigrid`) executes on Windows: `EmptyEnv`, `action_space=Discrete(7)`, observation dict `{image, direction, mission}`; random steps run correctly. **Missing native interface:** the TRIL VM has no RL action-loop/policy interface and no grid-observation encoder — integrating it would require missing cognitive functionality (an agent policy), so no task-specific agent intelligence was implemented.

### 1.4 Phase 6 zero-byte file audit — **recovered & verified**
An interrupted `git reset` during Phase 6 left many working-tree `.py` files at 0 bytes (NEXUS-107/117/118/119/121/130…). The **git object database was intact**; all files were recovered via `git checkout HEAD --`. **Spot-checks confirm Phase 6 findings hold** against recovered content — e.g., `NEXUS-118/dynamic118.py` (8032 B) contains the claimed hard-coded mask logic (comment lines 15–18; `mask_positions` at line 55), and `synth120.py` retains its external enumerator. The subagents had read intact files before the truncation. **Phase 6 conclusions stand.**

## 2. Stitch — library-learning / abstraction discovery — **WORKS**
- **Paper:** arXiv:2211.16605 ("Top-Down Synthesis for Library Learning"). **Implementation:** `mlb2251/stitch` (Rust) + `stitch-core` Python bindings. **License:** MIT. **Installed:** `stitch-core 0.1.25` (pre-built Windows cp311 wheel; no Rust toolchain needed).
- **Representation:** Lisp S-expressions; lambda format `` `(lam (param body))` ``; built-in **DreamCoder interoperability** (`dreamcoder_to_stitch` / `stitch_to_dreamcoder`).
- **Executed example** (corpus of 5 arithmetic programs sharing a `double` subexpression): Stitch learned a **hierarchy** of abstractions — `fn_0() := (+ a a)`, `fn_1(#0,#1) := (lam (a (+ #1 #0)))`, `fn_2() := (fn_1 fn_0)` — achieving **1.60× compression** (cost 3232→2020) and rewriting all programs to use them.
- **Assessment:** Stitch genuinely performs **abstraction discovery / library learning** — the capability TRIL lacks natively. It should be **reused, not reimplemented**.

## 3. Comparative evaluation (executed) — does a library improve *subsequent* acquisition?
Synthesize `f(x)=c·x` for c∈{1,2,4,8,16,32} (increasing composition depth), independent of any single fixture:

| c | A: cvc5 base {x,0,1,+,−} | B: cvc5 + Stitch `double` library | speedup |
|---|---|---|---|
| 8 | 0.028 s | 0.010 s | ~2.8× |
| 16 | 0.69 s | 0.016 s | ~43× |
| 32 | **28.7–31.0 s** | **0.037 s** | **~800×** |

- **Arm A (cvc5 alone):** exponential search blowup; solutions are deep addition trees (linear in c).
- **Arm B (cvc5 + library):** near-constant time; solutions are shallow `(double (double …))` compositions (logarithmic in c). The `double` abstraction was **learned by Stitch** (`fn_0=(+ a a)`) and **mechanically converted** to a cvc5 `define-fun` + grammar production.
- **Arm C (native TRIL):** the native VM **executes/verifies** the library-composed solutions correctly on all holdouts (e.g. `double⁴(5)=80` ✓) but **cannot synthesize** (FAIL — no induction).

**Compression ≠ learning — but here compression pays off:** Stitch's 1.60× corpus compression is distinct from, and here translates into, a **~800× subsequent-synthesis speedup** on compositional tasks. **Attribution:** discovery = cvc5 (external) accelerated by Stitch library (external); execution/verification = native TRIL VM; native synthesis = absent.

## 4. Interactive benchmark assessment
MiniGrid executes (§1.3). Missing native interfaces: RL action-loop/policy, grid-observation encoding, reward-driven sequential decision-making. No task-specific agent intelligence was implemented.

## 5. Final recommendation
**Existing reusable components provide a viable foundation for continuous competency acquisition when combined with native TRIL execution/verification/persistence:**
- **cvc5** = established synthesis engine (now confirmed working via Python API).
- **Stitch** = established abstraction-discovery / library-learning engine (confirmed working; MIT; Windows wheel).
- **Native TRIL VM** = execution, verification, abstention, persistence (verified).

The **concrete, experimentally-established gap** that remains — and the **only** place custom algorithm work is warranted — is **native hypothesis generation and native revision** (Phase 6 E1/F1; Phase 7B A-synth FAIL). Everything else can be reused. See `PHASE8-PROPOSAL.md`.

**Reproduce:** `.\scripts\10-run-phase7b.ps1` (cvc5 + Stitch + native arms; requires `external/sygus-benchmarks`, `stitch-core`, `cvc5`).
