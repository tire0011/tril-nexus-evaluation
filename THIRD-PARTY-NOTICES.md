# Third-party notices

This repository contains the evaluator's **original** work only. It does **not**
redistribute third-party source code, model checkpoints, or data artifacts.

## Upstream project (not redistributed)

- **TRIL-Nexus** — https://github.com/DragOOneD01/TRIL-Nexus
- Commits evaluated: `91e14de5a00123b599ab3a6c4228b9351dd6d887` (Phases 1–5);
  `9f7b6c44…` (Task 2/3 and Phase 7A); `06fea2940a991c0231ee3426b346e583097cd8bc`
  (Phases 6–10); `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (Phase 11 current-source audit)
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
| Soar (`soar-sml`) | 9.6.5 (Phase 11) | BSD-2-Clause |
| OpenNARS for Applications | `dc4efd0abd520cdb79bf53bfa3c285ebb24f2e8a` (Phase 11 build only) | MIT |
| XLand-MiniGrid (`xminigrid`) | 0.9.3 (Phase 11) | Apache-2.0 |
| JAX / JAXLib | 0.10.2 (Phase 11 XLand dependency) | Apache-2.0 |
| Hyperon (`hyperon`) | 0.2.10 (Phase 11; pre-alpha) | MIT |
| Symbolic Alchemy (`dm-alchemy`) | 1.0.0 (Phase 11 source build) | Apache-2.0 |
| Zig (`ziglang`) | 0.17.1 (OpenNARS build tool; not redistributed) | Python wrapper: MIT; bundled toolchain/components: separate licenses/notices |
| NumPy / SciPy (Alchemy historical targets) | 1.23.5 / 1.10.1 | BSD-3-Clause |

The complete tested Phase 11 package lists are recorded in
`experiment/PHASE11-COGNITIVE-ARCH-R1/venv-phase11-freeze.txt`, `venv-alchemy-freeze.txt`, and
`venv-engine-freeze.txt`. No virtual environment, official source tree, binary, benchmark data,
or model checkpoint is redistributed here.

Tools: `git`, `git-lfs` (3.8.1) — used to fetch and verify upstream artifacts; WSL2 — used only for
the separate OpenNARS Linux binary run.

## Benchmarks referenced (not redistributed)

- **SyGuS-Org/benchmarks** (https://github.com/SyGuS-Org/benchmarks) — referenced for task
  definitions in Phase 7B; **no LICENSE file is present in that repository**, so redistribution
  rights are unclear. No benchmark files are redistributed here (obtained separately); this is
  flagged as a licensing limitation in `PHASE7B-ESTABLISHED-BENCHMARKS.md`.

## Official reference architectures and environments (not redistributed)

- **Soar** — https://github.com/SoarGroup/Soar — BSD-2-Clause; official example executed locally.
  The upstream license also references included software with separate notices; no Soar source or
  binary is redistributed here, and those notices must be reviewed before any redistribution.
- **OpenNARS for Applications** — https://github.com/opennars/OpenNARS-for-Applications — MIT;
  separate build copy and binary used under WSL2; official clone unchanged.
- **OpenCog Hyperon** — https://github.com/trueagi-io/hyperon-experimental — MIT; pre-alpha;
  official scripts/tests executed locally.
- **Symbolic Alchemy** — https://github.com/google-deepmind/dm_alchemy — Apache-2.0; symbolic
  Python environment and official tests executed from separate build/install copies.
- **XLand-MiniGrid** — https://github.com/dunnolab/xland-minigrid — Apache-2.0; official `xminigrid`
  package smoke-tested on CPU; benchmark data obtained separately and not redistributed. The pinned
  `trivial_21k` dataset receipt records SHA-256 `36b11a3aaec1d00d768283644d978a93897d3bf93f15415dcfa1b1c083878086` and Apache-2.0 license metadata from the official Hugging Face README/API (`xland_dataset_provenance.json`).
- **ICARUS** — official manual http://www.isle.org/~langley/papers/manual.pdf referenced for
  author-described mechanisms only. No official implementation was obtained, so implementation
  licensing and behavior remain **UNKNOWN**. The manual itself is not redistributed here.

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

## Phase 12 additions

Phase 12 introduced **no new third-party dependencies**: all experiment code uses the Python
standard library only and reuses, read-only, the previously documented local evaluation
environments (Python 3.11.9) and the pinned upstream source clone (AGPL-3.0-only, runtime
import only, nothing copied). The Phase 12 fixtures are **original, independently constructed**
bounded fixtures (not derived from GSM8K, nlsynth151, or any upstream curriculum) and are
released under this repository's own license. The arm-(d) evidence rules are original
evaluator-side code, explicitly labeled an external classical reference.
