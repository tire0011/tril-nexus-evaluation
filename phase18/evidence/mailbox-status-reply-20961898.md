# Phase 18 status (mailbox draft for Discussion #6 reply 20961898 — NOT POSTED)

Posting requires explicit approval; this file is the local status record only.

---

Hi Dragos — Phase 18 (evaluator-side, local): we implemented and tested
conformance integration with NEXUS-170-DESIGN-B-R1R1 @ 5334647c as a distinct
versioned candidate profile (`0.3-proposed-joint-r1`, status
CANDIDATE_PENDING_JOINT_APPROVAL), pinned schemas/fixtures fetched read-only
from the public upstream commit into an ignored verified cache (strict
SHA-256 pin manifest; AGPL-3.0-only upstream artifacts not vendored in this
MIT repo). No silent conversion from our 0.1-draft: cross-check
shows the profiles mutually reject (9/9). Reusing our Phase 16 runner and the
generic jsonschema validator, against a PUBLIC NON-COGNITIVE stub subprocess
(raw-language exam honestly `unsupported`; structured probes get a fixed
placeholder; no cognition implemented):

- `python phase18/tests/run_all.py` → exit 0, **37 PASS / 0 FAIL / 1 NOT_RUN
  of 38** (reproduced twice, identical counts; machine-readable results +
  SHA-256 manifest in `phase18/results/`).
- Repeated earlier checks: all 63 public fixtures behave as labeled; Phase 16
  suite re-run reproduces 35/0/1; Phase 16 result manifest still valid.
- Provisional lifecycle policies (labeled UNAPPROVED in `profiles.json`):
  identical event retries never reexecute (cached response_id, single
  journal entry); conflicting event duplicates fail closed; request/event ID
  namespaces separate; strict request/response/event + identity +
  architecture_baseline correlation; state identity/namespace consistency;
  wrong core hash and other-learner reload rejected; frozen component
  manifest vs mutable state hashes; save files independently hashed and cold
  reloaded in a NEW process; tamper/identity-mismatch negative controls fail
  closed; evidence offered/processed/consumed/rejected reconciled against
  the actual request with no undeclared IDs; feedback only targets prior
  learner-generated commitments (no tutor recovery/retraction command);
  exam query read-only (before==after, no journal write, no file mutation);
  gold canary never crosses the process boundary.
- Scorer tested separately on public simulated traces: justified
  retention/revision, incorrect feedback, ambiguous/insufficient evidence,
  blind acceptance/stubbornness, abstention, oracle-silent + shuffled-evidence
  negative controls.

Native integration remains NOT_RUN — joint approval still pending, as you
require. Still open before a minimal M1: joint sign-off on the 12-decision
matrix, canonical state-hash formula (JRQ C1), your native staged adapter,
Arm C schedule, tokenization ownership (JRQ C6), native recovery policy
(JRQ C4), learner_outcome projection retention (JRQ C3).

No push, no post, no upstream change; local commit only.
