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
`06fea2940a991c0231ee3426b346e583097cd8bc` (Phases 6–10) ·
`d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (Phase 11 current-source audit).

**Publication state (evaluation repo):** Phase 6 = `27c942e` · Phase 7A = `fe1897d` ·
Phase 7B–9 = published in reviewed history · Phase 10 = local `31515dfb70f1cbc1106b65448b2586cb39266d12`
(not pushed) · Phase 11 = local only (not pushed).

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

## Phase 11 — Cognitive architecture research and TRIL improvement (2026-12-30, current source `d4a53b1`)
- **Phase 10 review [CORRECTION/VERIFIED]:** the original active-learning efficiency comparison omitted
  active conformance actions/resets and compared membership-only active cost with total passive data cost.
  A counting-SUL re-audit recorded learning/conformance actions, resets, explicit membership queries and
  cache hits. After also correcting an initial unpaired evaluator-seed issue, final arms use identical
  held-out sequences. At matched total actions/resets, active/passive-total mean accuracy is **0.998125/
  0.995000** at budget 250 and **1.0/1.0** at 1000/5000; 11/12 pairs are exactly equal. The 6–8× headline
  is withdrawn, without claiming active learning never helps elsewhere.
- **Revision [CORRECTION/VERIFIED]:** original Phase 10 adaptation was complete relearning. Across seeds
  99/100/101, complete/fresh/reference-assisted Adaptive L# all reached 1.0; complete/adaptive total-action
  ratios were 0.9835/1.0745/1.0644 and adaptive still used about 1000 conformance actions. A separate
  online monitor detected mismatches after 15/21/2 actions; this is diagnostic detection, not autonomous
  incremental revision.
- **Soar [VERIFIED external reference]:** official `soar-sml 9.6.5` and unmodified Blocks World agent;
  `chunk always` produced 1 new production versus 0 for `chunk never`, with identical 20 sourced
  productions, 5 decisions and 55 firings. Official source `6956c194…`, BSD-2-Clause. One demo only.
- **OpenNARS [VERIFIED external reference]:** separate static Linux/musl build under WSL2; official C tests
  and `example2`, `activequestion`, `avoid`, `plandeep` all returned 0 with expected operation traces.
  Source `dc4efd0a…`, MIT. These examples do not establish general cognition or TRIL capability.
- **Hyperon [VERIFIED external reference]:** `hyperon 0.2.10`; four official Metta scripts and official
  5-test/8-test Python suites passed. Source `3f76dc46…`, MIT; project is pre-alpha.
- **ICARUS [NOT_RUN/UNKNOWN]:** official manual retrieval receipt staged as `icarus_manual_receipt.json` (HTTP 200, 285890 bytes, SHA-256 `cb4a4885…`);
  hierarchical skills, teleoreactive execution, means-ends learning and incremental symbolic acquisition
  are author claims only. Documented implementation URLs returned 404/TLS/403; no official implementation
  or unofficial substitute was used.
- **XLand-MiniGrid [CORRECTION/VERIFIED]:** official package is `xminigrid 0.9.3`; CPU smoke test passed
  with 44 environments, 6 benchmarks and valid reset/four-step observations. Dataset bytes were pinned
  by SHA-256 before deserialization; ruleset ID 10022/21000 and the Apache-2.0 dataset receipt were
  recorded without logging ruleset contents (`xland_dataset_provenance.json`). The earlier PyPI-name
  blocker was insufficient.
- **Symbolic Alchemy [CORRECTION/VERIFIED]:** official symbolic Python smoke passed without Unity/Docker.
  Initial 10 protobuf errors were root-caused to Windows CRLF expansion of binary `0x0a` bytes (38021-byte
  worktree versus 34565-byte canonical blob; CRLF→LF reproduces the canonical SHA exactly). Canonical
  archive plus NumPy 1.23.5/SciPy 1.10.1 produced **Ran 88 tests … OK**. Current NumPy exposed a separate
  legacy `np.stack(generator)` incompatibility. The serialized smoke result contains shapes/hashes only;
  full-suite raw logs contain official fixture/expected-output payloads, which are redacted in published
  copies. Hidden runtime state is not inferred either way.
- **Current TRIL map [S/M/NV]:** revision `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` inspected in a clean
  sparse/LFS-limited clone. Canonical Git blobs of root Academy modules are byte-identical to Phase 6;
  the sparse/dirty historical worktree was not used as byte evidence. Newer NEXUS-128R1–151A
  directories exist. Bounded/external induction, planning, memory, verification and revision mechanisms
  are present in several lineages, so claims that no related mechanism exists anywhere are unsupported;
  narrower integrated-native absence remains UNKNOWN. NEXUS-128R1/142
  reports are explicitly FAIL, NEXUS-141 says IMPLEMENTED_NOT_RUN, and NEXUS-151A is a maintainer audit;
  underlying JSON/checkpoints remain unavailable as LFS pointers.
- **Improvement proposal [HYPOTHESIS/NOT_RUN]:** smallest candidate is source-gated native
  verified-derivation chunking in the existing formal VM, with independent equivalence, unseen-input reuse,
  restart persistence and no-chunk/exact-memoization/invalid/external-generator controls. If an equivalent
  mechanism exists, test native revision provenance instead. No TRIL improvement was implemented or claimed.
- **Evidence-pipeline correction [CORRECTION]:** independent review found that central sanitization could
  change official `.txt` bytes after standalone JSON recorded their nested hashes; file-level manifests
  did not detect that stale reference. The sanitizer now refreshes standalone nested hashes before freezing,
  the builder rejects mismatches, and publication validation recursively checks nested path/digest pairs.
  A final context SHA-256 sidecar was added. Alchemy payload metrics now distinguish substring occurrences
  from distinct marker-file categories, official test IDs are described as redacted/generic, and ICARUS is
  consistently NOT_RUN/UNKNOWN. The new full frozen run and independent re-review are acceptance gates.
- Detail: `PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md`, `PHASE11-TRIL-MECHANISM-MAP.md`,
  `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`, `PHASE11-ARCHITECTURE-DIAGRAM.md`,
  `PHASE10-CORRECTIONS-PHASE11.md`; `results/phase11-results.json`, `results/phase11-evidence.jsonl`;
  `experiment/PHASE11-COGNITIVE-ARCH-R1/`; `scripts/14-run-phase11.ps1`.

---

## Phase 12 — Semantic grounding vs formal synthesis + Gate 0 chunking audit (2026-12-30, pinned source `d4a53b1`)
- **Preregistration discipline [VERIFIED process]:** fixtures (24 train / 16 dev / 44 holdout, independent bounded fixtures in the NEXUS-151 slot domain, disjoint from upstream curricula and the exposed GSM8K diagnostic), arms, D1–D4 evidence rules, budgets and thresholds frozen and committed (`0af739b`) BEFORE the held-out run; dev used only for harness validation.
- **A1 runtime audit [S/E]:** per-answer NEXUS-151 path mapped (guards → neural beam [LFS-blocked] → `verify_slot_program` → bind → stepwise execution → native cross-check → confidence threshold). No semantic role/entity/relation/unit predicate in the runnable interface; covered-signature check is a memorization gate; module pinning (149BR1) verified; both module selfchecks pass; 108/112 run artifacts are LFS pointers incl. `slot151.pt` → neural arm BLOCKED/UNKNOWN, no substitute reported as native.
- **A3 matched arms, holdout [E]:** oracle (a) 36/36 correct with 36/36 triple cross-checks (stepwise==independent==native). Structural arm (b): 7 correct / 29 wrong / 5 control-violating, precision 0.171 — **formal validity ≠ semantic justification reproduced on fresh data**. Order control: accepted answer changed under candidate-order shuffles in **41/44** cases (ordering artifact). Runtime arm (c) = (b) + conflict guard: abstained 3/3 on contradictions (b and d wrongly accepted 3/3) — guards and grounding are complementary. Evidence-reference arm (d) (EXTERNAL classical reference, frozen D1–D4): precision 0.780; correct on all governor-distinguishable minimal pairs, distractors 4/4, novel compositions 4/4 (b/c wrong 4/4), evidence-gap 3/3 via D4; blind on compare-vs-join, sub direction, contradictions, scope ambiguity — all declared pre-holdout. Arm b2 == b on all 44 (memorization gate inert under first-passing acceptance).
- **B Gate 0 [S]:** no native trace→chunk construction or procedure-equivalence interface in runnable lineages (all "chunk" hits are tensor batch slices); native chunking test BLOCKED; external prototype proposed, not implemented (outstanding item). Not an architecture-wide absence claim.
- **Attribution:** arms (b)/(c) exercise actual lineage runtime modules with external candidate enumeration (neural generation blocked); arm (d) is an external classical reference, not native TRIL; arm (a) is an execution upper bound. No external LLM in any runtime path; scoring outside the runtime; no upstream modification; no push.
- Detail: `PHASE12-SEMANTIC-GROUNDING.md`, `PHASE12-CAUSAL-COMPETENCY-TRANSFER.md`; `results/phase12-results.json`, `results/phase12-evidence.jsonl` (8 records); `experiment/PHASE12-SEMANTIC-GROUNDING-R1/`; `scripts/15-run-phase12.ps1`.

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
- **[DO NOT REPEAT] Phase 10 membership-only versus total-data accounting.** Always count learning and
  conformance actions/resets, explicit queries, cache effects and evaluator-only queries separately; pair
  held-out evaluator sequences across arms.
- **[DO NOT REPEAT] PyPI-name absence as an environment impracticality proof.** Test official source,
  distribution names, symbolic interfaces and historical dependencies before assigning BLOCKED.
- **[DO NOT REPEAT] architecture-wide absence from one file or sparse clone.** Record S/E/M/NV evidence
  and artifact limitations independently.
- **[DO NOT REUSE] stale Alchemy protobuf logs as a project failure.** Check binary checkout bytes first;
  canonical archive + compatible historical NumPy/SciPy passed all 88 official tests.

## Phase 13/13B/13C — semantic certification contribution candidate and independent reviews (2026-12-30/31)

- Prepared NEXUS-151B (order-invariant candidate comparison + design-only semantic
  certification contract; evidence pathway BLOCKED) and NEXUS-151C (fixes for all ten
  Phase 13B findings) as new versioned siblings on base `d4a53b14…`; no prior file modified.
- Phase 13B independent functional review (executed): 33 fresh cases × 2 runs, 33/33 OK,
  headline metrics identical across runs; precision 8/9 on unique-with-GT with demonstrated
  false-accept mode (F04); order-invariant arm 8/8 stable vs first-passing 0/8. Findings
  H1-H3, M1-M4, L1-L4; outcome PARTIAL. Manifest v1→v2 documents the pre-run2 harness
  content-check fix (run1 check vacuous at budget 0).
- Phase 13C independent functional review (executed): 74 cases (41 holdout frozen before
  any 151C code existed + 33 regression) × 2 deterministic runs × 3 arms; 74/74 OK;
  475/475 expectations matched both runs (289+186); structural precision 18/20 = 90.0%
  (151B 16/18 = 88.9%); ZERO semantic certifications (UNKNOWN by design); permutation
  3/3 stable vs parent 0/3. Manifest v1→v2→v3 corrections fully documented (pre-run H17
  arithmetic fix; post-run0 harness bug + H17 c151b.answer_sets semantics; run0-preserved:
  258/259 with single documented c151b-arm mismatch). Outcome BOUNDED_PASS (structural
  robustness only); semantic certification remains BLOCKED/UNKNOWN.
- Publication: contribution candidates prepared for fork `tire0011/TRIL-Nexus` branch
  `research/semantic-grounding`; this branch publishes the evaluation material under
  `phase13b/` and `phase13c/` with full sanitization/provenance record
  (`SANITIZATION-AND-PROVENANCE.md`). No upstream PR, comment, or DCO sign-off.
  PASS here means specified structural assertions only — not cognitive performance,
  not promotion, and no claim about unpublished NEXUS-163AR1.
## Phase 15/16 publication on research/phase15-16-contract-integration-review (2026-12-31)

- Published the evaluator-original Phase 15 (joint contract reconciliation, DESIGN ONLY;
  44 PASS / 17 FAIL-AS-EXPECTED cross-profile mismatch / 1 DONE) and Phase 16 (evaluator
  protocol infrastructure R1; 35 PASS / 0 FAIL / 1 NOT_RUN of 36, fixture-learner
  subprocess only, native NOT_RUN) artifacts as a new dedicated branch based on
  research/phase14-contract-review @ 0c8636b0. See PHASE15-16-PUBLICATION-NOTES.md.
- Independent re-runs in scratch reproduced both published count sets exactly; Phase16
  result SHA-256 manifest verified. No upstream writes, no PR, no discussion post.
