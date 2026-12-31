# Phase 15 — Joint Educational Contract Reconciliation (DESIGN ONLY)

Date: 2026-12-31 (UTC). Evaluator-side (tire0011) local review work, prepared for joint
review with the maintainer (Dragos). **No implementation, no training, no inference, no
native TRIL code executed, no publication/push/PR/public comment, no changes to upstream or
to any existing published branch.** This document stops before native implementation and
waits for owner/evaluator agreement. Retry of refused job 20261231-tril-phase15-contract-reconcile-01.

## 0. Pinned sources and review method

| Source | Repo / branch | Pinned commit | Status at review |
|---|---|---|---|
| Upstream design | DragOOneD01/TRIL-Nexus `main` | `8af5dcdc5e014924b52a9889bb3df8b45495b65d` ("NEXUS-170-DESIGN-A\\validate_design") | `ls-remote` shows `main` tip == pinned commit; **no subsequent upstream changes observed**. Local remote-tracking ref was stale at `06fea294` before this review's fetch — flagged. |
| Evaluator draft | tire0011/tril-nexus-evaluation `research/phase14-contract-review` | `0c8636b0fd1715235963206beb5262ac98781ff6` | Branch tip == pinned commit; includes the corrections after `bdd165b5cc438af34b72e8cfd92bff1d12b199b8` (pilot-evidence/reproducibility clarifications). **No subsequent changes observed.** |

Method: both commits fetched **selectively** (`git fetch origin <sha>` / branch) into two
clean worktrees — `phase15/upstream-170-design-a` and `phase15/eval-phase14-contract` — with
`GIT_LFS_SKIP_SMUDGE=1`; only the 5 needed LFS objects (4 schema/mapping JSON + 1 summary,
55 KB total) were pulled via `git lfs fetch --include=...` for the upstream schemas. No bulk
downloads. All pre-existing local changes and previous runs (e.g. modified NEXUS-115 run files
in `repo/tril-nexus`) were left untouched; worktrees are additive. Read `AGENTS.md`
(`repo/tril-nexus/AGENTS.md` and `NEXUS-170-DESIGN-A/AGENTS.md`): honored — no native code
executed, no frozen artifact modified, no external LLM, design-only stop point respected.

Exact commands (evidence): see `evidence/phase15-schema-cross-validation.json` header and
`scripts/phase15_cross_validate.py`. Conformance re-run in a scratch copy
(`evidence/phase14c-rerun/`) reproduced the published **41 pass / 0 fail / 1 skipped of 42**.

## 1. Op-by-op compatibility map (summary; machine-readable: `evidence/phase15-compatibility-map.json`)

Wire-format cross-validation result: the two envelopes are **mutually incompatible at the
wire level and this is an expected version/profile mismatch, not a bug** — both sets use
`additionalProperties:false` with different top-level fields, so every evaluator fixture
fails the upstream `0.2-proposed` envelope and every upstream-shaped request fails the
`0.1-draft` envelope (17/17 cross-checks `FAIL-AS-EXPECTED`, 0 unexpected passes; exact
first-error messages recorded in the evidence JSON). Both schema sets themselves are valid
Draft 2020-12 schemas (12/12 self-checks PASS, standard `jsonschema` 4.25.1 validator).

| Op | Wire compatible? | Semantic delta (genuine) | Native capability today (upstream mapping, not re-run) | Unimplemented requirement |
|---|---|---|---|---|
| reset | No | Eval: one core hash + (session,arm) fresh memory. Upstream: per-component baseline manifest + `from_declared_baseline` | PARTIAL — fresh constructors only; no reset callable | unified reset/baseline manifest, isolation enforcement |
| teach | No | Eval: stage-free evidence items (annotation only on `paired_annotation`). Upstream: per-stage lessons with explicit target + track | AVAILABLE component-level (L/W/P/C/S/Tier4 callables validated) | unified teach orchestrator, exposure accounting |
| observe | No | Eval: raw text observations, annotations syntactically forbidden. Upstream: structured before/after delta frames | AVAILABLE bounded R12; no raw-English front-end | multi-event/context shapes; text↔delta mapping |
| feedback | No | Eval: link to evidence id. Upstream: previous-commitment link + explicit policy enum + revision record | PARTIAL — conflict/retract exist; conflict retains old commitment (R169-A false accepts) | unified feedback event, recovery policy (joint decision) |
| query | No | Eval: `mode:"evaluation"` only, read-only hash invariant. Upstream: 4 query kinds, practice mode, answer/abstain/unsupported/unknown | PARTIAL — controlled queries validated; raw-English UNSUPPORTED (R169-B) | unified envelope, native read-only flag, status taxonomy |
| save | No | Eval: implicit snapshot + ids. Upstream: explicit component manifest | AVAILABLE per-stage journal/save | unified manifest, canonical state hash |
| reload | No (closest) | Both fail closed on identity mismatch; upstream adds cold_process + manifest verification | AVAILABLE per-stage load + cold child | atomic multi-journal reload contract |
| inspect | No (closest) | Both diagnostic-only, allow-listed, non-mutating; include-list vs scope enum | PARTIAL — `journal()` introspection only | diagnostic-only inspect callable + redaction |

