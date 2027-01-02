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

**Tested revisions:** `91e14de` (Phases 1–5) · `9f7b6c4` (Task 2/3, 7A) · `06fea294` (Phases 6–10) · `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (Phase 11 current-source audit).

> **Current-review scope:** earlier rows preserve phase-specific evidence and wording. Any absence claim
> applies only to the explicitly tested component/interface/revision, not automatically to the complete
> architecture; see A12.1–A12.2. Fixture-bound comparisons are not universal, missing artifacts are not
> negative capability results, and the Phase 10 corrections in A11.7–A11.12 govern current conclusions.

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
| A2.2 | In the tested `nexus015g` interface, **induction was not exposed** — the VM did not synthesize a rule from examples (executed E1/E2; confirmed again on SyGuS tasks and Phase 8 config E). | High | `absent` (tested interface); integrated `UNKNOWN` | `PHASE6-…`; `PHASE7B-…`; `PHASE8-INTEGRATED-LEARNING.md`; `results/phase8-results.json` | Absence is scoped to `nexus015g`/tested interfaces and revisions; related mechanisms elsewhere do not prove an integrated native path. |
| A2.3 | In the tested `nexus015g` interface, **revision/retraction was not exposed** (executed F1). | High | `absent` (tested interface); integrated `UNKNOWN` | `PHASE6-…`; `results/phase6-results.json` | Same scoping caveat as A2.2; external/hybrid revision mechanisms are classified separately. |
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
| A5.1 | **Storage ≠ learning in the tested Phase 4 interface:** native memory stored/retrieved/persisted concept assertions but did not expose **inheritance, transfer-via-inference, or contradiction reconsideration** there. | High | `absent` (tested interface); integrated `UNKNOWN`; full concept learning shown only via `adapter` | `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`; `phase4-results.json` (workspace root) | Adapter result is custom code, not a native capability; related mechanisms in other lineages do not prove an integrated native path. |
| A5.2 | In the Phase 5 native-only test, TRIL **did not autonomously induce** new competencies from examples (0/5); induction was **adapter-provided** (5/5 with holdout 1.0). The tested native interface provided execution, verification, abstention, and provenance persistence. | High | induction `adapter`/`absent` (tested interface); integrated `UNKNOWN`; exec/verify `native` | `PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md`; `phase5-results.json` (workspace root) | Adapter is minimal custom code; absence is limited to the tested interface/revision. |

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

### A.11 Phase 10 — historical rows and Phase 11 corrections

> **Correction notice (Phase 11):** A11.1–A11.6 are preserved as the original Phase 10 record, but
> A11.1's efficiency headline and A11.6's environment blockers are **superseded** by A11.7–A11.12.
> A11.3's original detection was offline evaluator measurement, and A11.5 is component-scoped rather
> than proof of architecture-wide absence. Use the corrected rows and `PHASE10-CORRECTIONS-PHASE11.md`
> for current conclusions.

| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A11.1 | **Active learning is ~6–8× more interaction-efficient than passive/random** (AALpy): on random 4-state Mealy machines, active **L\*** reached a fully correct model (held-out acc 1.00 on all 4 seeds) with **43–48 membership queries**; passive **RPNI** at matched budget reached only **0.69–0.99** and needed **~272–376 traces (~958–1264 steps)** for 1.00; random exploration covered 0.75–1.00 of transitions. | High | learning `external` (AALpy L*/RPNI); harness `orchestration` | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md`; `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_aalpy_results.json` | small 4-state machines; random benchmarks; equivalence oracle is random-walk (not perfect) |
| A11.2 | **Established active learner autonomously builds predictive models of unknown stateful systems** (AALpy Angluin DFA + random Mealy reproduced): discovers action consequences, selects informative interactions, refines via counterexamples (2–3 rounds). | High | learning `external` (AALpy) | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §3; `phase10_aalpy_results.json` | deterministic+resettable SUL assumed; complete output observation assumed |
| A11.3 | **Learned models persist across real process restarts; rule changes are detected via misprediction and corrected by re-learning** (acc 1.00→0.565 on rule change; re-learn 46 queries → 1.00). Correction is by re-learning, not incremental patching. | High | persistence/relearning `external` (AALpy) | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §3.3; `phase10_aalpy_results.json` | one mutation type (output flip); re-learn from scratch |
| A11.4 | **No cross-environment transfer (acc 0.00)** — memorizing one environment is **not** meta-learning. | High | transfer `none observed` | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §3.3; `phase10_aalpy_results.json` | independent random machines share no structure; transfer with shared sub-structure untested |
| A11.5 | **Native TRIL has no active automata-learning capability** — native VM `nexus015g` has no membership/equivalence query loop, observation table, or active-learning mechanism. All Phase 10 learning is AALpy's (external); TRIL incremental contribution to autonomous model learning is **absent**. Integrating AALpy models with cvc5/Stitch is **not currently justified** (representation mismatch; no demonstrated gap). | High | capability `absent` in native TRIL; assessment `orchestration` | `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §6; `repo/tril-nexus-phase6/nexus015g.py` | absence in nexus015g by code inspection; integrated-architecture absence from Phase 6 responsibility map |
| A11.6 | **Symbolic Alchemy & XLand-MiniGrid are not on PyPI** (source builds need DeepMind dm-env/dm-tree and JAX); MiniGrid 3.4.0 runs but is a partially-observable visual RL env unsuited to discrete active automata learning without a disallowed adapter. Selected environment: AALpy established benchmark SULs. | High | environment availability `external` | `PHASE10-ENVIRONMENT-MODEL-LEARNING.md`; `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_env_probe.json` | blockers recorded, not reconstructed |
| A11.7 | **Phase 10 efficiency headline corrected:** with exact total action/reset matching and identical held-out sequences, active versus passive-total mean accuracy is **0.998125 vs 0.995000** at budget 250 and **1.0 vs 1.0** at budgets 1000/5000. Eleven of 12 pairs are exactly equal; one differs by 0.0125. The original 6–8× claim is withdrawn, not generalized to all active learning. | High (paired re-audit; narrow fixtures) | learning `external` (AALpy); accounting `orchestration` | `PHASE10-CORRECTIONS-PHASE11.md` §2; `experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_interaction_reaudit_results.json` | four seeds, four-state machines, random-walk oracle; no universal or asymptotic claim |
| A11.8 | **Adaptation is not proven incremental revision:** complete fresh L*, fresh L#, and reference-assisted Adaptive L# all reached 1.0 on three mutations; complete/adaptive total-action ratios were 0.9835/1.0745/1.0644 and adaptive still used about 1000 conformance actions. A separate online monitor detected mismatches after 15/21/2 actions. | High (executed; three mutations) | learning/relearning `external` (AALpy); monitor `orchestration` | `PHASE10-CORRECTIONS-PHASE11.md` §3; `experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_revision_reaudit_results.json` | no consistent adaptive savings; detection is not autonomous rule correction; L# counter semantics preserved raw |
| A11.9 | **Environment blockers corrected:** official `xminigrid 0.9.3` CPU reset/step smoke passed (44 environments, 6 benchmarks); official Symbolic Alchemy symbolic smoke and **88/88 tests OK** were reproduced after canonical binary recovery and NumPy 1.23.5/SciPy 1.10.1 setup. | High (executed official packages) | environment `external`; no TRIL learning attribution | `PHASE10-CORRECTIONS-PHASE11.md` §4; `xminigrid_smoke_results.json`; `alchemy_reproduction_audit.json` | smoke/environment reproduction only; historical dependencies and binary checkout caveat; no agent training |
| A11.10 | **Soar chunking causal ablation passed:** official Blocks World demo produced 1 new production with `chunk always` and 0 with `chunk never`, with identical 20 sourced productions, 5 decisions and 55 firings. | Medium (one official demo) | `external` reference architecture (Soar) | `PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md` §3; `soar_chunking_ablation_results.json` | not TRIL, not general intelligence; justifications not counted as productions |
| A11.11 | **OpenNARS and Hyperon official smoke/tests passed:** OpenNARS C tests plus four NAL examples returned 0 with expected operations; Hyperon four Metta scripts and 5+8 unittest cases returned 0/OK. | Medium (official examples only) | `external` reference architectures | `PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md` §4–5; `official_architecture_verify.json` | OpenNARS examples are not independent cognitive benchmarks; Hyperon is pre-alpha; no TRIL integration |
| A11.12 | **ICARUS remains documentation-only:** official manual retrieved (HTTP 200, 285890 bytes), but no official implementation was obtained; documented URLs returned 404/TLS/403. | Low (author manual only) | `external` author claims (M), execution `absent`/NV | `PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md` §6 | **NOT_RUN / UNKNOWN**, non-promotable; no unofficial mirror substituted |

