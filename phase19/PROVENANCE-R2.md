# Phase 19 evaluator-side pinned copies — provenance

- Source: DragOOneD01/TRIL-Nexus `main` @ `9b74b619d528dd175b4a8c35fbeb61341778d650`
  (NEXUS-170-DESIGN-B-R2, published 2027-01-01), fetched depth-1 into
  `phase19/upstream-r2/` (isolated; no prior pinned clone mutated).
- `schemas-r2/` (11 JSON docs) and `fixtures-r2/` (13 JSON files) extracted
  **byte-exact** via `git archive <sha> NEXUS-170-DESIGN-B-R2/{schemas,fixtures}`.
  SHA-256 manifests: `evidence/SHA256SUMS-schemas-r2.txt`,
  `evidence/SHA256SUMS-fixtures-r2.txt`.
- `evalproto_r2/` is a minimal evaluator-side copy of the Phase18 non-cognitive
  profile adapted to the R2 candidate (version `0.4-proposed-joint-m1`,
  schema `tril-educational-interface/0.4-proposed-joint-m1`,
  `m1_profile=m1-candidate-r2`, `tril-cj1-sha256-v1`). Phase18 files untouched.
  Candidate remains PENDING JOINT APPROVAL; no native learner/adapter executed.
- Upstream runner output captured read-only under
  `upstream-r2/NEXUS-170-DESIGN-B-R2/runs/schema-conformance-eval19b/`; copies in
  `evidence/`. Tier 3 "FAIL" there is a local autocrlf smudge artifact; all manifest
  hashes verified at git-object level (see `verify_manifest_blobs.py`).
