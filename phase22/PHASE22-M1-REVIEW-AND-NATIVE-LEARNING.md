# Phase 22 — independent M1 review + real functional native education experiments

Date: 2027-01-02 (UTC). cwd verified: `<eval-workspace>`. Continues Phase 21;
all Phase 20/21 reports, sources, checkouts, checkpoints, evidence and commits
preserved untouched (prior Phase-21 result files backed up to
`phase22/phase21-prior-artifacts/` before the independent re-run).

Authorization: maintainer discussion permalink
`https://github.com/DragOOneD01/TRIL-Nexus/discussions/6#discussioncomment-20992427`.
Contract pinned `8b16ca157218c6e1a5d3c593f5cf97f295e971a1`
(NEXUS-170-DESIGN-B-R2R2-R1); frozen native base
`5334647cba1ce42146328754347ecf628b49901b`. No public push, no upstream
issue/comment/PR, no external learner LLM, no training or weight changes, no sealed
exam/answer files read. Local work only; no new commit was needed (Phase 22 adds no
adapter code — see §7).

## 1. Workspace verification (independently re-checked)

- Clone `phase21/upstream-r2r2r1`, branch `feature/m1-native-educational-adapter`,
  HEAD = `35df5e8ab0ec80e53499e4a99c648ff8e41ba86e`, working tree clean.
- `git diff 8b16ca1..35df5e8a` = exactly 4 added files, all under `NEXUS-172-M1-R1/`
  (m1_adapter.py, m1_runtime.py, m1_wire.py, README.md); zero other changes.
- `git diff 5334647..8b16ca1` = 1012 paths, all pure additions (`A`) under
  `NEXUS-170*`/`NEXUS-171*`; frozen native sources unchanged.
- Frozen HRL checkpoints at `phase21/hrl-checkpoints/` re-hashed independently:
  core `191335831268…`, head `58257403a8ff…`, controller `2f11d212e863…`,
  verifier `5fb9087d1ac9…` — all match `PROVENANCE.json`.
- Local AGENTS.md in the clone read; its constraints (no external LLM, no mocks as
  PASS, fail-closed integrity, versioning immutability) were honored.

## 2. Independent re-run of Phase 21 (treating its claims as unverified)

- `tests/verify_freeze_compat.py` re-run: exit 0, **13 pass / 0 fail / 1 unavailable**
  (the UNAVAILABLE is the historical R1R1 tree-digest reproduction — 76/96 blobs
  absent from the blob-filtered clone; missing evidence, not a mismatch).
- `tests/run_tier4.py` re-run: exit 0, **18 pass / 0 fail / 2 not_run** of 20
  (raw log: `phase22/phase21-rerun-tier4.log`).
- The two NOT_RUN are legitimate scope gates, not hidden failures:
  - **T4-19** Tier-5 independent cognitive exam — requires separate authorization;
    no sealed items were used.
  - **T4-20** commitment-linked autonomous reconsideration — declared `unsupported`
    by design; native R12 records conflicts, retraction is manual.
- Native invocation is genuine, not a test double: the observe path calls
  `R12.DiscoveryRuntime.discover` with the real frozen HRL selector
  (`frontier126`+`relational128`); `hrl_calls` is read from the torch engine's own
  `engine.calls` counter (measured delta 4 in T4-04, 12 in Phase-22 runs, 2 in
  adversarial runs) — no forced calls, no fabricated counts.

## 3. Independent evidence audit / adversarial tests (`tests/run_adversarial.py`)

8 pass / 0 fail / 3 gap / 1 unavailable (exit 0; log `phase22-adversarial.log`,
results `results/phase22-adversarial-results.json`):

- **A1/A1b PASS — digest independence:** `tril-state-v1` was recomputed with
  independent code (own projection + rfc8785, raw snapshot bytes only, no `m1_wire`)
  and matches the manifest `state_hash` on both the Phase-21 re-run snapshot
  (`3f17be1e…`) and a fresh Phase-22 snapshot (`320c5a92…` in the adversarial run).
  The content digest is not merely relayed by the same code that produced it.
- **A4 PASS** — query read-only verified externally (inspect after query:
  before==after==pre-query). Note: the adapter's internal before/after check in
  `op_query` is computed before routing and is vacuous; the real read-only evidence
  is the external inspect. Low-severity defense-in-depth note.
- **A6 PASS** — unknown teach stage rejected at payload-schema level; state unchanged.
- **A8 PASS** — duplicate `snapshot_id` save rejected (immutability).
- **A7 PASS** — snapshot with one file removed → fail-closed `execution_failure`,
  "inventory mismatch", no partial restore.