### A.12 Phase 11 — current TRIL map and improvement position

| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A12.1 | **Architecture-wide absence claims are unsupported.** Current source contains bounded/external hypothesis proposal, planning/scheduling, memory, verification and revision mechanisms in several lineages; `nexus015g` findings remain component-scoped. | High for inspected source; runtime NV | `hybrid`/`external`/`native symbolic` by mechanism | `PHASE11-TRIL-MECHANISM-MAP.md`; `results/phase11-results.json` §3; revision `d4a53b1` | sparse/LFS clone; no current end-to-end run; absent sparse directories are not project absence |
| A12.2 | **Current maintainer metrics are not independently promotable.** NEXUS-128R1 and NEXUS-142 reports are explicitly FAIL with logging TypeErrors; NEXUS-141 says IMPLEMENTED_NOT_RUN; NEXUS-151A is a maintainer audit reporting 1 correct/29 wrong and missing semantic-grounding checks. | High for report inspection; claims M/NV | maintainer reports, not independent execution | `PHASE11-TRIL-MECHANISM-MAP.md` §6; upstream report paths recorded in phase11 evidence | underlying JSON/checkpoints are LFS pointers; no repair/rerun performed |
| A12.3 | **Recommended smallest next experiment:** source-gated native verified-derivation chunking in the existing formal VM, with independent equivalence, unseen-input reuse, restart persistence, no-chunk/exact-memoization/invalid-chunk/external-generator controls. If chunking already exists, test native revision provenance instead. | Hypothesis/proposal only | `native` proposed; no result yet | `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`; `PHASE11-ARCHITECTURE-DIAGRAM.md` | **NOT_RUN / UNKNOWN**; thresholds are proposed, not achieved; no upstream modification |
| A12.4 | **HRL integration and Adaptive L# are not default priorities.** Current docs call HRL integration proposed/not implemented; prior HRL evidence is reachability-specific; Adaptive L# showed no consistent total-cost advantage in the re-audit. | Medium (bounded evidence) | comparative assessment | `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md` §9; Phase 7A and Phase 11 re-audit | does not prove HRL or adaptive methods can never help under other tasks/oracles |

