# Sanitization and provenance record — branch research/phase13-publication

This document records every transformation applied while preparing this
publication branch, with original (private) and published SHA-256 hashes, so
that historical provenance is preserved and verifiable. Nothing was quietly
altered: every changed file is listed here with both hashes.

## Identity audit

- Every commit on this branch was created with author AND committer
  `René <tire0011@gmx.net>` (per-command `-c user.name/-c user.email`
  overrides; no global or repo config was changed). The machine's global git
  identity is a corporate identity and was never used.
- No DCO `Signed-off-by` trailer was added anywhere (not authorized).
- Commit bodies were audited for paths/identity; all new blobs were scanned
  before commit for: absolute drive-letter paths (any backslash escaping
  level), the local user account ID, corporate employer names, user-profile
  directory names, local workspace path fragments, local virtual-environment
  names, and secret material (credentials, keys, tokens). All scans returned
  clean for every file introduced by this branch; the only matches anywhere
  in the tree are pre-existing content already public on `main` (see below).
  The literal sensitive strings are deliberately not enumerated here.
- The private Phase 12 preregistration freeze commit
  `0af739b77e8c84dd4027c433dcc53a4e03af95e7` is NOT reachable from this
  branch (it embedded absolute local machine paths in two harness scripts).
  It is referenced by hash only, as evidence. The published Phase 12 files
  are the redacted tip state of private branch `research/phase12-grounding-transfer`
  (tip `4ca202aa50ae1966069a4b5f90521568a6f79910`).

## Placeholder glossary

| Placeholder | Meaning |
|---|---|
| `<FORK_ROOT>` / `<FORK_CHECKOUT>` | local checkout of fork `tire0011/TRIL-Nexus`, branch `research/semantic-grounding`, base `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` |
| `<PHASE13B_REVIEW>` | the private Phase 13B review workspace (published content now at `phase13b/`) |
| `<PHASE13C_REVIEW>` | the private Phase 13C review workspace (published content now at `phase13c/`) |
| `<PYTHON_EXE>` | any Python 3.10+ interpreter (executed with Python 3.14.0) |

## Fork contribution (NEXUS-151B / NEXUS-151C) — prepared commits

