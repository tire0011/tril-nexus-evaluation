# Phase 15/16 publication notes — research/phase15-16-contract-integration-review

Date: 2026-12-31 (UTC). Branch base: `research/phase14-contract-review` @
`0c8636b0fd1715235963206beb5262ac98781ff6` (verified against `git ls-remote origin`;
`main` and `research/phase13-publication` untouched). Author/committer for the new
commit(s): repo-local identity `René <tire0011@gmx.net>` only; no global git config
changed.

## Scope of this bundle

Evaluator-original Phase 15/16 review artifacts only:

- `phase15/` — joint contract reconciliation report, discussion draft (NOT posted),
  schema-decision proposals, cross-validation script and evidence (incl. the Phase 14C
  re-run bundle with public synthetic fixtures, evaluator-owned schemas, mock transport
  and repro script).
- `phase16/` — evaluator protocol infrastructure R1 (code, public synthetic fixtures,
  tests, profiles, results/evidence with SHA-256 manifest) and the maintainer review
  draft (NOT posted).

Explicitly excluded: upstream TRIL-Nexus source, checkpoints, LFS objects, copyright
artifacts of third parties, private paths/user/company metadata, secrets, sealed or
grader-only data/answers, raw logs, `__pycache__`, and any unrelated files. Existing
licenses and `THIRD-PARTY-NOTICES.md` are unchanged.

## Independent verification performed for this publication (2026-12-31)

- Remote ref check: `git ls-remote origin` shows
  `refs/heads/research/phase14-contract-review = 0c8636b0…` (base used here).
- Phase16 result hashes: `results/SHA256SUMS.txt` digests match `evidence.jsonl`,
  `last_run_console.txt`, `results.json` exactly.
- Phase16 independent re-run in a scratch copy (`python tests/run_all.py`,
  jsonschema 4.26.0 / Python 3.14): exit 0, **35 PASS / 0 FAIL / 1 NOT_RUN of 36**,
  identical to published counts. The single NOT_RUN is
  `native.learner_integration_tests` — requires the owner's native staged learner
  adapter and joint contract agreement; not run, by design.
- Phase15 independent re-run in a scratch copy (`scripts/phase15_cross_validate.py`,
  jsonschema 4.26.0, Draft 2020-12): **44 PASS / 17 FAIL-AS-EXPECTED / 1 DONE**,
  identical to published evidence. The 17 FAIL-AS-EXPECTED are the cross-profile
  wire-level mismatches between the evaluator `0.1-draft` and upstream `0.2-proposed`
  envelopes — expected version/profile mismatch, not a bug.

## Limits (unchanged, restated)

- Semantic free-text leakage cannot be ruled out by structural checks.
- Symlink handling untested on Windows.
- The fixture learner is a real subprocess but the process boundary is not a sandbox;
  internal native state is not observable from the evaluator side.
- All Phase15/16 results are protocol/schema-level only. No native implementation,
  invocation, inference, or training was performed or is claimed.
