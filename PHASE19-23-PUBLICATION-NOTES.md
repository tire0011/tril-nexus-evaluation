# Phase 19–23 publication notes (M1 native educational adapter evaluation)

Publication branch: `research/phase19-23-m1-evaluation` (based on `8dfdfcb`,
Phase 15/16/18 publication history preserved; no existing branch overwritten).

## Scope published here

Evaluator-owned reports, protocols, dev fixtures, test scripts, and
machine-readable results/evidence for Phases 19–23 only. The M1 adapter
contribution itself (NEXUS-172-M1-R1 `35df5e8a`, NEXUS-172-M1-R2 `8e660cd5`)
is published separately on the personal fork
`tire0011/TRIL-Nexus` branch `feature/m1-native-educational-adapter`
(pinned tip `8e660cd58ca5b12fdd60c3f2ed0d7d33b6f394a7`), on top of upstream
contract commit `8b16ca157218c6e1a5d3c593f5cf97f295e971a1`; frozen native base
`5334647cba1ce42146328754347ecf628b49901b` unchanged. Upstream TRIL-Nexus code,
checkpoints, and LFS objects are NOT copied into this MIT-licensed evaluator
repository; see `THIRD-PARTY-NOTICES.md` and each phase `PROVENANCE`/`MANIFEST`
for the pinned AGPL dependency.

## Verified headline counts (audited from machine-readable artifacts)

- Phase 21 freeze compatibility: 13 pass / 0 fail / 1 unavailable (historical
  tree 1daf5235 missing 76/96 blobs locally = missing evidence, not mismatch).
- Phase 21/23 Tier-4 lifecycle on M1: 18 pass / 0 fail / 2 not_run.
- Phase 22 adversarial review on R1 (historical control): 8 pass / 3 gap /
  1 unavailable (A5 symlink: WinError 1314 privilege not held).
- Phase 23 A3 gap reproduction on R1: 5/5 reproduced; resource-enforcement
  matrix on R1 8 pass / 10 fail / 2 info → on R2 18 pass / 0 fail / 2 info
  (independently re-run in Phase 24: 18/2/0).
- Phase 22 native learning (R1): staged + shuffled arms 20/20 correct each
  (Q1–Q4 × 5 seeds), cold arm 0/20 (all abstain), persistence after cold
  reload 10/10 state_match.
- Phase 23 hard learning (R2): bounded structured held-outs 15/15 per arm
  across 5 seeds (edu 45/45 expected outcomes: 35 correct + 10 expected
  abstentions; cold 0 correct on 7 novel tasks with 35 expected abstentions;
  cold-reload 45/45 restored, 5/5 per task). Multi-event and ambiguous
  conflict cases: abstain with cognitive_status conflict/insufficient_evidence;
  prior commitment persists after conflict (no autonomous reconsideration);
  no HRL-superiority or general-learning claim.

## Exclusions (by design)

No upstream AGPL code/binaries/checkpoints/LFS, no gold or sealed exam keys
(`gold-evaluator-only.json` withheld; only its SHA-256 custody hash is
published), no raw runtime state snapshots, no venv/cache, no local paths,
machine identifiers, or tokens. Local paths sanitized to `<eval-workspace>`.

## Known environment note

An intermittent Windows `WinError 5` (access denied) on snapshot save was
observed once during the Phase-23 rerun of the Phase-22 learning suite
(`phase23/results/phase23-rerun-learning.log`); the original Phase-22 run
completed and its results are preserved in `phase22/phase21-prior-artifacts`
and `phase22/results`. Not dismissed as environmental without evidence; not
reproduced in the Phase-23 R2 hard-learning run.
