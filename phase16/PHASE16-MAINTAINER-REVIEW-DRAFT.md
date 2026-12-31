# Phase 16 — Maintainer review draft (NOT POSTED — for Dragos, local only)

Short version for joint review. Nothing here is published; no upstream or
published branch was touched; no native code was implemented, trained or run.

## What Phase 16 adds (evaluator side only)

A working, versioned evaluator experiment `phase16/PHASE16-EVALUATOR-PROTOCOL-R1`
that can later test a native learner implementation over a real subprocess
boundary:

- Executable protocol client/runner: JSON-lines framed transport to an
  external learner process, bounded timeout (kills hung process) and 1 MiB
  frame cap, explicit profile selection (`phase14c-0.1-draft` only; unresolved
  joint profiles fail closed), strict request/response ID correlation,
  append-only request ledger with SHA-256 of sent bytes, local + server-side
  replay rejection (no implicit duplicate execution), transport errors strictly
  separated from cognitive outcomes.
- Custody controls: allow-listed public fields only toward the learner;
  synthetic canary proves gold never crosses the process boundary; cross-arm
  scope violations rejected; offered vs consumed vs rejected counted
  separately and independently recounted; raw utterance vs structured
  observation kept as distinct modes (no raw-English competency claimed).
- Lifecycle integration harness: fresh subprocess + temp dir per test;
  reset/teach/observe/query/inspect/save/reload + explicit feedback
  disposition; manifest + independently recomputed SHA-256; fail-closed on
  corruption/traversal; cold restart restores state; exam immutability via
  before/after filesystem snapshots and protocol-reported state hashes.
- Scheduler + accounting on small synthetic PUBLIC examples: prerequisite-
  legal ordering enforced, no-teaching control, offered vs consumed exposure
  reported separately, coverage / conditional / overall accuracy with
  explicit denominators, negative controls and false-accept rate.

## Result (protocol mechanics only — fixture endpoint, NOT native cognition)

`scripts/15-run-phase16.ps1` → exit 0, **35 PASS / 0 FAIL / 1 NOT_RUN of 36**
in ~6 s on CPU Windows (Python 3.14, jsonschema 4.25.1, no new dependencies).
The single NOT_RUN is `native.learner_integration_tests`: it needs your native
staged learner adapter and the joint contract agreement; it was not simulated.

## Proposed policy markers we implemented as evaluator-side conventions

(Each is versioned in `profiles.json` and fails closed until you agree —
none is presented as the joint agreement.)

1. Only the pinned `0.1-draft` profile is selectable; `0.3-joint-proposed`
   and the upstream `0.2-proposed` envelope raise a config error.
2. Error-class responses are validated at envelope level (they carry
   `error_detail`); substantive responses against the strict per-op schema.
3. The journal is append-only and excluded from frozen-snapshot digests;
   the snapshot file digest is enforced and independently recomputed.
4. Prerequisite order L→W→P→C→S/Tier4 (R12 independent) as a configurable map.

## Remaining native integration milestones

1. Joint agreement on the 12 open decisions in
   `phase15/PHASE15-JOINT-CONTRACT-RECONCILIATION.md` §2 (envelope/profiles,
   identity model, budget units, status taxonomy, feedback policy, hash
   canonicalization, raw-English interface, …).
2. Your native staged learner adapter with explicit capability flags and
   honest abstention (unsupported ≠ abstain ≠ error).
3. Point this harness at the native adapter (one-line change of the command
   in the tests) and re-run; attribute native hypotheses only with independent
   evidence. Cold-restore and read-only-exam checks then run against native
   state.

## Known limits

Fixture results are protocol mechanics only. Schema validation cannot catch
semantic leakage inside allowed free text (canary covers byte-level leakage
only). Symlink rejection could not be exercised on this Windows account
(privilege WinError 1314); the traversal guard is tested directly. Internal
learner state is not independently measurable for a native learner — only
protocol-reported hashes and filesystem snapshots are.
