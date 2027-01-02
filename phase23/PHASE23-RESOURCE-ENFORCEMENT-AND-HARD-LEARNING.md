# Phase 23 — M1 resource enforcement (A3 fix, NEXUS-172-M1-R2) + hard native learning challenge

Date: 2027-01-02 (UTC). cwd verified: `<eval-workspace>`. Continues Phase 22;
all prior reports, sources, checkouts, checkpoints, evidence and commits preserved
untouched (Phase-22 results backed up to `phase23/evidence/phase22-results-backup/`
before the independent re-run; Phase-21 originals remain in
`phase22/phase21-prior-artifacts/`).

Authorization: maintainer discussion permalink
`https://github.com/DragOOneD01/TRIL-Nexus/discussions/6#discussioncomment-20992427`.
Contract pinned `8b16ca157218c6e1a5d3c593f5cf97f295e971a1`
(NEXUS-170-DESIGN-B-R2R2-R1); frozen native base
`5334647cba1ce42146328754347ecf628b49901b`. No public push, no upstream
issue/comment/PR, no external learner LLM, no training or weight changes, no sealed
exam/answer files read (NEXUS-169A sealed exam/key not touched; only its public
README category methodology reused), no bulk LFS, no deletions. Local commits only
on `feature/m1-native-educational-adapter` with the repo-local identity
`René <tire0011@gmx.net>`; global git config untouched.

## 1. Workspace verification

- Clone `phase21/upstream-r2r2r1`, branch `feature/m1-native-educational-adapter`.
  Before this phase: HEAD = `35df5e8ab0ec80e53499e4a99c648ff8e41ba86e`, clean tree.
  After this phase: HEAD = `8e660cd5` (this phase's single local commit, 4 new files
  under `NEXUS-172-M1-R2/`, +1664 lines, zero modifications elsewhere; `35df5e8a`
  preserved for reproduction; `git status` clean).
- Frozen HRL checkpoints re-hashed before AND after all runs
  (`checkpoint-hashes-before.txt` / `-after.txt`): identical, matching
  `phase21/PROVENANCE.json` (core `19133583…`, head `58257403…`, controller
  `2f11d212…`, verifier `5fb9087d…`).
- Local AGENTS.md honored: new versioned files instead of editing R1, no mocks as
  PASS, fail-closed integrity, no external LLM, honest statuses. (The AGENTS.md
  line "YOU ARE NOT ALLOWED TO RUN ANYTHING" is overridden by the explicit,
  higher-priority owner authorization for this phase, which requires executing
  the reproduction and test suites.)

## 2. P1 — A3 reproduced, then fixed in NEXUS-172-M1-R2

### 2.1 Before (reproduction on R1, real adapter subprocess)

`tests/repro_a3.py` → `results/phase23-repro-a3-before.json`: **5/5 gaps
reproduced** — with `max_hrl_calls=0` an observe still ran frozen-HRL discovery
(`hrl_calls_delta=2`) and returned `completed`; `max_steps=0` teach executed 2
steps; `max_wall_seconds=1e-6` completed with `wall=0.0128s`;
`max_candidate_evaluations=0` completed with `cand=1`; `max_wall_ms` alias
mismatch silently accepted. Every such response claimed
`budget_enforcement_status: ENFORCED` (false).

`tests/run_resource_enforcement.py` with `P23_ADAPTER=...M1-R1` →
`results/phase23-enforcement-r1.json`: 8 pass / **10 fail** (the defects) /
2 info.

### 2.2 Fix (new versioned adapter, R1 untouched)

`NEXUS-172-M1-R2/` (commit `8e660cd5`): `m1_wire.py`/`m1_runtime.py`
byte-identical to R1 (no cognitive-source modification); only `m1_adapter.py`
changes:

- All nine per-event budget keys enforced at the adapter call boundary.
  `max_steps`/`max_wall_seconds`/`max_hrl_calls` are pre-checked **before** each
  native dispatch (actual prevention when the bound is already reached — e.g.
  `max_hrl_calls=0` rejects discovery before any engine call, `max_steps=0`
  executes zero items); `hrl_calls` = engine `calls` delta, `steps` = dispatched
  native cognitive callables, `candidate_evaluations` = native
  `generator_proposals`, `wall_seconds` = monotonic steady-state timer armed at
  first dispatch (startup/checkpoint load excluded, reported in the `startup`
  bucket). Limits exceeded only after a native call completed are reported as
  **measured overrun** `resource_exhausted` with actual partial consumption —
  never claimed as preemption. No thread cancellation; partial mutations are
  recorded and marked pending reconciliation, fail-closed, no successful
  conclusion.
