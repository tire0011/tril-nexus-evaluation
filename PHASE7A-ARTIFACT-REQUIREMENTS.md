# Phase 7A — Resource Audit & Artifact Requirements

**Purpose:** (Task 2) audit disk usage, propose a safe cleanup strategy, define the minimum artifacts for independent reproduction, and prepare a precise maintainer artifact request.

---

## 1. Disk-usage audit (D: drive)

**Overall:** `D:\` = 476 GB total, ~419 GB used, **~58 GB free (88%)** at time of writing. (During Phase 6 the drive briefly hit 100% during a bulk Git-LFS pull; ~57 GB was subsequently reclaimed externally, which unblocked Phase 7A.)

**Known consumers (workspace `<WORKSPACE>`):**

| Consumer | Notes | Approx. size |
|---|---|---|
| `repo/tril-nexus` (original pinned clone `91e14de`) | full LFS-smudged worktree + `.git/lfs` cache (426 MB) | large (smudged worktree dominates) |
| `repo/tril-nexus-fresh-9f7b6c4` | full clone **with verified Frontier checkpoints**; `.git/lfs` cache 163 MB | large (smudged worktree dominates) |
| `repo/tril-nexus-phase6` | source clone `06fea294`; **bulk LFS objects removed** during Phase 6 disk pressure | source-only now (small) |
| `venv`, `venv-engine` | isolated Python environments (torch CPU etc.) | moderate |
| `experiment/`, `results/`, `harness/` | our probes + evidence (small JSON/JSONL) | small |
| `D:\AI\tril-nexus-evaluation` | publication repo (our reports; no upstream binaries) | small |

**Caveat (honest):** a full recursive `du` across the 36,000-file clones is extremely slow on the thrashing disk and did not complete within command timeouts. The table above combines direct measurements (`.git/lfs` caches, checkpoint file sizes, `df`) with the structural fact that **LFS-smudged worktrees dominate**. Exact per-clone byte totals should be confirmed with the command in §5 before any cleanup.

**Duplicate / reproducible data identified:**
- The three upstream clones share the **same content-addressed Git-LFS object store** (identical OIDs for identical content). The core modules (`nexus009.py`, `nexus039_frontier_core.py`, `nexus015g.py`) are **byte-identical** across `9f7b6c4` and `06fea294` (verified by SHA-256).
- The Frontier checkpoints exist in `9f7b6c4` and are **reproducible from the upstream LFS store** (hash-pinned in `nexus009_reference.json`).
- `tril-nexus-phase6` is now largely redundant with `9f7b6c4` for source (core modules identical) and holds no unique checkpoints.

## 2. Safe cleanup strategy (PROPOSAL — no deletion performed)

**No data has been deleted. Nothing below is executed without explicit approval.**

1. **Preserve (do not touch):** all unique experimental evidence (`experiment/`, `results/`), all historical reports (`PHASE*.md`, `TASK*.md`, `TRIL-NEXUS-EVALUATION.md`), the publication repo, both venvs, and the pinned revisions `91e14de` / `9f7b6c4` / `06fea294`.
2. **Highest-value, lowest-risk reclaim:** the `repo/tril-nexus-phase6` worktree is now source-only and largely redundant with `9f7b6c4`. It could be removed and re-created on demand via `git worktree`/`git clone` (source is reproducible from the remote). **Requires approval.**
3. **Selective LFS instead of full pulls (adopted in Phase 7A):** rather than `git lfs pull` (which smudges all ~33k objects, ~10–36 GB), retrieve **only** the needed objects via `git lfs fetch --include=<path>` / `git lfs checkout <path>`. Phase 7A needed only ~74 MB of Frontier checkpoints and used the **already-present verified objects** in `9f7b6c4` — **zero new download**.
4. **Deduplicate clones:** prefer one full clone + `git worktree add` for additional revisions, so the LFS object store and smudged worktrees are shared rather than duplicated.
5. **Confirm sizes first:** run the §5 command and review before any deletion.

## 3. Minimum artifacts for independent reproduction

### 3.1 For the Phase 7A causal evaluation (Frontier reachability) — **COMPLETE / VERIFIED**
All required artifacts are **present and hash-verified** in `repo/tril-nexus-fresh-9f7b6c4`:

| Artifact | Path | SHA-256 (matches `nexus009_reference.json`) | Size (bytes) |
|---|---|---|---|
| core | `runs/NEXUS-007/replay/selected.pt` | `191335831268c26aff17016de8cc5eacf044763f2dbab33de4b6998372c747a8` | 73,420,919 |
| head | `runs/NEXUS-005R7/frontier_deep/selected.pt` | `58257403a8ffad6c53d874a1b708a3716e568c99fcc0e9ce5129341e9ba2e0f6` | 777,401 |
| controller | `runs/NEXUS-006/controller.pt` | `2f11d212e863b8dc65f31f99505cc217a968b5956128622e43134771b58850c4` | 15,189 |
| verifier | `runs/NEXUS-008/verifier.pt` | `5fb9087d1ac99c28a50ad4859f9e6148a4abc4effe0f106a0eb7b2a3e39aef81` | 114,125 |
| reference pins | `nexus009_reference.json` | (self) | 5,924 |

Plus source: `nexus039_frontier_core.py`, `nexus009.py` and their import chain (byte-identical across `9f7b6c4`/`06fea294`). **No additional download was needed for Task 3.**

### 3.2 For exact upstream NEXUS-125–128 reproduction — **PARTIAL**
- Frontier checkpoints + source: **present** (above).
- Upstream **run artifacts** (`summary.json`/`results.json`) that `NEXUS-126R1/run.py` reads for historical comparison: **NOT published** (only `REPORT.md`). Without these, the historical/reference sections report `available=False`.
- The NEXUS-120–124 seed-library fixtures are pure-Python (reproducible from source).

### 3.3 For the NEXUS-136R4–143R1 language-model line — **BLOCKED**
- Requires the frozen `direct-frozen/step-2048.pt` (and 15 sibling checkpoints) and native-core `manifest.json`/`operations.jsonl`/`transformations.jsonl`. **None are published** (only `.sha256` sidecars). This line remains **BLOCKED / UNKNOWN-provenance**.

## 4. Precise maintainer artifact request (draft — NOT sent)

> **Purpose:** independent, read-only reproduction and causal evaluation of the frozen HRL Frontier and the concept-grounded language model, using hash-verified frozen checkpoints, isolated memory, and full trace reporting. No retraining, no upstream modification, no external LLM, no sealed-exam access.

**Request A — already satisfied locally (confirm hashes):** the four Frontier checkpoints and `nexus009_reference.json` listed in §3.1. (We have byte-identical, hash-matching copies; listed for completeness.)

**Request B — needed to unblock the language-model line (NEXUS-136R4–143R1):**
| Artifact | Path (relative to repo root) | Expected SHA-256 | Size |
|---|---|---|---|
| frozen LM checkpoint | `NEXUS-136R4/runs/concept-acquisition-v1/arms/direct-frozen/step-2048.pt` | `32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9` | unknown (not published) |
| native-core manifest | `NEXUS-090R3/manifest.json` | — | — |
| native-core data | `NEXUS-090R3/.../operations.jsonl`, `transformations.jsonl` | — | — |
| upstream run artifacts | `NEXUS-125…128/runs/*/summary.json`, `results.json` | — | — |

**Request C — provenance clarification:** confirm whether the `REPORT.md`-only run folders are intentional (owner-executed, artifacts withheld) or an LFS-publication gap; if the latter, publish the machine-readable `summary.json`/`results.json`/`library.json` so independent verification is possible.

## 5. Command to confirm disk usage before any cleanup (for approval)

```powershell
# Run and review BEFORE approving any deletion:
du -sh <WORKSPACE>\repo\* <WORKSPACE>\venv* D:\AI\tril-nexus-evaluation
Get-ChildItem <WORKSPACE>\repo -Recurse -File | Measure-Object -Property Length -Sum
```

---

**Status:** disk audit complete to the extent feasible on the thrashing disk; cleanup **proposed, not executed**; Task 3 artifacts **verified present**; language-model line **blocked** pending Request B. No upstream contact made.
