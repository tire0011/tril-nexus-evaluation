# Third-party notices

This repository contains the evaluator's **original** work only. It does **not**
redistribute third-party source code, model checkpoints, or data artifacts.

## Upstream project (not redistributed)

- **TRIL-Nexus** — https://github.com/DragOOneD01/TRIL-Nexus
- Commit evaluated: `91e14de5a00123b599ab3a6c4228b9351dd6d887`
- License: **GNU Affero General Public License v3.0 (AGPL-3.0-only)**.
- The upstream source code, model checkpoints (`.pt`), and Git-LFS artifacts are
  **not included** in this repository. They are obtained separately by cloning the
  upstream repository into `repo/tril-nexus/` (see `README.md`) and fetching artifacts
  via Git LFS. Use of the upstream project is subject to its own AGPL-3.0-only license.

## Runtime dependencies (not redistributed; installed via package manager)

Installed into an isolated virtual environment by `scripts/01-setup-environment.ps1`:

| Package | Version used | License |
|---|---|---|
| PyTorch (`torch`) | 2.7.1+cpu | BSD-3-Clause |
| NumPy (`numpy`) | 2.2.6 | BSD-3-Clause |
| psutil | 7.2.2 | BSD-3-Clause |
| cvc5 (`cvc5` Python API) | 1.5.0 | BSD-3-Clause |
| Stitch (`stitch-core`) | 0.1.25 | MIT |
| MiniGrid (`minigrid`) | smoke-test only (Phase 7B) | Apache-2.0 |
| AALpy (`aalpy`) | 2.1.0 (Phase 10 active automata learning) | MIT |
| pydot (AALpy dep) | 4.0.1 | MIT |
| pyparsing (AALpy dep) | 3.3.4 | MIT |

Tools: `git`, `git-lfs` (3.8.1) — used to fetch and verify upstream artifacts.

## Benchmarks referenced (not redistributed)

- **SyGuS-Org/benchmarks** (https://github.com/SyGuS-Org/benchmarks) — referenced for task
  definitions in Phase 7B; **no LICENSE file is present in that repository**, so redistribution
  rights are unclear. No benchmark files are redistributed here (obtained separately); this is
  flagged as a licensing limitation in `PHASE7B-ESTABLISHED-BENCHMARKS.md`.

## Runtime relationship to upstream (for reviewer awareness)

The evaluation harness imports and calls upstream TRIL-Nexus modules **at runtime** on the
user's own machine (via `sys.path` into the separately-cloned upstream tree). No upstream code
is copied into this repository. Reviewers should confirm that this arm's-length, run-time-only
relationship is compatible with the intended distribution and with the upstream AGPL-3.0-only
license before publishing.

## Methods referenced (no code copied)

The Phase 3 design cites established, published methods — Pointer Networks (arXiv:1506.03134),
ByT5 (arXiv:2105.13626), PICARD (arXiv:2109.05093), and COGS (arXiv:2010.05465) — for
architectural principles only. No third-party implementation code is included.
