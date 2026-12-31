# Phase 18 — Evaluator-side conformance integration with NEXUS-170-DESIGN-B-R1R1 (IMPLEMENTATION + TESTS)

Date: 2026-12-31 (UTC). Evaluator (René / tire0011) local implementation.
**Joint approval is still PENDING** (the maintainer explicitly requires joint
approval before any native implementation; it has not been granted). This
phase implements the **evaluator side only**, against the upstream candidate
pinned at `5334647cba1ce42146328754347ecf628b49901b`, plus **public
non-cognitive fixtures**. No native TRIL code, models, sealed exams, or
owner-only experiments were modified or executed; no cognitive machinery and
no answer generator were created; no external runtime model was used. The
published Phase 15/16 branch `research/phase15-16-contract-integration-review`
@ `61600d13…` is untouched; older profiles (`phase14c-0.1-draft`) and their
results are preserved unchanged.

## 0. Pinned sources

| Item | Value |
|---|---|
| Upstream candidate | DragOOneD01/TRIL-Nexus `main` @ `5334647c…` (NEXUS-170-DESIGN-B-R1R1) |
| Pinned fetch (not vendored) | 75 upstream files (11 schema docs + 63 public fixtures + fixtures README) fetched read-only by `phase18/fetch_upstream_r1r1.py` from upstream `5334647c…` into ignored cache `phase18/.upstream-cache/`, strict SHA-256 verification against pin manifest `phase18/SHA256SUMS.txt` / `phase18/PROVENANCE.json`. Upstream is AGPL-3.0-only; its artifacts are deliberately NOT committed to this MIT repo (see `phase18/NOTICE.md`) |
| Evaluator base | `research/phase15-16-contract-integration-review` @ `61600d13…` (publication branch of record) |
| Tooling | installed `jsonschema` 4.25.1 (Python 3.14.0, Draft 2020-12) + `referencing`; standard library only otherwise; Phase 16 runner/framework/evalproto reused via `sys.path` (not copied) |

Owner-run scripts (`validate_design.py`, `run_schema_conformance.py`) and all
native/hidden material were **not executed**.

## 1. What was implemented (evaluator-side, versioned)

- `profiles.json`: distinct versioned candidate profile
  `upstream-0.3-proposed-joint-r1r1-candidate`
  (`0.3-proposed-joint-r1` / `tril-educational-interface/0.3-proposed-joint-r1`,
  status `CANDIDATE_PENDING_JOINT_APPROVAL`). The older `phase14c-0.1-draft`
  profile is kept as `SUPPORTED_PRESERVED` for regression only. **No silent
  semantic conversion from v0.1**: cross-profile test proves R1R1 valid
  requests are rejected by the 0.1-draft envelope (9/9) and the R1R1 client
  refuses 0.1-draft traffic.
- `evalproto_r1r1/schemas.py`: pinned-schema loader/validators (envelope +
  per-op payload entry points), reusing the Phase 16 `jsonschema` harness
  pattern.