### A.13 Phase 14A — grounded language learning research + reproduction

| # | Finding | Confidence | Attribution | Evidence | Limitations |
|---|---------|-----------|-------------|----------|-------------|
| A13.1 | Upstream HEAD `02fd8b4e` inventoried; newer language interfaces (163AR1…169B) store supplied annotations, use fixed schemas, or abstain on raw English — no public interface shown to acquire English from raw text (scoped, not universal). | High (public doc read) | n/a | `phase14a/PHASE14A-RELATED-WORK-AND-REPRODUCTION.md`; `phase14a/evidence.jsonl` | Public REPORT.md/README inspection; owner-run runs not re-executed. |
| A13.2 | R169-A 32/64, 8 false accepts; R169-B current chain 100% abstain on raw language, structured 163AR1 233/233+271/271; R167R2 ablations challenge cumulative benefit. | Low–Medium | maintainer-reported | upstream REPORT.md files @ `02fd8b4e`; `phase14a/results.json` | **[MAINTAINER]** — not independently reproduced. |
| A13.3 | Babel/FCG: Apache-2.0 Babel2 verified; 2025.cxgsnlp-1.9 (acquisition from sensory experience) vs 2026.conll-main.13 (annotation import) are distinct claims; local FCG execution **BLOCKED** (no Lisp runtime, downloads policy-blocked) with exact next-step commands; no reimplementation. | High (docs/license); execution BLOCKED | `external` reference | `phase14a/results.json`, `phase14a/evidence.jsonl` | No FCG run executed in this phase. |
| A13.4 | COGS dev mechanical conversion fidelity **3000/3000 set-equality** (1345/3000 exact-order; separator normalization only); dev vocab 578, 442 predicates, 5 roles, 2722 templates. | High | mechanical conversion, `orchestration` (no inference) | `phase14a/repro/cogs_dev_smoke.py`; `phase14a/results.json` | Representation fidelity only; gen/test never accessed. |
| A13.5 | Resource matrix: COGS MIT (executed), SLOG/gSCAN/BLiMP/EWoK/AmbiEnt/bAbI usable under CC/MIT with protected gold untouched, CHILDES registration-gated, WordNet link-only (R167R11 policy preserved), English Profile non-commercial breadth reference. | High (license pages) | n/a | `phase14a/RESOURCE-MATRIX.md` | No bulk downloads; links where license/privacy unresolved. |