**Mechanical, lossless field migration (no semantic adapter):** `op`↔`operation` (same 8-op
enum), `request_id`↔`event_id` (id-format decision needed: uuid4 vs free string), `seed`
(identical), payload op bodies per the mapping table in
`proposals/PHASE15-SCHEMA-DECISIONS-AND-DIFF.md`. **Not lossless / joint decision:**
identity model (`session_id`+`arm_id` vs `experiment_id`+`learner_id`+`run_id`),
budget units (item-count/wall-seconds vs steps/wall-ms/hrl-calls/candidates/evidence-items),
version const (`0.1-draft` vs `0.2-proposed`), status taxonomies (`transport_status`+
`learner_outcome` vs `protocol_status`+`cognitive_outcome.status` — both deliberately
separate transport from cognition; merge is a naming/union decision, not an adapter).

## 2. Decisions requiring joint owner approval (none resolved unilaterally here)

1. **Versioned envelope and profiles:** one envelope for all arms, or versioned profiles
   (e.g. `.../0.3-joint` superset)? Any payload change requires a new schema version before
   implementation (upstream Q10). Proposed: single envelope + `profiles[]` — needs approval.
2. **Reset baseline:** what counts as the declared initial baseline; per-component manifest
   hashes (L/W/P/C/S/TIER4/R12 + HRL checkpoints) vs single core hash; does reset count as
   exposure/resource consumption; reset as event vs pre-run only.
3. **Identities and correlation:** learner/isolation identity tuple, event correlation,
   idempotency (eval replay detection via uuid4 `request_id`) and replay semantics.
4. **Teach semantics:** form–meaning annotations (`supplied_semantic_annotation`) vs
   situated grounding — keep as distinct `curriculum_track`s, never mixed in exposure counts.
5. **Evidence accounting:** offered vs consumed (vs rejected) counted separately, in both
   request-declared and response-reported form; resource/budget units and HRL-call accounting.
6. **Stages and prerequisites:** L→W→P→C→S/Tier4 dependency chain; R12 independent; which
   orders are prerequisite-legal for shuffle controls.
7. **Status taxonomy:** unsupported vs abstain vs unknown vs protocol error — exact
   definitions and which combinations are legal per op (both drafts agree these must be
   distinct; the enums differ).
8. **Raw English vs public tokenization:** who tokenizes; no hidden structural annotations
   in exam text; raw-English query stays honestly `unsupported`/`abstain` until an approved
   language interface exists.
9. **Commitment links and feedback policy:** `previous_commitment` reference shape;
   explicit conflict/retain/retract/abstain/reconsider policy. **This reconciliation does
   not dictate the correct repair** — R12's conflict-retains-old-commitment behavior and its
   R169-A false accepts are documented as a known risk; the policy choice is the owners'.
10. **Read-only exam state and independently checked hashes:** state-hash canonicalization
    (SHA-256 over canonical JSON must be jointly frozen), before==after enforcement,
    inspect diagnostic-only with redaction, no semantic veto of HRL or independently
    available evidence.
11. **Snapshot/cold reload:** unified manifest, atomic multi-journal restore, cold-process
    verification, fail-closed on version/hash mismatch.
12. **Requirements vs demonstrated abilities:** native classifications (AVAILABLE /
    PARTIAL / UNSUPPORTED / UNVERIFIED) come from the upstream audit mapping and were NOT
    re-executed here; mock-transport results are protocol mechanics only.

Boundaries honored throughout: no gold, scores, hidden answers or owner-only exams accessed,
copied or executed; no external LLM, synthesis/repair or task-specific candidate generation
in any learner; no native TRIL code changed; no training; no gates bypassed; COGS
gen/test/hidden data untouched; no retry of the denied Babel execution (independent of it).

