# TRIL-Nexus Independent Evaluation — Research Journal

Chronological log of experiments, discoveries, failures, and corrections across the whole
project. This is the **narrative history**; consolidated claims live in `RESEARCH-FINDINGS.md`;
open questions and next steps live in `RESEARCH-ROADMAP.md`. Detailed reports are **linked, not
duplicated**.

**Legend for entry status:**
- **[VERIFIED]** — independently executed/reproduced by this evaluation.
- **[MAINTAINER]** — reported by the upstream maintainer; not independently re-verified.
- **[HYPOTHESIS]** — untested conjecture.
- **[DISPROVEN]** — an assumption that was tested and shown false.
- **[CORRECTION]** — a prior conclusion that was revised (original preserved).
- **[BLOCKED]** — could not be executed; exact blocker recorded.

**Tested upstream revisions:** `91e14de5a00123b599ab3a6c4228b9351dd6d887` (Phases 1–5, pinned) ·
`9f7b6c44c44ffafa1aca1590526f924d7aa84767` (Task 2/3 provenance fix; Phase 7A checkpoints) ·
`06fea2940a991c0231ee3426b346e583097cd8bc` (Phases 6, 7B, 8).

**Publication commits (evaluation repo):** Phase 6 = `27c942e` · Phase 7A = `fe1897d` ·
Phase 7B + Phase 8 = staged, uncommitted (held for review).

---

## Phase 1 — Language interface evaluation (2026-12-28, rev `91e14de`)
- Cloned upstream; recorded commit; read README/AGENTS.md/architecture docs. Root `AGENTS.md`
  forbids dev agents from running anything (owner-run convention); user authorized read-only eval.
- **Discovery [VERIFIED]:** three **disjoint lineages**, not one pipeline — (A) foundation
  byte-level transformers, (B) native HLR/HRL+Frontier+formal-VM "cognitive core", (C) learned
  neural language transducers (NEXUS-093…116R2R1). The learned parser (C) is **not wired into**
  the core's dialogue loop (B); the README single-flow diagram is aspirational.
- **Discovery [VERIFIED]:** documented NEXUS-115/116R1 metrics **reproduce bit-for-bit** on CPU
  from SHA-256-verified checkpoints via an independent loader (runs *were* executed despite stale
  `IMPLEMENTED_NOT_RUN` labels).
- **Discovery [VERIFIED]:** learned parser **fails to generalize to unseen entities** (0/8, 0/4)
  while a ~150-line deterministic rule baseline scores 8/8, 4/4. Root cause: parser masks only a
  fixed 31-word entity lexicon. One genuine edge: OOV *verb* morphology (5/5 vs 3/5) via char n-grams.
- **Discovery [VERIFIED]:** parser has **no abstention** and **fabricates** confident parses for
  out-of-domain / unsupported-relation / missing-argument input.
- **BLOCKED:** native core dynamic capabilities gated behind integrity-checked `setup()` + LFS chain.
- Detail: `TRIL-NEXUS-EVALUATION.md` §1–9; `results/evaluation-results.json`, `results/evidence.jsonl`.

## Phase 2 — Native cognitive core (rev `91e14de`)
- Fetched minimal native-core LFS subset (~156 MiB, all SHA-256-verified); full chain is 37.29 GiB.
- **Discovery [VERIFIED]:** formal VM (`nexus015g`) — symbolic procedure **acquisition with
  recursive prerequisite discovery**, transfer to unseen inputs, composition, **persistence across
  a real process restart**, abstention, recovery gates. Genuine but **deterministic symbolic**, not
  neural weight learning.
- **Discovery [VERIFIED]:** episodic memory (`nexus010`) — persistence (64/64), associative retrieval
  **64/64 top-1 even at severe noise**, strict validation gates; beats exact-dict baseline on noisy
  cues. Caveat: synthetic bipolar keys, not learned embeddings.
- **Discovery [VERIFIED]:** learned HLR core (`nexus009`) — boots (4 hash gates pass); **5/5** novel-graph
  reasoning; verify/repair/recover from single+double faults (5/5); negative control abstains
  (UNREACH). Caveat: hardcoded to trained domain (16 symbols).