---

## B. Maintainer-reported findings [MAINTAINER] (not independently re-verified)

Source: Discussion #6, comments `20882173` (Dec 29) and `20899271` (Dec 30); full text in
`PHASE6-NATIVE-COGNITIVE-LEARNING.md` and evaluation scratchpad. **Confidence: Low–Medium**
(single-source; many lack published artifacts — see A9.2). **Attribution: as stated by maintainer.**

> Phase 11 scope note: deterministic-equivalence and BFS comparisons are fixture-bound; they do not
> establish universal HRL uselessness. Current NEXUS-128R1/142/151A reports have the additional
> provenance limitations recorded in A12.2.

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
| C2 | **Native CEGIS-style induction + revision** over the typed VM grammar could address component-scoped hypothesis-generation and revision gaps without an external LLM; architecture-wide presence is mixed (see A12.1). | Targets A2.2/A2.3 directly; cvc5/Stitch provide baselines. | Implement minimal native CEGIS loop; ablations + negative controls. | `PHASE7B-NATIVE-LEARNING-PROPOSAL.md`; `PHASE8-PROPOSAL.md`. |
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
| D5 | "Native TRIL can induce/acquire new competencies autonomously." | **False for the tested Phase 5/6/8 interfaces** — induction was not exposed there and was adapter-provided; integrated native absence remains UNKNOWN. | `PHASE5-…`; `PHASE6-…`; `PHASE8-…` (config E). |
| D6 | "Native memory storing an assertion = semantic concept learning." | **False for the tested Phase 4 interface** — storage did not provide inheritance/inference/revision there. | `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`. |
| D7 | "Bulk `git lfs pull` is a feasible way to obtain artifacts." | **False** — filled the 476 GB D: drive to 100%. | `RESEARCH-JOURNAL.md` (Phase 6); use selective retrieval. |
| D8 | "DreamCoder can be reproduced directly on Windows Python 3.11." | **False** — legacy 2019 pins incompatible; use WSL2/Docker. | `PHASE7B-ESTABLISHED-BENCHMARKS.md` Task 4. |
| D9 | "External Python in upstream results is inherently task-specific answer-encoding." | **Overstated** — must distinguish general algorithms from task-specific encoding (Phase 7A correction). | `PHASE7A-HRL-CAUSAL-EVALUATION.md` Task 1. |
| D10 | "Phase 6 absence claims apply to the whole integrated architecture." | **Overstated** — scoped to `nexus015g`/tested interfaces only; current source audit finds mechanisms in several other lineages. | `PHASE7A-HRL-CAUSAL-EVALUATION.md` Task 1; `PHASE11-TRIL-MECHANISM-MAP.md`. |
| D11 | "Phase 10 proves a 6–8× active-learning advantage at equal total environment interaction cost." | **False as stated** — active membership-only cost was compared with passive total data cost and conformance actions/resets were omitted. Paired re-audit shows near-equivalence on the tested fixtures. | `PHASE10-CORRECTIONS-PHASE11.md` §2; `phase10_interaction_reaudit_results.json`. |
| D12 | "Phase 10 adaptation was incremental revision." | **False** — the original arm started fresh learning; reference-assisted Adaptive L# is not proven incremental and showed no consistent total-cost savings. | `PHASE10-CORRECTIONS-PHASE11.md` §3; `phase10_revision_reaudit_results.json`. |
| D13 | "No similarly named PyPI package proves Symbolic Alchemy or XLand-MiniGrid is impractical." | **False** — official `dm-alchemy` source and `xminigrid` package ran locally; Alchemy's 88 official tests passed after canonical binary/dependency setup. | `PHASE10-CORRECTIONS-PHASE11.md` §4; `alchemy_reproduction_audit.json`; `xminigrid_smoke_results.json`. |

