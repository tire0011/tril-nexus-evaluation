# TRIL-Nexus Independent Evaluation — Consolidated Research Findings

Consolidated claims with **evidence references, confidence, limitations, and capability
attribution**. Detailed reports are **linked, not duplicated**. Chronological history is in
`RESEARCH-JOURNAL.md`; open questions and next steps in `RESEARCH-ROADMAP.md`.

**Status categories (used throughout):**
- **[VERIFIED]** — independently executed/reproduced by this evaluation (strongest).
- **[MAINTAINER]** — reported by the upstream maintainer; **not** independently re-verified.
- **[HYPOTHESIS]** — plausible but untested conjecture.
- **[DISPROVEN]** — an assumption tested and shown false.
- **[UNRESOLVED]** — open research question.

**Confidence:** High = executed + independently cross-checked; Medium = executed but narrow/fixture-bound;
Low = code-inspection only or single-source.

**Capability attribution:** who/what causally produces the behavior —
`native` (TRIL core) · `external` (outside Python/tool) · `hybrid` · `adapter` (custom eval code) · `absent`.

**Tested revisions:** `91e14de` (Phases 1–5) · `9f7b6c4` (Task 2/3, 7A) · `06fea294` (Phases 6, 7B, 8).

---

## A. Independently verified findings [VERIFIED]

### A.1 Architecture & integration
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A1.1 | The codebase is **three disjoint lineages**, not one integrated pipeline; the learned language parser (NEXUS-093…116) is **not wired into** the native core's dialogue loop. | High | n/a (architectural fact) | `TRIL-NEXUS-EVALUATION.md` §5; `results/evaluation-results.json` | Static code inspection; runtime wiring could differ. |
| A1.2 | The full integrated Engine (NEXUS-078) **boots and passes integrity()** on rev `9f7b6c4`; runtime models are native (no external LM used in the pipeline). | High | `native` (boot); deps `external` | `TASK3-INTEGRATED-ENGINE-VERIFICATION.md`; `results/task3-engine-verification.json` | Behavioural eval (acquisition/sealed exams) remains owner-run. |
| A1.3 | `spacy`/`transformers` are **mandatory imports** for the full Engine but their model artifacts are **not used** in Engine-078; the clean core (`nexus009/010/015g/005r*`) imports neither. | High | `external` (import-level contamination, isolated) | `TRIL-NEXUS-EVALUATION.md` §10.3 | Broader standalone experiments (028/034/…) DO use DeBERTa/NLI/spaCy — tension with "no external LLM". |

### A.2 Native symbolic core (formal VM `nexus015g`)
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A2.1 | The formal VM **acquires procedures with recursive prerequisite discovery**, executes, **transfers to unseen inputs**, composes, **abstains** (missing/unsafe/budget/unknown), and **persists across a real process restart**. Self-test 17/17; independent probe 12 PASS / 1 NOT_RUN. | High | `native` (deterministic symbolic) | `PHASE6-NATIVE-COGNITIVE-LEARNING.md`; `results/phase6-results.json`; `experiment/PHASE6-NATIVE-BASELINE-R1/` | Symbolic import, not neural weight learning; non-negative Peano fragment only. |
| A2.2 | Native **induction is absent** — the VM cannot synthesize a rule from examples (executed E1/E2; confirmed again on SyGuS tasks and Phase 8 config E). | High | `absent` | `PHASE6-…`; `PHASE7B-…`; `PHASE8-INTEGRATED-LEARNING.md`; `results/phase8-results.json` | Absence scoped to `nexus015g`/tested interfaces; integrated architecture untested (Phase 7A correction). |
| A2.3 | Native **revision/retraction is absent** — no revise/retract mechanism (executed F1). | High | `absent` | `PHASE6-…`; `results/phase6-results.json` | Same scoping caveat as A2.2. |
| A2.4 | Native-store **scalability**: memory **O(N)** @226 B/procedure; acquisition & exact-key retrieval **O(1)**; JSON reload **O(N)**; retention intact to **N=10,000**. | Medium | `native` | `PHASE6-SCALABILITY.md`; `results/phase6-scalability.json` | "Consistent with" over measured range, **not proven asymptotic** (Phase 7A correction); exact-key retrieval only, not semantic retrieval. |