- **Discovery [VERIFIED]:** formal-memory **provenance MISMATCH** on `91e14de` (015H/015IR2
  `summary.json` hashes ≠ data files). Gate **fails closed** (mechanism genuine) but full runtime not
  reproducible from public snapshot.
- **Discovery [VERIFIED]:** full Engine import chain pulls **undeclared `spacy`/`transformers`**
  (contradicts "torch+numpy only" and "no external LLM" at import level); clean core is isolated from this.
- Detail: `TRIL-NEXUS-EVALUATION.md` §10–12; `results/phase2_*.json`.

## Task 1 — Provenance investigation (rev `91e14de`)
- Investigated the 015H/015IR2 mismatch. Initial conclusion: "stale-provenance packaging bug."
- Detail: `TASK1-PROVENANCE-INVESTIGATION.md` (original conclusion preserved).

## Task 2 — Provenance root cause & correction (2026-12-29)
- **CORRECTION [VERIFIED]:** root cause is **CRLF/LF** — recorded hashes are SHA-256 of original
  Windows **CRLF** bytes; published LFS blobs contain **LF** bytes. CRLF-normalizing reproduces every
  recorded hash; content intact. Mechanism: `nexus015c.write`=text-mode (CRLF on Windows) vs
  `nexus015c.sha`=raw bytes. **Corrects Task 1.** Upstream fix commit `9f7b6c4` restored CRLF bytes.
- Detail: `PROVENANCE-VERIFICATION.md`, `results/provenance-verification.json`.

## Task 3 — Integrated Engine (NEXUS-078) boot (rev `9f7b6c4`)
- **Discovery [VERIFIED]:** full Engine **now boots and passes integrity()** — both Phase-2 blockers
  resolved (provenance fixed upstream; `spacy`/`transformers` installed in isolated `venv-engine`).
  `Engine('cpu')` OK; runtime models native; **0 VRAM**; 39.65M params; 576 MiB peak RSS.
- **Discovery [VERIFIED]:** `spacy`/`transformers` **packages mandatory to import** but model
  artifacts **not used** in Engine-078 pipeline. Native language encoder is **open-vocabulary**
  (MD5+char-trigram) — unseen entities encode distinctly (contrast with Phase-1 parser 0/8).
  Encoding-level only; semantic grounding untested (owner-run).
- Behavioural evaluation (acquisition/sealed exams/scoring) remains **owner-run**.
- Detail: `TASK3-INTEGRATED-ENGINE-VERIFICATION.md`, `results/task3-engine-verification.json`.

## Phase 3 — Language generalization, inference-time (rev `91e14de`)
- Four variants share the **same frozen** NEXUS-115 checkpoint; only inference mechanism differs.
- **Discovery [VERIFIED]:** root cause of unseen-entity failure **confirmed** — normalizing argument
  spans to `@ent` on the frozen checkpoint parses every unseen case (copy/pointer mechanism is sound).
- **Discovery [VERIFIED]:** **Variant B (dynamic entity binding)** lifts unseen parsing **0.045→1.000**,
  matching the deterministic baseline, **no retraining, ~0 added params**. Restores realize→verify for
  unseen entities. Variant C (constrained decode) adds only **partial** abstention; still false-accepts
  well-formed-but-unsupported input. Ambiguity not preserved (neural commits; baseline abstains).
- Detail: `PHASE3-LANGUAGE-GENERALIZATION.md`; `phase3-results.json` (workspace root); `experiment/PHASE3-LANGGEN-R1/`.

## Phase 4 — Incremental concept learning (rev `91e14de`)
- Three systems (A original / B native `nexus010` memory / C custom reference store) over frozen
  synthetic concepts with hidden tests + real restart persistence.
- **Discovery [VERIFIED]:** **storage ≠ learning.** Native memory (B) stores/retrieves/persists concept
  assertions but does **no inheritance, no transfer-via-inference, no contradiction reconsideration**.
  Adapter (C) shows full concept learning — **custom code, not native**. No native class-level
  isa/inheritance mechanism exists.