- **A2 PASS (residual LOW)** — a corrupted on-disk admin ledger is silently ignored
  by `_load_ledger` (its comment claims fail-closed), but in-process replay still
  works (`replayed=true`) and any new process must `reset` first, which rewrites the
  ledger; save copies the healed in-memory ledger. Not exploitable as found.
- **A11 PASS** — native HRL genuinely invoked on the observe path
  (`hrl_calls_delta>0`, selector `frozen_hrl_frontier_candidate_local_reachability`).
- **A3 GAP (medium)** — only `max_teach_items`/`max_observe_items`/
  `max_feedback_items`/`max_query_chars`/`max_evidence_items` are enforced;
  `max_hrl_calls`, `max_wall_seconds`, `max_steps`, `max_candidate_evaluations` are
  never checked, although every response claims `budget_enforcement_status:
  ENFORCED`. Demonstrated: `max_hrl_calls=0` with a before/after observe still ran
  discovery with `hrl_calls_delta=2` and returned `completed`. The R2R2-R1 resource
  contract defines these as per-event limits that must produce
  `resource_exhausted`. No cognitive claim depends on this, but the accounting claim
  "ENFORCED" is overstated for 4 of 9 budget keys.
- **A9 GAP (low)** — feedback `public_evidence_refs` are counted `consumed` although
  only `public_observation` is routed to native R12; the refs took the
  `admin.ledger_only` route. Accounting semantics, not a cognitive failure.
- **A10 GAP (low)** — `budgets_consumed` is in-memory only and restarts after a cold
  reload; consistent with the contract's per-event budget definition (cumulative arm
  budgets are evaluator-side), recorded for completeness.
- **A5 UNAVAILABLE** — symlink creation is not permitted on this filesystem
  (WinError 1314), so the `is_symlink` fail-closed branch in `op_reload` could not be
  exercised at runtime; it was verified by code inspection only.

Review gate decision: **no critical integrity issue found.** Fail-closed reload,
idempotent replay, cross-scope rejection, atomic save, cold-process persistence,
digest independence, and genuine native/HRL invocation all verified independently.
The medium gap A3 concerns resource-budget enforcement breadth, not cognitive-state
integrity; it does not block the Tier-4 lifecycle claims. Proceed to functional
experiments; do not move to Tier 5.

## 4. Functional native education (Tier-4 lifecycle + R12 discovery; Tier-5 scope NOT entered)

Protocol frozen before runtime: `protocol/PHASE22-PROTOCOL.md`,
`protocol/phase22-protocol.json`, `protocol/fixtures-public.jsonl` (sha256 recorded),
evaluator-only gold `protocol/gold-evaluator-only.json` (sha256 recorded,
`protocol/custody.json`). Gold never entered any learner-visible request (tripwire
asserted). Public dev fixtures only, freshly authored; no upstream sealed items.
Runner: `tests/run_native_learning.py` (real adapter subprocesses; results
`results/phase22-learning-results.json`, per-item `results/phase22-evidence.jsonl`).

Design: 6 public before/after transfer observations (length-5 tokens
`["give", giver, object, receiver, qty]` with valid single-delta inventories);
8 supervised teach items (L/L/L/W/W/P/S/TIER4, annotation = supervision only);
6 held-out structured queries: Q1/Q2 novel identities+quantities (H1),
Q3/Q4 equivalence transfer (H1), Q5 novel surface form `zorg` (H5), Q6 malformed
short tokens (H6). Arms: A cold/no-education, B staged order, C shuffled with matched
exposure multiset (seeded permutations), D classical control evaluator-side
(`selector=None`, compatibility path, same evidence, outside the learner).
Seeds: 20270102–20270106 (5 pre-registered). Denominators: 5 seeds × 6 queries = 30
per arm (20 H1 + 10 negative/abstain).

### Results (per-seed paired, 5 seeds each)

| arm | Q1 H1 | Q2 H1 | Q3 eq | Q4 eq | Q5 H5 | Q6 H6 | cold-reload persistence |
|---|---|---|---|---|---|---|---|
| A cold | 0/5 correct (5/5 abstain) | 0/5 | 0/5 | 0/5 | 5/5 abstain met | 5/5 abstain met | n/a |
| B staged | 5/5 correct | 5/5 | 5/5 | 5/5 | 5/5 abstain met | 5/5 abstain met | 5/5 reload ok, state match, 0 outcome changes |
| C shuffled | 5/5 correct | 5/5 | 5/5 | 5/5 | 5/5 abstain met | 5/5 abstain met | 5/5 reload ok, state match, 0 outcome changes |
| D classical control (evaluator-side) | correct | correct | correct | correct | abstain | abstain | n/a |