### A.3 Memory & learned core
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A3.1 | Episodic memory (`nexus010`) **persists across restart** (64/64) and does **associative retrieval 64/64 top-1 even at severe noise**, beating an exact-dict baseline on noisy cues; strict validation gates. | High | `native` (deterministic; torch similarity, no learned weights) | `TRIL-NEXUS-EVALUATION.md` §10.1; `results/phase2_memory.json` | Operates over synthetic bipolar keys, not learned semantic embeddings. |
| A3.2 | Learned HLR core (`nexus009`) **generalizes to novel graph instances within its trained domain** (5/5) with verify/repair/recover from injected faults (5/5) and clean abstention on unreachable goals. | Medium | `hybrid` (learned neural + deterministic) | `TRIL-NEXUS-EVALUATION.md` §10.1; `results/phase2_hlr.json` | Hardcoded to trained domain (16 symbols, R/S ops); not out-of-domain generalization. |

### A.4 Language interface
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A4.1 | Documented NEXUS-115/116R1 metrics **reproduce bit-for-bit** on CPU from SHA-256-verified checkpoints (independent loader). | High | `native` (learned neural) | `TRIL-NEXUS-EVALUATION.md` §6; `results/reproduce_nexus115.json` | CPU vs owner CUDA bitwise identity not claimed; narrow synthetic domain. |
| A4.2 | The learned parser **fails to generalize to unseen entities/constraints** (0/8, 0/4) vs a deterministic rule baseline (8/8, 4/4); root cause = fixed 31-word entity lexicon. | High | `native` (learned neural) — weakest learned component | `TRIL-NEXUS-EVALUATION.md` §7; `results/independent_results.json` | Owner's exam reuses one lexicon in all splits (never exposed this). |
| A4.3 | The parser **lacks abstention and fabricates** confident parses for out-of-domain/unsupported/missing-argument input. | High | `native` | `TRIL-NEXUS-EVALUATION.md` §7 | Language interface only. |
| A4.4 | **Dynamic entity binding** (inference-time, frozen checkpoint) lifts unseen parsing **0.045→1.000**, matching the deterministic baseline, **no retraining, ~0 added params**; constrained decoding adds only partial abstention. | High | `native` mechanism reconfigured at inference (no new learning) | `PHASE3-LANGUAGE-GENERALIZATION.md`; `phase3-results.json` (workspace root) | Ambiguity not preserved; false-accepts well-formed-but-unsupported input; OOV-verb tradeoff remains. |
| A4.5 | Native Engine language encoder is **open-vocabulary** (MD5+char-trigram): unseen entities encode distinctly (contrast with A4.2). | Medium | `native` | `TASK3-INTEGRATED-ENGINE-VERIFICATION.md` | **Encoding-level only**; semantic grounding of unseen entities untested (owner-run). |

### A.5 Concept learning & acquisition
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A5.1 | **Storage ≠ learning:** native memory stores/retrieves/persists concept assertions but performs **no inheritance, no transfer-via-inference, no contradiction reconsideration**. No native class-level isa/inheritance mechanism exists. | High | `absent` (native); full concept learning shown only via `adapter` | `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`; `phase4-results.json` (workspace root) | Adapter result is custom code, not a native capability. |
| A5.2 | Native TRIL **cannot autonomously induce** new competencies from examples (0/5 native-only); induction is **adapter-provided** (5/5 with holdout 1.0). Native provides execution, verification, abstention, provenance persistence. | High | induction `adapter`/`absent` (native); exec/verify `native` | `PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md`; `phase5-results.json` (workspace root) | Adapter is minimal custom code; not a native mechanism. |

### A.6 Upstream "learning" results are externally driven
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A6.1 | NEXUS-120–124 hypothesis generation/selection/library = **external Python** (native VM = executor only). | High (code fact) | `external` | `PHASE6-ARCHITECTURE-ATTRIBUTION.md`; `results/phase6-results.json` | Static code review; base grammar 308 ASTs/16 functions. |
| A6.2 | NEXUS-125–128 "HRL Frontier selection" is **observationally equivalent to deterministic graph algorithms** (125 rank read-back; 126 edge-counting; 127 BFS; 128 counting). | High (code fact) | `external` / `hybrid` (Frontier real but not causally decisive) | `PHASE6-ARCHITECTURE-ATTRIBUTION.md` | Fixture-bound (Phase 7A correction); other topologies untested. |
| A6.3 | NEXUS-136R4–143R1 hypothesis enumeration/update/retraction = **external Python** (own audits disclaim native generation); 139R1/140 "binding" = external rewrite; 142R2 "hrl_planned" = scheduling only. | High (code fact) | `external` | `PHASE6-ARCHITECTURE-ATTRIBUTION.md` | Static review. |

