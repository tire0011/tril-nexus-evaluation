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

## Phase 14A — Independent English curriculum & grounded language learning: research + reproduction (2026-12-31, upstream HEAD `02fd8b4e`)

- **Upstream state [VERIFIED by read]:** HEAD `02fd8b4ef6dbc6c4bfdd913e59041211104bf3ab`
  ("Natural Language", 2026-12-31). Read `DOCS/docs/HISTORICAL_ARCHIVE.md` (`f62f5fc0…`),
  `CURRENT_ARCHITECTURE.md`, `LANGUAGE_CATEGORY_CURRICULUM_NOTE.md`, root `AGENTS.md`
  (owner-run rule respected), `CONTRIBUTING.md`. Newer interfaces inventoried
  (163AR1/164/166/167R2–R12R1/168-AUDIT/169-AUDIT/169A/169B): they store supplied
  annotations, use fixed schemas, or abstain on raw English — no public interface shown to
  *acquire* generalizable English from raw text; scoped, not universal.
- **Maintainer-reported [MAINTAINER], not reproduced:** R169-A 32/64 with 8 false accepts
  (H3/H6), capability PARTIAL, protocol gates true, promotion NONE; R169-B current chain
  0.00% / 100% honest abstain on raw ASDiv/MAWPS/SVAMP/exposed-50, structured 163AR1
  233/233+271/271, Transformer 166B sealed e2e 55.72% vs 167R2 20.66%; R167R2 no-letter vs
  no-words ablations (P 0.6447 vs 0.6842) challenge cumulative-benefit assumption.
- **Babel/FCG [VERIFIED docs / BLOCKED execution]:** Babel2 Apache 2.0 (LICENSE verified),
  SBCL/CCL, Windows manual; 2025.cxgsnlp-1.9 = genuine acquisition from sensory experience;
  2026.conll-main.13 = grammar import from annotations (distinct claim). Local install
  BLOCKED (no Lisp runtime; sandbox blocks downloads) — exact commands recorded, no
  reimplementation, no FCG/LLM at native inference.
- **Executed smoke [VERIFIED]:** COGS dev (MIT, blob `a1b43fa1…`) mechanical conversion
  3000/3000 set-equality; dev vocab 578, 442 predicates, roles {agent,ccomp,recipient,
  theme,xcomp}, 2722 templates; repro `phase14a/repro/cogs_dev_smoke.py`. train/gen/test
  untouched.
- **Deliverables:** `phase14a/` (related-work, curriculum protocol, resource matrix,
  results.json, evidence.jsonl). No push, no public comment, no upstream edits, no PR.
- Detail: `phase14a/PHASE14A-RELATED-WORK-AND-REPRODUCTION.md`,
  `phase14a/PHASE14A-CURRICULUM-PROTOCOL.md`, `phase14a/RESOURCE-MATRIX.md`,
  `phase14a/results.json`, `phase14a/evidence.jsonl`.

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

---

## Phase 14B (2026-12-31) — Babel/FCG reproduction attempt + public COGS curriculum pilot

- **Phase 14A verified first:** all `phase14a/` artifacts present; `cogs_dev_smoke.py`
  re-executed locally on blob-verified dev.tsv → 3000/3000 set-equality, 1345
  exact-order, matching `phase14a/results.json`. Caveat recorded: the 14A stats regex
  skips 706 `nmod` atoms (round-trip fidelity unaffected). 3000 set-equality is
  mechanical fidelity, **not** accuracy.
- **Runtime (approved mailbox worker, `reply_to 20261231-tril-phase14b-babel-runtime-02`,
  verified not assumed):** Ubuntu WSL2 `$HOME/.local/share/tril-phase14b/{packages,sbcl,babel}`;
  SBCL **2.2.9.debian** verified via extracted `usr/bin/sbcl` with
  `SBCL_HOME=.../sbcl/usr/lib/sbcl` (not on PATH; no system install).
- **Babel official repo** `gitlab.ai.vub.ac.be/ehai/babel.git` @ `baff19f` (master
  2026-06-19), Apache-2.0 verified; 1905/2941 files materialized (gitlab HTTP 429 on
  lazy fetches); `systems/fcg`, `tutorial/naming-game`, `experiments/clevr-grammar-learning`
  (= 2025.cxgsnlp-1.9 line) inspected read-only.