- `max_wall_ms` must exactly equal `max_wall_seconds*1000` (exact rational
  comparison), else `rejected_invalid_request` (`max_wall_ms_alias_mismatch`).
- `budget_enforcement_status: ENFORCED` is emitted only because every configured
  limit is now actually enforced/observed in R2; any unobservable metric would be
  `UNAVAILABLE` + `NOT_ENFORCEABLE_UNAVAILABLE`, never zero.
- Durable cumulative session/arm counters in the admin event ledger (survive
  cold reload — A10 cumulative aspect); per-event budgets still reset per event
  per contract. Idempotent replay returns the stored response with
  `replayed:true`, zero cognitive executions/exposure, and records only real
  transport/admin cost (retries never duplicate cognition).
- A2: corrupt on-disk admin ledger now fails closed (`execution_failure`) for
  all ops except `reset`, which reinitializes it (behavior change vs R1's silent
  ignore; reassessed A2 accordingly).
- A4: query read-only check now performed **after** routing, fail-closed.
- A9: feedback `public_evidence_refs` on the `admin.ledger_only` route are
  accounted `processed`, not `consumed`; only natively routed observations count
  as consumed. Also fixed an R1-inherited crash: a commitment-targeted feedback
  without `target_evidence_id` put a `fb-` id into evidence accounting (schema
  invalid); R2 derives a proper admin `ev-` id.
- A5 (symlink) remains **UNAVAILABLE** on this filesystem (WinError 1314) — not
  claimed as passed; code-inspected only.

### 2.3 After (same matrix on R2)

`results/phase23-enforcement-r2.json`: **18 pass / 0 fail / 2 info** —
zero/low/exact/high for `max_hrl_calls` (0 → prevention hrl=0; delta−1 →
measured overrun hrl=delta; delta → completed; delta+100 → completed),
`max_steps` (0 → prevention, state unchanged; 2-of-3 → partial fail-closed
steps=2; 3 → completed), `max_candidate_evaluations` (0 → measured overrun
cand=1; exact → completed), `max_wall_seconds` (1e-6 → measured overrun;
120 → completed with startup 2.06s excluded from steady-state 0.014s),
wall_ms alias mismatch → `rejected_invalid_request`, alias match accepted,
evidence offered/processed/consumed/rejected reconciliation, abstain distinct
from `resource_exhausted`, replay with zero duplicate cognition, cumulative
durable across cold reload.

### 2.4 Re-runs of prior suites (R1 preserved, unchanged behavior)

- Phase-21 freeze compat: **13 pass / 0 fail / 1 unavailable** (log
  `results/phase23-rerun-compat.log`).
- Phase-21 Tier-4, re-run after the R2 commit: **18 pass / 0 fail / 2 not_run**
  (`results/phase23-rerun-tier4.log`) — identical to Phase 21/22; the two NOT_RUN
  remain legitimate scope gates (T4-19 Tier-5 needs separate authorization;
  T4-20 autonomous reconsideration declared unsupported).
- Phase-22 adversarial, re-run on R1: **8 pass / 0 fail / 3 gap / 1 unavailable**
  (`results/phase23-rerun-adversarial.log`) — A3/A9/A10 gaps still present in R1
  as expected (that is the reproduction baseline); A5 unavailable. Phase-22 tests
  that depended on unenforced limits were reassessed via the R1/R2 before-after
  matrix, not silently counted: on R2 the same probes produce
  `resource_exhausted`.
- Phase-22 learning re-run hit an intermittent environmental `WinError 5` on
  snapshot save (Windows AV lock race); original Phase-22 results are preserved
  and backed up (`phase23/evidence/phase22-results-backup/`); R1 code is
  unchanged, so the original results stand.

## 3. P2 — harder native learning on R2 (H2/H3/H4 priority)

