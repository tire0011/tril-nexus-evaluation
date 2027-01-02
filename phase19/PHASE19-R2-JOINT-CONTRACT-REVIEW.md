# Phase 19 — Independent joint-contract R2 review (evaluator-only)

Date: 2027-01-01 (UTC). Reviewer: evaluator side (René / tire0011) local review.
Scope: read-only review of upstream `NEXUS-170-DESIGN-B-R2` at pinned commit
`9b74b619d528dd175b4a8c35fbeb61341778d650` (published 2027-01-01). No native
inference/training/adapter, no sealed exams, no native modifications, no
commit/push. All work under `phase19/`; prior phases untouched.

**Bottom line: ACCEPT R2 as the joint M1 candidate.** No blocking fix found.
Two minor clarifications (row 4 tree-digest recipe, row 9 cumulative-budget
declaration). Tier 4/5 remain `NOT_RUN`; `joint_approval` stays `PENDING` until
the joint reply is agreed. Goal met: the remaining decisions can be settled in
one joint pass, enabling a minimal M1 adapter next.

## 1. Retrieval and provenance verification

- Fetched only the pinned commit (depth-1) plus baseline `5334647c…` into a
  new isolated clone `phase19/upstream-r2/`; sparse checkout of
  `NEXUS-170-DESIGN-B-R2` (189 files), `NEXUS-170-DESIGN-B-R1R1`,
  `NEXUS-168-AUDIT`, `NEXUS-169-AUDIT`, `NEXUS-169A/B` and the manifest-listed
  native source files. No pinned prior clone mutated; no bulk LFS pull.
- `git diff --name-only 5334647..9b74b619` touches **only**
  `NEXUS-170-DESIGN-B-R2/` and `NEXUS-171-AUDIT*` — the newer commit is
  design-only relative to the native baseline; intended `5334647` baseline
  confirmed.
- `SOURCE_MANIFEST.json` verified at git-object level
  (`phase19/verify_manifest.py`, `verify_manifest_blobs.py`): all 9 native
  source SHA-256 match; the 2 LFS-pointer entries match their recorded LFS
  oids; all 75 legacy R1R1 schema/fixture copies are byte-identical to the
  R1R1 parent package. Authored `NOT_RUN` status fields are clearly separated
  from owner-run validation claims (`DESIGN_VALIDATION_COMPLETE` recorded in
  manifest vs `VALIDATION_PENDING` as authored in the spec) — no owner approval
  inferred.
- `NEXUS-169A/169B` are public synthetic-arm exam designs over the frozen
  R12R1 runtime (`IMPLEMENTED_NOT_RUN`, sealed gold, no raw third-party
  text); public mapping in `NATIVE_OPERATION_MAPPING.json` points only at
  hash-verified public callables. No hidden/grader-only data read.

## 2. Decision register review

Machine-readable table: `phase19/decision_table_r2.json`. Summary:
14 ACCEPT (incl. gating row 13 adapter scope), 2 CLARIFY (row 4 tree-digest
recipe; row 9 cumulative-vs-per-event budget declaration), 0 BLOCKING FIX,
0 DEFER beyond the already-deferred row 15 (raw-language front-end, separate
future task). Key technical points:

- **Preimage fields:** `tril-event-v1` excludes `request_id`/`retry_of_request_id`,
  so a transport retry with a new `request_id` maps to the same event digest
  (verified on `request_teach_m1_retry.json`); `request_content_sha256` uses
  `tril-request-v1` and is correlation-only; conflicting duplicate `event_id`
  with a different digest fails closed. No exactly-once claim — honest.
- **Session/identity tuple:** full six-field tuple at envelope and manifest;
  schema-valid other-learner identity is explicitly a lifecycle rejection (L05),
  matching our Phase17 finding. Event ledger is durable mutable state and
  survives save/cold reload; exam queries are read-only on persistent state
  with transient cognition allowed (L08/L09).
- **Windows/path and bytes:** manifest paths are normalized relative POSIX with
  traversal/drive/backslash rejection (V11/V12); raw artifact bytes are hashed
  as exact bytes, separate from canonical digests; no cryptographic
  authenticity is claimed — schema never proves authenticity, lifecycle does.
