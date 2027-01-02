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

## 2. Architectural hypotheses (the live Option A vs Option B debate)

| Option | Hypothesis | Current evidence | Verdict so far |
|---|---|---|---|
| **A** — Route newer progressive acquisition/induction through the NEXUS-128 candidate-local **HRL selection** architecture. | Learned selection could cut search cost / improve generalization. | Frontier ≈ BFS in accuracy but ~1000–1500× slower and size-capped **for reachability** [VERIFIED]. Non-reachability (utility/ranking) selection **untested** [UNRESOLVED E6]. | **Not justified now** for reachability-based selection. Keep open only for non-reachability utility scoring. |
| **B** — Develop or integrate a **native, revisable hypothesis-generation** mechanism inside the core. | Targets the integrated native generation/revision gap without assuming other lineages are empty. | `nexus015g` interface gaps verified; bounded/external mechanisms exist elsewhere [S/E/NV]. External cvc5/Stitch prove reference value, not native discovery. | **Favored only after Gate-0 source/interface audit.** Smallest current candidate is native verified-derivation chunking; broader induction remains a later option. |

**Recommendation [HYPOTHESIS]:** prioritize a **source-gated native verified-derivation chunking**
experiment using existing TRIL execution/verification/persistence interfaces, with independent equivalence
and negative controls. Use cvc5/Stitch/Soar/OpenNARS as **references and oracles**, not as permanent
runtime dependencies or evidence of native discovery. Revisit Option A only if a non-reachability
selection task shows a learned advantage; do not prioritize Adaptive L# as a proven revision win.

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

### P7 — Phase 14A grounded-language track (STARTED 2026-12-31; research + protocol done, native arms pending)

- **Done [VERIFIED]:** upstream inventory @ `02fd8b4e`; resource matrix with licenses;
  COGS dev fidelity smoke 3000/3000; curriculum protocol + 4-arm design in
  `phase14a/PHASE14A-CURRICULUM-PROTOCOL.md`; Babel/FCG documented as external reference
  (execution BLOCKED locally, exact commands recorded).
- **Maintainer-reported inputs [M]:** R169-A 32/64 + 8 false accepts; R169-B raw-language
  abstain vs 163AR1 233/233+271/271; R167R2 ablations.
- **Next (smallest):** (1) Dragon decision on Babel/FCG role (external reference vs borrowed
  mechanism vs neither); (2) owner-run arm exposing the staged curriculum runner to an
  evaluator-supplied public teaching set (smallest owner action, cf.
  `scripts/04-owner-run-commands.ps1`); (3) optional WSL/Docker SBCL + Quicklisp FCG
  minimal grounded experiment with held-out objects and replay; (4) phase 14B = run
  protocol arms B/C/D diagnostics on public splits only if the interface exists — otherwise
  UNSUPPORTED with justification. Independent exam custody plan (hashes, evaluator-only
  scoring) to be agreed with Dragon before any exam is created; no exam created in 14A.
- **Linked:** `phase14a/` (all deliverables + `results.json` + `evidence.jsonl`).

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
- Do **not** treat maintainer-reported R169-A/R169-B/167R2-ablation numbers as reproduced; they are
  [MAINTAINER] until an independent or owner-verified run exists (Phase 14A).
- Do **not** conflate FCG grounded acquisition (2025.cxgsnlp-1.9) with FCG grammar import from
  annotations (2026.conll-main.13), and do not call FCG/LLM during native inference.
- Do **not** bulk-import WordNet as "learned knowledge"; the R167R11 chain avoided it — links only
  unless the owner agrees otherwise.

## 7. Standing constraints (apply to all future work)

No external LLM at cognitive runtime · no new cognitive adapters presented as native · no upstream
source/checkpoint modification · no checkpoint retraining during baseline eval · no integrity-gate
bypasses · no sealed exams/hidden graders/answer keys · no task-specific intelligence disguised as
infrastructure · observation callbacks expose only legitimate evidence · executing a supplied
procedure ≠ autonomous discovery · preserve negative/inconclusive results · dual-axis taxonomy
(capability × provenance) on every result · frozen run ID/input hashes and sanitized evidence required
for promotion · local commits permitted for history; **no push/publish without explicit approval**.