- **FCG execution BLOCKED, honestly:** session approval denied SBCL script execution;
  Quicklisp + deps (split-sequence/cl-ppcre/closer-mop/cl-who/cl-store/alexandria) not
  vendored and downloads unauthorized. No experiment run, nothing reimplemented, no
  claim that 2025.cxgsnlp-1.9 is reproduced; 2026.conll-main.13 = annotation-based
  grammar import (distinct claim). Metrics (baseline, learning curve, interactions,
  held-out eval, negative controls, persistence) all UNAVAILABLE.
- **Public curriculum pilot EXECUTED:** `phase14b/pilot/` — 280 items (40 × 7
  competencies) from COGS train @ `165a7b66` (MIT, blob-verified), curriculum vs
  seeded matched-shuffle arm (seed 20261231), equal exposure 280, observable sentence
  separated from supplied LF annotations, manifest with sha256/blob SHAs, 6/6 tests
  pass incl. gold-access guards. gen/test never accessed. Supervision = supervised
  semantic parsing only; no grounding, no native TRIL simulation.
- **Pending with Dragos (Discussion #6 comment 20950691):** native staged teaching
  interface (init/reset, incremental evidence, save/reload, raw English query,
  external scoring, no gold) not yet supplied — no native adapter built.
- Artifacts: `phase14b/PHASE14B-BABEL-REPRODUCTION.md`,
  `phase14b/PHASE14B-PUBLIC-CURRICULUM-PILOT.md`, `phase14b/results.json`,
  `phase14b/evidence.jsonl`, `phase14b/repro/run-phase14b.sh`, `phase14b/pilot/`,
  `phase14b/data/`, `phase14b/wsl/`.

---

## Phase 14C (2026-12-31) — Educational contract v0.1 review + evaluator-side protocol preparation

- **Phase 14B re-verified first:** `phase14b/pilot/test_pilot.py` re-executed → **6/6 PASS**;
  train/dev blob SHAs re-match (`eb101d57…`/`a1b43fa1…`); the phase14a stats-block nmod caveat
  reproduces as documented (fidelity check itself unaffected).
- **Contract draft v0.1 (evaluator-side only, negotiable):** `phase14c/schemas/` — request/response
  JSON Schema (Draft 2020-12, `jsonschema` 4.25.1) for ops reset/teach/observe/feedback/query/save/
  reload/inspect; versioned envelope; status taxonomy with `transport_status` separate from
  `learner_outcome` (accepted/abstain/unsupported/error); provenance via evidence type+origin;
  annotation only as `supplied_semantic_annotation` on paired items; reset/reload isolation with
  state/core hashes + seed pinning; query read-only in evaluation mode (state-hash invariant);
  inspect diagnostic-only; offered/consumed/rejected counts.
- **Conformance executed:** `phase14c/tests/run_conformance.py` → **41 pass, 0 fail, 1 skipped of 42**
  (8 valid + 15 negative fixtures; lifecycle: replay, conflicting duplicate, cross-arm isolation,
  wrong baseline/seed, save/reload identity, read-only query hash, missing evidence, unsupported
  capability, status attribution). Tier-3 learner-integrity SKIPPED — needs the native adapter.
  **Caveat recorded:** schema validation cannot detect semantic leakage in free text
  (`query_text_carries_gold` is syntax-valid; caught only by the lifecycle tripwire).
  Mock transport is labeled TEST TRANSPORT ONLY — protocol conformance ≠ cognitive learning.
- **Research design (design only):** arms A cumulative (owner-run), B parallel form–meaning,
  C matched shuffle (seed 20261231, prerequisite-legal only, unfair matches disclosed), D
  no-teaching; metrics with denominators incl. false accepts, justified abstention, transfer/
  retention, contradictory feedback, cold restart, causal ablation; protocol-integrity vs
  cognition verdicts separated; exam = 6 categories + evaluator-only procedure, no secret items
  created. Distinctions preserved: 7 COGS competency groups ≠ L→W→P→C→S chain ≠ parallel
  form–meaning; curriculum order ≠ evidence type/availability; COGS = supervised semantic
  parsing, not grounding.
- **Babel unblock assessment:** read-only metadata re-checked — `apt-cache policy sbcl` candidate
  2:2.2.9-1ubuntu2 (noble/universe); **new: `cl-quicklisp` 20150128-1 available as a distro
  package** (legitimate alternative to the blocked quicklisp.org download); babel @ `baff19f`,
  1905/2941 files materialized (gitlab 429, not retried). Still blocked: SBCL script execution
  (session denial, owner action), a multi-package apt metadata loop (smart-approve denial this
  phase, reported not retried), external dep clones, gitlab lazy fetches. No FCG run; no
  acquisition claim.
- **Pending with Dragos:** joint review of v0.1 API (Discussion #6 #20951199/#20951927/#20952593);
  native staged teaching interface still not supplied — no native adapter built, nothing simulated.
- Artifacts: `phase14c/PHASE14C-EDUCATIONAL-CONTRACT-REVIEW.md`, `schemas/`, `transport/`,
  `fixtures/`, `tests/`, `repro/`, `results.json`, `evidence.jsonl`.

## Phase 15 (2026-12-31) — Joint educational contract reconciliation (DESIGN ONLY)

- **Pinned sources (selective fetch, clean worktrees, LFS skip-smudge; only 5 small LFS
  objects pulled):** upstream NEXUS-170-DESIGN-A @ `8af5dcdc5e014924b52a9889bb3df8b45495b65d`
  (= current `main` tip per ls-remote; local tracking ref was stale at `06fea294` — flagged,
  no subsequent changes observed) and evaluator draft `research/phase14-contract-review` @
  `0c8636b0fd1715235963206beb5262ac98781ff6` (branch tip; includes corrections after
  `bdd165b`; no subsequent changes observed). Local changes and previous runs untouched.
- **Cross-validation executed with the existing jsonschema 4.25.1 Draft 2020-12 validator**
  (`phase15/scripts/phase15_cross_validate.py`): 12/12 schema self-checks PASS; evaluator
  tier-1 reproduced 23/23; full 14C conformance re-run in scratch copy reproduced
  **41 pass / 0 fail / 1 skipped of 42**; 17/17 cross-set checks fail only at envelope level
  (`additionalProperties`) = expected version/profile mismatch; 0 unexpected passes/fails.
  Evidence: `phase15/evidence/phase15-schema-cross-validation.json/.jsonl`.
- **Op-by-op compatibility map** (`phase15/evidence/phase15-compatibility-map.json`): wire
  incompatible for all 8 ops (expected); genuine semantic deltas in identity model, budget
  units, status enums, observe representation, feedback commitment model; native capability
  per upstream mapping (teach/save/reload AVAILABLE component-level, reset/feedback/query/
  inspect PARTIAL, raw-English query UNSUPPORTED) — not re-executed, requirements vs
  demonstrated abilities kept separate. Lossless mechanical field migration mapped; no
  semantic adapter proposed.
- **12 joint owner decisions listed** (envelope version/profiles, reset baseline + component
  manifest hashes, identities/idempotency/replay, teach track semantics, offered vs consumed
  accounting + budgets, stages/prerequisites, status taxonomy, raw English vs public
  tokenization, commitment links + conflict/retain/retract/abstain/reconsider policy without
  dictating repair, read-only exam + independently checked hashes, snapshot/cold reload,
  requirements vs abilities). Phase14C caveats re-confirmed: COGS = supervised annotations
  not grounding; dev-fidelity smoke tautological; shuffle not proven prerequisite-legal;
  schema ≠ leakage detection; mock ≠ native; 41/0/1 is protocol mechanics only.
- **Deliverables (local, unpublished):** `phase15/PHASE15-JOINT-CONTRACT-RECONCILIATION.md`,
  `phase15/PHASE15-DISCUSSION-DRAFT-FOR-DRAGOS.md`, `phase15/proposals/` (schema
  decisions/diff + evaluator test plan), `phase15/evidence/`, `phase15/scripts/`.
- **Stop point honored:** no native implementation started; waiting for joint
  owner/evaluator agreement. No publication/push/PR/comments; no upstream or published-branch
  changes; no gold/hidden data accessed; no external LLM; no training; Babel denial not
  retried (independent).

## Phase 16 (2026-12-31) — Evaluator protocol infrastructure IMPLEMENTED (R1, local, unpublished)

- **Built `phase16/PHASE16-EVALUATOR-PROTOCOL-R1/`** (new versioned local experiment,
  outside upstream source; nothing committed/pushed/posted; existing sources, evidence,
  local changes and worktrees untouched): executable evaluator protocol client/runner for
  an EXTERNAL learner subprocess (JSON-lines framed transport, stdlib subprocess only, no
  new deps; Python 3.14 + jsonschema 4.25.1 reused), bounded per-request timeout + 1 MiB
  frame cap, explicit profile selection with fail-closed unresolved joint profiles
  (`profiles.json`), strict request/response ID correlation, append-only ledger with SHA-256
  of sent bytes, local + server-side replay rejection (no implicit duplicate execution),
  transport errors strictly separated from learner outcomes. Pinned inputs reused read-only:
  evaluator contract `0c8636b0…`, upstream DESIGN-A `8af5dcdc…`, Phase15 reconciliation.
- **Custody/lifecycle/scheduler implemented and tested with a TEST-ONLY trivial fixture
  learner subprocess** (real process boundary, fresh temp dirs): allow-listed public fields
  only toward the learner, synthetic canary proves gold never crosses the boundary,
  cross-arm scope violations rejected, offered vs consumed vs rejected independently
  recounted, raw utterance byte-identical vs structured observation as distinct modes (no
  raw-English competency claimed), full reset/teach/observe/query/inspect/save/reload +
  explicit feedback disposition, manifest + independently recomputed SHA-256, fail-closed on
  corruption/traversal, cold subprocess restart restore, exam immutability via before/after
  filesystem snapshots + independently recomputed state hashes, prerequisite-legal ordering
  (L→W→P→C→S, R12 independent), no-teaching control, coverage/conditional/overall accuracy
  with explicit denominators, negative controls with false-accept rate, zero-denominator
  rates undefined.
- **Test result (protocol mechanics ONLY — fixture endpoint, NOT native cognition):**
  `scripts/15-run-phase16.ps1` (next free number, one line) → exit 0, **35 PASS / 0 FAIL /
  1 NOT_RUN of 36** (~6 s CPU Windows). The NOT_RUN is `native.learner_integration_tests` —
  requires the owner's native adapter + joint agreement; not simulated. Machine-readable
  `results/results.json`, `evidence.jsonl`, `SHA256SUMS.txt`, console log under
  `phase16/PHASE16-EVALUATOR-PROTOCOL-R1/results/`.
- **Proposed policy markers kept explicit/versioned (NOT joint agreement, fail closed):**
  only `phase14c-0.1-draft` selectable (`0.3-joint-proposed`/`upstream-0.2-proposed` raise
  ProtocolConfigError); error-class responses validated at envelope level; journal
  append-only and excluded from frozen-snapshot digests; prereq order as configurable map.
- **Deliverables:** `PHASE16-EVALUATOR-PROTOCOL-IMPLEMENTATION.md` (commands, exit, counts,
  timing, SHA-256 provenance, bugs/limits), `phase16/PHASE16-MAINTAINER-REVIEW-DRAFT.md`
  (not posted), `scripts/15-run-phase16.ps1`. Remaining native milestones: joint agreement
  on the 12 Phase15 §2 decisions → owner native adapter → re-run this harness against it.
- **Boundaries honored:** no native implementation/inference/training, no upstream or
  published-branch edits, no commits/push/PR/posts, no gold/hidden COGS data (synthetic
  canary only), no external LLM, no evaluator hypothesis generation or tutor repair, no
  Babel retry, no owner-run exams. No claims of native learning.

## Phase 17 (2026-12-31) — Joint contract review + Phase15/16 publication (DESIGN ONLY, local)

- **Published** Phase15/16 reviewed artifacts to new branch
  `research/phase15-16-contract-integration-review` @ `61600d13` (base `0c8636b0`, remote
  verified; identity tire0011; no force push). Independent scratch re-runs reproduced
  Phase16 35/0/1 and Phase15 44/17/1; Phase16 result hashes verified.
- **Independent read-only review** of upstream NEXUS-170-DESIGN-B-R1R1 @ `5334647c` (main tip,
  no newer commits): clean skip-smudge worktree, selective LFS (79 files, 79/79 SHA-256 OK),
  evaluator-owned jsonschema 2020-12 harness (owner scripts NOT executed): 105 PASS / 0 FAIL /
  2 CONFIRMED-LIMIT; 63/63 fixtures independently confirmed; 120/120 refs resolve; 10 entry
  points OK; cross-profile mismatch vs 0.1-draft expected (9/9 rejected). Evidence:
  `phase17/evidence/`. 12-decision matrix in `phase17/PHASE17-JOINT-CONTRACT-REVIEW.md`.
- **Task C proposal:** epistemic-autonomy falsifiability design (public toy trials, independent
  oracle, negative controls; R12 limits documented) + minimal native lifecycle milestone
  proposal. Phase17 output local/unpublished; no upstream writes; no native execution.

## Phase 18 (2026-12-31) — Evaluator-side R1R1 conformance implementation + subprocess tests (local)

- **Implemented** (evaluator-side only; joint approval still PENDING): `phase18/` — distinct
  versioned candidate profile `upstream-0.3-proposed-joint-r1r1-candidate`
  (`0.3-proposed-joint-r1`, pinned upstream `5334647c…`, schemas+63 public fixtures copied
  read-only with SHA-256 manifest `phase18/SHA256SUMS.txt`/`PROVENANCE.json`). Phase 16
  runner/framework/evalproto reused via sys.path; installed jsonschema 4.25.1 (Py 3.14);
  no new dependencies; no silent conversion from 0.1-draft (cross-profile 9/9 mutual reject).
- **Components:** `evalproto_r1r1/` (pinned schema loader, subprocess client with strict
  request/event/response + identity + architecture_baseline correlation, PROVISIONAL
  UNAPPROVED lifecycle checks, separate public-trace scorer); `stub/stub_learner_r1r1.py`
  PUBLIC NON-COGNITIVE stub (raw exam honestly `unsupported`, structured probe placeholder
  only; real transport + file effects: namespaced state, journals, snapshot/manifest SHA-256,
  event-idempotent retries, fail-closed reload). No native code/models/sealed exams touched;
  no cognition or answer generator; no external runtime model.
- **Tests executed (Windows, reproducible, twice identical):** `python phase18/tests/run_all.py`
  → exit 0, **37 PASS / 0 FAIL / 1 NOT_RUN of 38** (conformance 5, repeat 2, protocol 10,
  lifecycle 10, custody 2, scorer 8, native NOT_RUN). Repeats: 63/63 upstream fixtures as
  labeled; Phase16 suite re-run 35/0/1; Phase16 result manifest valid. Negative controls:
  identical retry never reexecutes, conflicting duplicate fails closed, tampered snapshot /
  other-learner reload / wrong core hash rejected, exam query read-only (no file/journal
  mutation), gold canary never crosses process boundary, oracle-silent + shuffled-evidence
  scorer controls. Evidence: `phase18/results/` (+SHA256SUMS), report
  `phase18/PHASE18-R1R1-CONFORMANCE-IMPLEMENTATION.md`, mailbox draft
  `phase18/evidence/mailbox-status-reply-20961898.md` (NOT posted).
- **Limits restated:** stub subprocess is not an OS sandbox; semantic free-text leakage not
  provable by schema (canary only); mock hash formula test-only (JRQ C1 OPEN); 2 Phase-17
  schema blind spots remain lifecycle responsibilities by design.
- **Remaining before minimal M1:** joint sign-off on 12-decision matrix; canonical state-hash
  formula freeze; owner native staged adapter (then re-run this harness; native NOT_RUN);
  Arm C schedule, tokenization ownership (JRQ C6), native recovery policy (JRQ C4),
  learner_outcome projection retention (JRQ C3) OPEN.
- **Boundaries honored:** no push/post/upstream change; Phase15/16 publication @ `61600d13`
  and older profiles/results preserved; local commit only, repo-local identity
  René <tire0011@gmx.net>; no private exams.

## Phase 19–23 — M1 native educational adapter evaluation (published on research/phase19-23-m1-evaluation)

- **Phase 19:** independent R2 joint-contract review; freeze-compat evidence audited (13/0/1; historical tree 1daf5235 missing 76/96 blobs = missing evidence, not mismatch).
- **Phase 20:** evaluator readiness + exam protocol pre-registration (public dev fixtures only; gold evaluator-only, never learner-visible).
- **Phase 21:** M1-R1 adapter implemented on local branch (35df5e8a); Tier-4 18/0/2; compat rerun 13/0/1.
- **Phase 22 (R1, historical control):** adversarial 8 pass/3 gap/1 unavailable (A3 resource-enforcement gap, A9 ledger-only refs accounting, A10 in-memory budgets; A5 symlink unavailable WinError 1314); learning 20/20 staged + 20/20 shuffled correct, cold 0/20, persistence 10/10.
- **Phase 23 (R2 = 8e660cd5):** A3 reproduced 5/5 on R1; enforcement matrix R1 8/10 fail → R2 18 pass/0 fail/2 info; Tier-4 rerun 18/0/2; hard learning 15/15 bounded held-outs per arm ×5 seeds, cold 0 correct, cold-reload 5/5 per task; conflict/multi-event → abstain, prior commitment persists, no autonomous reconsideration, no HRL-superiority claim. Intermittent WinError 5 on save observed once in learning rerun (logged, not dismissed); A5 remains privilege-unavailable.
- **Phase 24:** contribution published to fork tire0011/TRIL-Nexus branch feature/m1-native-educational-adapter @ 8e660cd5 (verified remote tip, René identity); R2 enforcement suite independently re-run 18/0/2. No upstream PR/discussion post (owner communicates after verified publication).
