# TRIL-Nexus Independent Evaluation — Research Roadmap

Open research questions, architectural hypotheses, dependencies, and prioritized next
experiments. Consolidated claims are in `RESEARCH-FINDINGS.md`; history in `RESEARCH-JOURNAL.md`.
Detailed proposals are **linked, not duplicated**.

**Status categories:** [VERIFIED] · [MAINTAINER] · [HYPOTHESIS] · [DISPROVEN] · [UNRESOLVED]
(see `RESEARCH-FINDINGS.md` for definitions).

---

## 1. Established position (the verified baseline we build on)

- The **native symbolic core executes, verifies, abstains, persists, and transfers** procedures
  (formal VM `nexus015g`; episodic memory `nexus010`; learned HLR core within domain) — [VERIFIED].
- The `nexus015g` interface **does not provide the tested induction/revision operations** — [VERIFIED
  component-scoped]. Current source nevertheless contains bounded/external hypothesis proposal, planning,
  memory, verification and revision mechanisms in several other lineages — [VERIFIED source / runtime NV].
  Architecture-wide absence must not be inferred.
- The **principal bottleneck is an integrated, independently demonstrated native path for open-ended
  hypothesis generation and provenance-preserving revision**, not the total absence of mechanisms —
  [VERIFIED as the Phase 11 evidence boundary].
- The learned **HRL Frontier is a genuine reasoner but computationally dominated by BFS** for
  reachability — [VERIFIED]; routing acquisition through HRL selection is **not justified now**.
- An **external pipeline (cvc5 synthesis + Stitch abstraction discovery + native VM
  execution/verification/persistence) forms a viable continual-learning foundation**, but discovery
  remains external and automatic abstraction discovery is ~5× less efficient than hand-selection —
  [VERIFIED].
- **Autonomous finite-state model learning is achievable with external AALpy**, but Phase 11 corrected the
  efficiency claim: at matched total actions/resets and identical held-out sequences, active and passive
  accuracy are near-equivalent on the tested four-state fixtures (budget-250 means 0.998125/0.995000;
  budgets 1000/5000 both 1.0). Models persist; original adaptation was complete relearning; reference-
  assisted Adaptive L# showed no consistent savings; no cross-environment transfer was observed.
  `nexus015g` lacks the tested active-learning interface, but this is not an architecture-wide absence
  proof — [VERIFIED corrected Phase 10/11 evidence].
- **Phase 12 (executed, frozen preregistration `0af739b`):** on 44 held-out independent fixtures, the
  runnable NEXUS-151 structural certification path accepted 7 correct vs 29 wrong answers (precision
  0.171) and its accepted answer changed under candidate-order shuffles in 41/44 cases — **formal
  validity is not semantic justification, reproduced on fresh data** [VERIFIED, fixture-bound]. The
  contradiction guard, fail-closed abstention, execution-conditional-on-correct-spec (36/36 triple
  cross-checked), and provenance/module pinning all work [VERIFIED]. No semantic role/unit grounding
  predicate exists in the runnable interface (interface-scoped, not architecture-wide) [VERIFIED S/E].
  An external frozen evidence-rules reference reached 0.780 precision with declared blind spots —
  guards and grounding are complementary [VERIFIED, external attribution]. Gate 0 found no native
  trace→chunk interface in runnable lineages; the native chunking test is BLOCKED and an external
  prototype is proposed but not implemented [VERIFIED source-scoped / OUTSTANDING].

## 2. Architectural hypotheses (the live Option A vs Option B debate)

| Option | Hypothesis | Current evidence | Verdict so far |
|---|---|---|---|
| **A** — Route newer progressive acquisition/induction through the NEXUS-128 candidate-local **HRL selection** architecture. | Learned selection could cut search cost / improve generalization. | Frontier ≈ BFS in accuracy but ~1000–1500× slower and size-capped **for reachability** [VERIFIED]. Non-reachability (utility/ranking) selection **untested** [UNRESOLVED E6]. | **Not justified now** for reachability-based selection. Keep open only for non-reachability utility scoring. |
| **B** — Develop or integrate a **native, revisable hypothesis-generation** mechanism inside the core. | Targets the integrated native generation/revision gap without assuming other lineages are empty. | `nexus015g` interface gaps verified; bounded/external mechanisms exist elsewhere [S/E/NV]. External cvc5/Stitch prove reference value, not native discovery. Phase 12 Gate 0: no trace→chunk interface in runnable lineages [S]. | **Gate-0 audit executed (Phase 12): native chunking BLOCKED on interface absence.** Redirect to a semantic-grounding evidence-predicate layer in the existing slot runtime (Phase 12 A recommendation); broader induction remains a later option. |

