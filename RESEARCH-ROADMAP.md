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
- The native core **cannot generate hypotheses (induce), formulate learning objectives, or revise
  knowledge** — [VERIFIED absent]. Every cognitively loaded step in upstream "learning" results is
  delegated to **external Python** — [VERIFIED as code fact].
- The **principal architectural bottleneck is native hypothesis generation + revision** — [VERIFIED].
- The learned **HRL Frontier is a genuine reasoner but computationally dominated by BFS** for
  reachability — [VERIFIED]; routing acquisition through HRL selection is **not justified now**.
- An **external pipeline (cvc5 synthesis + Stitch abstraction discovery + native VM
  execution/verification/persistence) forms a viable continual-learning foundation**, but discovery
  remains external and automatic abstraction discovery is ~5× less efficient than hand-selection —
  [VERIFIED].
- **Autonomous environmental model learning is achievable with an established external active-learner
  (AALpy L\*)** — active learning is ~6–8× more interaction-efficient than passive/random; models persist
  across restarts; rule changes are detected and corrected by re-learning; **no cross-environment transfer**
  (memorization ≠ meta-learning). **Native TRIL has no active-learning capability** — [VERIFIED] (Phase 10).

## 2. Architectural hypotheses (the live Option A vs Option B debate)

| Option | Hypothesis | Current evidence | Verdict so far |
|---|---|---|---|
| **A** — Route newer progressive acquisition/induction through the NEXUS-128 candidate-local **HRL selection** architecture. | Learned selection could cut search cost / improve generalization. | Frontier ≈ BFS in accuracy but ~1000–1500× slower and size-capped **for reachability** [VERIFIED]. Non-reachability (utility/ranking) selection **untested** [UNRESOLVED E6]. | **Not justified now** for reachability-based selection. Keep open only for non-reachability utility scoring. |
| **B** — Develop a **native, revisable hypothesis-generation** mechanism inside the core. | Directly targets the two confirmed-absent capabilities (induction + revision). | Absence confirmed [VERIFIED]; no native mechanism exists. External cvc5/Stitch prove the capability is achievable and valuable [VERIFIED]. | **Favored.** The bottleneck is generation, not selection. |

**Recommendation [HYPOTHESIS]:** prioritize **Option B** (native hypothesis generation + revision),
using cvc5/Stitch as **baselines and oracles**, not as permanent runtime dependencies. Revisit
Option A only if a non-reachability selection task shows a learned advantage.

## 3. Open research questions [UNRESOLVED]

Cross-reference `RESEARCH-FINDINGS.md` §E. The highest-value open questions:

1. **E1 — Native hypothesis generation (induction).** Can the core synthesize a procedure from
   examples natively? *The* central gap.
2. **E2 — Native revision/retraction.** Can it reliably retract incorrect knowledge with provenance?
3. **E3 — Autonomous learning-objective formulation.** Can it decide *what* to learn next?
4. **E4 — Reproducibility of maintainer claims.** Do NEXUS-118–143R1 metrics reproduce given the
   artifacts? (Blocked on published checkpoints — see §4.)
5. **E5 — Generality of automatic abstraction discovery** beyond the c·x family.
6. **E6 — Learned selection on non-reachability tasks** (does the Frontier ever beat classical?).
7. **E7 — End-to-end semantic grounding** of unseen entities (beyond encoding-level).
8. **E8 — Asymptotic scalability** of semantic retrieval / competency discovery (vs exact-key).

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

### P1 — Utility-based adaptive abstraction selection  *(EXECUTED in Phase 9 — Sec 2/4)*
- **Result [VERIFIED]:** adaptive utility-based selection **prevents degradation** as the library grows
  (complete library 15× slower, adaptive flat); **random selection can catastrophically fail** (timeout);
  **type-only filtering == complete** within one sort (type ≠ utility). Persistence across restart verified.
- **Linked:** `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`; `experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_select.py`.

### P1b — Spec-conditioned utility selector  *(smallest meaningful next step)*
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

### P6 — Model-guided synthesis: does a learned predictive model reduce cvc5 search cost?  *(Phase 11 candidate; smallest next step from Phase 10)*
- **Goal:** test whether an AALpy-learned predictive model of an environment can **generate targeted
  training examples** that reduce cvc5 synthesis search cost (Phase 10 Sec 6 hypothesis). Only pursue if a
  concrete task demonstrates the gap — do not force integration (Phase 10 constraint).
- **Method:** learn a Mealy model of a task environment via AALpy L\*; use the model to simulate and emit
  informative input/output examples; compare cvc5 synthesis time/success with model-generated examples vs
  random examples vs no model, at matched example budgets.
- **Acceptance:** model-generated examples reduce cvc5 search effort (time or candidate evaluations) vs
  random examples at matched budget on held-out tasks; negative control = random-example budget matched.
- **Linked:** `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §6/§10; `RESEARCH-FINDINGS.md` A11.1–A11.5.

### P6b — Active learning scale-up  *(extends Phase 10 to larger state spaces)*
- **Goal:** measure how active-vs-passive interaction efficiency scales with state-space size (Phase 10 used
  only 4-state machines). Test whether active learning's advantage grows with state count, and measure
  memory/time scaling.
- **Linked:** `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md` §8 limitations.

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

## 7. Standing constraints (apply to all future work)

No external LLM at cognitive runtime · no new cognitive adapters presented as native · no upstream
source/checkpoint modification · no checkpoint retraining during baseline eval · no integrity-gate
bypasses · no sealed exams/hidden graders/answer keys · no task-specific intelligence disguised as
infrastructure · observation callbacks expose only legitimate evidence · executing a supplied
procedure ≠ autonomous discovery · preserve negative/inconclusive results · dual-axis taxonomy
(capability × provenance) on every result · local commits permitted for history; **no push/publish
without explicit approval**.