- `evalproto_r1r1/client.py`: subprocess client (newline-delimited JSON,
  Phase 16 framing reused) with exact R1R1 payload validation before send,
  bounded timeout/frame size, strict correlation of
  protocol/version/schema_version/op/request_id/**event_id** + full identity
  tuple (experiment/learner/run/session/arm/seed) + unchanged
  `architecture_baseline`, stable SHA-256 ledger, and transport-vs-outcome
  separation.
- `evalproto_r1r1/lifecycle.py`: PROVISIONAL, explicitly UNAPPROVED lifecycle
  policies (listed in `profiles.json`): identical event retries never
  reexecute; conflicting duplicates (same `event_id`, different payload
  hash) fail closed before send; request/event ID namespaces separate;
  evidence accounting (offered/processed/consumed/rejected) reconciled
  against the actual request with no undeclared IDs; read-only exam check;
  frozen component manifest vs mutable state hash distinction.
- `stub/stub_learner_r1r1.py`: **PUBLIC NON-COGNITIVE stub** — explicitly
  unsupported for cognition (raw-language exam query → `unsupported`;
  structured probe → fixed placeholder string, never a real answer). It
  exercises actual transport and file effects only: namespaced state files,
  journals, snapshot + manifest files with independently recomputable
  SHA-256 digests, event-idempotent retries, fail-closed reload.
- `evalproto_r1r1/scorer.py`: separate evaluator-side scorer for **public
  simulated traces** (justified retention/revision, incorrect feedback,
  ambiguous/insufficient evidence, blind acceptance/stubbornness,
  abstention; oracle-silent and shuffled-evidence negative controls). No
  cognition implemented.

Unresolved serialization/status policy (e.g. the canonical state-hash
formula, JRQ C1) is **marked open**, not invented: the stub's mock core hash
is labeled test-only; `state_hashes.algorithm` follows the upstream
`sha256-canonical-json-proposed` label without claiming the formula is
final.

## 2. Test results (Windows, reproducible)

`python phase18/tests/run_all.py` → exit 0, run twice with identical counts:

**TOTAL: 37 PASS / 0 FAIL / 1 NOT_RUN of 38**

| group | PASS | notes |
|---|---|---|
| conformance | 5 | pinned-file SHA-256 manifest (75 files); 11 schemas meta-valid, all `$ref`s resolve; 63/63 upstream public fixtures behave as labeled (26 valid / 37 negative); 4 evaluator negative controls rejected; cross-profile 9/9 mutual rejection |
| repeat | 2 | Phase 16 published `SHA256SUMS.txt` still valid (35/0/1); Phase 16 suite re-run in scratch reproduces **35/0/1 of 36** |
| protocol | 10 | strict correlation incl. event_id + identity + baseline echo; identical retry never reexecutes (ledger+journal single entry); event retry with new request_id returns cached `response_id`; conflicting duplicate fails closed; per-session ID namespaces; outcome distinctions (accepted/abstain/unsupported/error vs transport timeout/malformed/echo/dead); local schema rejection before send; fail-closed profile selection; ledger stability |
| lifecycle | 10 | namespaced state identity; wrong `expected_core_hash` rejected; frozen `core_hashes` invariant vs changing state hash; save files independently hashed + **cold reload in a new process**; tampered snapshot fails closed; other-learner identity rejected on reload; evidence accounting reconciled (budget rejection, identical repeat with `repeat_of`, conflicting duplicate, no undeclared IDs); feedback targets prior learner-generated commitments only; exam query read-only (before==after, state files byte-identical, no journal write); cross-session isolation |
| custody | 2 | gold canary never crosses the process boundary (raw + structured paths); exam data dir untouched |
| scorer | 8 | valid-correction revision, justified retention, blind acceptance, ambiguous/insufficient-evidence abstention, withheld-evidence citation defect, stubbornness, session aggregation with explicit denominators, oracle-silent + shuffled-evidence negative controls |
| native | 0 / NOT_RUN 1 | `native.learner_integration_tests` NOT_RUN — joint approval pending |

Machine-readable evidence: `results/results.json`, `results/evidence.jsonl`,
`results/last_run_console.txt`, `results/SHA256SUMS.txt`.

### Negative controls / limits (honest)

- Structural schema pass ≠ lifecycle or cognitive integrity (wrong-but-
  well-formed hashes and cross-learner identity are caught by lifecycle
  checks, tested above — 2 CONFIRMED-LIMIT from Phase 17 remain schema
  blind spots by design).
- The stub is a real subprocess but **not an OS sandbox**; semantic free-text
  leakage is not provable by schema — only the explicit canary is tested.
  No claim of zero semantic leakage is made.
- Symlink handling untested on this Windows account (Phase 16 guard reused).
- Mock core/state hash formula is test-only; the joint canonical formula
  (JRQ C1) is OPEN.

## 3. What genuinely remains before a minimal M1

1. **Joint approval** of the 12-decision matrix and of `0.3-proposed-joint-r1`
   as the single contract (maintainer gate; not granted).
2. Jointly frozen **canonical state-hash formula/serialization** (JRQ C1).
3. Owner-supplied **native staged adapter**; only then point this harness at
   it (native tests stay NOT_RUN until then; Tier 4/5 NOT_RUN).
4. Arm C legal constrained schedule; raw-language tokenization ownership
   (JRQ C6); native recovery policy (JRQ C4); long-term retention of the
   `learner_outcome` projection (JRQ C3) — all still OPEN.
5. Epistemic-autonomy falsifiability trials with the native learner after M1
   (the scorer here is already exercised on simulated public traces).

## 4. Boundaries honored

No upstream writes/PRs/discussion posts; no push; no native code executed;
owner-run scripts not executed; no gold/hidden/COGS or private exam data
touched; Phase 15/16 publication and older profiles/results preserved;
local commit only, repo-local identity `René <tire0011@gmx.net>`.