**Recommendation [HYPOTHESIS, updated after Phase 12]:** the Phase 11 candidate (source-gated native
verified-derivation chunking) is now **Gate-0-blocked**: no trace→chunk or procedure-equivalence
interface exists in the runnable lineages at `d4a53b1`, and checkpoints are LFS-unavailable. The
smallest justified next step is instead a **semantic-grounding interface** in the existing NEXUS-151
slot runtime: add an evidence-predicate layer (role/unit/context binding over a bounded observation
callback, evidence-gap abstention via completeness rules, and retention of the existing conflict
guard) — Phase 12 measured that structural certification alone accepts wrong specs at 0.171 precision
while a frozen external evidence-rule reference reached 0.780 with declared blind spots, and that
guards and grounding are complementary. Implement natively only after owner approval; keep the
external prototype clearly labeled. The external chunking prototype (Phase 12 B §3) remains an
outstanding option once a trace→chunk interface exists.

## 3. Open research questions [UNRESOLVED]

Cross-reference `RESEARCH-FINDINGS.md` §E. The highest-value open questions:

1. **E1 — Integrated native hypothesis generation (induction).** Can the core synthesize a procedure from
   examples natively when bounded/external mechanisms in other lineages are accounted for? Component-scoped
   absence is verified; open-ended integrated generation remains open.
2. **E2 — Integrated native revision/retraction.** Can existing native/hybrid revision mechanisms reliably
   retract incorrect knowledge with dependency provenance across a real integrated path?
3. **E3 — Autonomous learning-objective formulation.** Can it decide *what* to learn next?
4. **E4 — Reproducibility of maintainer claims.** Do NEXUS-118–143R1 metrics reproduce given the
   artifacts? (Blocked on published checkpoints — see §4.)
5. **E5 — Generality of automatic abstraction discovery** beyond the c·x family.
6. **E6 — Learned selection on non-reachability tasks** (does the Frontier ever beat classical?).
7. **E7 — End-to-end semantic grounding** of unseen entities (beyond encoding-level).
8. **E8 — Asymptotic scalability** of semantic retrieval / competency discovery (vs exact-key).
9. **E9 — Native verified-derivation chunking.** Can a native trace produce a semantically equivalent,
   reusable procedure that beats no-chunk and exact-memoization controls on unseen inputs?
10. **E10 — Scale/oracle dependence of active and adaptive learning.** Do benefits appear on larger
    structured environments or with other conformance oracles when total interactions are counted?

## 4. Dependencies

| Dependency | Type | Status | Action |
|---|---|---|---|
| Published **checkpoints + machine-readable run artifacts** for NEXUS-118–143R1 | External (maintainer) | **Missing** — blocks E4; most claims non-promotable [VERIFIED gap] | Maintainer artifact request **drafted, not sent** (`PHASE7A-ARTIFACT-REQUIREMENTS.md`): frontier checkpoint paths+hashes+sizes; Request B for 136R4 LM line. **Awaiting user approval to send.** |
| Owner-run behavioural evaluation (acquisition / sealed exams / scoring / training) | External (maintainer convention) | Owner-run only; not bypassed | Respected throughout; owner-run commands in `scripts/04-owner-run-commands.ps1`. |
| WSL2 / Docker for DreamCoder reproduction | Environment | Present (Ubuntu WSL2; Docker 29.10.2, daemon stopped) | Only if DreamCoder reproduction is prioritized; legacy-deps setup effort. |
| Disk space | Environment | D: 476 GB, ~58 GB free (was 100% in Phase 6) | Cleanup **proposed, not executed** (needs approval); selective-LFS strategy in use. |
| SyGuS-Org/benchmarks **license** | Legal | **No LICENSE file** in repo — redistribution rights unclear [VERIFIED flag] | Clarify before redistributing benchmark tasks. |

## 5. Prioritized next experiments

Ordered by (scientific value × feasibility). Each lists acceptance criteria and negative controls.

### P0 — Native verified-derivation chunking  *(Phase 11 proposal; smallest next experiment / NOT_RUN)*
- **Goal:** determine whether an existing native TRIL interface can turn a verified multi-step derivation
  into a reusable procedure that improves unseen-input execution, without external generation or answer
  leakage. Complete Gate 0 in `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md` first; if an equivalent mechanism
  exists, test it rather than implementing a duplicate.
- **Method:** native trace → candidate chunk → independent semantic-equivalence proof → unseen-input reuse
  → real restart persistence. Compare no-chunk, exact-input memoization, supplied/invalid chunks, and an
  explicitly labeled external-generator control. If chunking already exists, substitute the native
  revision-provenance experiment in proposal §8.
- **Acceptance (proposed, not achieved):** independent equivalence on all eligible development/held-out
  inputs; zero false acceptance of invalid chunks; trace/proof/dependency provenance and unchanged
  integrity gates; suggested ≥30% median native-step reduction at equal correctness on ≥20 held-out
  fixtures per family; benefit must exceed exact memoization; unrelated knowledge preserved.