---

## E. Unresolved research questions [UNRESOLVED]

| # | Question | Why it matters | Blocking dependency | Linked report |
|---|---------|----------------|---------------------|---------------|
| E1 | Can the native core **generate hypotheses** (induction) natively in an integrated path? | Component-scoped absence is verified, but bounded/external proposal mechanisms exist elsewhere (A12.1); open-ended native generation remains undemonstrated. | Full-current-source interface audit, then a frozen native experiment; do not assume total absence. | `PHASE11-TRIL-MECHANISM-MAP.md`; `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`. |
| E2 | Can the native core **revise/retract** incorrect knowledge reliably across components? | Revision-related mechanisms exist in several lineages; reliable integrated behavior and provenance are not independently verified. | Current artifact-backed contradiction/dependency/reverification experiment. | `PHASE11-TRIL-MECHANISM-MAP.md` §4–6. |
| E3 | Can it **formulate learning objectives** autonomously? | Maintainer lists as open. | Depends on E1. | `PHASE6-…` (maintainer open questions). |
| E4 | Do the maintainer's claimed NEXUS-118–143R1 metrics **reproduce**? | Most are non-promotable (A9.2). | **Published checkpoints + run artifacts** (maintainer artifact request drafted, not sent). | `PHASE7A-ARTIFACT-REQUIREMENTS.md`. |
| E5 | Does automatic abstraction discovery **generalize beyond c·x**? | Phase 8 tested one family. | None — needs a second task family. | `PHASE8-INTEGRATED-LEARNING.md` §11. |
| E6 | Does the learned Frontier help on **non-reachability** selection (utility/ranking)? | Phase 7A tested reachability only. | Answer-free utility fixtures. | `PHASE7A-HRL-CAUSAL-EVALUATION.md`. |
| E7 | Can semantic **grounding** of unseen entities be demonstrated end-to-end? | A4.5 is encoding-level only. | Owner-run behavioural eval. | `TASK3-INTEGRATED-ENGINE-VERIFICATION.md`. |
| E8 | What is the **asymptotic** scalability of semantic retrieval / competency discovery (vs exact-key)? | A2.4 is exact-key only, "consistent with" not proven. | Larger-scale semantic-retrieval benchmarks. | `PHASE6-SCALABILITY.md`. |
| E9 | Can **native revision** (retraction with justification-tracking over the native competency store) be demonstrated inside TRIL? | Orchestration-level revision works (A10.4); `nexus015g` lacks the tested interface, but other native/hybrid revision mechanisms exist (A12.1). | First map existing Journal/EvidenceMemory/feedback interfaces; then test dependency-aware retraction without duplicating them. | `PHASE9-KNOWLEDGE-REVISION.md`; `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md` §8. |
| E10 | Can a native verified derivation be converted into a reusable chunk that improves unseen-input execution without external generation? | Soar supplies an executed reference abstraction; current TRIL interface equivalence is not yet audited completely. | Gate-0 source audit, then the controlled chunking experiment in the Phase 11 proposal. | `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`. |
| E11 | Do active learning or reference-assisted revision provide benefits at larger scales or under other oracles? | Phase 11 found no meaningful advantage on small matched-total fixtures and no consistent Adaptive L# savings; this is not a universal negative. | Larger structured environments, alternative conformance oracles, repeated independent fixtures and total-cost accounting. | `PHASE10-CORRECTIONS-PHASE11.md` §2–3. |
| E5-status | ~~Does automatic abstraction discovery generalize beyond c·x?~~ | **Partially addressed (Phase 9):** within-sort transfer is positive (A10.5) but cross-sort is rejected and list/recursive is unrepresentable — generality is bounded by sort/representation. | Test on a second same-sort family; add datatypes for lists. | `PHASE9-CROSS-DOMAIN-TRANSFER.md`. |

