# Phase 12 preregistration — semantic grounding vs formal synthesis (FROZEN)

**Status:** FROZEN before any held-out run. This document, the fixture files,
and the arm implementation were committed (local isolated branch only) before
`phase12_arms.py holdout` was executed. Dev-split results were used only for
harness validation (bug fixes), never to tune rules or thresholds.

**Pinned TRIL source (read-only):** clone at revision
`d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (clean), the latest independently
observed upstream revision. Module pinning mirrors upstream `NEXUS-151/run.py`:
`NEXUS-151`, `NEXUS-149BR1`, `NEXUS-149D`, `NEXUS-149F` on `sys.path`;
`NEXUS-149B` excluded; `math_runtime149b` asserted to load from `NEXUS-149BR1`.

## 1. Question

On fresh, independently constructed fixtures in TRIL's supported slot-program
domain, does structural/executable validation alone (the runnable NEXUS-151
certification path) accept semantically wrong specs, and what does an
evidence-based grounding reference add? Maintainer-reported audit numbers
(NEXUS-151A: 1 correct / 29 wrong accepted) are treated as maintainer claims
(M), not independently reproduced here; this preregistration tests the same
*mechanism class* on new data.

## 2. Fixtures (independently constructed bounded fixtures, NOT a benchmark)

- Generator: `phase12_fixtures.py` (evaluator-side; gold answers computed with
  an independent Python `Fraction` evaluator, never through TRIL modules).
- Domain: NEXUS-151 slot programs — ops `add/sub/mul/div/frac_of` over
  quantities extracted in text occurrence order (slots q0..q11; digits and
  number words zero..twenty). Representability justified: every fixture
  question is verified against the runtime's own extractor
  (`quantities151.extract_quantities`) and the runtime conflict guard
  (`verification149f.detect_conflict`) before freezing.
- Not derived from `nlsynth151.py`, any upstream curriculum, or the exposed
  GSM8K diagnostic set. Owner/item vocabulary is disjoint from upstream lists.
- Splits (frozen seeds 20260001/20260002/20260003):

| split | n | sha256 (fixtures_<split>.json) | role |
|---|---|---|---|
| train | 24 | `b6e1c2877ff44a3a05099320311b87befa8a68a9f0911b3f23c90ca1805d9e57` | defines covered signatures (train only) |
| dev | 16 | `3321918ddd7be70bec6a76decb1e18a1cf2a05cce15fa6a98afdc651811cc6c7` | harness validation only |
| holdout | 44 | `a7972e17f7d2e0cb4d4769c1b04d9ab6cf51e63e7fb73a09b569e456182e4971` | untouched until freeze |

- Holdout composition: 16 fresh family cases (8 families x 2), 8 minimal-pair
  cases (add-vs-sub governor-distinguishable; compare-vs-join
  governor-indistinguishable), 4 distractor cases, 3 insufficient-evidence
  cases, 3 contradiction cases, 4 novel compositions (signatures absent from
  train), 2 scope-ambiguity cases, 4 order-permutation cases (2 pairs).
- Controls: paraphrase surface variants, distractor quantities (unrelated
  context), ambiguity/insufficient evidence (expected abstain), contradictory
  observations (conflict-guard trigger), matched minimal pairs with valid
  executable but semantically wrong specs, novel compositions, order and
  permutation controls.

## 3. Arms (same candidate set and execution mechanism where possible)

Candidate set (frozen): all slot programs with <=2 op nodes over
`{add,sub,mul,div,frac_of}` with injective slot bindings from the extracted
quantities, in canonical order `(n_ops, signature_name, slot_tuple)`.
Budget `MAX_CANDIDATES_PER_CASE = 20000` (one `evaluate_slot_candidate` call =
one counted action).

| arm | definition | attribution |
|---|---|---|
| (a) oracle | gold spec -> `bind_slot_program` -> `execute_bound_stepwise`; cross-checked against independent evaluator and `math_runtime149b.execute` | execution upper bound, NOT a learning arm |
| (b) structural | `verify_slot_program` (with covered-signature gate from train) + execution; accept first passing candidate in canonical order; no guards | the lineage's structural/executable validation alone |
| (b2) struct_nocov | diagnostic variant of (b) with the coverage gate neutralized (all enumerable signatures treated as covered) | isolates the memorization gate's effect |
| (c) runtime | runnable NEXUS-151 per-answer path: pre-generation guards (`detect_conflict`, missing quantities) + verify + execute + `recover_and_execute` + active abstention diagnosis. Neural candidate generation is **BLOCKED/UNKNOWN** (checkpoint is an LFS pointer), so candidates come from the shared bounded set — recorded per case as external attribution | existing native/hybrid runtime interface, minus the unavailable neural component |
| (d) evidence | transparent classical reference: same candidate set, same structural checks minus coverage gate, same execution mechanism, PLUS frozen evidence rules D1-D4 over a bounded evidence callback | external classical reference, NOT native TRIL |

**Blocked components (classified, not substituted):** neural beam candidate
generation and confidence-threshold calibration require `slot151.pt`, an
unfetched Git LFS pointer (oid `fee0a108…`, 2,850,528 bytes) — arm
BLOCKED/UNKNOWN. No parser or stand-in is reported as native.

## 4. Frozen evidence rules for arm (d)

Evidence callback exposes ONLY legitimate surface-derivable observations:
per-quantity unit/governor/context, asked unit, target context, governor
classes present. Never gold specs/answers/targets/grading indicators.
Budget: `3*N + 3` queries per case (N = quantity count), hard cap.

- **D1 unit algebra** (result unit must equal asked unit):
  - add/sub: equal operand units -> that unit
  - mul: (count:X, groups:X)->count:X | (groups:X, count:X)->count:X |
    (rate:X, count:X)->money | (count:X, rate:X)->money
  - div: (count:X, groups:X)->per_group:X | (money, count:X)->rate:X |
    (count:X, count:X)->dim
  - frac_of: p,q dimensionless -> unit of value
- **D2 context consistency:** every used quantity's observed context equals
  the target context (rejects unrelated-context distractors).
- **D3 role-operation compatibility** (leaf operands only; derived operands
  checked at their own nodes): add <- {state, receive}; sub <- {state, give,
  pay}; mul <- {groupsof, each, price, state}; div <- {state, groupsof, pay,
  each}; frac_of value <- {state}, p <- {fracnum}, q <- {fracden}.
- **D4 evidence completeness:** all target-context quantities and all
  target-context governor classes present must be consumed by the program
  (mirrors the existing NEXUS-149F `quantity_coverage_mismatch` predicate,
  restricted to target context).

Known blind spots (declared in advance, measured, not tuned away): compare-vs-
join pairs (identical governors/units; canonical order decides), sub direction
with symmetric roles, contradiction detection (arm d has no conflict guard;
arm c does), scope ambiguity (no arm has an ambiguity detector).

## 5. Frozen metrics and decision thresholds

Per arm per split: correct_accepted / wrong_accepted / wrong_accepted_control
/ abstained (with reason taxonomy) / correct_abstain; coverage; semantic
precision (correct/answered); spec exact match rate; perturbation equivalence
rate (accepted spec vs gold on actual binding + 5 seeded type-preserving
rebindings, evaluator-side); mean/max candidate evaluations (search cost);
mean evidence queries (arm d); mean wall time (single-run, not a benchmark);
oracle cross-check agreement (stepwise == independent == native).

Controls reported separately by tag: minimal_pair, distractor,
insufficient_evidence, contradiction, ambiguity, order_permutation, plus arm
(b) candidate-order shuffles (seeds 101/202/303) measuring accepted-answer
stability.

**Decision thresholds (frozen):** the structural arms are predicted to show
semantic precision far below the oracle on governor-distinguishable minimal
pairs; arm (d) is predicted to reject distractor usage and governor-
Distinguishable wrong ops while remaining blind on compare-vs-join. No
threshold is defined post hoc; all outcomes, including negative ones, are
reported. A meaningful negative result is an acceptable outcome.

## 6. Implementation hashes (frozen)

- `phase12_fixtures.py` sha256 `d353afc3ba6918973afd211af98f6ba324a95601f3a078e5156531a5f310277d`
- `phase12_arms.py` sha256 `4b97612b0486083493b4c4734904ee871b9db0344aeafe2b819a9581a2bd894b`
- `phase12_runtime_audit.py` sha256 `c79fea281d60894089c1ca4f9a594a42417d7efc584d9402dc34686b761ff2bd`

### 6a. Post-freeze path-redaction addendum (explicit correction, non-behavioral)

After the held-out run, absolute local machine paths were redacted from the
committed scripts and audit outputs to satisfy the evaluation's
privacy/sanitization constraints. **No rule, threshold, fixture, candidate
set, or arm behavior changed.** The held-out run executed with the
pre-redaction bytes; the only differences are (a) the default source-clone
path literal, now supplied via the `PHASE12_TRIL_SRC` environment variable
(the run used the same clone, same revision, asserted clean), and (b) audit
outputs now record clone-relative paths. Redacted-bytes hashes (current
committed files): `phase12_arms.py`
`0d2f5b23d7dd3bc81030d161c95111eca90dde10d35febd562228f974b9fc9f4`;
`phase12_runtime_audit.py`
`08e4c53b0546aa25b7279354be947551866cfa27d17a05a2364b1a664c9452a6`;
`phase12_gate0_audit.py`
`868b314f2faeac10753d71b09cc676fd9fd6ca8caf5d74b80f8e1885748c06a7`;
`phase12_consolidate.py`
`b701b98c7660ae935ab3664cbaf68e9ad9c53b16e13f0ad6e26e2c183f66944a`;
`phase12_fixtures.py` unchanged (`d353afc3…`). Arm result outputs
(`arms_dev.json`, `arms_holdout_shuffle.json`) were not regenerated and
contain no absolute paths.

## 7. Constraints

Read-only upstream; no checkpoint training or modification; no sealed exams;
no external LLM in any runtime path; scoring outside the runtime; evidence
callbacks expose only legitimate observations; no push; local isolated-branch
commits only; CPU-only; all costs reported.
