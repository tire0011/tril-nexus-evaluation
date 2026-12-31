# Phase 13B — Independent functional review of the NEXUS-151B contribution candidate

> Publication note (added 2026-12-31): published on branch
> `research/phase13-publication` of `tire0011/tril-nexus-evaluation` under
> `phase13b/`. Absolute local machine paths in this document are generalized
> (marked where changed); fixtures, harness and evidence files are
> byte-identical to the executed originals (SHA-256 in `manifest/`).
> See `../SANITIZATION-AND-PROVENANCE.md` for the full hash mapping.

**Status:** EXECUTED locally (see `output/`). Local only, not pushed.
**Date:** 2026-12-30
**Evaluator:** independent Phase 13B functional review (this repository)
**Evaluated candidate:** `NEXUS-151B` in fork `tire0011/TRIL-Nexus`
(branch `research/semantic-grounding`, base `d4a53b14714d93a7deb8ae14088c5ec6c57d5215`, HEAD verified equal to base; local workspace path redacted for publication)
**License separation:** this MIT evaluation repo contains only original
evaluation material. The AGPL-3.0-only candidate and parent sources are
imported in place, read-only, from the fork workspace; no AGPL code is copied
here.

## What this is

A genuinely independent functional test harness for the NEXUS-151B candidate
(`semantic_certification151b.py`): fresh fixtures authored by the evaluator
with ground truth independent of the candidate, executed against the ACTUAL
candidate functions and ACTUAL parent structural functions
(`quantities151`, `slot_runtime151`, `math_runtime149b`) imported in place.
No mocks for headline results. Contract-schema probes are labeled
`schema_only` (interface tests with synthetic claims, not native evidence).

## What this is NOT

- Not the owner-run `NEXUS-151B/run.py` (that path remains NOT_RUN; its
  advertised virtual environment does not exist in the workspace).
- Not the upstream official tests, sealed exams, training, grader or scoring
  paths (all NOT_RUN, not accessed).
- Not a promotion decision. NEXUS-151B is a historical baseline diagnostic,
  not the latest TRIL architecture.
- Not a claim of integrated native competency retention (neural checkpoint
  LFS-blocked; HRL/Frontier not in the evaluated call path).

## Layout

| Path | Role |
|------|------|
| `fixtures/phase13f_fixtures.json` | Fresh independently-authored cases + ground truth (frozen by SHA256 before execution) |
| `harness/phase13f_harness.py` | Evaluator: per-case worker subprocesses, hard timeout, metrics, evidence |
| `manifest/test_manifest.json` | Frozen SHA256 manifest (created before execution) |
| `output/phase13f_results.json` | Full results + metrics + provenance |
| `output/phase13f_evidence.jsonl` | One evidence record per case execution |
| `PHASE13F-INDEPENDENT-FUNCTIONAL-REVIEW.md` | Findings report |

## Reproduce (one line, PowerShell)

```powershell
Set-Location phase13b; $env:PYTHONDONTWRITEBYTECODE="1"; $env:PHASE13F_FORK_ROOT="<FORK_CHECKOUT>"; & python -B harness\phase13f_harness.py --fixtures fixtures\phase13f_fixtures.json --manifest manifest\test_manifest.json --out output
```

Run from the evaluation repository root. `<FORK_CHECKOUT>` is a local checkout
of fork `tire0011/TRIL-Nexus` branch `research/semantic-grounding` at
`d4a53b14…` containing the published `NEXUS-151B/` files.

Environment: any Python 3.10+ interpreter (verified with Python 3.14.0,
stdlib only, no
dependencies, no installs, CPU only). Bytecode writes disabled (`-B`,
`PYTHONDONTWRITEBYTECODE=1`, `sys.dont_write_bytecode`) so the fork workspace
receives no `__pycache__` writes. Each case runs in a worker subprocess with
a 60 s hard timeout.

## Independence statement

All fixture questions, candidate sets, covered structures, claim sets and
ground-truth answers were authored fresh for this evaluation from the
evaluator's own arithmetic, without reading Phase 12's 44 fixtures, the
candidate's expectations, or any sealed/upstream material. Ground truth is
never visible to the evaluated code. The `expect` fields are the evaluator's
predictions of actual behavior (reproducibility oracles); divergence between
`expect` and `ground_truth` is itself reported as a finding.
