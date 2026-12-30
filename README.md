# tril-nexus-evaluation

An **independent, read-only technical evaluation** of the open-source cognitive architecture
**TRIL-Nexus** (https://github.com/DragOOneD01/TRIL-Nexus). This repository contains the
evaluator's *original* reports, experimental harnesses, frozen test sets, reproducible
scripts, and evidence. It does **not** redistribute the upstream project, its source code,
or its model checkpoints.

> **Status:** Published in `tire0011/tril-nexus-evaluation`. The independent evaluation, experimental
> implementations and evidence are available for review and reproduction.

---

## Upstream reference

| | |
|---|---|
| Project | TRIL-Nexus |
| Repository | https://github.com/DragOOneD01/TRIL-Nexus |
| Commit evaluated | `91e14de5a00123b599ab3a6c4228b9351dd6d887` (pinned, Phases 1–5); `9f7b6c44…` (Task 2/3); `06fea2940a991c0231ee3426b346e583097cd8bc` (Phase 6) |
| Upstream license | **AGPL-3.0-only** (see `THIRD-PARTY-NOTICES.md`) |
| Redistributed here? | **No.** Upstream source, checkpoints, and LFS artifacts are *not* included. |

## What this evaluation found (summary — negative results preserved)

- **Phase 1 (language interface):** the documented NEXUS-115/116R1 metrics reproduce **exactly**
  from the SHA-256-verified checkpoints, but the learned parser **does not generalize to unseen
  entities** (0/8) and **fabricates** on unsupported input (no abstention). A ~150-line
  deterministic rule baseline outperforms it on unseen entities.
- **Phase 2 (native core):** symbolic procedure acquisition (formal VM), content-addressed
  episodic memory, and learned graph reasoning with verify/repair/recover **work within narrow
  synthetic domains**. The **full integrated Engine is blocked** by (a) a 015H/015IR2
  formal-memory provenance mismatch and (b) undeclared `spacy`/`transformers` dependencies.
- **Phase 3 (language generalization):** the unseen-entity failure is caused **solely by the
  parse-time masking criterion** (a fixed 31-word entity lexicon). **Dynamic entity binding**
  (inference-time, no retraining) lifts unseen-entity parsing from **0.045 → 1.000**, matching
  the deterministic baseline, with unchanged parameters. Constrained decoding adds only partial
  abstention; fabrication on well-formed-but-unsupported input remains.
- **Phase 4 (concept learning):** native mechanisms **store/retrieve/persist** assertions but
  perform **no inheritance/transfer/reconsideration** — *storing an assertion is not demonstrated
  semantic learning*. Full concept inheritance is shown only by a clearly-labeled **adapter**
  reference, not a native capability. Includes a component-level interactive playground.
- **Phase 5 (autonomous competency acquisition):** native TRIL **cannot induce** new
  competencies from examples (0/5) — its acquisition is **import-based**. A minimal, clearly-labeled
  **adapter** adds hypothesis generation + search, letting the native formal VM **induce, verify,
  persist, compose, and actively learn** rules (5/5, holdout 1.0), with memory O(N) and ~O(1)
  retrieval/acquisition up to N=1000. Hypothesis generation remains adapter-provided, not native.
- **Task 1 (provenance investigation):** the maintainer's initial hypothesis that the 015H/015IR2
  mismatch is caused by **Git LFS pointer files was disproven** (the files are real JSON, byte-identical
  to the committed LFS objects). The root cause was initially mis-diagnosed as a stale-provenance
  packaging bug — **corrected by Task 2** (below); the original report is preserved.
- **Task 2 (provenance verification):** the mismatch is caused by **CRLF→LF line-ending normalization**
  between the original Windows runs and the published LFS blobs — **content is intact** (CRLF-normalizing
  the stored bytes reproduces every recorded hash; logical content identical). Root cause: `write_text`
  (text mode → CRLF on Windows) + raw-byte `sha`. Upstream correction commit **`9f7b6c4`** restored the
  original CRLF bytes; a fresh clone + `git lfs pull` now reproduces all recorded hashes (independently
  validated). See `PROVENANCE-VERIFICATION.md`.
- **Task 3 (integrated Engine verification):** on the corrected commit `9f7b6c4` the full Engine (NEXUS-078) **now boots and passes its own integrity checks** — both Phase-2 blockers resolved (provenance fixed upstream; undeclared `spacy`/`transformers` installed in a dedicated venv). The cognitive pipeline is **fully native** (no external pretrained model used). Native language encoder is **open-vocabulary** at the encoding level. Behavioural evaluation (acquisition/sealed exams/scoring) remains **owner-run**. See `TASK3-INTEGRATED-ENGINE-VERIFICATION.md`.
- **Phase 6 (native cognitive learning, integration & scalability; upstream `06fea294`):** the **native symbolic core is genuinely functional** — `nexus015g` formal-VM self-test **17/17 PASS** and an independent probe **12 PASS / 1 NOT_RUN** confirm native prerequisite discovery, execution, transfer to unseen inputs, composition *execution*, abstention, and fresh-process persistence. But **native induction and native revision are confirmed absent** (executed), and every upstream "learning"/"selection"/"binding" result in NEXUS-118–143R1 is **externally driven**: hypothesis generation, selection semantics, graph construction, and retraction are external Python, and the NEXUS-125–128 "HRL Frontier selection" is **observationally equivalent to deterministic graph algorithms** (the frozen Frontier is a real neural model but not causally decisive in any reported case). Native-store **scalability is clean** (memory O(N) at 226 B/procedure; acquisition/retrieval O(1); retention intact to N=10,000). Most upstream quantitative claims are **not independently re-verifiable** from the published snapshot (checkpoints/run artifacts largely unpublished) — marked **BLOCKED / UNKNOWN-provenance**, a provenance gap rather than a failed capability. See `PHASE6-NATIVE-COGNITIVE-LEARNING.md`.
- **Phase 7A (HRL Frontier causal contribution; frozen checkpoints, hash-verified):** on **answer-free** graph fixtures (ground truth from an independent BFS oracle; no winner encoded into topology), the learned Frontier is a **genuine reasoner** — **100% accuracy (sd 0)** across 8 topologies × 4 sizes × 2 seeds, label-permutation invariant, robust to irrelevant nodes, graceful on incomplete evidence, and far above trivial heuristics — **but it provides no computational advantage over classical BFS** (~1000–1500× slower at equal accuracy, and hard-capped at 16 nodes). Integrating newer acquisition through HRL selection is **not justified now**. Phase 6 was independently reviewed, corrected (scope/fixture-bound/asymptotic caveats), and **published** (`27c942e`). See `PHASE7A-HRL-CAUSAL-EVALUATION.md`.
- **Phase 7B (established benchmarks — CORRECTED):** an earlier draft prematurely called cvc5/DreamCoder "blocked." Reassessment with official APIs: **cvc5's Python synthesis API works** (`Solver(TermManager())`+`sygus` option) and **Stitch** (`stitch-core`, MIT, Windows wheel) **discovers hierarchical abstractions** (1.60× compression). A **comparative evaluation** shows a Stitch-learned library gives **~800× subsequent-synthesis speedup** on compositional tasks (cvc5 base c=32→~30s vs library c=32→0.037s), while native TRIL **executes/verifies** correctly but **cannot synthesize**. MiniGrid interactive smoke test passes. Phase 6 zero-byte files recovered from git and findings re-verified. See `PHASE7B-ESTABLISHED-BENCHMARKS.md` and `PHASE8-PROPOSAL.md`.
- **Phase 8 (integrated continual learning — cvc5 + Stitch + native TRIL VM; committed locally `c3c6114`):** the full cycle runs **end-to-end** (cvc5 synthesizes → independent holdout verification → native VM executes/confirms → provenance persistence → Stitch discovers abstractions from solved-so-far → mechanical lambda-lifting conversion, fidelity-checked → later tasks faster). The **B-vs-C control** tempers the Phase-7B claim: hand-supplied `double` alone gives **~919×**, Stitch **autonomously rediscovers `double`** (~179×, genuine automatic learning, no hand-selection), but automatic discovery is **~5× less efficient** than optimal hand-selection because the unfiltered library carries redundant abstractions. Mechanical Stitch→cvc5 conversion is **lossy but sound** (curried/higher-order abstractions rejected; free-var lambda-lifting preserves variable-sharing). Native VM **executes/verifies/persists but cannot synthesize**; discovery stays external. See `PHASE8-INTEGRATED-LEARNING.md`.
- **Phase 9 (adaptive knowledge selection, transfer & revision; committed locally `c3c6114`):** **adaptive utility-based selection prevents degradation** as the library grows (complete library 15× slower, adaptive flat); **random selection can catastrophically fail** (timeout); **type compatibility ≠ predictive utility**. Orchestration-level **revision** (JTMS-inspired) detects/retracts-archives/cascades/reverifies/preserves, distinguishing empirical-hypothesis correction from verified-procedure context-invalidation. Cross-domain transfer is **bounded by sort/representation** (within-sort positive; cross-sort rejected; list unrepresentable). Objectively, a plain **Python evaluator is ~92× faster** than the native Peano VM; native synthesis/revision remain absent. See `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`, `PHASE9-CROSS-DOMAIN-TRANSFER.md`, `PHASE9-KNOWLEDGE-REVISION.md`.
- **Phase 10 (autonomous experimental learning — AALpy active automata learning; committed locally):** reusing the established **AALpy 2.1.0** library (no custom benchmark/algorithm), active **L\*** autonomously learned fully correct predictive models of unknown stateful systems (held-out acc 1.00 on all seeds) with **43–48 membership queries** — **~6–8× more interaction-efficient** than passive RPNI (0.69–0.99 at matched budget) or random exploration. Learned models **persist** across process restarts; **rule changes are detected** via misprediction (acc 1.00→0.565) and **corrected by re-learning**; **no cross-environment transfer (0.00)** — memorization ≠ meta-learning. Symbolic Alchemy / XLand-MiniGrid are **not on PyPI** (blocked). Critically, **all learning is AALpy's (external)** — native TRIL has **no active-learning capability** (UNSUPPORTED). See `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md`, `PHASE10-ENVIRONMENT-MODEL-LEARNING.md`.

**Bottom line:** TRIL-Nexus is a substantial, well-documented body of work, but its *demonstrated*
capabilities are narrow and domain-bound; the integrated general-cognitive claim is not reproduced
from the public snapshot. All negative findings and limitations are preserved in the reports.

## Repository layout

```
tril-nexus-evaluation/
├── README.md, LICENSE, THIRD-PARTY-NOTICES.md, .gitignore
├── TRIL-NEXUS-EVALUATION.md              # consolidated report (Phases 1–5 + Task 1)
├── PHASE3-LANGUAGE-GENERALIZATION.md     # Phase 3 report
├── PHASE4-INCREMENTAL-CONCEPT-LEARNING.md# Phase 4 report
├── PHASE4-EXAMPLE-SCENARIOS.md           # playground scenarios/instructions
├── PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md  # Phase 5 report
├── TASK1-PROVENANCE-INVESTIGATION.md     # Task 1 (LFS-pointer hypothesis disproven; Task 2 correction)
├── PROVENANCE-VERIFICATION.md            # Task 2 (CRLF/LF root cause; correction 9f7b6c4 validated)
├── TASK3-INTEGRATED-ENGINE-VERIFICATION.md # Task 3 (Engine boots on 9f7b6c4; native pipeline)
├── PHASE6-NATIVE-COGNITIVE-LEARNING.md     # Phase 6 report (native learning/integration/scalability)
├── PHASE6-ARCHITECTURE-ATTRIBUTION.md      # Phase 6 responsibility/attribution analysis
├── PHASE6-SCALABILITY.md                   # Phase 6 scalability report
├── PHASE6-ARCHITECTURE-DIAGRAM.md          # Phase 6 observed execution paths/responsibility/evidence flow
├── PHASE7-RESEARCH-PROPOSAL.md             # Phase 7 proposal (Option A/B assessment + smallest next experiment)
├── PHASE7A-HRL-CAUSAL-EVALUATION.md        # Phase 7A: learned Frontier vs classical BFS (causal contribution)
├── PHASE7A-ARTIFACT-REQUIREMENTS.md        # Phase 7A: disk audit + artifact requirements + maintainer request
├── PHASE7B-NATIVE-LEARNING-PROPOSAL.md     # Phase 7B: integration feasibility + native-learning proposal
├── PHASE7B-ESTABLISHED-BENCHMARKS.md       # Phase 7B: benchmark assessment + SyGuS + Stitch + comparative (corrected)
├── PHASE8-PROPOSAL.md                      # Phase 8: native hypothesis generation + revision (remaining gap)
├── PHASE8-INTEGRATED-LEARNING.md           # Phase 8: integrated continual learning (cvc5+Stitch+native VM) + B-vs-C control
├── PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md  # Phase 9: adaptive selection + scalability + TRIL contribution
├── PHASE9-CROSS-DOMAIN-TRANSFER.md         # Phase 9: cross-domain transfer across distinct families
├── PHASE9-KNOWLEDGE-REVISION.md            # Phase 9: dependency-tracking knowledge revision (JTMS-inspired)
├── PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md  # Phase 10: autonomous active learning (AALpy) + comparative eval
├── PHASE10-ENVIRONMENT-MODEL-LEARNING.md       # Phase 10: environment assessment + model-learning details
├── PHASE10-ARCHITECTURE-DIAGRAM.md             # Phase 10: active-learning execution paths/responsibility boundaries
├── RESEARCH-JOURNAL.md                     # chronological experiments/discoveries/failures/corrections
├── RESEARCH-FINDINGS.md                    # consolidated findings (verified/maintainer/hypotheses/disproven/unresolved)
├── RESEARCH-ROADMAP.md                     # open questions, architectural hypotheses, dependencies, next experiments
├── Start-CognitivePlayground.ps1         # one-command playground launcher
├── phase3-results.json / phase3-evidence.jsonl   # Phase 3 evidence (as produced)
├── phase4-results.json / phase4-evidence.jsonl   # Phase 4 evidence (as produced)
├── phase5-results.json / phase5-evidence.jsonl   # Phase 5 evidence (as produced)
├── harness/                  # Phase 1/2 + Task 1 harness code, LFS manifests, stubs/shims
├── experiment/
│   ├── PHASE3-LANGGEN-R1/    # Phase 3 versioned code + frozen tests
│   ├── PHASE4-CONCEPT-R1/    # Phase 4 versioned code + playground + frozen tests
│   ├── PHASE5-ACQUISITION-R1/ # Phase 5 versioned code + frozen tests
│   └── PHASE6-NATIVE-BASELINE-R1/ # Phase 6 native-VM probes + results
│   └── PHASE7A-HRL-CAUSAL-R1/     # Phase 7A HRL causal-contribution harness + results
│   └── PHASE7B-SYGUS-R1/          # Phase 7B SyGuS synthesis benchmark harness + results
│   └── PHASE8-INTEGRATED-R1/      # Phase 8 integrated continual-learning cycle (cvc5+Stitch+native VM) + results
│   └── PHASE9-ADAPTIVE-LEARNING-R1/ # Phase 9 adaptive selection / cross-domain / revision / TRIL-contribution + results
│   └── PHASE10-ACTIVE-LEARNING-R1/  # Phase 10 AALpy active-learning harness + env probe + results
├── scripts/                  # reproducible PowerShell/bash scripts (01–13 + owner-run)
├── results/                  # Phase 1/2 + Task 1/2 + Phase 6/7A/7B/8 evidence (JSON/JSONL)
└── repo/tril-nexus/          # ← clone upstream HERE (gitignored; not included)
```

## Dependencies

- Python 3.11 (tested on 3.11.9, Windows).
- `torch 2.7.1+cpu`, `numpy 2.2.6`, `psutil 7.2.2` (installed into an isolated venv; see
  `scripts/01-setup-environment.ps1`). Licenses: BSD-3-Clause (all three).
- `cvc5 1.5.0` (BSD-3-Clause) and `stitch-core 0.1.25` (MIT) for Phases 7B–9 synthesis/abstraction.
- `aalpy 2.1.0` (MIT) for Phase 10 active automata learning (with `pydot`, `pyparsing`, both MIT).
- `git` + `git-lfs` (tested with git-lfs 3.8.1) to fetch upstream artifacts.
- **No external LLM, no Ollama, no network model inference** is used anywhere in this evaluation.

## Setup

```powershell
# 1. Clone this repository, then clone upstream INTO repo/tril-nexus (not redistributed):
git clone https://github.com/tire0011/tril-nexus-evaluation
cd tril-nexus-evaluation
git clone https://github.com/DragOOneD01/TRIL-Nexus repo/tril-nexus
cd repo/tril-nexus; git checkout 91e14de5a00123b599ab3a6c4228b9351dd6d887; cd ../..

# 2. Create an isolated venv and install pinned deps (CPU wheel used for the bounded eval):
.\scripts\01-setup-environment.ps1

# 3. Fetch + SHA-256-verify the required checkpoints/artifacts (Git LFS):
.\scripts\02-fetch-verify-checkpoints.ps1
```

The harness resolves upstream via relative paths (`Path(__file__)…/repo/tril-nexus`), so the
layout above is required for reproduction. Checkpoints and LFS artifacts are fetched on demand
and verified against their committed SHA-256 sidecars / LFS object IDs; no integrity gate is
bypassed.

## Reproduce

```powershell
# Phase 1 — reproduction + independent unseen-case evaluation vs deterministic baseline
.\scripts\03-run-independent-evaluation.ps1

# Phase 2 — native-core experiments (formal VM, memory, HLR) — see harness/phase2_*.py
.\venv\Scripts\python.exe -B .\harness\phase2_vm.py
.\venv\Scripts\python.exe -B .\harness\phase2_memory.py
.\venv\Scripts\python.exe -B .\harness\phase2_hlr.py

# Phase 3 — language-generalization variants A/B/C/D on frozen tests
.\scripts\05-run-phase3.ps1

# Phase 4 — concept-learning A/B/C comparison
.\venv\Scripts\python.exe -B .\experiment\PHASE4-CONCEPT-R1\run_phase4.py

# Phase 4 — interactive playground (component-level)
.\Start-CognitivePlayground.ps1     # → http://127.0.0.1:8137/

# Phase 5 — autonomous competency acquisition (native vs +adapter vs reference)
.\scripts\06-run-phase5.ps1

# Phase 5 — playground rule-induction endpoint (component-level)
#   POST http://127.0.0.1:8137/api/induce  body: {"examples":[[0,1],[1,2],[2,3]]}

# Task 1 — provenance investigation
.\venv\Scripts\python.exe -B .\harness\investigate_provenance.py
.\venv\Scripts\python.exe -B .\harness\investigate_provenance2.py

# Task 2 — provenance verification (CRLF/LF diagnosis on the pinned commit)
.\venv\Scripts\python.exe -B .\harness\verify_provenance_crlf.py --out .\results\provenance-crlf-diagnosis.json
# Task 2 — validate the upstream correction from a separate fresh clone (9f7b6c4)
.\venv\Scripts\python.exe -B .\harness\verify_provenance_freshclone.py --repo .\repo\tril-nexus-fresh-9f7b6c4
# Task 2 — consolidated result
.\venv\Scripts\python.exe -B .\harness\consolidate_provenance_verification.py

# Task 3 — integrated Engine verification (corrected commit 9f7b6c4; dedicated venv-engine)
.\scripts\07-run-task3-engine.ps1

# Phase 6 — native cognitive learning / integration / scalability (upstream 06fea294)
# (requires a source clone of upstream at repo/tril-nexus-phase6, commit 06fea294;
#  pure-Python native VM — no bulk LFS pull needed for the executed probes)
.\scripts\08-run-phase6.ps1

# Phase 7A — HRL Frontier causal contribution (frozen hash-verified checkpoints)
# (requires a clone WITH the Frontier checkpoints, e.g. repo/tril-nexus-fresh-9f7b6c4;
#  no bulk LFS pull needed — uses already-present verified objects)
.\scripts\09-run-phase7a.ps1

# Phase 7B — established benchmarks (SyGuS synthesis on native VM + DreamCoder assessment)
# (requires external/sygus-benchmarks and external/dreamcoder-ec clones + repo/tril-nexus-phase6)
.\scripts\10-run-phase7b.ps1

# Phase 8 — integrated continual learning (cvc5 + Stitch + native VM)
# (requires repo/tril-nexus-phase6; cvc5 + stitch-core in venv)
.\scripts\11-run-phase8.ps1

# Phase 9 — adaptive knowledge selection / cross-domain transfer / revision / TRIL contribution
# (requires repo/tril-nexus-phase6; cvc5 + stitch-core in venv)
.\scripts\12-run-phase9.ps1

# Phase 10 — autonomous experimental learning (AALpy active automata learning)
# (requires aalpy 2.1.0 in venv; the learning harness needs no upstream clone)
.\scripts\13-run-phase10.ps1
```

Owner-run steps (training / sealed examinations / full Engine boot) are **not** executed here;
exact commands are provided in `scripts/04-owner-run-commands.ps1`.

## Limitations and remaining blockers (preserved)

- The **full integrated Engine now boots** on commit `9f7b6c4` (Task 3) after installing the
  previously-undeclared `spacy`/`transformers` dependencies; its pipeline is native. **Behavioural**
  evaluation (full acquisition experiment, sealed exams, scoring via `grader_only.json`) remains
  **owner-run** and was not executed.
- All executed neural results concern a **narrow synthetic possession/containment microworld**;
  no claim is made about open-domain language.
- Phase 5 hypothesis generation + search orchestration are **adapter-provided**, not native;
  native TRIL acquisition is import-based and cannot induce rules from examples.
- Phase 3/4 improvements are **inference-time** and domain-bound; open-vocabulary semantic
  *meaning*, multi-turn understanding, and fabrication on well-formed-but-unsupported input
  remain unsolved.
- Phase 6 (upstream `06fea294`): native **induction and revision are absent** (executed); all
  NEXUS-118–143R1 "learning/selection/binding" results are **externally driven** (external Python
  owns hypothesis generation, selection semantics, graph construction and retraction; the frozen
  HRL Frontier is a real neural model but **not causally decisive** in any reported case). Most
  upstream quantitative claims are **not independently re-verifiable** from the published snapshot
  (checkpoints and machine-readable run artifacts largely unpublished) — tracked as a **provenance
  gap (BLOCKED / UNKNOWN)**, not a failed capability. See `PHASE6-NATIVE-COGNITIVE-LEARNING.md`.
- CPU wheels were used for the bounded evaluation; documented CUDA metrics were reproduced
  exactly on CPU, but bitwise identity with the owner's CUDA runs is not claimed.

## Sensitive-information sanitization

Local absolute paths (e.g. the evaluator's workspace root) and machine-specific strings were
replaced with placeholders (`<WORKSPACE>`, `<OWNER-MACHINE>`, `<OWNER-PROJECT>`, `<USER>`)
throughout the published files. No credentials, tokens, or usernames are present. The upstream
project's own artifacts embed absolute paths from the maintainer's machine; those are described
generically. Contributors should verify sanitization before publishing additional evidence.

## License

The evaluator's original code, reports, and evidence in this repository are provided under the
MIT license in `LICENSE`. The upstream TRIL-Nexus
project is **AGPL-3.0-only** and is **not** redistributed here; see `THIRD-PARTY-NOTICES.md`.
Because the harness loads upstream modules at runtime, reviewers should confirm the chosen
license is appropriate for their intended distribution.
