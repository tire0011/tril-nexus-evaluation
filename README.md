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
| Commit evaluated | `91e14de5a00123b599ab3a6c4228b9351dd6d887` (pinned) |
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
├── Start-CognitivePlayground.ps1         # one-command playground launcher
├── phase3-results.json / phase3-evidence.jsonl   # Phase 3 evidence (as produced)
├── phase4-results.json / phase4-evidence.jsonl   # Phase 4 evidence (as produced)
├── phase5-results.json / phase5-evidence.jsonl   # Phase 5 evidence (as produced)
├── harness/                  # Phase 1/2 + Task 1 harness code, LFS manifests, stubs/shims
├── experiment/
│   ├── PHASE3-LANGGEN-R1/    # Phase 3 versioned code + frozen tests
│   ├── PHASE4-CONCEPT-R1/    # Phase 4 versioned code + playground + frozen tests
│   └── PHASE5-ACQUISITION-R1/ # Phase 5 versioned code + frozen tests
├── scripts/                  # reproducible PowerShell/bash scripts (01–06 + owner-run)
├── results/                  # Phase 1/2 + Task 1/2 evidence (JSON/JSONL)
└── repo/tril-nexus/          # ← clone upstream HERE (gitignored; not included)
```

## Dependencies

- Python 3.11 (tested on 3.11.9, Windows).
- `torch 2.7.1+cpu`, `numpy 2.2.6`, `psutil 7.2.2` (installed into an isolated venv; see
  `scripts/01-setup-environment.ps1`). Licenses: BSD-3-Clause (all three).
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
