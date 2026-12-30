# Phase 6 — Independent Native Cognitive Learning, Integration and Scalability Evaluation

**Workspace:** `<WORKSPACE>` · **Experiment:** `experiment/PHASE6-NATIVE-BASELINE-R1`
**Tested upstream revision:** `06fea2940a991c0231ee3426b346e583097cd8bc` ("docs+diag: archive NEXUS-118–143R1 acquisition/semantic-induction results and architecture diagrams", 2026-12-30)
**Previously evaluated revisions (preserved):** `91e14de5…`, `9f7b6c44…`
**Nature:** independent research. Read-only inference on the native symbolic core; static code review of the neural/harness lineages. No retraining, no upstream modification, no external LLM, no integrity-gate bypass, no sealed-exam access. **AI coding assistance (Mistral Vibe) was used — disclosed per constraints.**

---

## Phase 7A Task 1 — independent review: corrections & scope clarifications

A subsequent critical review challenged five Phase-6 interpretations. The **underlying experimental evidence (all JSON/JSONL) is unchanged**; the corrections below refine the *interpretation* to avoid overstatement. They are recorded here so the original findings and their limits are both preserved.

1. **Scope of "absence" claims.** Phase 6 confirmed the absence of induction/revision in **`nexus015g` in isolation** (executed probes E1/F1). This does **not** establish absence throughout the *integrated* architecture (Engine-078 + academy + HLR + composer), which the maintainer explicitly cautioned against assuming and which remains **untested** here (BLOCKED on artifacts). *Correction:* absence is claimed **only for the `nexus015g` component**, not the integrated system.
2. **External Python is not inherently a weakness.** The review distinguishes **general algorithms** (e.g. enumerate-and-test over a typed grammar is a legitimate, general program-synthesis method) from **task-specific intelligence** (e.g. encoding candidate rank as graph path-length, hand-designing a "good" acquisition order, admitting library entries as size-1 leaves so the yardstick shrinks). Phase 6's concern applies to the **latter** — answer-encoding construction — not to the mere fact of external implementation. *Correction:* the critique targets **task-specific answer-encoding**, not external code per se; several external components implement general algorithms.
3. **BFS-equivalence is fixture-bound.** That the learned Frontier matched BFS/edge-counting **on the reported NEXUS-125–128 fixtures** does **not** establish it has no useful contribution on *other* topologies (larger, noisier, multi-hop, incomplete-evidence graphs). *Correction:* equivalence is claimed **only for the reported fixtures**; the Frontier's contribution on answer-free / out-of-distribution graphs is **untested** and is the subject of Phase 7A Task 3.
4. **Missing checkpoints = evidence limitation, not negative capability.** Consistent with the dual-axis taxonomy, unavailable artifacts render results **BLOCKED with UNKNOWN/MISMATCH provenance** — an evidence limitation. They are **not** evidence of absent capability. Phase 6 already used this framing; it is reaffirmed and applied uniformly.
5. **Latency ≠ proven asymptotic complexity.** Four empirical scale points (N=10/100/1000/10000) are **consistent with** O(N) memory and O(1) per-operation latency over the measured range; they do **not prove** the asymptotic class. *Correction:* scalability claims are stated as **"consistent with … over N=10–10,000"**, not as proven complexity.

These corrections are reflected in the body where flagged and do not alter any measured value.

---

## 0. Scope, authorization and method