---

## Reproducibility & machine-readable evidence
- **Consolidated report:** `TRIL-NEXUS-EVALUATION.md` (sections 1–24, including Phase 11 corrections).
- **Per-phase machine-readable evidence:** `results/evaluation-results.json`, `results/evidence.jsonl`,
  `results/independent_results.json`, `results/reproduce_nexus115.json`, `results/phase2_*.json`,
  `phase3-results.json` + `phase3-evidence.jsonl`, `phase4-results.json` + `phase4-evidence.jsonl`,
  `phase5-results.json` + `phase5-evidence.jsonl` (**Phase 3–5 evidence files live at the workspace
  root, not under `results/`**), `results/phase6-results.json` + `phase6-evidence.jsonl` +
  `phase6-scalability.json`, `results/phase7a-results.json` + `phase7a-evidence.jsonl`,
  `results/phase7b-results.json` + `phase7b-evidence.jsonl`, `results/phase8-results.json` +
  `phase8-evidence.jsonl`, `results/phase9-results.json` + `phase9-evidence.jsonl`,
  `results/phase10-results.json` + `phase10-evidence.jsonl` (historical; see Phase 11 corrections),
  `results/phase11-results.json` + `phase11-evidence.jsonl`, `results/task3-engine-verification.json`,
  `results/provenance-verification.json`.
- **Repro scripts:** `scripts/01…14-*.ps1` (01 setup, 02 fetch, 03 phase1, 04 owner-run, 05 phase3,
  06 phase5, 08 phase6, 09 phase7a, 10 phase7b, 11 phase8, 12 phase9, 13 phase10, 14 phase11).
- **Versioned experiments:** `experiment/PHASE3-LANGGEN-R1/`, `PHASE4-CONCEPT-R1/`,
  `PHASE5-ACQUISITION-R1/`, `PHASE6-NATIVE-BASELINE-R1/`, `PHASE7A-HRL-CAUSAL-R1/`,
  `PHASE7B-SYGUS-R1/`, `PHASE8-INTEGRATED-R1/`, `PHASE9-ADAPTIVE-LEARNING-R1/`,
  `PHASE10-ACTIVE-LEARNING-R1/`, `PHASE11-COGNITIVE-ARCH-R1/`.
- **Dual-axis taxonomy** (capability × provenance) applied from Phase 6 onward; UNKNOWN/MISMATCH
  provenance is non-promotable. Historical Phase 1–5 verdicts preserved unchanged.

## Phase 14B findings (2026-12-31)

- **Phase 14A verified:** artifacts intact; COGS dev 3000/3000 set-equality
  re-executed and matches `phase14a/results.json` (stats-block nmod caveat noted).
- **Grounded-acquisition reference (FCG/Babel) runtime status:** SBCL 2.2.9.debian
  verified working in Ubuntu WSL2 (`~/.local/share/tril-phase14b/sbcl`, apt package
  extracted, `SBCL_HOME` set); official Babel repo cloned @ `baff19f` (Apache-2.0).
  **No FCG experiment executed** — blocked by session approval on SBCL script
  execution, missing Quicklisp-hosted deps (downloads unauthorized), and gitlab 429 on
  remaining lazy fetches. 2025.cxgsnlp-1.9 NOT claimed reproduced; 2026.conll-main.13
  correctly classified as annotation-based grammar import, not grounded acquisition.
  FCG remains an external reference; never in the TRIL runtime.
- **Public curriculum pilot executed (VERIFIED):** `phase14b/pilot/` — 280 public COGS
  train items across 7 competency stages, curriculum vs matched-shuffle (seed
  20261231) arms with equal exposure (280), observable evidence separated from
  supplied LF supervision, manifest with hashes, 6/6 tests pass, gen/test untouched.
  COGS = supervised semantic parsing; not grounding evidence.
