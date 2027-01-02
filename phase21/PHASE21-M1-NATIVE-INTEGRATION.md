# Phase 21 — M1 native educational adapter: implementation + Tier-4 evidence

Date: 2027-01-01 (UTC). Working directory verified: `<eval-workspace>`
(case-insensitive resolved Windows path). Continues Phases 18–20; not a new
architecture. Prior phases and all working trees preserved untouched.

**Authorization record:** maintainer Dragos explicitly authorized M1 native
adapter implementation at
`https://github.com/DragOOneD01/TRIL-Nexus/discussions/6#discussioncomment-20992427`
against frozen native base `5334647cba1ce42146328754347ecf628b49901b`; joint
freeze candidate `NEXUS-170-DESIGN-B-R2R2-R1` @
`8b16ca157218c6e1a5d3c593f5cf97f295e971a1` (upstream HEAD confirmed via
`git ls-remote`). The design documents' historical `NOT_GRANTED` labels
describe their pre-comment state and are preserved unmodified; the later
authorization is recorded here with permalink. René authorized proceeding
after independent compatibility review. Scope limits honored: no unrelated
native changes, no training, no owner-only exam runs, no sealed data access,
no public push/PR/discussion post.

## 1. Workspace and branch layout

- Isolated clone: `phase21/upstream-r2r2r1` (blob-filtered clone of
  DragOOneD01/TRIL-Nexus), branch **`feature/m1-native-educational-adapter`**,
  base `8b16ca157218c6e1a5d3c593f5cf97f295e971a1`, adapter commit
  **`35df5e8a`** ("Add NEXUS-172-M1-R1 …"), local only. Project-local git
  identity set in that clone only: `René <tire0011@gmx.net>` (global config
  untouched). Existing fork `tire0011/TRIL-Nexus` (local
  `<eval-workspace-fork>`, branch `pub/151bc-publication`) untouched.
- New versioned package: `NEXUS-172-M1-R1/` (`m1_adapter.py`,
  `m1_runtime.py`, `m1_wire.py`, `README.md`) — NEXUS-172 was free (highest
  existing: NEXUS-171), per `agent_handoff/VERSIONING_v1.md` immutability
  rules; no previous version/source/checkpoint/journal modified.
- Frozen HRL checkpoints reused from verified existing objects: selective
  `git lfs fetch` of only the 4 checkpoint objects + `nexus009_reference.json`
  (sizes match LFS pointers; `load_models` verifies SHA-256 against the frozen
  reference and fails closed otherwise). Staged at
  `phase21/hrl-checkpoints/` (outside the repo). An earlier `git lfs pull`
  fetched additional LFS objects into the clone's `.git/lfs` only (worktree
  smudge skipped); noted honestly here.
- `phase21/hrl-overlay/`: byte-identical copies of root modules plus
  LFS-resolved reference JSONs, used only so the HRL import chain reads real
  reference files without touching the frozen checkout's pointer files.
- Evaluator side: `phase21/evalproto/` = phase20 evaluator with the schema pin
  updated to R2R2-R1 (`phase21/schemas-r2r2r1`, extracted from upstream with
  per-file SHA-256 verification against LFS pointers) and the R2R2
  numeric-closure refinement in `canonical.py` (bare-unsafe-integer rejection
  only; `1e21` stays `1e+21`). Phase 20 itself is preserved unchanged.

## 2. Section A — independent freeze compatibility gate (results/phase21-compat-results.json)

13 PASS / 0 FAIL / 1 UNAVAILABLE of 14:

- **Native base unchanged:** `git diff 5334647..8b16ca1` = 1012 paths, all pure
  additions under `NEXUS-170*`/`NEXUS-171*` design/audit dirs; zero
  modifications/deletions outside them. Wire constants retained:
  `0.4-proposed-joint-m1` / `tril-educational-interface/0.4-proposed-joint-m1`
  / `m1-candidate-r2`.
- **Four corrected semantics verified independently:**
  - canonical vectors V01–V28 (historical, preserved incl. V17 acceptance) +
    V29–V42 closure all reproduce via the established `rfc8785 0.1.4`
    serializer + TRIL-CJ-1 strict parse (duplicate keys, non-finite, lone
    surrogates incl. keys, strict UTF-8). V29 rejects `1e20` as
    `unsafe_integer`; `1e21`→`1e+21`, `0.000001` decimal, `1e-7` exponent,
    `-0.0`→`0`, safe boundary `9007199254740991` all confirmed.
  - tree-digest recipe: synthetic vectors T01–T06 + 5 rejection controls
    reproduce exactly (relative POSIX path + LF + checkout-byte SHA-256 hex +
    LF, Unicode casefold sort with UTF-8 tiebreak, any `runs/` segment
    excluded). Historical R1R1 `1daf5235…` checkout reproduction is
    **UNAVAILABLE**: the blob-filtered clone lacks 76 of 96 R1R1 blobs
    (recorded as missing evidence, explicitly NOT an actual mismatch; the
    git-blob aggregate `8f214cd7…` over local blobs was computed for the
    available subset). No native baseline gate was bypassed.
  - resource cases R01–R13 (+R04b) and cognitive-identity cases D01–D12 present
    with expected semantics (exhaustion distinct from cognitive failure;
    content-only `tril-state-v1` continuity; UNAVAILABLE never zero).