### A.7 HRL Frontier causal contribution
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A7.1 | The frozen learned Frontier is a **genuine learned reasoner** — 100% accuracy (sd 0) on 256 answer-free graph cells, permutation-invariant, robust to irrelevant nodes, graceful on incomplete evidence, beats trivial heuristics. | High | `native` (learned neural) | `PHASE7A-HRL-CAUSAL-EVALUATION.md`; `results/phase7a-results.json`; `experiment/PHASE7A-HRL-CAUSAL-R1/` | Reachability only; capped at 16 nodes. |
| A7.2 | **But it provides no computational advantage over classical BFS** for reachability — BFS is ~1000–1500× faster at equal accuracy and uncapped. Equivalent accuracy, detrimental speed/capacity. | High | n/a (comparative) | `PHASE7A-HRL-CAUSAL-EVALUATION.md`; `results/phase7a-results.json` | Reachability task only; other tasks untested. |

### A.8 External tool integration (cvc5 + Stitch + native VM)
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A8.1 | **cvc5 Python synthesis API works** (`Solver(TermManager())`+sygus); **Stitch works** (`stitch-core 0.1.25`, MIT) and discovers hierarchical abstractions (1.60× compression). | High | `external` tools | `PHASE7B-ESTABLISHED-BENCHMARKS.md`; `experiment/PHASE7B-SYGUS-R1/` | — |
| A8.2 | A reusable library gives a **real subsequent-synthesis speedup** (cvc5 base c=32→~30 s exponential blowup vs library c=32→0.037 s, ~800× in Phase 7B). | High | `external` (cvc5+Stitch) | `PHASE7B-…`; `results/phase7b-results.json` | Single compositional task family. |
| A8.3 | **B-vs-C control (Phase 8):** hand-supplied `double` alone → **~919×**; Stitch **autonomously rediscovers `double`** → **~179×** (genuine automatic learning, no hand-selection); automatic discovery **~5× less efficient** than hand-selection (redundant-abstraction bloat). | High | discovery `external` (cvc5+Stitch); the *magnitude* is mostly the obvious primitive | `PHASE8-INTEGRATED-LEARNING.md`; `results/phase8-results.json`; `experiment/PHASE8-INTEGRATED-R1/` | Single task family (c·x); absolute times load-dependent (~2×), ratios stable; no utility filter yet. |
| A8.4 | The **integrated cycle runs end-to-end** (config D): synthesize→verify→native-execute→persist→discover→convert→reuse, all verified; **no abstraction hand-selected using future-task knowledge**. | High | orchestration `external`; execution/verification `native`+`independent` | `PHASE8-INTEGRATED-LEARNING.md`; `results/phase8-results.json` | First-order fragment only; higher-order abstractions rejected. |
| A8.5 | Mechanical Stitch→cvc5 conversion is **lossy but sound**: default Stitch emits curried/higher-order abstractions that don't port; `no_curried_bodies=True` yields convertible ones; free-var lambda-lifting preserves variable-sharing but adds trailing params for context-capturing abstractions; all admitted conversions pass a behavior-preservation fidelity check (0 failures). | High | `external` converter (mechanical, domain-independent) | `PHASE8-INTEGRATED-LEARNING.md`; `experiment/PHASE8-INTEGRATED-R1/phase8_lib.py` | Convertibility is corpus-structure-dependent; higher-order porting would need non-mechanical conversion. |
| A8.6 | Native VM **executes/verifies/persists but cannot synthesize**; native branch selection uses the **classical structural matcher** (default `Selector`), not the learned HRL Frontier. | High | execution/verification `native`; synthesis `absent`; branch-selection `native` (classical) | `PHASE8-INTEGRATED-LEARNING.md`; `results/phase8-results.json` | — |

