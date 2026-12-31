# Licensing / provenance notice — phase18

- `phase18/schemas-r1r1/` and `phase18/fixtures-r1r1/` are **NOT vendored in
  this repository**. They are public JSON design artifacts (JSON Schema
  documents and synthetic fixtures) from the upstream project **TRIL-Nexus**
  (https://github.com/DragOOneD01/TRIL-Nexus), commit
  `5334647cba1ce42146328754347ecf628b49901b`, path `NEXUS-170-DESIGN-B-R1R1/`,
  which is licensed **GNU Affero General Public License v3.0-only
  (AGPL-3.0-only)** (see upstream `LICENSE` and `THIRD-PARTY-NOTICES.md` in
  this repository). Because this evaluator repository is MIT-licensed, the
  upstream AGPL-3.0-only files are deliberately **not committed here**; a
  NOTICE alone is not a substitute for the upstream license and would not make
  AGPL-3.0-only content redistributable under MIT.
- Instead, `phase18/fetch_upstream_r1r1.py` fetches the 75 pinned files
  read-only from the public upstream commit into the ignored, isolated cache
  `phase18/.upstream-cache/` (see `.gitignore`) and verifies every file
  byte-for-byte against the SHA-256 pin manifest (`PROVENANCE.json`,
  `SHA256SUMS.txt`) before writing a `.verified-sha256` marker. Upstream stores
  most of these JSON files as Git LFS objects; the fetcher resolves LFS
  pointers via the public LFS batch API (or `--offline-clone` for a local
  clone). Tests and the schema loader resolve paths via
  `phase18/upstream_cache.py` and fail closed if the verified cache is absent.
  The copies are used read-only for evaluator-side conformance testing and are
  never modified.
- All other files under `phase18/` are the evaluator's original work
  (repo license applies, see `../LICENSE`).
- No upstream source code, model checkpoints, LFS binaries, sealed exams, or
  hidden tests are included. Runtime dependencies: none beyond the
  already-used installed `jsonschema`/`referencing` and the Python standard
  library.
