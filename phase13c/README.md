# Phase 13C — Independent functional review of NEXUS-151C (eval workspace)

> Publication note (added 2026-12-31): published under `phase13c/` on branch
> `research/phase13-publication` of `tire0011/tril-nexus-evaluation`. Absolute
> local machine paths are generalized in this copy; the holdout fixtures are
> byte-identical to the executed originals (SHA-256 in `manifest/`), while the
> harness, regression adaptation, manifests and output JSONs differ from the
> executed originals only in generalized path strings — original-to-published
> hash mapping in `../SANITIZATION-AND-PROVENANCE.md`.

MIT-licensed original evaluation material only. The evaluated AGPL-3.0-only
code (NEXUS-151C, NEXUS-151B, NEXUS-151, NEXUS-149BR1) is imported in place,
read-only, from a checkout of fork `tire0011/TRIL-Nexus` branch
`research/semantic-grounding` at `d4a53b14…` (local workspace path generalized);
no AGPL code is copied into this directory.

## Contents

- `harness/phase13c_harness.py` — evaluator (worker subprocess per case,
  60 s hard timeout, bytecode writes disabled, fork never written)
- `fixtures/phase13c_holdout_fixtures.json` — 41 fresh holdout cases,
  authored and frozen BEFORE any NEXUS-151C code existed
- `fixtures/phase13b_regression_adaptation.json` — adapted expectations for
  the 33 Phase 13B regression cases (published at
  `phase13b/fixtures/phase13f_fixtures.json` in this repository; originally
  read in place from the private Phase 13B review workspace, read-only)
- `manifest/phase13c_manifest.json` (v1) and `phase13c_manifest_v2.json` —
  frozen pre-execution SHA-256 manifests (v2 documents one pre-run
  correction of an evaluator arithmetic error in H17, made before any
  candidate evaluation)
- `output/run1`, `output/run2` — results + evidence JSONL per run
- `PHASE13C-INDEPENDENT-FUNCTIONAL-REVIEW.md` — report

## One-line reproduction (PowerShell)

```powershell
Set-Location phase13c; $env:PYTHONDONTWRITEBYTECODE="1"; $env:PHASE13C_FORK_ROOT="<FORK_CHECKOUT>"; & python -B harness\phase13c_harness.py --manifest manifest\phase13c_manifest_v3.json --out output\run1
```

Run from the evaluation repository root. `<FORK_CHECKOUT>` is a local checkout
of fork `tire0011/TRIL-Nexus` branch `research/semantic-grounding` at
`d4a53b14…` containing the published `NEXUS-151B/` and `NEXUS-151C/` files.
The regression fixtures default to `../phase13b/fixtures/phase13f_fixtures.json`
(override with `$env:PHASE13C_REGRESSION_FIXTURES`).

Requirements: Python 3.10+ standard library only (verified with
Python 3.14.0). No installs, no network, CPU only.
Run twice (e.g. `--out output\run1` and `--out output\run2`) to confirm
deterministic reproduction.