- **Machine-readable:** `phase14b/results.json`, `phase14b/evidence.jsonl`.

## Phase 14C findings (2026-12-31)

- **Phase 14B pilot re-verified:** 6/6 tests pass on re-execution; input blob SHAs match.
- **Educational contract v0.1-draft delivered (evaluator-side, negotiable):** JSON Schema
  (Draft 2020-12) for reset/teach/observe/feedback/query/save/reload/inspect with versioned
  envelope, separated transport vs learner status, provenance-tagged evidence, read-only
  evaluation query with state-hash invariant, save/reload identity hashes, diagnostic-only
  inspect, offered/consumed/rejected accounting. Conformance: **41 pass / 0 fail / 1 skipped
  of 42** (`phase14c/results.json`). Mock transport explicitly test-only.
- **Key negative result / caveat:** JSON Schema alone cannot detect semantic leakage inside
  allowed free-text fields — one negative control is syntax-valid and caught only by a
  lifecycle tripwire; final protocol must pair schema with procedural content review.
- **Tier-3 (actual learner integrity) not run:** native staged learner interface still not
  supplied by the maintainer; not simulated. Protocol conformance demonstrated ≠ cognitive
  learning demonstrated.
- **Design distinctions recorded:** 7 COGS competency groups vs full L→W→P→C→S vs parallel
  form–meaning are different claims; curriculum stage/order ≠ evidence type/availability;
  COGS train/dev = supervised semantic parsing only, never grounding evidence.
- **Babel readiness improved but execution still blocked:** `cl-quicklisp` 20150128-1 is a
  legitimate Ubuntu noble/universe package (avoids the blocked quicklisp.org download); SBCL
  script execution remains session-denied (owner action), a multi-package apt metadata query
  was smart-approve-denied this phase (reported, not retried), gitlab lazy fetches remain
  HTTP 429. No FCG experiment executed; 2025.cxgsnlp-1.9 not claimed reproduced.
- **Machine-readable:** `phase14c/results.json`, `phase14c/evidence.jsonl`.

- **Phase 18 (2026-12-31): evaluator-side R1R1 conformance is implementable and green without
  native code.** `phase18/` implements the upstream `5334647c` candidate wire profile
  (`0.3-proposed-joint-r1`) as a distinct versioned profile with pinned, hash-verified
  schemas/fixtures; 37/0/1 of 38 subprocess/schema/scorer tests pass (reproduced twice),
  reusing the Phase 16 runner and generic jsonschema. Provisional lifecycle policies
  (event-retry idempotency, fail-closed conflicting duplicates, separate request/event ID
  namespaces, identity/namespace consistency, fail-closed reload on tamper or wrong
  identity/hash, evidence accounting reconciliation, read-only exam, commitment-targeted
  feedback) all behave as specified against a public non-cognitive stub — but they remain
  UNAPPROVED proposals, not the final contract. No silent 0.1→R1R1 conversion exists
  (profiles mutually reject). Limits: stub subprocess is not a sandbox; schema cannot prove
  absence of semantic leakage (canary-tested only); canonical state-hash formula (JRQ C1)
  still OPEN and marked, not invented. Minimal M1 still requires joint approval + owner
  native adapter; native tests remain NOT_RUN.

## Phase 19–23 findings (M1 adapter evaluation)

- M1-R2 enforces all nine budget keys at the call boundary: pre-check prevention where known, measured overruns reported as resource_exhausted with actual counters (never claimed as preemption); honest ENFORCED status; durable cumulative ledger across cold reload; idempotent replay (0 cognitive executions). Verified 18/0/2 on R2 vs 8/10 fail on R1.
- Native learner acquires bounded public-fixture tasks through M1 (20/20 staged+shuffled, 15/15×5 seeds held-outs on R2) but cold-start without staged evidence abstains (0/20); persistence after cold reload holds (10/10; 5/5 per task).
- Conflict and multi-event inputs yield abstention (conflict / insufficient_evidence); the prior commitment persists — no autonomous native reconsideration demonstrated. This motivates the Phase-24 native epistemic-revision research proposal (read-only; no cognitive change).