### A.9 Provenance & reproducibility
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A9.1 | The 015H/015IR2 formal-memory provenance **MISMATCH** on `91e14de` was root-caused to **CRLF/LF** (recorded hashes = CRLF bytes; LFS blobs = LF bytes); content intact; **resolved upstream in `9f7b6c4`**. | High | n/a (packaging) | `PROVENANCE-VERIFICATION.md`; `results/provenance-verification.json` | Corrects Task 1's "stale-provenance packaging bug" conclusion. |
| A9.2 | Most upstream quantitative claims are **not independently re-verifiable** from the published snapshot (checkpoints/run artifacts largely unpublished; `REPORT.md`-only + `.sha256` sidecars). | High | n/a (provenance gap) | `PHASE6-NATIVE-COGNITIVE-LEARNING.md`; `results/phase6-results.json` | A **provenance/evidence limitation, not a failed capability** (Phase 7A correction); affected results non-promotable. |

### A.10 Phase 9 — adaptive selection, transfer, revision, TRIL contribution
| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A10.1 | **Adaptive utility-based selection prevents degradation** as the library grows: complete library (C) slowed **15×** (0.007→0.106 s, lib 2→20) on mul_48 while adaptive top-k (D) stayed **flat** (0.007→0.010 s). | High | selection `orchestration` (utility from past outcomes); synthesis `external` (cvc5) | `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`; `results/phase9-results.json`; `experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_select_results.json` | single family (c·x); global (not spec-conditioned) utility; single run |
| A10.2 | **Random selection can catastrophically fail** — random-k on mul_64 **timed out (25 s)** (picked only linear distractors that cannot build c·x); adaptive solved it in 0.005 s. | High | selection `orchestration` | `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`; `phase9_select_results.json` | seed-dependent; one seed shown |
| A10.3 | **Type compatibility ≠ predictive utility** — type-only filtering equaled the complete library within a single Int sort (non-discriminating); only utility ranking prunes. Cross-sort (Int→BitVec), type filtering **is** essential (Int lib rejected by sort mismatch). | High | selection `orchestration` | `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`; `PHASE9-CROSS-DOMAIN-TRANSFER.md` | — |
| A10.4 | **Revision is achievable at orchestration level** (JTMS-inspired): contradiction → detection, retraction-with-archive (not overwrite), dependent cascade, reverification, preservation of unrelated knowledge; empirical-hypothesis correction distinguished from verified-procedure context-invalidation. **Not native** (native revision absent). | High | revision `orchestration` (NOT native) | `PHASE9-KNOWLEDGE-REVISION.md`; `experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_revision_results.json` | minimal JTMS; small scenario set |
| A10.5 | **Cross-domain transfer is bounded by sort/representation**: within-sort (Int) transfer positive (`double` reused for `x+2y`); cross-sort (Int→BV) rejected; recursive/list **not representable** in the native Peano fragment. | High | synthesis `external` (cvc5); representability `native` limit | `PHASE9-CROSS-DOMAIN-TRANSFER.md`; `phase9_crossdomain_results.json` | BV used base grammar; list not executed |
| A10.6 | **TRIL contribution (objective):** native VM verifies/persists correctly, but a plain **Python evaluator is ~92× faster** (0.000038 s vs 0.0035 s; Peano add O(n) steps); both persist across restart. Native synthesis/revision absent. | High | execution/verification `native` (correct, slower); synthesis/revision `absent` | `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md` §6; `phase9_tril_contribution_results.json` | single procedure; Peano fragment |
| A11.1 | **Active learning is ~6–8× more interaction-efficient than passive/random** (AALpy): on random 4-state Mealy machines, active **L\*** reached a fully correct model (held-out acc 1.00 on all 4 seeds) with **43–48 membership queries**; passive **RPNI** at matched budget reached only **0.69–0.99** and needed **~272–376 traces (~958–1264 steps)** for 1.00; random exploration covered 0.75–1.00 of transitions. | High | learning `external` (AALpy L*/RPNI); harness `orchestration` | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md`; `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_aalpy_results.json` | small 4-state machines; random benchmarks; equivalence oracle is random-walk (not perfect) |
| A11.2 | **Established active learner autonomously builds predictive models of unknown stateful systems** (AALpy Angluin DFA + random Mealy reproduced): discovers action consequences, selects informative interactions, refines via counterexamples (2–3 rounds). | High | learning `external` (AALpy) | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §3; `phase10_aalpy_results.json` | deterministic+resettable SUL assumed; complete output observation assumed |
| A11.3 | **Learned models persist across real process restarts; rule changes are detected via misprediction and corrected by re-learning** (acc 1.00→0.565 on rule change; re-learn 46 queries → 1.00). Correction is by re-learning, not incremental patching. | High | persistence/relearning `external` (AALpy) | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §3.3; `phase10_aalpy_results.json` | one mutation type (output flip); re-learn from scratch |
| A11.4 | **No cross-environment transfer (acc 0.00)** — memorizing one environment is **not** meta-learning. | High | transfer `none observed` | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §3.3; `phase10_aalpy_results.json` | independent random machines share no structure; transfer with shared sub-structure untested |
| A11.5 | **Native TRIL has no active automata-learning capability** — native VM `nexus015g` has no membership/equivalence query loop, observation table, or active-learning mechanism. All Phase 10 learning is AALpy's (external); TRIL incremental contribution to autonomous model learning is **absent**. Integrating AALpy models with cvc5/Stitch is **not currently justified** (representation mismatch; no demonstrated gap). | High | capability `absent` in native TRIL; assessment `orchestration` | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §6; `repo/tril-nexus-phase6/nexus015g.py` | absence in nexus015g by code inspection; integrated-architecture absence from Phase 6 responsibility map |
| A11.6 | **Symbolic Alchemy & XLand-MiniGrid are not on PyPI** (source builds need DeepMind dm-env/dm-tree and JAX); MiniGrid 3.4.0 runs but is a partially-observable visual RL env unsuited to discrete active automata learning without a disallowed adapter. Selected environment: AALpy established benchmark SULs. | High | environment availability `external` | `PHASE10-ENVIRONMENT-MODEL-LEARNING.md`; `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_env_probe.json` | blockers recorded, not reconstructed |

---

## B. Maintainer-reported findings [MAINTAINER] (not independently re-verified)

Source: Discussion #6, comments `20882173` (Dec 29) and `20899271` (Dec 30); full text in
`PHASE6-NATIVE-COGNITIVE-LEARNING.md` and evaluation scratchpad. **Confidence: Low–Medium**
(single-source; many lack published artifacts — see A9.2). **Attribution: as stated by maintainer.**

| Claim | Maintainer's framing | Independent status |
|---|---|---|
| NEXUS-136R4–143R1 = layered diagnostics over a **frozen** native foundation, not a new end-to-end trained core. | Architectural clarification | Consistent with A6.3 (external enumeration) — **[VERIFIED as code fact]**. |
| NEXUS-125–128 frozen `FrozenFrontierEngine` selection "is real"; **no Python fallback**. | Claims native HRL selection | **Contested** — A6.2/A7.2 show selection ≡ deterministic algorithms and Frontier dominated by BFS. |
| NEXUS-139R1–143R1 hypothesis enumeration/update in **external Python**; frozen model parses; native VM/Frontier executes/verifies. | Attributes generation to external harness | **Consistent** with A6.3 — **[VERIFIED as code fact]**. |
| NEXUS-142R2 frozen HRL planner only **scheduled** probe→reconcile→finalize (72 calls); results matched external arm exactly. | Scheduling only | **Consistent** with A6.3 — **[VERIFIED as code fact]**. |
| Maintainer: **"We do not claim native core hypothesis generation from these runs."** | Explicit disclaimer | **Consistent** with A2.2/A5.2 — **[VERIFIED]**. |
| Specific metrics (NEXUS-118R1 47/51; 120 library 8/8 vs no_library 5/8; 121–123 order effects; 141–143R1 concept induction/retraction; etc.). | Claimed results | **Not independently re-verifiable** (A9.2) — **[UNRESOLVED / non-promotable]**. |
| NEXUS-119 continual language acquisition **FAILED/inconclusive**. | Negative result | Consistent with A4.2/A5.1 — plausible **[MAINTAINER]**. |

---

## C. Hypotheses [HYPOTHESIS] (plausible, untested)

| # | Hypothesis | Rationale | How to test | Linked report |
|---|-----------|-----------|-------------|---------------|
| C1 | A **utility-based abstraction filter** (keep only Stitch abstractions actually reused / that reduce held-out cost) would close the ~5× gap between automatic (179×) and hand-selected (919×) libraries. | Phase 8 B-vs-C shows bloat is the cause. | Add filter; re-run B-vs-C. | `PHASE8-INTEGRATED-LEARNING.md` §12; `RESEARCH-ROADMAP.md`. |
| C2 | **Native CEGIS-style induction + revision** over the typed VM grammar could supply the two confirmed-absent capabilities (hypothesis generation + revision) without an external LLM. | Targets A2.2/A2.3 directly; cvc5/Stitch provide baselines. | Implement minimal native CEGIS loop; ablations + negative controls. | `PHASE7B-NATIVE-LEARNING-PROPOSAL.md`; `PHASE8-PROPOSAL.md`. |
| C3 | Automatic abstraction discovery would generalize to a **second, structurally distinct** task family (conditionals / multi-variable), not just c·x. | Phase 8 tested only c·x. | Re-run B-vs-C on a new family. | `PHASE8-INTEGRATED-LEARNING.md` §11. |
| C4 | Routing progressive acquisition through **candidate-local HRL selection** (Option A) could reduce search cost IF selection moves beyond reachability to utility scoring. | Phase 7A only tested reachability (where BFS dominates). | Test Frontier on utility/ranking tasks, not reachability. | `PHASE7A-HRL-CAUSAL-EVALUATION.md` Task 4. |
| C5 | A **spec-conditioned utility selector** (weight utility by task-spec similarity, not just global) would beat global-utility selection on cross-family probes by picking family-relevant abstractions. | Phase 9 showed global utility is "good enough" but not perfectly relevance-aware (a mul-distractor entered top-2 yet quad carried the solve). | Implement spec-similarity weighting; compare vs global on cross-family probes. | `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md` final assessment. |
| C1-status | ~~Utility filter closes the ~5× automatic-vs-hand gap~~ | **Partially addressed (Phase 9):** adaptive selection prevents bloat *degradation* (C 15× slower, D flat), but the direct 5× gap-closure on the Phase-8 B-vs-C metric was not re-measured. | Re-run Phase-8 B-vs-C with the adaptive selector. | `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`. |

---

## D. Disproven assumptions [DISPROVEN] (tested and shown false — do not repeat)

| # | Assumption | Reality | Evidence |
|---|-----------|---------|----------|
| D1 | "cvc5 is blocked / impractical (no standalone binary)." | **False** — Python synthesis API works. | `PHASE7B-ESTABLISHED-BENCHMARKS.md` (correction); `experiment/PHASE7B-SYGUS-R1/cvc5_*.py`. |
| D2 | "The learned HRL Frontier gives a computational advantage over classical algorithms." | **False for reachability** — BFS ~1000–1500× faster at equal accuracy. | `PHASE7A-HRL-CAUSAL-EVALUATION.md`; `results/phase7a-results.json`. |
| D3 | "The ~800× library speedup demonstrates automatic library learning." | **Mostly false** — magnitude is mostly the obvious `double` primitive; automatic discovery is genuine but ~5× less efficient. | `PHASE8-INTEGRATED-LEARNING.md`; `results/phase8-results.json`. |
| D4 | "The learned parser generalizes to unseen entities." | **False** — 0/8, 0/4 vs baseline 8/8, 4/4. | `TRIL-NEXUS-EVALUATION.md` §7. |
| D5 | "Native TRIL can induce/acquire new competencies autonomously." | **False** — induction is absent natively; adapter-provided. | `PHASE5-…`; `PHASE6-…`; `PHASE8-…` (config E). |
| D6 | "Native memory storing an assertion = semantic concept learning." | **False** — storage ≠ inheritance/inference/revision. | `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`. |
| D7 | "Bulk `git lfs pull` is a feasible way to obtain artifacts." | **False** — filled the 476 GB D: drive to 100%. | `RESEARCH-JOURNAL.md` (Phase 6); use selective retrieval. |
| D8 | "DreamCoder can be reproduced directly on Windows Python 3.11." | **False** — legacy 2019 pins incompatible; use WSL2/Docker. | `PHASE7B-ESTABLISHED-BENCHMARKS.md` Task 4. |
| D9 | "External Python in upstream results is inherently task-specific answer-encoding." | **Overstated** — must distinguish general algorithms from task-specific encoding (Phase 7A correction). | `PHASE7A-HRL-CAUSAL-EVALUATION.md` Task 1. |
| D10 | "Phase 6 absence claims apply to the whole integrated architecture." | **Overstated** — scoped to `nexus015g`/tested interfaces only. | `PHASE7A-HRL-CAUSAL-EVALUATION.md` Task 1. |

---

## E. Unresolved research questions [UNRESOLVED]

| # | Question | Why it matters | Blocking dependency | Linked report |
|---|---------|----------------|---------------------|---------------|
| E1 | Can the native core **generate hypotheses** (induction) natively? | The principal bottleneck (A2.2). | None technical — needs implementation (Option B). | `PHASE8-PROPOSAL.md`; `RESEARCH-ROADMAP.md`. |
| E2 | Can the native core **revise/retract** incorrect knowledge reliably? | Second confirmed-absent capability (A2.3). | Needs implementation. | `PHASE8-PROPOSAL.md`. |
| E3 | Can it **formulate learning objectives** autonomously? | Maintainer lists as open. | Depends on E1. | `PHASE6-…` (maintainer open questions). |
| E4 | Do the maintainer's claimed NEXUS-118–143R1 metrics **reproduce**? | Most are non-promotable (A9.2). | **Published checkpoints + run artifacts** (maintainer artifact request drafted, not sent). | `PHASE7A-ARTIFACT-REQUIREMENTS.md`. |
| E5 | Does automatic abstraction discovery **generalize beyond c·x**? | Phase 8 tested one family. | None — needs a second task family. | `PHASE8-INTEGRATED-LEARNING.md` §11. |
| E6 | Does the learned Frontier help on **non-reachability** selection (utility/ranking)? | Phase 7A tested reachability only. | Answer-free utility fixtures. | `PHASE7A-HRL-CAUSAL-EVALUATION.md`. |
| E7 | Can semantic **grounding** of unseen entities be demonstrated end-to-end? | A4.5 is encoding-level only. | Owner-run behavioural eval. | `TASK3-INTEGRATED-ENGINE-VERIFICATION.md`. |
| E8 | What is the **asymptotic** scalability of semantic retrieval / competency discovery (vs exact-key)? | A2.4 is exact-key only, "consistent with" not proven. | Larger-scale semantic-retrieval benchmarks. | `PHASE6-SCALABILITY.md`. |
| E9 | Can **native revision** (retraction with justification-tracking over the native competency store) be added inside TRIL? | Orchestration-level revision works (A10.4) but native revision is absent (A2.3). | Implement native justification-tracking over `nexus015g` memory. | `PHASE9-KNOWLEDGE-REVISION.md`. |
| E5-status | ~~Does automatic abstraction discovery generalize beyond c·x?~~ | **Partially addressed (Phase 9):** within-sort transfer is positive (A10.5) but cross-sort is rejected and list/recursive is unrepresentable — generality is bounded by sort/representation. | Test on a second same-sort family; add datatypes for lists. | `PHASE9-CROSS-DOMAIN-TRANSFER.md`. |

---

## Reproducibility & machine-readable evidence
- **Consolidated report:** `TRIL-NEXUS-EVALUATION.md` (sections 1–21).
- **Per-phase machine-readable evidence:** `results/evaluation-results.json`, `results/evidence.jsonl`,
  `results/independent_results.json`, `results/reproduce_nexus115.json`, `results/phase2_*.json`,
  `phase3-results.json` + `phase3-evidence.jsonl`, `phase4-results.json` + `phase4-evidence.jsonl`,
  `phase5-results.json` + `phase5-evidence.jsonl` (**Phase 3–5 evidence files live at the workspace
  root, not under `results/`**), `results/phase6-results.json` + `phase6-evidence.jsonl` +
  `phase6-scalability.json`, `results/phase7a-results.json` + `phase7a-evidence.jsonl`,
  `results/phase7b-results.json` + `phase7b-evidence.jsonl`, `results/phase8-results.json` +
  `phase8-evidence.jsonl`, `results/task3-engine-verification.json`, `results/provenance-verification.json`.
- **Repro scripts:** `scripts/01…11-*.ps1` (01 setup, 02 fetch, 03 phase1, 04 owner-run, 05 phase3,
  06 phase5, 08 phase6, 09 phase7a, 10 phase7b, 11 phase8).
- **Versioned experiments:** `experiment/PHASE3-LANGGEN-R1/`, `PHASE4-CONCEPT-R1/`,
  `PHASE5-ACQUISITION-R1/`, `PHASE6-NATIVE-BASELINE-R1/`, `PHASE7A-HRL-CAUSAL-R1/`,
  `PHASE7B-SYGUS-R1/`, `PHASE8-INTEGRATED-R1/`.
- **Dual-axis taxonomy** (capability × provenance) applied from Phase 6 onward; UNKNOWN/MISMATCH
  provenance is non-promotable. Historical Phase 1–5 verdicts preserved unchanged.