## 3. Phase 14C protocol review and corrected-branch caveats (evaluator side)

Re-verified at pinned `0c8636b` (corrections after `bdd165b` reviewed in full diff):

- COGS 280 public train/dev fixtures were **supervised annotations**
  (`supplied_semantic_annotation`), not grounding — the draft states this correctly.
- The dev-fidelity smoke check compares an atom list with itself (`back = A`): tautological;
  6/6 test-run count preserved, but it is **not** evidence of a conversion round trip.
- The matched-shuffle pilot is **not** proven prerequisite-legal; a constrained schedule
  remains to be prepared if needed. Disclosed, not hidden.
- Conformance **41 pass / 0 fail / 1 skipped of 42** reproduced locally in a scratch copy
  (`evidence/phase14c-rerun/`): 23 syntax + 18 lifecycle PASS, 1 native learner-integrity
  SKIP. Schema validation cannot detect free-text semantic leakage
  (`query_text_carries_gold` is syntax-valid; lifecycle tripwire only) — procedural control
  required. Mock transport = TEST TRANSPORT ONLY; not native cognition, not a conformance
  exam of any implementation.

Proposed evaluator-side corrections/controls (public synthetic examples only), detailed in
`proposals/PHASE15-EVALUATOR-TEST-PLAN.md`: replay/duplicate request handling, cross-learner
(cross-session/arm) isolation, unsupported vs malformed evidence, immutable read-only exam
state with independently recomputed hashes, offered vs consumed vs rejected counters kept
separate, matched effective exposures (including coverage/unsupported and offered vs consumed
reported separately), matched budgets, legal-order controls, and a no-teaching control.
Neither order effects nor model improvement are established by any existing run; synthetic
protocol conformance is kept separate from actual behavioral experiments.

**Smallest meaningful native implementation milestone (proposed, only AFTER joint review):**
isolated `reset`/`teach`/`observe`/`query`/`inspect`/`save`/`reload` plus `feedback` as
applicable, with explicit capability flags, honest abstention (`unsupported`/`abstain`/
`unknown` distinct from protocol error), cold restore, independent observation, and no
evaluator inference inside the learner. Not all capabilities at once. Native hypotheses are
attributed only when independently evidenced.

## 4. Deliverables in `phase15/` (all local, reviewable, unpublished)

```
phase15/
├── PHASE15-JOINT-CONTRACT-RECONCILIATION.md     # this document
├── PHASE15-DISCUSSION-DRAFT-FOR-DRAGOS.md       # concise English discussion draft
├── proposals/
│   ├── PHASE15-SCHEMA-DECISIONS-AND-DIFF.md     # proposed decisions + mechanical migration/diff
│   └── PHASE15-EVALUATOR-TEST-PLAN.md           # narrowly scoped evaluator test plan
├── evidence/
│   ├── phase15-schema-cross-validation.json/.jsonl  # exact validator pass/fail + errors + sha256 of schema files
│   ├── phase15-compatibility-map.json           # op-by-op machine-readable map
│   └── phase14c-rerun/                          # scratch copy; 41/0/1 reproduced
├── scripts/phase15_cross_validate.py            # harness (jsonschema 4.25.1, Draft 2020-12)
├── upstream-170-design-a/                       # clean worktree @ 8af5dcdc (selective LFS)
└── eval-phase14-contract/                       # clean worktree @ 0c8636b
```

## 5. Negative findings, unresolved choices, blockers

- **Negative finding:** zero wire-level compatibility between the two envelopes (expected);
  17/17 cross-validations fail on envelope shape only — no payload was ever reached, so no
  payload-level incompatibility beyond the documented per-op differences is claimed.
- **Negative finding:** no native reset/feedback/inspect contract, no unified envelope,
  no raw-English front-end, no enforced read-only exam flag exist natively today (upstream
  gap inventory G01–G15 stands).
- **Unresolved owner choices:** all 12 items in section 2, especially identity model,
  budget units, version/profile policy, and the feedback conflict/retain/retract policy.
- **Blockers (reported, not bypassed):** joint owner/evaluator agreement on the contract
  before any native implementation; native staged learner adapter still not supplied;
  SBCL execution denial and Babel dependency sourcing remain owner-action items (out of
  scope here, not retried).

## 6. Status

Design-only reconciliation complete and left as local reviewable work. **Stop before native
implementation — waiting for joint owner/evaluator agreement.** No upstream or evaluation
publication, push, PR or public comment was made; no existing published branch was modified.
