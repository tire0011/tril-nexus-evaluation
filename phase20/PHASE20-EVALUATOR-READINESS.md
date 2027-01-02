# Phase 20 — R2 evaluator readiness and curriculum test design (pre-approval; evaluator only)

Date: 2027-01-01 (UTC). Working directory verified: `<eval-workspace>` (case-insensitive
resolved Windows path; no other workspace entered). Continues Phase 18/19, not a new
architecture. Upstream checked at start: `NEXUS-170-DESIGN-B-R2` still at pinned
`9b74b619d528dd175b4a8c35fbeb61341778d650`; baseline `5334647c…` unchanged; **no upstream
advance**, so no new revision recorded and the Phase 19 pinned review stays reproducible.

## 1. Evidence recovery and verification (before extending)

- Phase 19 deliverables reconciled against machine-readable evidence: decision register
  `phase19/decision_table_r2.json` = **18 rows: 14 ACCEPT / 2 CLARIFY (row 4 tree-digest
  recipe, row 9 budget scope) / 0 blocking** (0 DEFER beyond already-deferred row 15);
  `phase19/evidence/eval-r2-conformance.txt` = **88 PASS / 0 FAIL of 88**. No unclassified
  rows found; no numbers invented.
- Worker result schema: the current worker/mailbox schema (schemaVersion 1; root keys
  `schemaVersion,status,summary,findings,verification,artifacts,decisionRequired,jobId`)
  requires `jobId` to be a **string** when present — the prior export's `type_error at
  jobId` is explained by a non-string value. A sanitized `results/worker-result.json` was
  written with `jobId` as string and validated locally by
  `tests/validate_worker_result.py` → **errors: NONE**. No worker source or config
  modified.
- Tier 3 Windows EOL vs git-blob identity kept separate (`evidence/tier3-blob-vs-worktree.json`):
  all **8 native .py git blobs match SOURCE_MANIFEST SHA-256**; the local working tree is
  CRLF-smudged (autocrlf artifact) so working-tree bytes differ — a local clone EOL
  artifact, not a content change; `summary.json` is an LFS pointer whose oid matches the
  manifest. No historical artifact rewritten. Fixture/version hashes captured in
  `MANIFEST.sha256`.
- Open clarifications (no unilateral freeze): row 4 — the documented tree-digest recipe plus
  8 further variants do **not** reproduce `r1r1_parent_package.tree_digest_sha256`
  `1daf5235…` (`evidence/treedigest-recipe-attempts.txt`; per-file hashes all verify);
  row 9 — budget scope tested as the contract's distinction (per-event/request default vs
  separately declared cumulative experiment config), no new schema field.

## 2. Extended independent evaluator (no native implementation)

Versioned evaluator-side candidate under `phase20/` reusing the Phase 18/19 subprocess
harness pattern, pinned R2 schemas/fixtures, `rfc8785 0.1.4` (established validator; strict
duplicate-key parser per V07) and `jsonschema` Draft 2020-12. The only "learner" is
`double/transport_double_r2.py`, a **NOT_NATIVE** test-only deterministic
transport/lifecycle double over a real subprocess — protocol mechanics only.

**Local result (`tests/run_all.py`, run twice, identical): 31 PASS / 0 FAIL / 5 NOT_RUN of 36,
0 not-applicable.** Suites:

- A (schema/canonical/legacy): A1 11 schema docs meta-valid; A2 pinned R2 fixtures as labeled
  (4+8); A3 9 valid payloads covering **all 8 ops incl. partial feedback** schema-valid;
  A4 8 negative mutants schema-rejected (gold field, requested_policy, wrong profile,
  missing event_id, raw+interpretation, observe annotation, evaluator_score,
  unsupported-as-accepted); A5 **immutable legacy** 63 R1R1 fixtures vs frozen R1R1 schemas
  (kept separate from migrations); A6 63 migrated counterparts vs R2 schemas; A7 V01–V12 via
  rfc8785 0.1.4; A8 request/event split digest stability.
- B (protocol, NOT_NATIVE): B01 reset+capability_declaration; B02 teach + item-level
  reconciliation; B03 observe with surface_text rejected unsupported (no faux success);
  B04 partial feedback; B05 structured query read-only; B06 raw-language query → honest
  unsupported; B07 inspect allowlisting; B08 save manifest; B09 simulated cold reload;
  B10 retry same event/new request → replayed, no double-count; B11 conflicting duplicate
  fail-closed; B12 retry across simulated reload via durable ledger, no double-count;
  B13a/b cross-learner/cross-arm replay rejected; B14 corrupted snapshot fail-closed;
  B15 schema-valid **wrong** state hash rejected (L06); B16 L08 exam mutation detected;
  B17 multi-op evidence reconciliation; B18 budget exhaustion → resource_exhausted with partial
  accounting.
- C (negative mutants, evaluator must reject): C1 wrong-echo, C2 repeated consumption,
  C3 gold/scoring leak, C4 unsupported-as-accepted — all detected.
- D (declared NOT_RUN): Tier 4 native integration; Tier 5 cognitive evaluation; M1 adapter
  (NOT_STARTED); real cold-process persistence; HRL trace attribution.

Budgets reconciled by units and declared scope (per-event default; cumulative only via
declared experiment config); offered/processed/consumed/rejected/repeats/context tracked
separately; equal offered exposure is never equated with consumed evidence; startup vs
steady-state separation is part of the exam plan, not charged here. Schema-valid is never
claimed to mean actual lifecycle or cognitive behavior.

## 3. Independent educational examination protocol (public DEVELOPMENT fixtures only)

`exam-protocol/` contains the design doc, machine-readable `protocol-plan.json`,
`acceptance-matrix.json`, and fresh public dev examples (`dev-examples/`, 12 items across
H1–H6; learner-visible file tripwire-scanned, gold only in `gold-evaluator-only.json`).
NEXUS-169A's documented H1–H6 families and the native structured R12R1 input mapping are
reused; **no sealed exam files, keys, or upstream exam items were read or used**, and no
final sealed items/keys were created. Pre-registered: cold/no-education vs staged vs
shuffled arms with matched evidence multiset and budgets, isolated resets, no cross-arm
state reuse, ≥5 preselected seeds, multiple permutations, item-level pairing, per-seed
outcomes/coverage/false-accept/abstention, paired bootstrap or exact paired analysis,
separate retention/composition/transfer/efficiency metrics, fixed resource ceilings,
separate reporting of unsupported/exhausted/execution-failure/protocol-violation.
Prior pilot (evidence-only): 22 observations, 32 queries, 0/32 cold, 32/32 staged, 24/32
shuffled, 32/32 after reload, single seed/order confound — **no general curriculum effect
claimed**. Persistence only after a real cold process once Tier 4 is authorized; HRL
trace only when actual native calls are observable.

## 4. Status, limitations, next gate

- Tier 4 native integration **NOT_RUN**; Tier 5 native cognitive evaluation **NOT_RUN**;
  M1 implementation **NOT_STARTED**; joint approval **PENDING** (René); training/inference 0;
  promotion **NONE**. Double results are protocol mechanics, never cognitive findings.
- Reproduce: `powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase20\Run-Phase20.ps1`
  (reruns tests, validates worker-result, rewrites `MANIFEST.sha256`).
- Artifacts: `results/phase20-results.json`, `results/phase20-evidence.jsonl`,
  `results/worker-result.json`, `evidence/`, `exam-protocol/`, `MANIFEST.sha256`,
  `PROVENANCE.json`.
- Untouched: upstream sources/checkpoints/journals, sealed exams/keys, worker source/config,
  all prior phase artifacts. Nothing pushed/committed upstream; no discussion posts; no user
  data deleted.
- **Recommended next gate:** joint reply settling register rows 1,3,4,5,6,7,13,18 with the two
  clarifications answered (tree-digest recipe publication; cumulative-budget declaration
  mechanism), then — and only then — joint M1 native-adapter authorization. Phase 20
  evaluator side is ready for that adapter's protocol tests.