- **TRIL-CJ-1 vs rfc8785:** independently reproduced with Trail of Bits
  `rfc8785` v0.1.4 (not the upstream serializer): V01–V06 canonical bytes, raw
  SHA-256 and domain digests all match; V08/V09/V10 rejections confirmed
  (non-finite, unsafe integer > 2^53−1, lone surrogate); UTF-16 code-unit key
  ordering for astral keys and ECMAScript shortest round-trip numbers confirmed
  on adversarial extras. V07 duplicate-key rejection is a documented
  restriction beyond base JCS (Python's parser is last-wins) — evaluator must
  use a strict parser. Profile is consistent.

## 3. Executable checks (public, non-cognitive only)

- Upstream test-only runner `tests/run_schema_conformance.py`: Tier 1 PASS,
  Tier 2 PASS (R2 4 valid / 8 negative; legacy 26+37; migrated 26+37; L01–L11;
  V01–V12), Tier 4/5 NOT_RUN. Tier 3 reports hash mismatches **only** because a
  default Windows clone smudges LF→CRLF (`core.autocrlf=true`); at git-object
  level every manifest hash matches (see §1). Output:
  `upstream-r2/NEXUS-170-DESIGN-B-R2/runs/schema-conformance-eval19b/`.
- Evaluator-side candidate migration (copy of the Phase18 non-cognitive
  profile, minimal changes: R2 schemas, version/profile/algorithm constants,
  tril-event-v1 digest): `phase19/tests/run_r2_conformance.py` →
  **88 PASS / 0 FAIL** — R2 fixtures as labeled, 63 migrated counterparts vs R2
  schemas, legacy 63 vs frozen R1R1 schemas, retry digest stability,
  `profile_not_supported` status separation, reset capability declaration,
  legacy hash-algorithm rejection, raw-query supplied-interpretation rejection,
  feedback `requested_policy` rejection, unsupported ≠ protocol error.
  Code: `phase19/evalproto_r2/`; byte-exact pinned schemas/fixtures:
  `phase19/schemas-r2/`, `phase19/fixtures-r2/` (extracted via `git archive`).
- Unexpected cases (all minor clarifications, none an acceptance blocker):
  autocrlf smudge vs blob hashes; non-reproducible R1R1 tree-digest recipe;
  strict duplicate-key parser requirement; UTF-8 decoding of vector files on
  Windows. Details in the decision table.

## 4. INDEPENDENT-NATIVE-SYSTEM-LEARNING-R1 evidence verification (evidence-only, no rerun)

- `results/results.json` + `evidence/evidence.jsonl` (343 rows) confirm the
  reported table: arm A cold 0/32 (all abstain); arm B staged final 32/32
  (H1 12/12, H2 12/12, H3 8/8); arm C matched-exposure 24/32 with H3 0/8
  (sequence/prerequisite confound: `observe_acquire` before any length-5 schema
  → `observation_incompatible_with_discovered_roles`); fresh-subprocess reload
  32/32 with `match_inprocess: true`.
- 22 teaching items, 32 holdouts (12+12+8), seed 20261231 (single-seed caveat
  stands); matched call budgets A/B/C (3 discover + 3 observe_acquire each
  for B/C); all five `results/SHA256SUMS.txt` entries verify, including
  `fixtures.json` (`fcf8032a…`) and `armB_journal.json` (`d27d3978…`, 7167 B).
- Upstream runtime hash `39ea0d14…` unchanged before/after. Classification
  "BOUNDED CONNECTED NATIVE SUBSYSTEM; full-system learning NOT_RUN" is
  consistent with the evidence; **no claim of full system learning is made**.
- Mailbox export fixed: validated `results/mailbox-result.json` (worker
  schemaVersion 1, `harness/validate_mailbox.py` → errors: NONE) and wrote it
  byte-identically (sha256 `f4969a21…`) to the process-provided
  `MAILBOX_JOB_RESULT_PATH`. No other jobs, secrets or runtime config
  inspected.

## 5. Recommendation and remaining acceptance criteria

**Accept R2 as-is** (the two clarifications can be answered in the joint reply,
they do not block). Decisive remaining criteria before any M1 adapter work:
joint approval of register rows 1, 3, 4, 5, 6, 7, 13, 18 (all currently
`REQUIRES_JOINT_APPROVAL`), with rows 4/9 clarifications answered. Tier 4
(native integration) and Tier 5 (independent cognitive evaluation) remain
`NOT_RUN` and must stay so until a separately approved experiment.

Proposed joint reply (not sent): `phase19/PHASE19-JOINT-REPLY-DRAFT.md`.