- **Discovery [VERIFIED]:** integration PASS — Phase-3 parser bound OOV `daxu` + concept store confirmed
  `isa(daxu,container)`.
- Built interactive playground (stdlib browser UI) with explicit native-vs-adapter labeling.
- Detail: `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`; `phase4-results.json` (workspace root); `experiment/PHASE4-CONCEPT-R1/`.

## Phase 5 — Autonomous competency acquisition (rev `91e14de`)
- Controlled comparison A (native) / B (native+minimal induction adapter) / C (pure-Python reference) / D (ablations).
- **Discovery [VERIFIED]:** native VM **imports/executes** pre-written procedures but has **no inductive
  synthesis**. Native-only **cannot induce (0/5)**; native+adapter induces 5/5 with holdout 1.0.
  Composition (succ∘double) discovered by adapter; active-learning/correction works via adapter;
  unsupported targets **abstain**; broken Selector **abstains** (no fabrication).
- **Central finding [VERIFIED]:** native TRIL **cannot discover/induce** competencies — that capability
  is **adapter-provided**. Native provides execution, verification, abstention, provenance persistence.
- Detail: `PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md`; `phase5-results.json` (workspace root); `experiment/PHASE5-ACQUISITION-R1/`.

## Phase 6 — Native cognitive learning, integration & scalability (rev `06fea294`)
- Three parallel read-only code-analysis workstreams (118–124; 125–128; 136R4–143R1) + **executed**
  probes on the `nexus015g` VM. Maintainer-authorized interfaces (Discussion #6) respected.
- **Discovery [VERIFIED]:** native VM self-test **17/17 PASS**; independent probe **12 PASS / 1 NOT_RUN**
  — prerequisite discovery, execution, transfer, composition execution, abstention, restart persistence.
- **Discovery [VERIFIED]:** native **induction and revision CONFIRMED ABSENT** (executed E1/E2, F1).
- **Discovery [VERIFIED as code facts]:** upstream "learning"/"selection"/"binding" results in
  NEXUS-118–143R1 are **externally driven** (hypothesis gen/selection/library = external Python;
  125–128 "HRL Frontier selection" observationally equivalent to deterministic graph algorithms;
  136R4–143R1 enumeration/update/retract = external Python).
- **Discovery [VERIFIED]:** native-store scalability — memory **O(N)** @226 B/proc; acquisition &
  exact-key retrieval **O(1)**; reload **O(N)**; retention intact to **N=10,000**.
- **BLOCKED [provenance gap]:** most upstream quantitative claims not independently re-verifiable
  (checkpoints/run artifacts largely unpublished) — marked BLOCKED/UNKNOWN, non-promotable.
- **Failure encountered:** D: drive hit 100% during a bulk LFS pull (~10–36 GB); stopped; selective-LFS
  strategy adopted thereafter.
- **Taxonomy extended:** dual-axis (capability × provenance) applied to all results.
- Detail: `PHASE6-NATIVE-COGNITIVE-LEARNING.md`, `PHASE6-ARCHITECTURE-ATTRIBUTION.md`,
  `PHASE6-SCALABILITY.md`, `PHASE6-ARCHITECTURE-DIAGRAM.md`; `results/phase6-*.json`.

## Phase 7A — HRL Frontier causal contribution (frozen checkpoints, rev `9f7b6c4`)
- **Task 1 [CORRECTION]:** independently reviewed Phase 6; **five overstatements corrected without
  altering evidence** (absence scoped to `nexus015g`; external Python split into general-algorithms vs
  task-specific answer-encoding; BFS-equivalence fixture-bound; missing checkpoints = evidence limit not
  negative capability; latency "consistent with" not "proven" asymptotic). Phase 6 **published** (`27c942e`).
- **Task 3 [VERIFIED — central experiment]:** frozen `FrozenFrontierEngine` (all 4 checkpoint SHA-256
  match `nexus009_reference.json`) on **answer-free** graph fixtures (independent BFS oracle; no winner
  encoded). 256 cells (8 topologies × 4 sizes × 4 reps × 2 seeds): **Frontier accuracy 1.0000 (sd 0)**,
  permutation-invariant, robust to irrelevant nodes, graceful on incomplete evidence, beats trivial
  heuristic — **BUT BFS is ~1000–1500× faster** at equal accuracy and uncapped (Frontier capped at 16 nodes).
  **Conclusion: genuine learned reasoner but computationally DOMINATED by BFS for reachability.**
- **Task 4:** routing newer acquisition through HRL selection **not justified now**.
- **Task 2:** disk audited (~58 GB free); cleanup proposed not executed; maintainer artifact request
  drafted (not sent).
- Phase 7A **published** (`fe1897d`).
- Detail: `PHASE7A-HRL-CAUSAL-EVALUATION.md`, `PHASE7A-ARTIFACT-REQUIREMENTS.md`; `results/phase7a-*`;
  `experiment/PHASE7A-HRL-CAUSAL-R1/`.

## Phase 7B — Established benchmarks & reusable mechanisms (rev `06fea294`)
- **Task 2:** assessed 8 established benchmarks (SyGuS, cvc5, DreamCoder, Symbolic Alchemy, XLand-MiniGrid,
  MiniGrid/BabyAI, ARC-AGI-2, ScienceWorld) — **none directly compatible** with the native VM interface
  (interface mismatch, not cognitive failure). Licensing flag: SyGuS-Org/benchmarks has **no LICENSE file**.
- **Task 3 [VERIFIED]:** native VM executes+verifies supplied SyGuS solutions (constant, commutative,
  recursive absdiff) but **cannot synthesize**; upstream synth120 enumerator discovers via **external**
  Python (unary-only). Bitvector/sign-conditional tasks unsupported (absent from Peano fragment).
- **Task 4 [BLOCKED]:** DreamCoder reproduction blocked by legacy 2019 Python pins incompatible with 3.11,
  OCaml solver, PyTorch recognizer, uninitialized submodules. Documented, not reconstructed.
- **CORRECTION (premature blockers reassessed):** an earlier draft wrongly called cvc5/DreamCoder
  "blocked." Reassessment: **cvc5 Python synthesis API WORKS** (`Solver(TermManager())`+sygus);
  **Stitch WORKS** (`stitch-core 0.1.25`, MIT, Windows wheel; module `stitch_core`).
- **Discovery [VERIFIED]:** comparative eval — cvc5 base grammar **exponential blowup** (c=32→~30 s);
  cvc5 + Stitch-learned `double` library **~800× faster** (c=32→0.037 s); native VM executes/verifies but
  cannot synthesize. MiniGrid smoke test PASS.
- **Failure encountered & recovered:** interrupted `git reset` left many 0-byte `.py` files; recovered
  from intact git objects via `git checkout HEAD --`; spot-checks confirm Phase 6 findings hold.
- Detail: `PHASE7B-ESTABLISHED-BENCHMARKS.md` (corrected); `results/phase7b-*`;
  `experiment/PHASE7B-SYGUS-R1/`.

## Phase 8 — Integrated continual learning (cvc5 + Stitch + native VM) (rev `06fea294`)
- Built integrated cycle harness; configs A–E + scaling arm (A2/B2/C2, 3 reps).
- **Discovery [VERIFIED]:** full cycle runs **end-to-end** (config D): cvc5 synthesizes → independent
  holdout verification → native VM executes/confirms → provenance persistence → Stitch discovers
  abstractions from solved-so-far → mechanical lambda-lifting conversion (fidelity-checked, 0 failures;
  `rewrite_check=True`) → later tasks faster. All 9 tasks solved; all checks correct.
- **Discovery [VERIFIED] — B-vs-C control (central):** hand-supplied `double` alone → **~919×**;
  Stitch **autonomously rediscovers `double`** → **~179×** (genuine automatic learning); but automatic
  discovery **~5× less efficient** than hand-selection (redundant-abstraction bloat).
- **Discovery [VERIFIED]:** mechanical Stitch→cvc5 conversion **lossy but sound** — default Stitch emits
  curried/higher-order abstractions that don't port; `no_curried_bodies=True` yields convertible ones;
  free-var lambda-lifting preserves variable-sharing but adds trailing params for context-capturing
  abstractions; convertibility is corpus-structure-dependent.
- **Discovery [VERIFIED]:** native VM **executes/verifies/persists but cannot synthesize**; native branch
  selection = **classical structural matcher**, not learned HRL. Discovery stays external.
- Detail: `PHASE8-INTEGRATED-LEARNING.md`; `results/phase8-*`; `experiment/PHASE8-INTEGRATED-R1/`.

## Phase 9 — Adaptive knowledge selection, transfer & revision (rev `06fea294`)
- **Sec 1 [research]:** surveyed existing solutions — Stitch compression-utility pruning, DreamCoder
  PCFG (wake-sleep), SyGuS typed nonterminals, Doyle/de Kleer TMS + pure-Python LTMS. Reused these
  rather than implementing new mechanisms without a demonstrated gap.
- **Sec 2+4 [VERIFIED]:** adaptive utility-based abstraction selection (utility from real past outcomes)
  **prevents degradation** as the library grows — complete library (C) slowed 15× (0.007→0.106 s, lib 2→20)
  while adaptive top-k (D) stayed flat (0.007→0.010 s) on mul_48. Base grammar blows up exponentially on
  large tasks (mul_64 base=11.6 s). **Random selection catastrophically failed** (mul_64 TIMEOUT — picked
  only linear distractors that cannot build c·x). **Type-only filtering == complete library** within one
  sort → type compatibility ≠ predictive utility. Persistence across a fresh process restart verified.
- **Sec 5 [VERIFIED, orchestration-level]:** JTMS-inspired revision — contradiction triggered detection,
  retraction-with-archive (not overwrite), dependent cascade, reverification, and preservation of
  unrelated knowledge; empirical-hypothesis correction distinguished from verified-procedure
  context-invalidation. ALL checks passed. NOT a native capability (native revision absent).
- **Sec 3 [VERIFIED]:** cross-domain transfer — within-sort (Int) transfer positive (double reused for
  x+2y); conditional (ite) solvable in LIA; cross-sort (Int→BitVec) REJECTED by sort mismatch (type
  filtering essential across sorts); recursive/list NOT representable in the native Peano fragment.
- **Sec 6 [VERIFIED, objective]:** native VM, Python evaluator, and cvc5 all verify correctly and persist
  across restart; BUT the plain Python evaluator is **~92× faster** than the native Peano VM. Native
  synthesis/revision remain absent. External synthesis/abstraction not claimed as native.
- Detail: `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`, `PHASE9-CROSS-DOMAIN-TRANSFER.md`,
  `PHASE9-KNOWLEDGE-REVISION.md`; `results/phase9-results.json`, `results/phase9-evidence.jsonl`;
  `experiment/PHASE9-ADAPTIVE-LEARNING-R1/`; `scripts/12-run-phase9.ps1`.

---

## Phase 10 — Autonomous experimental learning (AALpy active automata learning) (rev `06fea294`)
- **Goal:** move from externally supplied examples / static synthesis toward **autonomous acquisition of
  environmental knowledge through interaction**, reusing the established **AALpy 2.1.0** library (no custom
  benchmark or algorithm).
- **Sec 2 [BLOCKED/VERIFIED]:** Symbolic Alchemy (`dm_alchemy`) and XLand-MiniGrid (`xland-minigrid`) are
  **not on PyPI** (source builds need DeepMind dm-env/dm-tree and JAX). MiniGrid 3.4.0 runs (smoke test
  passed) but is a partially-observable visual RL env unsuited to discrete active automata learning without
  a disallowed adapter. **Selected environment:** AALpy's own benchmark SULs (Angluin DFA + random Mealy).
- **Sec 1 [VERIFIED]:** reproduced AALpy Angluin DFA — active **L\*** learned the correct 4-state DFA (17
  membership queries + 354 eq steps, 3 rounds, acc 1.00); passive **RPNI** from 400 traces (acc 1.00).
- **Sec 3/4 [VERIFIED]:** on random 4-state Mealy machines (seeds 11/22/33/44), **active L\* reached a fully
  correct model (acc 1.00 every seed) with 43–48 membership queries**; passive RPNI at matched budget reached
  only **0.69–0.99** and needed **~6–8× more interactions** (~272–376 traces) for 1.00; random exploration
  covered 0.75–1.00 of transitions. Active is ~6–8× more interaction-efficient.
- **Sec 5 [VERIFIED]:** model **persists** across a fresh-process restart (470-byte .dot); a **rule change is
  detected** via misprediction (acc 1.00→0.565) and **corrected by re-learning** (46 queries → 1.00); **no
  cross-environment transfer (acc 0.00)** — memorization ≠ meta-learning.
- **Sec 6 [VERIFIED assessment]:** integrating AALpy finite-state models with cvc5/Stitch is **not currently
  justified** (representation mismatch; no demonstrated gap). **Native TRIL has no active-learning
  capability** (nexus015g has no query loop / observation table) — capability UNSUPPORTED. Config E NOT_RUN;
  Config F UNSUPPORTED.
- **Attribution (critical):** ALL learning here is **AALpy's (external)**; not evidence of native TRIL
  intelligence.
- **API gotchas fixed:** Mealy RPNI data must be **prefix-closed** `[(prefix,last_output),...]`; passive
  models can be **input-incomplete** (query raises KeyError → count as generalization failure); `model.save`
  needs path-without-ext + `file_type='dot'`, `load_automaton_from_file(path, automaton_type='mealy')`;
  `AutomatonSUL` has no `.state`, `MealyMachine` no `.reset()`; don't shadow the results-path var with the
  output-alphabet list.
- Detail: `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md`, `PHASE10-ENVIRONMENT-MODEL-LEARNING.md`;
  `results/phase10-results.json`, `results/phase10-evidence.jsonl`;
  `experiment/PHASE10-ACTIVE-LEARNING-R1/`; `scripts/13-run-phase10.ps1`.

---

## Cross-cutting corrections & dead ends (to prevent repeated work)
- **[DISPROVEN] "cvc5 is blocked (no standalone binary)."** → Python API works; use
  `cvc5.Solver(cvc5.TermManager())` (no-arg constructor raises TypeError), `mkGrammar` 2-arg + `addRules`,
  `declareSygusVar(name, sort)` (name-first).
- **[DISPROVEN] "Stitch module is `stitch`."** → module is `stitch_core`; install with
  `pip install --only-binary=:all: stitch-core` (plain install hangs building Rust from source; no Rust
  toolchain on this machine). Lambda format is `(lam (param body))`, not `(lam (param) body)`.
- **[BLOCKED] DreamCoder direct reproduction on Windows Python 3.11** — legacy 2019 pins
  (numpy 1.16.4, matplotlib 3.1.0, Pillow 6.0.0, frozendict, pathos) incompatible; default OCaml solver;
  PyTorch recognizer; uninitialized submodules. Use WSL2/Docker if pursued; do not re-attempt direct.
- **[DISPROVEN] "bulk `git lfs pull` is feasible."** → filled D: (476 GB) to 100% in Phase 6. Use
  selective retrieval / existing verified clones only.
- **[CORRECTION] Phase 6 overstatements** (5) corrected in Phase 7A Task 1 — see `RESEARCH-FINDINGS.md`.
- **[CORRECTION] Phase 7B premature "blocked" labels** for cvc5/DreamCoder corrected on reassessment.
- **[DISPROVEN] "the ~800× library speedup = automatic library learning."** → Phase 8 B-vs-C control:
  mostly the obvious primitive; automatic discovery is genuine but ~5× less efficient than hand-selection.