- **Evaluator pin:** R2R2-R1 schema set meta-valid (11 docs); 12 valid/negative
  fixtures behave as labeled.
- **Compatibility decision: ACCEPTED** — no substantive incompatible or
  unresolved blocking contract ambiguity found; decisions recorded here and in
  `results/phase21-compat-results.json`.

## 3. Section B — NEXUS-172-M1-R1 implementation (branch feature/m1-native-educational-adapter @ 35df5e8a)

Thin NDJSON subprocess adapter (`m1_adapter.py` + `m1_runtime.py` + `m1_wire.py`)
routing the 8 contract ops to the **actual frozen native callables** — no
evaluator mock, no new cognition, no parser/LLM, no gold access:

| op | native routing | declaration |
|---|---|---|
| reset | fresh L/W/P/C/S/Tier4 constructors (L→W→P→C→S topology) + standalone R12; frozen HRL selector initialized only with verified checkpoints | supported |
| teach | `LetterConceptSpace.acquire`, `OrthographicMemory.teach`, `WordConceptMemory.learn`, `PhraseConceptRuntime.learn_phrase`, `StructureConceptRuntime.learn_structure`, `SemanticLexicon.acquire`, `Tier4SemanticLexicon.acquire`; annotation = supervised evidence only | supported |
| observe | `DiscoveryRuntime.observe_acquire`; `discover` with real frozen HRL (`frontier126`+`relational128`), real call counts; BLOCKED (not compatibility fallback) if checkpoints unavailable | supported |
| query | structured probes only: `R12.predict_sentence` / `R12.equivalent` / `S.verify_claim`; read-only with before/after state-digest enforcement; raw English → honest `unsupported` | partial |
| feedback | evidence-only; native R12 conflict recording; no auto-retraction; autonomous reconsideration `unsupported` | partial |
| inspect | allow-listed read-only diagnostics | supported |
| save | native per-component `save()` + complete manifest (raw-byte SHA-256, content-only state digest, admin ledger digest), atomic | supported |
| reload | cold-process verify (inventory, identity, path/symlink, hashes, digests) fail-closed, no partial restore; durable admin ledger → idempotent retry, conflicting-duplicate and cross-scope rejection | supported |

`tril-state-v1` is content-only (volatile counters/discovery history excluded;
full journals remain untouched in snapshot files). Resource accounting is
measured (startup vs steady state separated; retry/admin costs recorded;
`UNAVAILABLE` never zeroed). No measured counter was invented.

## 4. Section C — Tier-4 results (results/phase21-results.json, evidence.jsonl)

**18 PASS / 0 FAIL / 2 NOT_RUN of 20** (`tests/run_tier4.py`, run against the
real adapter subprocess; evaluator-side schema/lifecycle validation of every
response): T4-01..T4-18 PASS — reset+HRL FROZEN_ACTIVE with verified
checkpoint hashes; teach all stages native-bound (state digest changed);
observe with real HRL calls (hrl_calls_delta=4) and discovery report; structured
query read-only (before==after==saved digest); raw query honest unsupported;
equivalence probe; inspect; feedback evidence-only; idempotent retry replay
(no second consumption) + conflicting duplicate rejected; cross-arm replay
rejected; save with manifest + raw byte hashes verified on disk; **cold-process
reload in a NEW adapter process reproducing the identical `tril-state-v1`
digest**; corrupted snapshot fail-closed; wrong-learner reload rejected; negative
schema controls; resource exhaustion distinct; frozen sources unchanged
(`git status` clean except `NEXUS-172-M1-R1/`). NOT_RUN: Tier-5 cognitive exam
(requires separate authorization), commitment-linked autonomous
reconsideration (declared unsupported).

Explicitly verified unchanged after all runs: frozen native sources and
checkpoints (T4-18 + commit base). No mock result counted as Tier-4.

## 5. Section D — artifacts, reproduction, limits

- Machine-readable: `results/phase21-results.json`, `results/phase21-evidence.jsonl`,
  `results/phase21-compat-results.json`, `results/phase21-worker-result.json`
  (validated with `phase20/tests/validate_worker_result.py` → errors: NONE;
  `jobId` is the string `job-5053b4a392cc` = `$env:MAILBOX_JOB_ID`; a bounded
  sanitized copy was written to `$env:MAILBOX_JOB_RESULT_PATH`), `MANIFEST.sha256`,
  `PROVENANCE.json`.
- Reproduce: `powershell -ExecutionPolicy Bypass -File <eval-workspace>\phase21\Run-Phase21.ps1`
  Dependencies: system `C:\Python314\python.exe` (rfc8785 0.1.4, jsonschema),
  adapter venv `<eval-workspace>\venv\Scripts\python.exe` (torch 2.7.1+cpu)
  with `phase21/pylibs311` on PYTHONPATH.
- Limits: adapter is integration/routing only — it does not add cognitive
  capability; R12 discovery is bounded hypothesis selection over public
  before/after inventories, not general language understanding. HRL
  participation verified on the R12 path only. Historical tree-digest
  reproduction UNAVAILABLE locally (missing blobs), not failed. Tier 5
  NOT_RUN. **No promotion; no claim of native general intelligence or
  autonomous correction.** Next: joint review of Tier-4 evidence; Tier-5
  exam only under separate authorization.