Prepared on local branch `pub/151bc-publication` in a clean isolated clone at
base `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (verified equal to remote
`research/semantic-grounding` via `git ls-remote` before commit):

- `005651fcd8784bd8b7b17ad8ffd93b58e6b8b00a` — NEXUS-151B (5 new files)
- `d277b39105fbced3005b475e6f174f5e7de6f416` — NEXUS-151C (5 new files)

Byte-identical to the privately evaluated originals (frozen hashes):
`NEXUS-151B/semantic_certification151b.py`
`a488c20bd0530cdcdfc68ce43229bce42a42453e3c707e2edfa961533cf75b66`,
`NEXUS-151C/semantic_certification151c.py`
`e4d74ece5f1c204eb99d0fdeda20b9df9b288fe0b0143f291b9bffdfaf5d5f57`,
`NEXUS-151B/AGENTS.md`, `NEXUS-151B/IMPLEMENTATION_REPORT.md`.

Sanitized (absolute local machine paths generalized; owner-run commands made
repo-relative; evaluation references pointed at this repository):
`NEXUS-151B/README.md` (also gained the SPDX `AGPL-3.0-only` line for
consistency with 151C), `NEXUS-151B/run.py` (docstring usage line),
`NEXUS-151C/README.md`, `NEXUS-151C/AGENTS.md`,
`NEXUS-151C/IMPLEMENTATION_REPORT.md`, `NEXUS-151C/run.py` (docstring).
No source logic was changed; both core modules are byte-identical.

## Phase 12 snapshot

Files are the private tip state (`4ca202a…`), which already redacts absolute
paths via the `PHASE12_TRIL_SRC` environment variable (documented in-file).
Fixture and output content is byte-identical to the private tip. The freeze
commit `0af739b…` remains private local evidence (hash reference only).

## Phase 13B (`phase13b/`) — original → published SHA-256

Byte-identical (frozen hashes preserved):
- `fixtures/phase13f_fixtures.json` `6adc1c7fb16749b318673adfc879c35ea899e4b7ed9656f653690575dbad0c77`
- `harness/phase13f_harness.py` `06b86317da696afd5062b48c5d9353628efccf3cc1eb101459856b9bb8ab5c37`
- `output/run1/phase13f_evidence.jsonl` `1ec2ecc7f6aeac2d9ae58f452317b4b275df14f6afc964018aff96f4a937ffaf`
- `output/run2/phase13f_evidence.jsonl` `29e0ecc6131dd39bbb57512b6436041d832b566b3523b1d8355414c408c8f4d0`
- `LICENSE` `d04650c249858bdd639a9f0f90c671feae5b17464cab1a1149f1c26d873d123d`

Sanitized (path strings generalized only):
- `manifest/test_manifest.json` `d19f43068d1d697cc54c46793f541edc698978d32e64d1ee467e484a8be42c55` → `905044a4b6c4e7867ad23246ec8fc020710354ef5b6fba38423444c92ed05c51`
- `manifest/test_manifest_v2.json` `810cfc78c679bea44bba6f0684c3a7e541b5e9aaac47ef712dd77e46651df0e1` → `50028eca02cc715d0f2355a9c3daa8df61ce7a4df9a1ebc2c17a0b3ee723a270`
- `output/run1/phase13f_results.json` `ee7f2fac0c68dce5770acf5c81c0ef538405b93075420c57b807df76d561c15f` → `9e9a6821325ec98866d7ced3048049d055e3a93c432f10456f55c7f8e87f8097`
- `output/run2/phase13f_results.json` `f4e5b3c45a3735a1cd8eebe9ef8e5a296ae5b79286cce1c21d219c110c588a9d` → `65650cb3740c94131fe4c968736b4afe34d595adedf9a5b5049bee9982703806`
- `README.md` `a4eeb63dac5d56cad7f162c9806078cab15f7a984e501a2127288958229fd6af` → `dc881a913b9abf760f7e07319a328d0a3c2ebf4e0a16e7b2f0e81c707b712c5d`
- `PHASE13F-INDEPENDENT-FUNCTIONAL-REVIEW.md` `c829c7fe197e262fcf255407c8a049b8e4279430bfd172cba9a72386ef8948a1` → `124e4392984f527a4d3fb1b5bf4cc8bf90c210bdc97a61b19d9b3124bbc348e1`

Manifest history preserved: v1 (run1; fixtures `4a1dbb1d…`, harness
`97348890…`) and v2 (run2; fixtures `6adc1c7f…`, harness `06b86317…`) after
the pre-run2 harness content-check fix (run1 content check was vacuous at
budget 0). The v1 fixture/harness file contents were superseded in place
before run2 and are not retained; their SHA-256 values are preserved in
manifest v1 and the run1 evidence. Headline metrics are identical across
run1 and run2.

## Phase 13C (`phase13c/`) — original → published SHA-256

Byte-identical (frozen hashes preserved):
- `fixtures/phase13c_holdout_fixtures.json` `b3221dae1bdf2006ff1ea469d73d0dc2d4c9e514139632e9c722a8eb8d58062c`
- `output/run1/phase13c_evidence.jsonl` `59badf23475e8e07a9fd1c1458d60969ba45c66466d815a1ed34215f966fe723`
- `output/run2/phase13c_evidence.jsonl` `0365e12a41520eec611293af7b34d0999b0011d46190895584f7cc57a62579f7`
- `LICENSE` `a7ebd93941a3ede0271df63ef687848749673126eb0380c8884c1c04a83eec95`

Sanitized (path strings generalized only; all case content, expectations and
metrics untouched):
- `README.md` `a423bc34a0190c66a1392a95718d86e6a660e5962b41fb1233a9f73ff85faaa0` → `4ed7b09e1739206406f694e65428c20f128e6c7f8123445d36e4d5c4a8ed80a9`
- `PHASE13C-INDEPENDENT-FUNCTIONAL-REVIEW.md` `e81a7ccf8bdf29565912d8d20bd5a27929911d348c9412ce9f1993c24655ab99` → `b018006b6bd8906651fc6021a9ea094f2180e7228d013381024389bbbc98d3e6`
- `fixtures/phase13b_regression_adaptation.json` `09838d10cc1fcb0d6b05b76657e3e2b9376f8c3bff6910c8abe54a56051aca96` → `8aefca1d231767b60842c23022b7e3bff004e25ec10487b9a88f050d4412f15f` (only the `source_fixtures` provenance string changed)
- `harness/phase13c_harness.py` `d8ed2d25a0c69f827662a004ab40f975eb5c17e72ee83ebe3626b31c83e482b8` → `fe26e341c5c747a3d1dbd26498063477fb3fdd25798d8cc5df4c8d47803a0d52` (hardcoded absolute regression-fixtures default replaced by `PHASE13C_REGRESSION_FIXTURES` env var with repo-relative default `../phase13b/fixtures/phase13f_fixtures.json`; docstring generalized; syntax-checked)
- `manifest/phase13c_manifest.json` `aa2a4141ea22fee0424a3ef5de69602a1ab3fb81289eeb045d14bb05897aa46a` → `6ad5480ba173f1ab0f28e7687c768f61fb42ed1294761f7b19ffa046eaf9dd8b`
- `manifest/phase13c_manifest_v2.json` `6fc9e485de2048a74aed30afd467451c91097e977c784d4d30d7c01272190db1` → `46147b638146c8438a3c97f556de76deb637e0536dbbbc73dc3ff7f71100fca9`
- `manifest/phase13c_manifest_v3.json` `3512a4cd213560ed0b61b2c09adc1d9a2aa477ab48b2ab2c59491f8a7f6eb80e` → `eed0735935f42e3c55aa85491985ddf358b9f1c2fbba20d1284e4c2b40ad94ad`
  (manifest changes: the `external_inputs_read_only` key path generalized to `phase13b/fixtures/phase13f_fixtures.json`; all recorded hash VALUES unchanged)
- `output/run0-precorrection/phase13c_results.json` `8943b0f21a690cbef8ef96f20f8b41ed269fbb8d5f2802822e9c0978309080e7` → `752712ebeba5cbf513b7a17b96112e1c7eb9f0a5a3426cf6482ec259c19ed687`
- `output/run0-precorrection/phase13c_evidence.jsonl` `6d7d5a743ebc16dbd150ea1a84a03c67d6335083e953195c5e9f61cef1219478` → `fa264c26d9333d722022a8bc11e23ae59292bddac58e5b16fe82da4a5402daf6`
- `output/run1/phase13c_results.json` `f3042de38e16b403c1330ee418e3bfdc477a60b636d37e4521b7a40b39d59e8c` → `10cde3f911826761b0cb37ec754b5ae2fcd05e0bb9bed37d5cb1e8e857a022be`
- `output/run2/phase13c_results.json` `e0c2806ad84c59d387bcf597a71218fe1c3bcea2abb730446fbe73a8907344a0` → `888d4f5875b22a054c366d452b43f15a32d0467c26691e3ec4b608f5b90caf37`

## Reproduction notes (expected, documented hash implications)

- Reproducing Phase 13C with the published files against `manifest v3`:
  `holdout_hash_match` and `regression_fixtures_hash_match` are true
  (byte-identical fixtures); `adaptation_hash_match` is false by design
  (published adaptation differs from executed original `09838d10…` only in the
  `source_fixtures` provenance string). The published harness hash likewise
  differs from the v3-recorded `d8ed2d25…` only by the generalized
  `DEFAULT_REGRESSION` path. All 475 expectation checks are unaffected —
  they compare case behavior, not file hashes.
- Phase 13B reproduction uses `manifest/test_manifest_v2.json` (run2) or
  `test_manifest.json` (run1); fixtures and harness match their recorded
  hashes exactly.
- The published 13C README reproduction command uses manifest v3 (the formal
  runs' manifest); the original private README referenced v2 (written before
  v3 existed). This is a documented correction.
- All published JSON/JSONL files were re-validated as parseable after
  sanitization (197 records in `phase13c/`, 71 in `phase13b/`), and a
  residual scan for drive-letter paths, user IDs, corporate names and local
  workspace names returns clean.

## Pre-existing public issues (not introduced by this branch)

Already present on the public `main` (verified against `fffa189…` before this
branch was built) and left untouched (no overwriting of existing remote work):

- `PHASE7A-ARTIFACT-REQUIREMENTS.md` contains absolute local workspace paths
  (lines 20 and 82).
- `PHASE6-NATIVE-COGNITIVE-LEARNING.md`, `harness/consolidate_phase6.py`,
  `results/phase6-results.json` and `scripts/04-owner-run-commands.ps1`
  contain references to a local virtual-environment directory name
  (relative name, not an absolute path).

Flagging both here for the owner's awareness; remediation of already-public
content is outside this branch's scope.