Totals: arm A 0/20 H1 correct, 10/10 abstain-met; arm B 20/20 H1 correct, 10/10
abstain-met; arm C identical to B. Zero wrong answers, zero false accepts,
zero protocol_error / resource_exhausted across all 90 learner queries (30 per arm).

Process evidence: each educated observe event ran native discovery via the frozen HRL
selector (`hrl_calls=12` per event, `generator_proposals=1`, `selected_schemas=1`,
selector `frozen_hrl_frontier_candidate_local_reachability`); evidence accounting
offered=6, consumed=0 for observations (acquisition happened through `discover`,
reported in the discovery report — offered vs consumed kept separate). Wall time per
run: cold arm ≈ 2.8 s, educated arms ≈ 5.8–6.2 s (includes ~2.5–3 s measured HRL
startup; startup and steady state are separated in each response's
resource_consumption).

Interpretation (bounded): on this small native paired pilot, observation-trained
learners (staged and shuffled alike) answered all held-out structured queries on new
identities/quantities/combinations correctly and abstained appropriately on the novel
surface form and the malformed probe, while the cold baseline abstained on all H1
queries. Staged vs shuffled exposure made no difference on this suite (both 20/20) —
no curriculum-order effect is claimed. The classical control produced identical
outcomes on identical evidence, so **no HRL-vs-classical difference and no HRL
superiority is claimed**; the selector's causal contribution is not separable on this
suite because the verifier leaves a single consistent candidate. Comparison with the
prior Phase-20 single-suite pilot (0/32, 32/32, 24/32, 32/32) is indicative only —
different fixtures, seeds and denominators; not a direct equivalence. Persistence was
verified only through real cold processes (new adapter process per reload, 10/10
state-hash match, 0 outcome changes). Raw English remains a separate unsupported arm
(not run). This is Tier-4 lifecycle/protocol evidence on public development fixtures —
**not** a Tier-5 cognitive evaluation, and no general learning, new cognitive
mechanism, or capability promotion is claimed.

## 5. Exact NOT_RUN / UNAVAILABLE record

- T4-19 Tier-5 exam: NOT_RUN (separate authorization; no sealed items).
- T4-20 autonomous reconsideration: NOT_RUN (declared unsupported by design).
- A5 symlink runtime probe: UNAVAILABLE (WinError 1314, no privilege); code-inspected.
- H2 multi-event composition, H3 ambiguity/conflict, H4 change/restore: not exercised
  as separate scored categories in this pilot (single-event positional suite);
  reported as pending categories rather than overstated. H1/H5/H6 covered as above.

## 6. Remaining blockers / next recommendation

- Fix (in a future M1 revision, not here): enforce `max_hrl_calls`/`max_wall_seconds`/
  `max_steps`/`max_candidate_evaluations` or report `budget_enforcement_status`
  honestly per enforced subset (gap A3); clarify feedback ref accounting (A9);
  make the `op_query` read-only check post-routing (A4 note); make `_load_ledger`
  fail closed or fix its comment (A2).
- Next recommendation for a reviewed contribution: publish the Tier-4 evidence package
  (adapter + 18/0/2 suite + this review with adversarial results and the 3-seed→5-seed
  native learning pilot) for joint review; Tier-5 independent cognitive exam only
  under separate authorization with evaluator-custody holdouts.

## 7. Provenance / commits

- Production branch `feature/m1-native-educational-adapter` full commit:
  `35df5e8ab0ec80e53499e4a99c648ff8e41ba86e`; sanitized diff summary: 4 files added
  under `NEXUS-172-M1-R1/`, +1401 lines, no modifications elsewhere; base
  `8b16ca157218c6e1a5d3c593f5cf97f295e971a1`; native base `5334647c…` unchanged.
- Phase 22 added **no commit**: it adds review/experiment artifacts only, kept outside
  the clone in `phase22/` (same convention as phase20/phase21 working dirs). Local
  repo identity in the clone remains `René <tire0011@gmx.net>` (repo-local); global
  config untouched. Nothing pushed.
- Machine-readable: `results/phase22-results.json` (combined summary),
  `results/phase22-adversarial-results.json`, `results/phase22-learning-results.json`,
  `results/phase22-evidence.jsonl`, `phase21-rerun-compat.log`,
  `phase21-rerun-tier4.log`, `phase22-adversarial.log`, `phase22-learning.log`,
  `protocol/*`, `phase22-prior-artifacts/`.
- Reproduce (PowerShell):
  `powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase22\Run-Phase22.ps1`