Protocol frozen before runtime (`protocol/phase23-protocol.json`, test-file
hashes recorded); fresh dev fixtures + independent held-out queries authored in
`tests/run_hard_learning.py`; evaluator-only gold scorer in the evaluator
process only, never in any learner-visible request; real R2 subprocesses; 5
frozen seeds (20270201–20270205); arms cold vs educated; classical reference =
evaluator-side positional rule on identical inputs (as in Phase 22 arm D).
Results: `results/phase23-hard-learning-results.json`,
`results/phase23-hard-evidence.jsonl`, log `results/phase23-hard-learning.log`.

Educated arm taught three distinct surface schemas — `give` (L5, via 6
observations + frozen-HRL discovery, hrl_calls=12, 1 proposal, 1 selected),
`dax` (L5, acquired from a single before/after observation), and the
reversed-direction paraphrase `[gain,"received",qty,object,"from",lose]` (L6,
discovery) — then queried on novel identities/quantities:

| query family | cold arm | educated arm | cold reload |
|---|---|---|---|
| H2 individual mastery (give / dax / paraphrase, novel) | 0/5 abstain each | 5/5 correct each | 5/5 correct each |
| H2 novel combinations (give↔dax, give↔para, negative) | abstain | 5/5 correct each | 5/5 correct each |
| H2 multi-event probe (two events, one token seq) | abstain (expected) | 5/5 abstain — **explicitly unsupported** by the single-event native representation, not a false fail | 5/5 abstain |
| H3 unknown surface verb | 5/5 abstain (expected) | 5/5 abstain (expected) | 5/5 abstain |
| H3 ambiguous observation (two losers) | — | 5/5 `abstain_insufficient_evidence`, offered=1 consumed=0 rejected=1, evidence_need reported | — |
| H3/H4 contradictory observation | — | 5/5 `conflict`, consumed=0, **zero false accepts** | — |
| H4 belief after conflict / after contradictory feedback | — | 5/5 old commitment persists (unjustified persistence recorded; feedback is evidence-only, no autonomous retraction — declared unsupported) | — |
| H4 restoration by consistent re-observation | — | 5/5 consumed, belief correct | — |
| save + cold-process reload | — | 5/5 completed, state match, 0 outcome changes | — |

Interpretation (bounded): on these public dev fixtures the native learner
acquires distinct surface schemas, masters each on held-out entities, and
answers cross-schema combination queries correctly (retrieval/recombination of
acquired schemas — not evidence of general learning); it abstains honestly on
ambiguous, conflicting, unknown-surface and multi-event inputs (multi-event
syntax is not representable — recorded as unsupported); under contradictory
evidence it records conflicts and keeps the old commitment (no autonomous
revision; retraction is manual and not exposed). No HRL-vs-classical difference
is claimed (the verifier leaves a single consistent candidate, as in Phase 22);
no Tier-5 cognitive evaluation, no capability promotion. H5/H6 were covered in
Phase 22 (novel surface abstain, malformed probe abstain); the knowledge-growth
stress arm (H5-growth N=1/5/20) is not representable beyond distinct surface
schemas within this timebox and is recorded as remaining work rather than
fabricated.

## 4. Provenance / commits / reproduction

- Local commit `8e660cd5` on `feature/m1-native-educational-adapter` (clone
  `phase21/upstream-r2r2r1`), repo-local identity `René <tire0011@gmx.net>`;
  sanitized diff vs `35df5e8a`: 4 added files under `NEXUS-172-M1-R2/`,
  +1664/−0, nothing else. Nothing pushed. `35df5e8a` preserved.
- Machine-readable: `results/phase23-results.json` (combined),
  `phase23-repro-a3-before.json`, `phase23-enforcement-r1.json` /
  `phase23-enforcement-r2.json`, `phase23-hard-learning-results.json` +
  `phase23-hard-evidence.jsonl`, re-run logs, `protocol/phase23-protocol.json`,
  `MANIFEST.sha256`, `checkpoint-hashes-{before,after}.txt`.
- Reproduce (PowerShell):
  `powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase23\Run-Phase23.ps1`

## 5. Remaining work / roadmap

- Tier-5 independent cognitive exam only under separate authorization with
  evaluator-custody holdouts (T4-19 NOT_RUN).
- H5 knowledge-growth stress (retention/interference at N=1/5/20 acquired
  schemas) once multi-schema accumulation beyond surface forms is
  representable; H2 multi-event composition remains unsupported natively.
- Autonomous reconsideration/retraction remains declared unsupported (T4-20).
- A5 symlink fail-closed branch still needs a filesystem that permits symlinks.