- **Resource/scalability:** frozen CPU/time/memory budgets; separate trace/chunk/verification/execution/
  retrieval costs; initial library sizes 10/100/1000; no asymptotic claim beyond measurements.
- **Linked:** `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`; `PHASE11-TRIL-MECHANISM-MAP.md`;
  `PHASE11-ARCHITECTURE-DIAGRAM.md`; `results/phase11-results.json`.

### P1 — Utility-based adaptive abstraction selection  *(EXECUTED in Phase 9 — Sec 2/4)*
- **Result [VERIFIED]:** adaptive utility-based selection **prevents degradation** as the library grows
  (complete library 15× slower, adaptive flat); **random selection can catastrophically fail** (timeout);
  **type-only filtering == complete** within one sort (type ≠ utility). Persistence across restart verified.
- **Linked:** `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`; `experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_select.py`.

### P1b — Spec-conditioned utility selector  *(later follow-up; Phase 11 P0 is now the smallest candidate)*
- **Goal:** test whether weighting utility by **task-spec similarity** (relevance) beats global-utility
  selection on cross-family probes (Hypothesis C5). Phase 9 showed global utility is good-enough but not
  perfectly relevance-aware.
- **Method:** track utility per (abstraction, spec-signature); select top-k by spec-conditioned utility;
  compare vs global-utility, complete, and random on held-out cross-family probes.
- **Acceptance:** spec-conditioned selection matches/exceeds global on cross-family probes and excludes
  family-irrelevant high-global-utility abstractions.
- **Linked:** `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md` final assessment; `RESEARCH-FINDINGS.md` C5.

### P2 — Minimal native CEGIS-style induction + revision over the typed VM grammar  *(targets E1+E2; Option B)*
- **Goal:** give the native core a genuine, revisable hypothesis-generation loop without an external LLM.
- **Method:** implement a small native counterexample-guided induction loop over the `nexus015g`
  typed grammar: enumerate candidate hypotheses natively, execute on examples via the VM, use
  counterexamples to refine, and support retraction with provenance. Use **cvc5 as an oracle/baseline**
  and Stitch for abstraction discovery comparison.
- **Acceptance:** native loop induces a held-out-generalizing rule on a task the VM previously could
  only import (contrast A2.2); revision retracts a planted wrong rule and re-induces correctly (contrast A2.3).
- **Negative controls:** no-counterexample ablation; recency-only vs cumulative evidence; fresh vs
  persistent memory; unsupported-target abstention.
- **Linked:** `PHASE7B-NATIVE-LEARNING-PROPOSAL.md`; `PHASE8-PROPOSAL.md`.

### P3 — Non-reachability learned-selection test  *(resolves E6; decides Option A's fate)*
- **Goal:** determine whether the learned Frontier ever beats classical algorithms on **utility/ranking**
  selection (not reachability).
- **Method:** answer-free candidate-utility fixtures; compare frozen Frontier vs deterministic scoring
  vs random control; candidate-order/label permutation; independent holdouts.
- **Acceptance:** pre-registered metric; Frontier must beat the deterministic reference on held-out
  topologies to justify Option A.
- **Linked:** `PHASE7A-HRL-CAUSAL-EVALUATION.md` Task 4.

### P4 — Reproduce maintainer claims given artifacts  *(resolves E4; unblocks promotion)*
- **Goal:** independently re-verify NEXUS-118–143R1 metrics.
- **Blocked on:** published checkpoints + run artifacts (maintainer artifact request).
- **Linked:** `PHASE7A-ARTIFACT-REQUIREMENTS.md`.

### P5 — DreamCoder reproduction via WSL2/Docker  *(optional; abstraction-discovery reference)*
- **Goal:** reproduce a manageable DreamCoder domain as a reference baseline for native abstraction discovery.
- **Blocked on:** legacy-deps environment setup (WSL2/Docker).
- **Linked:** `PHASE7B-ESTABLISHED-BENCHMARKS.md` Task 4.

### P6 — Model-guided synthesis: does a learned predictive model reduce cvc5 search cost?  *(deferred hypothesis; not the Phase 11 priority)*
- **Goal:** test whether an AALpy-learned predictive model of an environment can **generate targeted
  training examples** that reduce cvc5 synthesis search cost (Phase 10 Sec 6 hypothesis). Only pursue if a
  concrete task demonstrates the gap — do not force integration (Phase 10 constraint).
- **Method:** learn a Mealy model of a task environment via AALpy L\*; use the model to simulate and emit
  informative input/output examples; compare cvc5 synthesis time/success with model-generated examples vs
  random examples vs no model, at matched example budgets.
- **Acceptance:** model-generated examples reduce cvc5 search effort (time or candidate evaluations) vs
  random examples at matched budget on held-out tasks; negative control = random-example budget matched.
