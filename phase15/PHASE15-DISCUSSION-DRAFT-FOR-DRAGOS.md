# Phase 15 — Discussion draft for Dragos (concise English; for joint review, not posted)

Hi Dragos — evaluator-side reconciliation of your NEXUS-170-DESIGN-A (`8af5dcdc`, current
main tip) against our published draft (`research/phase14-contract-review` @ `0c8636b`).
Design only; nothing implemented, nothing published from our side.

**What matches.** The intent is aligned: the same 8 operations; protocol status kept
separate from cognitive outcome; read-only exam queries with state-hash equality; inspect
diagnostic-only; offered vs consumed evidence counted separately; supervised annotations
vs situated grounding kept distinct; no gold/scoring in any learner-visible field; HRL and
independently available evidence never vetoed; honest `unsupported`/`abstain` for raw
English (R169-B). Your native mapping (teach/save/reload AVAILABLE at component level;
reset/feedback/query/inspect PARTIAL; raw-English query UNSUPPORTED) is consistent with
what we can verify publicly.

**What differs (genuine, not version noise).** Envelope identity model — ours pins
(session, arm, seed, core hash); yours declares per-component baselines
(L/W/P/C/S/TIER4/R12) plus experiment/learner/run ids. Budget units differ (item counts and
wall-seconds vs steps/wall-ms/HRL-calls/candidates/evidence-items). Status enums differ
(`accepted/abstain/unsupported/error` vs `answer/abstain/unsupported/unknown/...`).
Observe payload shape differs (raw text vs before/after delta frames). Feedback differs in
the commitment model (evidence-id link vs previous-commitment link + explicit
conflict/retain/retract policy — we do not propose the "correct" repair; R169-A false
accepts are on record and the policy is yours to set jointly).

**Validation evidence.** With the standard jsonschema 4.25.1 validator: both schema sets
are valid Draft 2020-12; our 23/23 syntax checks and full 41/0/1 conformance re-ran clean;
all 17 cross-set checks fail only at the envelope level (additionalProperties), i.e. an
expected version/profile mismatch — no payload-level surprise. Lossless mechanical field
migration is mapped op-by-op; everything else is listed as a joint decision (12 items in
the main doc).

**Ask.** Jointly pick: one versioned envelope + profiles (we propose `0.3-joint-proposed`),
the identity tuple, budget units, status enum union, observe representation (public
tokenization vs delta frames), feedback policy, state-hash canonicalization, and the
snapshot/cold-reload manifest. After agreement, the smallest native milestone would be
isolated reset/teach/observe/query/inspect/save/reload (+feedback as applicable) with
explicit capability flags, honest abstention, cold restore, and no evaluator inference in
the learner — we will not start before your explicit approval.

Full detail: `phase15/PHASE15-JOINT-CONTRACT-RECONCILIATION.md` (+ compatibility map JSON,
schema decisions/diff, evidence JSON/JSONL, evaluator test plan) in the local workspace.