## 8. Phase 14B outcome and next gate (2026-12-31)

- Public COGS teaching-set pilot delivered and tested (`phase14b/pilot/`, 6/6): curriculum
  vs matched-order arms, equal exposure, evidence/annotation separation, gold-access guards.
- FCG/Babel external reference: runtime verified (SBCL 2.2.9.debian, WSL2), repo inspected
  @ `baff19f`, **execution blocked** (approvals + Quicklisp deps + gitlab 429) — recorded,
  not worked around. Next gate for any FCG claim: owner-run documented experiment
  (naming game or clevr-grammar-learning) with held-out evaluation; tutorial parses with
  hand-supplied rules do not count as acquisition.
- Next gate for native TRIL curriculum arms: Dragos's staged teaching interface
  (Discussion #6 comment 20950691) — until supplied, arms remain evaluator-side/public only.

## 9. Phase 14C outcome and next gate (2026-12-31)

- **Educational contract v0.1-draft delivered and conformance-tested** (`phase14c/`):
  8 op schemas, 8 valid + 15 negative fixtures, **41 pass / 0 fail / 1 skipped of 42**;
  Phase 14B pilot re-verified 6/6. Draft is negotiable — joint review with Dragos
  (Discussion #6 #20951199/#20951927, our reply #20952593) is the next gate before any
  implementation.
- **Protocol vs cognition kept separate:** conformance proves mechanics only; tier-3
  learner-integrity tests remain SKIPPED until the native staged learner interface
  exists. Schema cannot detect free-text semantic leakage — procedural control required.
- **Research design pre-registered:** arms A (cumulative, owner-run) / B (parallel
  form–meaning) / C (matched shuffle, seed 20261231, prerequisite-legal only) /
  D (no-teaching); exam = 6 categories, evaluator-only procedure, no secret items.
- **Babel track:** `cl-quicklisp` confirmed as distro package (readiness improved);
  execution still blocked on SBCL script-execution denial (owner action) + gitlab 429 +
  unauthorized external dep clones. No FCG run; no acquisition claim.
- Next gates: (1) owner joint review of v0.1 API; (2) owner-supplied native staged
  teaching interface → then smallest discriminating native experiment (A vs C vs D on the
  verified 280-item public fixture); (3) owner-run Babel experiment only after denials
  are resolved through normal controls.

## 10. Phase 15 outcome and next gate (2026-12-31)

- **Joint contract reconciliation delivered (DESIGN ONLY, local):** upstream
  NEXUS-170-DESIGN-A @ `8af5dcdc` vs evaluator draft @ `0c8636b` compared op-by-op;
  schemas cross-validated with jsonschema 4.25.1 (12/12 self-checks, 23/23 tier-1, 17/17
  expected envelope-level cross mismatches, 14C 41/0/1 reproduced); compatibility map +
  evidence JSON/JSONL + proposed schema decisions/diff + evaluator test plan + discussion
  draft for Dragos under `phase15/`.
- **Next gates (unchanged, now sharper):** (1) joint owner/evaluator agreement on the 12
  listed decisions (envelope version/profiles, identity tuple, budgets, status taxonomy,
  observe representation, feedback policy, hash canonicalization, snapshot/cold reload);
  (2) only then the smallest native milestone: isolated reset/teach/observe/query/inspect/
  save/reload (+feedback as applicable), explicit capability flags, honest abstention, cold
  restore, no evaluator inference in the learner; (3) Babel track still owner-action
  (SBCL denial + dependency sourcing), not retried.
- No native run executed; no order or model-improvement claim; protocol conformance kept
  separate from behavioral experiments.

## 11. Phase 16 outcome and next gate (2026-12-31)

- **Evaluator-side protocol infrastructure implemented and green (R1, local only):**
  `phase16/PHASE16-EVALUATOR-PROTOCOL-R1/` — real-subprocess JSON-lines protocol client
  (timeouts/size caps, ledger + SHA-256, replay rejection, transport vs cognitive outcome
  separation, fail-closed profile selection), custody controls (canary-proven gold
  exclusion, scope/isolation, offered vs consumed), lifecycle harness (save/reload manifests,
  independent hashes, cold restart, corruption fail-closed, exam immutability), scheduler +
  accounting (legal order, no-teaching control, explicit-denominator metrics, negative
  controls). Result: `scripts/15-run-phase16.ps1` → exit 0, **35/0/1 (pass/fail/NOT_RUN) of
  36**, protocol mechanics only via a TEST-ONLY fixture endpoint; native test NOT_RUN.
- **Next gates:** (1) joint owner/evaluator agreement on the 12 Phase15 §2 decisions (the
  harness fails closed on each unresolved one — see `profiles.json` policy markers);
  (2) owner-supplied native staged learner adapter → point the same harness at it and re-run
  (native tests currently NOT_RUN/awaiting approval); (3) only then attribute native
  hypotheses, with independent evidence; (4) Babel track unchanged (owner action, not
  retried).

## 13. Phase 17 outcome and next gate (2026-12-31)

- `research/phase15-16-contract-integration-review` @ `61600d13` published (Task A complete).
- R1R1 @ `5334647c` independently schema-reviewed: structure sound, 2 lifecycle blind spots
  confirmed; 12 decisions classified (most resolved-by-proposal; canonical hash formula, Arm C
  schedule, tokenization ownership, native recovery policy OPEN).
- **Next gates:** joint sign-off on the 12-decision matrix; freeze canonical state-hash formula;
  then (only then) authorize minimal native lifecycle milestone; epistemic-autonomy falsifiability
  trials after native milestone; Tier 4/5 remain NOT_RUN. Hard stop before native code/inference.

## 14. Phase 18 outcome and next gate (2026-12-31)

- Evaluator-side R1R1 candidate conformance implemented and green (local): `phase18/` →
  `python tests/run_all.py` exit 0, **37/0/1 of 38** (twice, identical), machine-readable
  results + SHA-256 manifest; Phase 16 runner reused; pinned upstream `5334647c` schemas/
  fixtures hash-verified; public non-cognitive stub only; provisional lifecycle policies
  labeled UNAPPROVED; no silent 0.1→R1R1 conversion; native NOT_RUN (joint approval pending).
- **Next gates (unchanged, still blocking M1):** (1) joint owner/evaluator sign-off on the
  12 Phase15 §2 decisions and on `0.3-proposed-joint-r1` as the single contract; (2) joint
  freeze of the canonical state-hash formula (JRQ C1); (3) owner-supplied native staged
  adapter → point `phase18` harness at it and re-run (native tests currently NOT_RUN);
  (4) Arm C schedule, tokenization ownership (JRQ C6), native recovery policy (JRQ C4),
  learner_outcome projection retention (JRQ C3) resolved; (5) only then epistemic-autonomy
  falsifiability trials with the native learner (scorer already tested on public simulated
  traces). Tier 4/5 remain NOT_RUN. Hard stop before native code/inference.

## Phase 24 next steps

- Contribution pinned at tire0011/TRIL-Nexus@8e660cd5 (branch feature/m1-native-educational-adapter); evaluation evidence on research/phase19-23-m1-evaluation. Owner to communicate results upstream after verified publication; no PR opened by evaluator.
- Native epistemic-revision study proposed (read-only analysis of frozen R12 conflict path, S/Tier4 retraction, provenance; AGM/JTMS/TMS literature review; minimal separately versioned native experiment pre-registered with matched controls) — pending joint scope with Dragos. No cognitive implementation yet.
