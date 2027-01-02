# tril-nexus-evaluation

An **independent, read-only technical evaluation** of the open-source cognitive architecture
**TRIL-Nexus** (https://github.com/DragOOneD01/TRIL-Nexus). This repository contains the
evaluator's *original* reports, experimental harnesses, frozen test sets, reproducible
scripts, and evidence. It does **not** redistribute the upstream project, its source code,
or its model checkpoints.

> **Status (branch `research/phase13-publication`):** Phases 1–9 are published on `main`;
> this branch adds Phase 10, Phase 11, Phase 12 (sanitized snapshot of the private tip;
> freeze commit referenced by hash only), the Phase 13 prepared design doc, and the
> executed independent Phase 13B/13C reviews under `phase13b/` and `phase13c/`.
> The NEXUS-151B/151C contribution candidates are prepared for fork
> `tire0011/TRIL-Nexus` branch `research/semantic-grounding` (commits `005651fc…` /
> `d277b391…`). No upstream PR, issue comment, or DCO sign-off is part of this
> publication. Full transformation record: `SANITIZATION-AND-PROVENANCE.md`.
>
> **Historical-claim notice:** original phase reports are preserved. Later corrections govern current
> conclusions: component-scoped absence is not architecture-wide absence, missing artifacts are not
> negative capability results, fixture-bound comparisons are not universal, and Phase 10's original
> efficiency/environment headlines are superseded by `PHASE10-CORRECTIONS-PHASE11.md`.

---

## Phases 10–13C on this branch (reproducibility map)

| Phase | Content | Location |
|---|---|---|
| 10 | Autonomous experimental learning (AALpy active automata learning); corrected by Phase 11 | `PHASE10-*.md`, `experiment/PHASE10-ACTIVE-LEARNING-R1/`, `results/phase10-*` |
| 11 | Cognitive architecture research + TRIL improvement proposal; Phase 10 interaction corrections | `PHASE11-*.md`, `PHASE10-CORRECTIONS-PHASE11.md`, `experiment/PHASE11-COGNITIVE-ARCH-R1/`, `results/phase11-*` |
| 12 | Semantic grounding matched arms (44 fresh holdout fixtures) + Gate 0 chunking audit | `PHASE12-*.md`, `experiment/PHASE12-SEMANTIC-GROUNDING-R1/`, `results/phase12-*`, `scripts/15-run-phase12.ps1` |
| 13 | Prepared contribution design doc (NOT_RUN historical record) | `PHASE13-SEMANTIC-CERTIFICATION.md` |
| 13B | Independent functional review of NEXUS-151B (executed, 33 cases × 2 runs) | `phase13b/` (README, report, fixtures, harness, manifests v1/v2, outputs) |
| 13C | Independent functional review of NEXUS-151C (executed, 74 cases × 2 runs × 3 arms, 475/475 expectations) | `phase13c/` (README, report, fixtures, harness, manifests v1/v2/v3, outputs incl. run0-precorrection) |

**Fork contribution candidates (AGPL-3.0-only, not redistributed here):** NEXUS-151B and
NEXUS-151C are published to fork `tire0011/TRIL-Nexus` branch `research/semantic-grounding`
(base `d4a53b14714d93a7deb8ae14088c5ec6c57d5215`) as new versioned directories
`NEXUS-151B/` and `NEXUS-151C/`; the evaluation harnesses import them in place from a
local fork checkout via `PHASE13F_FORK_ROOT` / `PHASE13C_FORK_ROOT`. Core module SHA-256:
151B `a488c20bd0530cdcdfc68ce43229bce42a42453e3c707e2edfa961533cf75b66`,
151C `e4d74ece5f1c204eb99d0fdeda20b9df9b288fe0b0143f291b9bffdfaf5d5f57` (byte-identical
to the evaluated originals).

**Headline verified metrics (Phase 13C, run1 = run2):** 74/74 workers OK both runs;
475/475 frozen expectations matched both runs (289 holdout + 186 regression); structural
precision on unique-with-GT 18/20 = 90.0% (151B baseline 16/18 = 88.9%) with 2 intentional
H1-probe false accepts (H02, F04); **zero semantic certifications** (semantic outcome always
UNKNOWN — no native evidence producer exists; the contract cannot detect forged provenance);
permutation stability 3/3 both candidate arms vs parent first-passing 0/3. Phase 13B:
33/33 OK both runs, precision 8/9 on unique-with-GT with one demonstrated false-accept
mode (F04), order-invariant arm 8/8 stable vs first-passing 0/8. These are PASS results on
specified structural assertions only — not cognitive performance claims, not a promotion,
and not a statement about the maintainer's unpublished NEXUS-163AR1.

---

## Upstream reference

| | |
|---|---|
| Project | TRIL-Nexus |
| Repository | https://github.com/DragOOneD01/TRIL-Nexus |
| Commits evaluated | `91e14de5a00123b599ab3a6c4228b9351dd6d887` (Phases 1–5); `9f7b6c44…` (Task 2/3 and Phase 7A); `06fea2940a991c0231ee3426b346e583097cd8bc` (Phases 6–10); `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (Phase 11 current-source audit; Phase 12 pinned runtime audit + executed arms) |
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
- **Phase 4 (concept learning):** in the tested Phase 4 interface, native mechanisms **store/retrieve/persist** assertions but did not expose **inheritance/transfer/reconsideration** — *storing an assertion is not demonstrated semantic learning there*. Integrated native absence remains **UNKNOWN**. Full concept inheritance is shown only by a clearly-labeled **adapter** reference, not a native capability. Includes a component-level interactive playground.
- **Phase 5 (autonomous competency acquisition):** in the tested Phase 5 native interface, TRIL **did not induce** new competencies from examples (0/5) — its acquisition was **import-based** there; integrated native absence remains **UNKNOWN**. A minimal, clearly-labeled **adapter** adds hypothesis generation + search, letting the native formal VM **induce, verify, persist, compose, and actively learn** rules (5/5, holdout 1.0), with memory O(N) and ~O(1) retrieval/acquisition up to N=1000. Hypothesis generation remains adapter-provided, not native.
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
- **Phase 6 (native cognitive learning, integration & scalability; upstream `06fea294`):** the **native symbolic core is genuinely functional** — `nexus015g` formal-VM self-test **17/17 PASS** and an independent probe **12 PASS / 1 NOT_RUN** confirm native prerequisite discovery, execution, transfer to unseen inputs, composition *execution*, abstention, and fresh-process persistence. But the tested **`nexus015g` induction/revision interfaces are absent** (executed), while related mechanisms exist in other current lineages; many upstream "learning"/"selection"/"binding" result in NEXUS-118–143R1 is **externally driven**: hypothesis generation, selection semantics, graph construction, and retraction are external Python, and the NEXUS-125–128 "HRL Frontier selection" was **observationally equivalent to deterministic graph algorithms on the inspected fixtures** (this does not establish universal uselessness or absence of contribution). Native-store measurements were **consistent with** memory O(N) at 226 B/procedure and exact-key acquisition/retrieval O(1) over the tested range (retention intact to N=10,000), not an asymptotic proof or a semantic-retrieval result. Most upstream quantitative claims are **not independently re-verifiable** from the published snapshot (checkpoints/run artifacts largely unpublished) — marked **BLOCKED / UNKNOWN-provenance**, a provenance gap rather than a failed capability. See `PHASE6-NATIVE-COGNITIVE-LEARNING.md`.
- **Phase 7A (HRL Frontier causal contribution; frozen checkpoints, hash-verified):** on **answer-free** graph fixtures (ground truth from an independent BFS oracle; no winner encoded into topology), the learned Frontier is a **genuine reasoner** — **100% accuracy (sd 0)** across 8 topologies × 4 sizes × 2 seeds, label-permutation invariant, robust to irrelevant nodes, graceful on incomplete evidence, and far above trivial heuristics — **but it provides no computational advantage over classical BFS** (~1000–1500× slower at equal accuracy, and hard-capped at 16 nodes). Integrating newer acquisition through HRL selection is **not justified now**. Phase 6 was independently reviewed, corrected (scope/fixture-bound/asymptotic caveats), and **published** (`27c942e`). See `PHASE7A-HRL-CAUSAL-EVALUATION.md`.
- **Phase 7B (established benchmarks — CORRECTED):** an earlier draft prematurely called cvc5/DreamCoder "blocked." Reassessment with official APIs: **cvc5's Python synthesis API works** (`Solver(TermManager())`+`sygus` option) and **Stitch** (`stitch-core`, MIT, Windows wheel) **discovers hierarchical abstractions** (1.60× compression). A **comparative evaluation** shows a Stitch-learned library gives **~800× subsequent-synthesis speedup** on compositional tasks (cvc5 base c=32→~30s vs library c=32→0.037s), while the tested native TRIL VM **executes/verifies** correctly but **does not synthesize through that interface**. MiniGrid interactive smoke test passes. Phase 6 zero-byte files recovered from git and findings re-verified. See `PHASE7B-ESTABLISHED-BENCHMARKS.md` and `PHASE8-PROPOSAL.md`.
- **Phase 8 (integrated continual learning — cvc5 + Stitch + native TRIL VM; committed locally `c3c6114`):** the full cycle runs **end-to-end** (cvc5 synthesizes → independent holdout verification → native VM executes/confirms → provenance persistence → Stitch discovers abstractions from solved-so-far → mechanical lambda-lifting conversion, fidelity-checked → later tasks faster). The **B-vs-C control** tempers the Phase-7B claim: hand-supplied `double` alone gives **~919×**, Stitch **autonomously rediscovers `double`** (~179×, genuine automatic learning, no hand-selection), but automatic discovery is **~5× less efficient** than optimal hand-selection because the unfiltered library carries redundant abstractions. Mechanical Stitch→cvc5 conversion is **lossy but sound** (curried/higher-order abstractions rejected; free-var lambda-lifting preserves variable-sharing). The tested native VM **executes/verifies/persists but does not synthesize through that interface**; discovery stays external. See `PHASE8-INTEGRATED-LEARNING.md`.
- **Phase 9 (adaptive knowledge selection, transfer & revision; committed locally `c3c6114`):** **adaptive utility-based selection prevents degradation** as the library grows (complete library 15× slower, adaptive flat); **random selection can catastrophically fail** (timeout); **type compatibility ≠ predictive utility**. Orchestration-level **revision** (JTMS-inspired) detects/retracts-archives/cascades/reverifies/preserves, distinguishing empirical-hypothesis correction from verified-procedure context-invalidation. Cross-domain transfer is **bounded by sort/representation** (within-sort positive; cross-sort rejected; list unrepresentable). Objectively, a plain **Python evaluator is ~92× faster** than the native Peano VM; the tested native VM synthesis/revision interfaces remain absent; other current lineages contain related hybrid/external mechanisms. See `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`, `PHASE9-CROSS-DOMAIN-TRANSFER.md`, `PHASE9-KNOWLEDGE-REVISION.md`.
- **Phase 10 (autonomous experimental learning — corrected in Phase 11):** AALpy 2.1.0 learned finite-state models and persisted them, but the original **6–8× active-learning headline is withdrawn**. With total actions/resets matched and identical held-out sequences, active/passive-total mean accuracy was **0.998125/0.995000** at budget 250 and **1.0/1.0** at budgets 1000/5000 (11/12 pairs exactly equal). Original adaptation was complete relearning; Adaptive L# showed no consistent total-cost savings. Official **XLand-MiniGrid (`xminigrid`)** and **Symbolic Alchemy** now run locally; Alchemy passed **88/88 official tests** after canonical binary/dependency setup. All learning remains external to TRIL; `nexus015g` findings are component-scoped. See `PHASE10-CORRECTIONS-PHASE11.md` (authoritative) and the preserved original Phase 10 reports.
- **Phase 11 (cognitive architectures and current TRIL map; local only, not pushed):** official **Soar** chunking ablation produced 1 versus 0 new productions; **OpenNARS** C tests/four examples and **Hyperon** scripts/tests passed; **ICARUS** remains documentation-only (`NOT_RUN / UNKNOWN`). Current TRIL source `d4a53b1` contains bounded/external/hybrid induction, planning, memory, verification and revision mechanisms, so architecture-wide claims that no related mechanism exists are unsupported; narrower integrated-native absence remains UNKNOWN. Several current upstream reports are explicitly FAIL or artifact-limited and remain non-promotable. The smallest proposed next experiment is source-gated **native verified-derivation chunking** with independent equivalence, reuse, persistence and negative controls — **NOT_RUN**, no TRIL modification. See `PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md`, `PHASE11-TRIL-MECHANISM-MAP.md`, and `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`.
- **Phase 12 (semantic grounding vs formal synthesis; executed locally, frozen preregistration `0af739b`, not pushed):** on 44 held-out **independently constructed** fixtures (not a benchmark; disjoint from upstream curricula and the exposed GSM8K diagnostic), the runnable NEXUS-151 structural certification path accepted **7 correct vs 29 wrong** answers (precision 0.171) and its accepted answer changed under candidate-order shuffles in **41/44** cases — **formal validity is not semantic justification, reproduced on fresh data**. Working mechanisms verified: execution conditional on correct spec (36/36, triple cross-check), contradiction guard (3/3 abstentions), fail-closed evidence-gap abstention, active abstention diagnosis, module pinning/provenance gates. No semantic role/unit grounding predicate exists in the runnable interface (interface-scoped finding). An **external** frozen evidence-rules reference reached 0.780 precision with pre-declared blind spots (compare-vs-join, contradictions, scope ambiguity) — guards and grounding are complementary; no single arm suffices. Neural candidate generation is BLOCKED/UNKNOWN (LFS checkpoint); no substitute reported as native. Gate 0 (B): no native trace→chunk interface in runnable lineages → native chunking test BLOCKED; external prototype proposed, not implemented. See `PHASE12-SEMANTIC-GROUNDING.md` and `PHASE12-CAUSAL-COMPETENCY-TRANSFER.md`.

**Bottom line:** TRIL-Nexus is a substantial body of work with native symbolic execution/storage and many
bounded, hybrid, and external mechanisms. Current evidence does not reproduce an integrated general-
cognitive claim or an open-ended native learning path, but it also does not support blanket statements
that induction, revision, planning, or memory are absent throughout the architecture. Capability and
provenance are reported independently; missing artifacts remain non-promotable rather than negative
cognitive results. All positive, negative, historical, and corrected findings are preserved.

## Repository layout

```
tril-nexus-evaluation/
├── README.md, LICENSE, THIRD-PARTY-NOTICES.md, .gitignore
├── TRIL-NEXUS-EVALUATION.md              # consolidated report (Phases 1–24 + historical corrections)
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
├── PHASE10-ARCHITECTURE-DIAGRAM.md             # Phase 10: original active-learning paths (historical)
├── PHASE10-CORRECTIONS-PHASE11.md           # authoritative Phase 10 accounting/environment corrections
├── PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md # Soar/OpenNARS/ICARUS/Hyperon official-reference research
├── PHASE11-TRIL-MECHANISM-MAP.md            # current TRIL responsibility/classification/evidence map
├── PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md     # smallest source-gated native experiment (NOT_RUN)
├── PHASE11-ARCHITECTURE-DIAGRAM.md          # observed/proposed responsibility and evidence flows
├── PHASE12-SEMANTIC-GROUNDING.md           # Phase 12 A: runtime audit + frozen matched-arm evaluation
├── PHASE12-CAUSAL-COMPETENCY-TRANSFER.md   # Phase 12 B: Gate 0 audit; native chunking BLOCKED, prototype proposed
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
│   ├── PHASE6-NATIVE-BASELINE-R1/ # Phase 6 native-VM probes + results
│   ├── PHASE7A-HRL-CAUSAL-R1/     # Phase 7A HRL causal-contribution harness + results
│   ├── PHASE7B-SYGUS-R1/          # Phase 7B SyGuS synthesis benchmark harness + results
│   ├── PHASE8-INTEGRATED-R1/      # Phase 8 integrated continual-learning cycle + results
│   ├── PHASE9-ADAPTIVE-LEARNING-R1/ # Phase 9 adaptive selection / transfer / revision + results
│   ├── PHASE10-ACTIVE-LEARNING-R1/  # Phase 10 original AALpy harness + env probe + results
│   ├── PHASE11-COGNITIVE-ARCH-R1/ # Phase 11 paired re-audits + official reference probes + results
│   └── PHASE12-SEMANTIC-GROUNDING-R1/ # Phase 12 fixtures + preregistration + arm runner + audits + outputs
├── scripts/                  # reproducible PowerShell/bash scripts (01–15 + owner-run)
├── results/                  # Phase 1/2 + Tasks + Phases 6–12 evidence (JSON/JSONL)
└── repo/tril-nexus/          # ← clone upstream HERE (gitignored; not included)
```

## Dependencies

- Python 3.11 (tested on 3.11.9, Windows).
- `torch 2.7.1+cpu`, `numpy 2.2.6`, `psutil 7.2.2` (installed into an isolated venv; see
  `scripts/01-setup-environment.ps1`). Licenses: BSD-3-Clause (all three).
- `cvc5 1.5.0` (BSD-3-Clause) and `stitch-core 0.1.25` (MIT) for Phases 7B–9 synthesis/abstraction.
- `aalpy 2.1.0` (MIT) for Phase 10 and the Phase 11 paired re-audits (with `pydot`, `pyparsing`, both MIT).
- Phase 11 isolated reference environments: `soar-sml 9.6.5` (BSD-2-Clause), `xminigrid 0.9.3`
  (Apache-2.0), `hyperon 0.2.10` (MIT), `dm-alchemy 1.0.0` (Apache-2.0), and `ziglang 0.17.1`
  (MIT/Expat, OpenNARS build tool). OpenNARS itself is MIT and ran as a separate static Linux/musl
  binary under WSL2. The successful legacy Alchemy suite used NumPy 1.23.5 and SciPy 1.10.1
  (BSD-3-Clause); these are separate from the main evaluation environment.
- `git` + `git-lfs` (tested with git-lfs 3.8.1) to fetch upstream artifacts; WSL2 is required only for
  the optional OpenNARS binary verification.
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

## Phase 11 additional setup (isolated; not redistributed)

Use **Python 3.11.9** for the new environments. The exact direct requirements and complete tested
freeze lists are in `experiment/PHASE11-COGNITIVE-ARCH-R1/requirements-*.txt` and
`venv-*-freeze.txt`.

```powershell
py -3.11 -m venv venv-engine
py -3.11 -m venv venv-phase11
py -3.11 -m venv venv-alchemy
.\venv-engine\Scripts\python.exe -m pip install aalpy==2.1.0 psutil==7.2.2
.\venv-phase11\Scripts\python.exe -m pip install -r .\experiment\PHASE11-COGNITIVE-ARCH-R1\requirements-phase11-direct.txt
.\venv-alchemy\Scripts\python.exe -m pip install -r .\experiment\PHASE11-COGNITIVE-ARCH-R1\requirements-alchemy-build.txt
```

If current dependency resolution selects incompatible XLand packages, install `xminigrid==0.9.3`
with `--no-deps` and then the explicitly recorded dependencies from `venv-phase11-freeze.txt`.
Official source clones belong under `external/phase11/` at the revisions recorded in
`results/phase11-results.json`; they are not included in this repository. OpenNARS verification also
requires WSL2 and the separate static build procedure documented in the Phase 11 report.

For the current TRIL source audit, avoid another full LFS download. In Git Bash, use the proven pattern:

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --single-branch --no-checkout --filter=blob:none \
  https://github.com/DragOOneD01/TRIL-Nexus repo/tril-nexus-phase11-src
GIT_LFS_SKIP_SMUDGE=1 git -C repo/tril-nexus-phase11-src sparse-checkout init --cone
GIT_LFS_SKIP_SMUDGE=1 git -C repo/tril-nexus-phase11-src sparse-checkout set DOCS/docs NEXUS-078 NEXUS-128R1 NEXUS-141 NEXUS-142 NEXUS-147B-1 NEXUS-149D NEXUS-150 NEXUS-151 NEXUS-151A
GIT_LFS_SKIP_SMUDGE=1 git -C repo/tril-nexus-phase11-src checkout d4a53b14714d93a7deb8ae14088c5ec6c57d5215
```

The Phase 11 builder compares canonical Git blobs of root modules with `repo/tril-nexus-phase6` at
`06fea294`; it does not treat missing files in the sparse/dirty historical worktree as identical.
For Symbolic Alchemy, start with fresh, non-existent target directories (do not reuse stale build
trees). In Git Bash, create the canonical archive and isolated targets without modifying the clone:

```bash
mkdir external/phase11/dm_alchemy-build-canonical
git -C external/phase11/dm_alchemy -c core.autocrlf=false archive HEAD | tar -x -C external/phase11/dm_alchemy-build-canonical
```

Then, in PowerShell, install into separate targets:

```powershell
.\venv-alchemy\Scripts\python.exe -m pip install --no-deps --no-build-isolation --target .\external\phase11\alchemy-canonical-site .\external\phase11\dm_alchemy-build-canonical
.\venv-alchemy\Scripts\python.exe -m pip install --no-deps --target .\external\phase11\alchemy-numpy123 numpy==1.23.5
.\venv-alchemy\Scripts\python.exe -m pip install --no-deps --target .\external\phase11\alchemy-scipy110 scipy==1.10.1
```

`alchemy_run_historical_tests.py` checks those prerequisites, writes an actual interpreter/dependency
receipt, and never edits the official clone. Full setup details are in `PHASE10-CORRECTIONS-PHASE11.md` §4.2.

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

# Phase 10 — ORIGINAL historical harness (retains the superseded accounting protocol;
# do not use its headline for current conclusions; requires aalpy 2.1.0)
.\scripts\13-run-phase10.ps1

# Phase 11 — corrected paired re-audits + official reference/environment probes + current source map
# (requires the isolated environments/source copies above; WSL2 for optional OpenNARS arm)
.\scripts\14-run-phase11.ps1
# Optional shortcuts: -SkipOfficialArchitecture and/or -SkipAlchemyFullSuite

# Phase 12 — semantic grounding matched arms + Gate 0 audit (read-only pinned source clone
# and Python environment under the local evaluation root; set PHASE12_TRIL_SRC / edit the
# script parameters — absolute local paths are intentionally not stored here;
# holdout runs only after the preregistration freeze commit; -SkipHoldout for audit/dev only)
.\scripts\15-run-phase12.ps1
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
- Phase 6 (upstream `06fea294`): the tested `nexus015g` **induction and revision interfaces are absent**
  (executed), but this is not an architecture-wide absence claim. Many inspected NEXUS-118–143R1
  "learning/selection/binding" paths are **external or hybrid** (external Python owns important hypothesis
  generation, selection semantics, graph construction and retraction steps; attribution is lineage-specific).
  Frontier comparisons are fixture-bound, not proof of universal uselessness. Most
  upstream quantitative claims are **not independently re-verifiable** from the published snapshot
  (checkpoints and machine-readable run artifacts largely unpublished) — tracked as a **provenance
  gap (BLOCKED / UNKNOWN)**, not a failed capability. See `PHASE6-NATIVE-COGNITIVE-LEARNING.md`.
- Phase 11 current-source conclusions are limited by a sparse/LFS-artifact checkout and by upstream reports
  that are explicitly FAIL, contradictory, or maintainer-authored. Current integrated runtime behavior is
  **UNKNOWN** where artifacts are unavailable. The native chunking proposal is **NOT_RUN**, not an
  implemented improvement. ICARUS is documentation-only; Soar/OpenNARS/Hyperon results are external
  reference-example evidence, not general-intelligence or TRIL-integration proof.
- CPU wheels were used for the bounded evaluation; documented CUDA metrics were reproduced
  exactly on CPU, but bitwise identity with the owner's CUDA runs is not claimed.

## Sensitive-information sanitization

Local absolute paths (e.g. the evaluator's workspace root) and machine-specific strings were
replaced with placeholders (`<WORKSPACE>`, `<OWNER-MACHINE>`, `<OWNER-PROJECT>`, `<USER>`)
throughout the published files. No local-machine usernames, credentials, or tokens are present;
public upstream owner/project names in URLs and citations are explicitly allowlisted. Published
Alchemy evidence redacts official fixture/expected-output payloads and retains test counts/status;
raw local logs remain workspace-only. The upstream project's own artifacts embed absolute paths
from the maintainer's machine; those are described generically. Contributors should verify
sanitization before publishing additional evidence.

## License

The evaluator's original code, reports, and evidence in this repository are provided under the
MIT license in `LICENSE`. The upstream TRIL-Nexus
project is **AGPL-3.0-only** and is **not** redistributed here; see `THIRD-PARTY-NOTICES.md`.
Because the harness loads upstream modules at runtime, reviewers should confirm the chosen
license is appropriate for their intended distribution.

## Phase 19–23 publication (M1 native educational adapter evaluation)

See `PHASE19-23-PUBLICATION-NOTES.md`. Evaluator-owned Phase 19–23 reports,
protocols, dev fixtures, scripts, and results are under `phase19/`–`phase23/`.
The M1 contribution itself is pinned on the personal fork
`tire0011/TRIL-Nexus` branch `feature/m1-native-educational-adapter` at commit
`8e660cd58ca5b12fdd60c3f2ed0d7d33b6f394a7` (upstream AGPL code/checkpoints are
referenced, not redistributed, here). Gold/sealed exam keys, raw runtime state,
local paths, and credentials are excluded by design.