- **Caution:** Phase 11 withdrew the original active-efficiency headline; this hypothesis must stand on a
  newly demonstrated synthesis gap, not on the superseded 6–8× claim.
- **Linked:** `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §6/§10 (historical);
  `PHASE10-CORRECTIONS-PHASE11.md`; `RESEARCH-FINDINGS.md` A11.7–A11.8.

### P6b — Active learning scale-up  *(extends Phase 10 to larger state spaces)*
- **Goal:** measure how active-vs-passive interaction efficiency scales with state-space size and oracle
  choice (Phase 10/11 used only 4-state machines). Test whether any advantage appears at larger scale;
  do not assume one. Count total actions, resets, whole membership/cached queries (not action units),
  conformance interactions and cache effects, with paired held-out sequences and memory/time scaling.
- **Linked:** `PHASE10-CORRECTIONS-PHASE11.md` §2 and §8 limitations; `RESEARCH-FINDINGS.md` E11.

## 6. Dead ends & approaches NOT to repeat  [DISPROVEN]

See `RESEARCH-FINDINGS.md` §D for the full list. Key ones:
- Do **not** re-attempt direct DreamCoder reproduction on Windows Python 3.11 (legacy pins).
- Do **not** do bulk `git lfs pull` (fills the drive); use selective retrieval / existing clones.
- Do **not** assume cvc5 is blocked (Python API works) or that the module is `stitch` (it is `stitch_core`).
- Do **not** claim the learned Frontier beats classical algorithms for reachability (it does not).
- Do **not** attribute the ~800× library speedup to "automatic library learning" without the B-vs-C
  control (it is mostly the obvious primitive).
- Do **not** count externally synthesized/imported procedures as native discovery (attribution rule
  applied throughout).
- Do **not** reuse Phase 10's 6–8× active-learning headline or call its fresh relearning incremental
  revision; use `PHASE10-CORRECTIONS-PHASE11.md` and the final paired JSON.
- Do **not** classify Alchemy/XLand as blocked solely from a PyPI name/import failure; official executions
  and the 88-test Alchemy suite are now recorded.
- Do **not** infer current TRIL architecture-wide absence from `nexus015g`, one report, or the sparse clone.
  Conversely, external/hybrid mechanisms do not disprove a narrower integrated-native absence claim;
  that claim remains UNKNOWN until tested through the relevant integrated interface.

## 7. Standing constraints (apply to all future work)

No external LLM at cognitive runtime · no new cognitive adapters presented as native · no upstream
source/checkpoint modification · no checkpoint retraining during baseline eval · no integrity-gate
bypasses · no sealed exams/hidden graders/answer keys · no task-specific intelligence disguised as
infrastructure · observation callbacks expose only legitimate evidence · executing a supplied
procedure ≠ autonomous discovery · preserve negative/inconclusive results · dual-axis taxonomy
(capability × provenance) on every result · frozen run ID/input hashes and sanitized evidence required
for promotion · local commits permitted for history; **no push/publish without explicit approval**.

## Phase 13+ roadmap (from Phase 13B/13C reviews)

- **Maintainer decision needed:** semantic evidence pathway design authorization — no
  native evidence-production interface exists in the runnable lineage; the 151B/151C
  contract defines what a conforming provider must expose. Do not add a standalone
  semantic classifier to fill the gap (AGENTS.md rule 7).
- **Neural candidate generation arm:** blocked on unfetched LFS checkpoint `slot151.pt`;
  no substitute may be reported as native.
- **Covered-signature memorization gate:** left unchanged in 151B/151C; whether to
  strengthen it (e.g. NEXUS-149F `quantity_coverage_mismatch`) is a separate maintainer
  decision.
- **Portable contract patterns:** share the 13B failure/fix table and harness design with
  the maintainer; request updated source/checkpoint/provenance for NEXUS-163AR1 if he
  wants these contract checks adapted to the new architecture. Align before any PR.
- **Provider trust:** the certification contract cannot detect forged provenance (H38);
  provider trust remains a maintainer decision, not an automatable check.
## 12. Phase 15/16 published for joint review; next gate is Phase 17 (2026-12-31)

- `research/phase15-16-contract-integration-review` publishes the Phase15 reconciliation
  and Phase16 evaluator protocol R1 bundle (verified counts above).
- **Next gate:** Phase 17 independent read-only review of upstream NEXUS-170-DESIGN-B-R1R1
  (DragOOneD01/TRIL-Nexus @ 5334647c) — schema/fixture validation with the generic
  jsonschema 2020-12 validator, cross-field semantics, 12-decision classification — plus
  an epistemic-autonomy falsifiability design. Hard stop before any native
  implementation/inference; joint approval on the 12 Phase15 §2 decisions still pending.