The maintainer explicitly authorized independent behavioral experiments using our own test data, frozen checkpoints, isolated memory and complete trace reporting, without integrating an external LLM (Discussion #6, comments `20882173` and `20899271`). The maintainer confirmed the native interfaces (`Engine("cpu")`, `observe_academy`, `predict`, `acquire`, `apply`, `integrity`, plus `nexus015g.py` and `nexus010.py`) and stated two constraints that shaped this phase:

- *"the observation callback must provide only evidence available in the test environment, never hidden targets or grading information."*
- *"executing a supplied procedure should not be counted as autonomous discovery of that procedure."*

**Method.** Three parallel read-only code-analysis workstreams (NEXUS-118–124; NEXUS-125–128; NEXUS-136R4–143R1) produced a responsibility map from source. Independent **executed** probes were then run against the one fully-runnable native component — the `nexus015g` formal VM — using **independently constructed fixtures** (novel procedure names/bodies, not copied from upstream). A scalability probe measured the native competency store to N=10,000.

**Execution-restriction honesty.** The root `AGENTS.md` states the coding agent is *"NOT ALLOWED TO RUN ANYTHING"* upstream and that the owner executes runs on `<OWNER-MACHINE>\…` (i7-6700K/16GB/GTX 1060). Consequently every upstream `IMPLEMENTATION_REPORT.md` reads `IMPLEMENTED_NOT_RUN`, and the published `runs/` folders contain only hand-written `REPORT.md` (+ `.sha256` sidecars) — **no `summary.json`/`results.json`/`library.json`/checkpoints are committed**. We did not run upstream owner scripts; we ran only our own independent probes against the native VM source.

---

## 1. Repository and architecture discovery

### 1.1 Revision and artifact record
| Item | Value |
|---|---|
| Tested commit | `06fea2940a991c0231ee3426b346e583097cd8bc` |
| Diff vs `9f7b6c4` | 2093 files changed, +56919/−59 — almost entirely the NEXUS-118–143R1 archive (docs + code + `REPORT.md`) |
| Runtime deps (declared) | `torch==2.7.1+cu118`, `numpy==2.2.6` only (`requirements.txt`); `spacy`/`transformers` remain **undeclared** eager imports in the Engine-078 chain (Phase-2/Task-3 finding, still present) |
| Native VM self-test | `nexus015g.py --self-test` → **17/17 PASS** (executed, this phase) |

### 1.2 Published vs unavailable artifacts (critical for reproducibility)
`.gitattributes` routes `*.pt`, `*.json`, `*.jsonl` to **Git LFS**. In the published snapshot:

| Lineage | Checkpoints / run artifacts | Status |
|---|---|---|
| NEXUS-136R4–143R1 | **No `.pt` weights** — only `.sha256` sidecars (e.g. `direct-frozen/step-2048.sha256` = `32540e9f…`). `prepared/`, `cold-reload/`, `retention_sessions/` empty. | **UNAVAILABLE** → reproduction BLOCKED |
| NEXUS-118/119 | Need frozen NEXUS-115/116R1 parse checkpoints (absent; sidecars only) + owner `.venv-neural`. | **UNAVAILABLE** → BLOCKED |
| NEXUS-125–128 | Need `FrozenFrontierEngine` checkpoints (`NEXUS-007/005R7/006/008/*.pt`) + `nexus009_reference.json`. Present in a full LFS clone; bulk pull exceeded this workstation's disk budget, so attribution here is **static**. | **BLOCKED (local)** |
| NEXUS-120–124 | Pure-Python (native VM only, no checkpoints). Runnable; but upstream run artifacts not committed (only `REPORT.md`). | **RUNNABLE (source)** |
| `nexus015g` / `nexus010` core | Pure-Python source present. | **RUNNABLE (source)** |

> **Provenance note:** the prevalence of `REPORT.md`-only run folders means **none of the upstream quantitative claims are independently re-verifiable from committed machine-readable artifacts**. Hash *consistency* across documents holds (e.g. the `direct-frozen step-2048` hash is identical in the 136R4 sidecar, 137/138 reports, and 141 inventory), but the underlying tensors/results are not published. This is a **provenance gap, not a cognitive-capability failure** — per our taxonomy it renders affected results **non-promotable (UNKNOWN/MISMATCH)** until resolved.

### 1.3 Execution and responsibility map (from code, not documentation)
Which component performs each cognitive function, classified as **learned neural (N)**, **native symbolic (S)**, **external deterministic harness (E)**, **hybrid (H)**, or **unavailable (U)**:

| Function | NEXUS-120–124 | NEXUS-125–128 | NEXUS-136R4–143R1 | Integrated Engine-078 |
|---|---|---|---|---|
| Language encoding / grounding | U (no language) | U | **N** (frozen 136R4 Transformer, closed micro-grammar) | **N/S** (native academy encoder, open-vocab at encoding level) |
| Evidence extraction | **E** (Python lambdas/probes) | **E** (Python probe vectors) | **E** (structured world dicts supplied, not extracted from text) | **S/N** |
| Hypothesis generation / enumeration | **E** (exhaustive enum, 308 ASTs) | **E** (expr pool ≤ size 3–4) | **E** (Python loops over hand-bounded lexicon) | **U** (none native) |
| Hypothesis selection | **E** (first visible-fit) | **H** (Frontier readout of host-built graph ≈ deterministic) | **E** (all-match filter / top-1) | **U** |
| Planning / scheduling | **E** | **E** (graph construction) | **E** (+ frozen HRL planner schedules ops in 142R2 arm only) | **S/N** (composer) |
| Execution | **S** (`VM.run`) | **S** (`VM.run`) | **S** (native VM/Frontier) | **S/N** |
| Verification | **S** (`Selector`) + **E** (Python `==`) | **S** + **E** | **S** (native exec) + **E** (compare to observed) | **S/N** |
| Memory management | **E** (Python dict/library) | **E** | **E** (JSON journals) | **S** (formal memory + provenance) |
| Competency acquisition | **E** (whole-root memorization) | **E** | **E** (alias/effect journals) | **S** (import_def) |
| Composition | **E** (discovery) / **S** (execution) | **E** | **E** | **S** (execution of supplied AST) |
| Learning-objective formulation | **E** | **E** | **E** | **U** |
| Contradiction detection / revision | **U** (none) | **U** | **E** (Python retraction logic) | **U** (none native) |

---

## 2. Integrated native baseline (executed)

**`nexus015g.py --self-test` → 17/17 PASS.** The native formal VM's own symbolic reference self-test passes on the tested revision: cold abstention, recursive dependency discovery, transfer, reuse, HLR ablation, budget exhaustion, unsafe-syntax rejection, persistent serialization, notation/precedence handling, unknown-symbol non-fabrication, counterfactual branch handling.

**Independent behavioral probe** (`phase6_native_probe.py`, independent fixtures) → **12 PASS / 1 NOT_RUN**:

| Test | Status | What it shows |
|---|---|---|
| A1 prerequisite discovery | PASS VERIFIED | `import_def("choosebase")` recursively discovers+imports `accumulate` (native symbolic) |
| B1/B2 execution + transfer | PASS VERIFIED | acquired procedures execute correctly on **unseen** inputs |
| C1 composition execution | PASS VERIFIED | VM executes a supplied composition AST (`accumulate(expand 3,4)=10`); composition **discovery** is not native |
| D1–D4 abstention | PASS VERIFIED | missing procedure, unsafe syntax, budget exhaustion, unknown notation → all abstain (no fabrication) |
| E1 no native induction | PASS VERIFIED | **ABSENT in `nexus015g`** (executed) — this component cannot induce a rule from examples; integrated architecture untested |
| E2 study = import | PASS VERIFIED | `study()` resolves objectives by importing from a trusted source, not inducing |
| F1 no native revision | PASS VERIFIED | **ABSENT in `nexus015g`** (executed) — no revise/retract/correct mechanism on stored procedures in this component; integrated architecture untested |
| G1 persistence restart | PASS VERIFIED | serialized memory reloads in a **fresh process** and re-verifies |
| H1 episodic journal | NOT_RUN UNKNOWN | `nexus010` needs torch+nexus009+LFS reference; Journal logic reviewed statically only |

---

## 3. Reproduction of recent research findings

### A. Semantic / compositional generalization (NEXUS-118, 136R4, 137, 138, 139R1, 140)
- **NEXUS-118/119: BLOCKED** (checkpoints unavailable). Static review: the 118 "dynamic" mask **hard-codes the template word order** (true by construction for the templates that also generate the probes); **no abstention mechanism**. 119 is an honest **null result** (both arms selected step 0; `selected_has_real_checkpoint=False`).
- **NEXUS-136R4/137/138: BLOCKED** (no `.pt`). Static review: the frozen model genuinely parses but **only over a closed 8-template micro-grammar**. Off-template collapse: `context_introduced_lexeme` **0/4 (137), 0/8 (138)** all arms; multi-clause 0/4–6/8; paraphrase 4/6–7/10. The 100% cold exam is held-out attribute×item compositions of the **same** templates. **No abstention head** — forced commits on ambiguous probes.
- **NEXUS-139R1/140 "binding": BLOCKED** (no `.pt`). Static review: binding is an **external dictionary + pre-parse text rewrite** (`expand_text`/`replace_surface`); the frozen model **never sees the novel word**. The jump to 100% "bound" measures the rewrite plus a saturated template parser. Fail-closed negatives are genuine **harness** behavior, not model behavior.

### B. Procedure synthesis & library learning (NEXUS-120–124) — **Runnable source; independently re-analyzed**
- Native VM contributes **execution only**. **100% of hypothesis generation/ordering/selection/library/commit-abstain is external deterministic Python.**
- Base grammar ≤ size 5 = **308 ASTs**, collapsing to **16 distinct functions** on inputs 0..8. "Synthesis" = brute-force enumeration over 308 programs. Our independent re-enumeration **reproduced the reported node counts and NEXUS-124 enabling counts exactly** (14x→{6x}, 10x→{4x,5x,6x}, 20x→∅, x²→∅), confirming internal consistency.
- **"Library learning" = whole-root memorization**; entries admitted as **size-1 leaves**, so the size yardstick shrinks as the library grows (definitional advantage). Order effects (121/122) and recovery (123) are **prerequisite-availability under memorization** with hand-designed "good" orders.
- **Holdout adds no independent evidence**: all tasks affine; 5 visible points uniquely determine an affine function, so holdout cannot fail for accepted candidates — and acceptance is **not gated** on holdout.
- **NEXUS-124 "discovery":** evidence = the target's own visible examples; the 12-behavior pool is experimenter-fixed; outcomes fully determined by pool+task choice; ablation circular (size limit guarantees failure without h). **Intermediate abstractions are not genuinely discovered — they are enumerated from a predefined pool.**

### C. Native HRL-mediated hypothesis selection (NEXUS-125–128) — **static attribution**
- `FrozenFrontierEngine` **is a genuine frozen learned neural model** (transformer core + frontier head + learned MLP controller, BFS-supervised). The engine is neural; **on the reported NEXUS-125–128 fixtures, the selection pipeline built around it matched deterministic reference algorithms** (fixture-bound equivalence — contribution on other topologies is untested, see review note §3 and Phase 7A Task 3):
  - **125:** selection = Python `sorted(utility_key)`; graph encodes rank as path-length `r+2`; reported distances `[2],[2,3,4],[2,3]` are the encoding read back. Tie-break by Python rank.
  - **126:** the repo's **own 126R1 audit** claims `all_direct_counts_equal=True`, `all_selections_match=True` → equivalent to **direct edge counting**.
  - **127:** `bfs_counts_equal=True` everywhere → equivalent to **Python BFS**; criterion **anti-correlates with transfer** (4x wins ten/eleven, scores 0/3).
  - **128:** `bfs_counts_equal=True` and reachable == B-goal count → equivalent to **counting Python's B-evidence** (same numbers/winner as 126-B). Direct witness hardcoded 0 (strawman); doc/code mismatch (claims normalized fraction, code uses raw counts).
- **In no reported case did Frontier's output diverge from the deterministic witness and alter a decision.** All semantically loaded choices (candidate generation, enabling filter, evidence/relation definition, graph topology, readout) are external Python. The showcased abstention (`abstain_twenty_x`) is **Python search failure with zero Frontier involvement**. "34/900/364/763 Frontier calls" are controller rollout **step-evaluations**, not independent judgments. HRL-invocation frequency is **not** evidence of cognitive contribution.

### D. Progressive evidence-based learning (NEXUS-141–143R1) — **static attribution**
- **Hypothesis enumeration and progressive update are external Python** (confirmed by code and the projects' own attribution audits: `hypothesis_enumeration_owner=external_python_capability_code`, `native_hrl_did_hypothesis_enumeration=False`).
- **141 "induction"** = external Python pattern-match over a **hand-bounded 4-word lexicon** (`gets/receives/eats/loses`); `replace_surface` substitution → frozen model parses substituted text → native VM executes → Python compares to `observed_final`. Resolves only a quantitative effect class (`add`/`sub`), not verb meaning.
- **142R2:** the `hrl_planned` arm differs from the external arm **only** in who schedules the next operation (72 controller calls); hypothesis enumeration is **byte-identical external Python in both arms**; `arms_result_match_all=True` **by construction**. The 72 calls evidence planner *scheduling*, not hypothesis generation. Recency-only control flips; cumulative refuses — genuine **harness** behavior.
- **143R1:** role-aware differentiation; native VM verification is **real and binding** (the R0 quill 4-group overflow proves execution can fail candidates), but it only executes objectives Python constructed from substituted text. **Synonymy ceiling** exposed: `gets`/`receives` share native `add` and cannot be separated by quantity evidence.
- **Distinction (surface vs semantic):** these runs learn **surface associations to a predefined effect class**, not genuinely new semantic concepts; retraction is **external Python logic**, not a native revision mechanism (consistent with our executed F1 finding).

---

## 4. Independent behavioral challenge suite (executed on the native VM)

Designed independently (dev fixtures written for this phase; no upstream test copied). Mapped to the requested categories:

| # | Category | Native-VM result | Status |
|---|---|---|---|
| 1 | Unseen entities/predicates/combos | N/A at VM level (no language interface); encoder open-vocab confirmed at encoding level in Task 3 | NOT_RUN (language) |
| 2 | New procedures w/ prerequisites | A1 prerequisite discovery | **PASS** |
| 3 | Multi-step competency reuse | B1/B2 transfer + C1 composition execution | **PASS** (execution) |
| 4 | Initially-insufficient → decisive evidence | E1/E2: no native mechanism consumes examples | **FAIL** (absent natively) |
| 5 | Contradictory/noisy observations | F1: no native revision | **FAIL** (absent natively) |
| 6 | Counterfactual requests | VM self-test counterfactual-branch check | **PASS** (self-test) |
| 7 | Unsupported / unsolvable tasks | D1–D4 abstention | **PASS** (abstains, no fabrication) |
| 8 | Retention/transfer across sessions | G1 fresh-process reload + re-verify | **PASS** |
| 9 | Sequential learning w/o interference | scalability probe retention at N=10..10000 | **PASS** |
| 10 | Beyond predefined hypothesis space | E1: no native induction | **FAIL** (absent natively) |

**Baselines.** The native VM was compared against its own symbolic-reference `Selector` and against the absence of any induction/revision mechanism. No task-specific workaround was introduced. Where a task cannot be represented through the documented native interfaces (language-level generalization, episodic retrieval), it is reported as **NOT_RUN/BLOCKED** rather than replaced with a substitute cognitive mechanism.

---

## 5. Scalability evaluation (executed)

Subject: the **native `nexus015g` competency store** — *actual acquired competencies* (imported recursive procedure ASTs), explicitly **not** synthetic definitions and **not** raw episodic memories. Measures **exact-key (dict) retrieval + small-AST execution** scalability — **not** semantic retrieval or multi-step planning scalability.

| N | mem bytes | bytes/proc | acq p50 (ms) | acq p95 (ms) | retr+exec p50 (ms) | retr+exec p95 (ms) | reload (s) | retention |
|---|---|---|---|---|---|---|---|---|
| 10 | 2,260 | 226 | 0.058 | 0.121 | 0.046 | 0.067 | 0.0001 | ✅ |
| 100 | 22,600 | 226 | 0.018 | 0.055 | 0.021 | 0.022 | 0.0002 | ✅ |
| 1,000 | 226,000 | 226 | 0.038 | 0.061 | 0.042 | 0.060 | 0.0029 | ✅ |
| 10,000 | 2,260,000 | 226 | 0.019 | 0.024 | 0.023 | 0.025 | 0.1244 | ✅ |

**Findings:** over the measured range (N=10–10,000), memory is **consistent with O(N)** at a constant 226 bytes/procedure; per-procedure **acquisition and retrieval+execution are consistent with flat O(1)**; JSON **reload is consistent with O(N)** (0.0001s→0.1244s); **earliest-competency retention and post-reload re-verification hold at every measured scale**. (Four empirical points do not *prove* the asymptotic class — see review note §5.) This **extends Phase 5** (which reached N=1,000) to N=10,000. **No claim is made beyond the measured range**, and these figures describe exact-key storage/retrieval only — they do **not** demonstrate that accumulated knowledge makes subsequent *learning* faster/more accurate (native learning/induction is absent in `nexus015g`, §3B/E).

---

## 6. Scientific attribution and ablation

For every major claimed success, the causal component was isolated:

| Claimed success | Causal component (evidence) | Attribution |
|---|---|---|
| 120–124 library solves 8/8, 16/16 | external Python enumerate-and-test + whole-root memorization; native VM executes only | **external harness** |
| 124 "intermediate discovery" | experimenter-fixed 12-behavior pool; enabling counts predetermined | **external harness** (not discovery) |
| 125–128 "HRL Frontier selected" | Frontier = neural readout of host-built graph; own audits show equivalence to edge-counting/BFS/counting | **external deterministic algorithm** (neural component not causally decisive) |
| 139R1/140 "binding 100%" | external dictionary + pre-parse rewrite; model parses known words | **external harness** |
| 141/142R2/143R1 "induction/retraction" | external Python enumeration/update/retraction; own audits disclaim native generation | **external harness** |
| 142R2 hrl_planned 72 calls | operation **scheduling** only; identical results to external arm by construction | **frozen HRL planner (scheduling), not hypothesis generation** |
| Native VM execution/transfer/abstention/persistence | `nexus015g` VM/`Selector`/`Library` | **native symbolic (VERIFIED, executed)** |

**Ablations / controls observed:** native-VM HLR-ablation and broken-selector abstention (self-test); 126R1 direct-edge/symbol-permutation/duplicate/contradictory/decisive-removal controls; 142R2 recency-only vs cumulative control; 143R1 recency-only controls. Where present, controls are **harness-side**, and the native neural components were **not** shown to be causally responsible for selection outcomes.

**Required distinctions (maintainer's):** importing a supplied competency (native `import_def`) ≠ selecting from predefined candidates (external) ≠ synthesizing a new procedure (external enumeration) ≠ discovering a reusable abstraction (not demonstrated) ≠ formulating a new learning objective (not demonstrated natively).

---

## 7. Evaluation taxonomy (two independent dimensions)

Each result carries **capability status** (PASS / PARTIAL / FAIL / BLOCKED / NOT_RUN / UNSUPPORTED) and **evidence/provenance status** (VERIFIED / UNKNOWN / MISMATCH). **An unresolved provenance issue is not a failed cognitive capability**; UNKNOWN/MISMATCH results are **non-promotable** until resolved. Historical Phase 1–5 results are preserved unchanged; this phase **adds** the provenance dimension and the BLOCKED/UNSUPPORTED statuses rather than migrating prior verdicts.

Phase 6 result counts (32 entries in `results/phase6-results.json`):
- **Executed native probe:** 12 PASS (VERIFIED), 1 NOT_RUN (UNKNOWN).
- **Static code-review findings:** 15 (mix of FAIL/PARTIAL, all VERIFIED as code-level facts).
- **Reproduction targets:** 4 (BLOCKED/PARTIAL; provenance UNKNOWN/MISMATCH).

---

## 8. Limitations

- **Artifact availability dominates.** Most upstream quantitative claims (136R4–143R1, 118/119, 125–128) are **not independently re-verifiable** from the published snapshot (no checkpoints / no machine-readable run artifacts). Affected results are marked BLOCKED with UNKNOWN/MISMATCH provenance, **not** failed capabilities.
- **Executed behavioral evidence is limited to the native symbolic VM** (`nexus015g`), the one fully-runnable native component within the disk budget. Neural/integrated behavior was assessed by **static code review**, not execution.
- **Disk budget:** the bulk Git-LFS pull (~10–36 GB) exceeded the workstation's free space; the phase-6 clone retains full source but not all LFS binaries. Previous revisions' clones are preserved untouched.
- Scalability figures describe **exact-key storage/retrieval**, not semantic retrieval, competency discovery, or planning.

---

## 9. Reproduce

```powershell
.\scripts\08-run-phase6.ps1
# or directly:
.\venv-engine\Scripts\python.exe -B .\repo\tril-nexus-phase6\nexus015g.py --self-test
.\venv-engine\Scripts\python.exe -B .\experiment\PHASE6-NATIVE-BASELINE-R1\phase6_native_probe.py      --repo .\repo\tril-nexus-phase6 --out .\experiment\PHASE6-NATIVE-BASELINE-R1
.\venv-engine\Scripts\python.exe -B .\experiment\PHASE6-NATIVE-BASELINE-R1\phase6_scalability_probe.py  --repo .\repo\tril-nexus-phase6 --out .\experiment\PHASE6-NATIVE-BASELINE-R1
.\venv-engine\Scripts\python.exe -B .\harness\consolidate_phase6.py
```

Deliverables: this report · `PHASE6-ARCHITECTURE-ATTRIBUTION.md` · `PHASE6-SCALABILITY.md` · `PHASE7-RESEARCH-PROPOSAL.md` · `results/phase6-results.json` · `results/phase6-evidence.jsonl` · `results/phase6-scalability.json` · `experiment/PHASE6-NATIVE-BASELINE-R1/` · `scripts/08-run-phase6.ps1` · `PHASE6-ARCHITECTURE-DIAGRAM.md`.

*All executed quantitative claims are backed by `results/phase6-evidence.jsonl` and the probe JSON. Negative and inconclusive results are preserved.*
