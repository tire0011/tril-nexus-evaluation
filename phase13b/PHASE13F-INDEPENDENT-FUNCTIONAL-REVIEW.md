# Phase 13F — Independent functional review of NEXUS-151B (EXECUTED)

> Publication note (added 2026-12-31): published under `phase13b/` on branch
> `research/phase13-publication` of `tire0011/tril-nexus-evaluation`. Absolute
> local machine paths are generalized in this copy (original private hashes
> preserved in `../SANITIZATION-AND-PROVENANCE.md`); fixtures, harness and
> evidence files are byte-identical to the executed originals.

**Outcome: PARTIAL** (process exit 0; functional outcome distinct from exit code — see §8)
**Date:** 2026-12-30 · **Evaluator repo:** `phase13b/` in `tire0011/tril-nexus-evaluation` (MIT, original material only)
**Evaluated candidate:** `NEXUS-151B/semantic_certification151b.py` sha256 `a488c20bd0530cdcdfc68ce43229bce42a42453e3c707e2edfa961533cf75b66` in fork `tire0011/TRIL-Nexus` checkout, branch `research/semantic-grounding` (AGPL-3.0-only, imported in place read-only; no AGPL code copied into this repo)
**Base verified:** HEAD = `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` = claimed base. Git status: exactly 5 new staged files under `NEXUS-151B/`, zero modifications, zero unstaged changes, before and after all runs. No remotes configured. No `__pycache__`/`.pyc` written into the fork (verified after runs).

---

## 1. Lineage and workspace verification (all checks passed)

| Check | Result |
|---|---|
| Base commit = claimed `d4a53b14…` | PASS (HEAD identical) |
| Staged files | 5 new files, all `NEXUS-151B/*`, none modified |
| Parent hashes vs IMPLEMENTATION_REPORT | PASS — `slot_runtime151.py` `8a215588d1fa…`, `quantities151.py` `0e51a929fb45…` match report claims |
| `math_runtime149b` resolution | run.py excludes `NEXUS-149B`, resolves `NEXUS-149BR1` copy (`a0decd4b…`); identical pattern in NEXUS-151's own run.py — consistent, no divergence. The two copies DIFFER (BR1 adds float handling); runtime provenance confirms BR1 copy loaded |
| Owner-run command dependencies | **BLOCKER (report-only, not executed):** the advertised virtual-environment interpreter (local venv path, generalized here) does not exist in the workspace; command would fail at interpreter launch. Verified by filesystem inspection only |
| Remotes | None configured (matches Phase 13 doc open question #4) |

## 2. What was executed (independent harness, actual code, no mocks)

- **Harness:** `harness/phase13f_harness.py` (this repo), any Python 3.10+ interpreter (verified with Python 3.14.0), stdlib only, no installs, CPU only. Each of 33 cases ran in a worker **subprocess with 60 s hard timeout**; bytecode writes disabled three ways (`-B`, `PYTHONDONTWRITEBYTECODE=1`, `sys.dont_write_bytecode`).
- **Fixtures:** 33 fresh cases authored by the evaluator (`fixtures/phase13f_fixtures.json`), ground truth computed independently from question text. Phase 12's 44 fixtures were **not read and not reused**. Manifest frozen by SHA256 **before** each execution (v1 for run1, v2 for run2 after a harness content-check fix); harness verified fixtures hash at startup: **match=true both runs**.
- **Runs:** run1 (manifest v1) and run2 (manifest v2): **33/33 cases OK both runs, identical headline metrics** (deterministic reproduction). Total wall ≈ 4.8 s per run. RAM not instrumented (no new dependencies); wall-clock per case recorded in results JSON.
- **Headline results come from the ACTUAL candidate functions** (`evaluate_all_candidates`, `compare_with_first_passing`, `check_certification_contract`, `selfcheck`) and ACTUAL parent functions (`recover_and_execute`, `evaluate_slot_candidate`, `verify_slot_program`, `execute_bound_stepwise`, `extract_quantities`) imported in place. Contract probes are labeled `schema_only` (synthetic claims = interface tests, not native evidence).

**One-line reproduction (PowerShell):**
```
Set-Location phase13b; $env:PYTHONDONTWRITEBYTECODE="1"; $env:PHASE13F_FORK_ROOT="<FORK_CHECKOUT>"; & python -B harness\phase13f_harness.py --fixtures fixtures\phase13f_fixtures.json --manifest manifest\test_manifest_v2.json --out output\run2
```

## 3. Headline metrics (run2, n=19 standard cases, denominators explicit)

| Metric | Value |
|---|---|
| Classification distribution | unique 9, ambiguous 3, none 7 (of 19) |
| Abstain rate | 10/19 = 52.6% |
| Coverage (unique / total) | 9/19 = 47.4% |
| Certification precision on unique-with-GT | **8/9 = 88.9%** |
| False accepts on unique-with-GT | **1/9 = 11.1%** (F04: certified 13 where GT=5) |
| Permutation stability, invariant arm (F22, 8 seeds) | **8/8 stable** (ambiguous, answer set {13,5} every seed) |
| Permutation stability, first-passing baseline (F22, same 8 seeds) | **0/8 stable** — answers flip {13 ×5 seeds, 5 ×3 seeds}; negative control N1 confirms the harness detects order-dependence |
| Module selfchecks (F25) | quantities151, slot_runtime151, semantic_certification151b: all `all_ok=true` (structural regression only) |

Note: F06 counts numerically correct (answer 0 = GT 0) but is a canonicalization flaw case (§4, finding 3) — two distinct slot bindings collapsed to one "interpretation".

## 4. Severity-ranked findings (all functionally demonstrated, run2 evidence)

### HIGH

**H1 — `unique` certifies semantically wrong answers (false-accept mode demonstrated).**
F04: subtraction word problem, only `add(q0,q1)` covered → classification `unique`, answer 13, GT 5, `answer_matches_ground_truth=false`. The candidate documents the semantic pathway as BLOCKED (design-only schema), so this is an expected limitation — but it means **`unique` must never be consumed as semantic certification**. Precision 8/9 on this small fresh set is not evidence of semantic accuracy; the one failure is exactly the mode the schema was designed to prevent and cannot yet prevent.

**H2 — Commutative blindness inflates ambiguity and collapses coverage; candidate's own diagnostic note contradicts its behavior.**
F05: `add(q0,q1)` vs `add(q1,q0)` (same semantic interpretation, same answer 10) produce different frozen keys → `distinct=2` → `ambiguous`. F20: a simple 2-quantity question with all four 1-op signatures covered yields **8 "distinct interpretations" → ambiguous**, where first-passing returns an answer. The frozen key is operand-order-significant, so commutative variants never dedup. Consequence: `run.py`'s own diagnostic case `diag_add_simple` carries the note *"expect unique passing interpretation"* but the actual behavior on that exact candidate structure is `ambiguous` (demonstrated via the identical F20 structure) — an internal inconsistency in the candidate's owner-run diagnostic, and a by-construction failure of the proposed acceptance criterion "no regression on baseline-correct-and-unique cases".

**H3 — Value-based canonical key collapses distinct bindings when quantities repeat.**
F06: quantities [5,5]; `sub(q0,q1)` and `sub(q1,q0)` are two distinct slot bindings (direction reversal) but freeze identically (bound values equal) → `distinct=1` → `unique`. The docstring claims dedup by "same quantity-to-role binding", but roles are lost when values repeat: the key uses bound **values**, not slot identity. Direction reversal becomes invisible to dedup exactly when quantities repeat.

### MEDIUM

**M1 — One malformed candidate aborts the entire batch (no dict-level error isolation).**
F18: a candidate dict missing `tokens` raises `KeyError('tokens')` out of `evaluate_all_candidates`; in a mixed set [valid, malformed] the **valid candidate's result is lost** — the whole call raises. Contrast: well-formed dicts with bad tokens ARE handled gracefully (parse-failure attempt recorded, F17/F18c). Parse/verification/execution-level errors are isolated; structural (dict-shape) errors are not.

**M2 — `order_invariant: true` is hardcoded unconditionally, including under budget exhaustion where content is order-dependent.**
F20/F21 content checks: at budget 3, different seeds evaluate disjoint candidate subsets; at budget 4 (F21) seed 11 finds 2 distinct keys while seed 101 finds 1 — same `unresolved_budget_exhausted` label, different result content, `order_invariant_flag=true` in every row. The classification **label** is order-stable (always `unresolved_budget_exhausted` when exhausted); the **content** (attempts, distinct counts, first_ranks) is not. The unconditional flag and note overclaim. (When budget suffices, label+answer-set invariance held 8/8 in F22 — the core claim is genuinely true in that regime.)

**M3 — Certification contract enforces less than documented (two holes).**
C02: a **single** `supported` claim of one type → `certified`. The documented rule is "all required claim types supported", but no required-claim-type enumeration exists in the schema, so partial evidence certifies. C08: provenance containing only `independent_of_candidate: true` (no `source`/`derivation`/`evidence_type`, all listed in `provenance_schema`) → `certified`; only the independence flag is validated. Positive controls work: candidate-as-own-evidence rejected (C05), missing fields (C06), invalid status (C07), contradicted blocks (C03), unknown abstains (C04), empty abstains (C01).

**M4 — `first_passing_was_order_artifact` mislabels.**
F23: order_b's first-passing answer was **5 = ground truth (correct)**, yet flagged `first_passing_was_order_artifact=true`; the budget-exhausted variant (classification `unresolved_budget_exhausted`) is also flagged true. The flag actually means "classification != unique", conflating ambiguity, exhaustion, and genuine order artifacts. Additionally, `compare_with_first_passing` runs `recover_and_execute` **unbounded** — the parent API has no budget parameter; only the invariant arm is bounded.

### LOW / INFO

**L1 — Confidence ignored:** F24 — a candidate with confidence 0.01 is accepted as a passing interpretation; `evaluate_all_candidates` applies no threshold (the 0.8 threshold lives downstream in `slotmodel151`). Consumers must apply their own gating.
**L2 — Exhaustion discards classification-level information:** F21 budget 4 found a unique passing key but reports `unresolved_budget_exhausted` (raw `distinct_passing` data is retained; the classification is fail-closed). Defensible, but should be reported as "unique-so-far, unresolved" rather than bare unresolved.
**L3 — No HRL invocation anywhere in the call path.** Import chain (verified at runtime via module provenance): `semantic_certification151b` → `quantities151`, `slot_runtime151` → `math_runtime149b`. No HRL/Frontier/associative/epistemic module is called. "Downstream of HRL/planning, never vetoes" is architectural positioning, not wired integration; **retention of full HRL cannot be claimed** from this module, and this review makes no such claim.
**L4 — Report inconsistencies:** README owner-run command references a nonexistent virtual environment; remotes unset; run.py diagnostic note vs actual behavior (H2).

### Verified strengths (positive findings)

Exact-duplicate dedup works (F02: 2 identical candidates → 1 interpretation, `unique`); genuine inequivalent passing pairs detected as `ambiguous` (F03); all structural error paths graceful and correctly classified `none` (F12 improper fraction, F13 division-by-zero with rollback recorded, F14 slot-out-of-range, F15 insufficient-distinct, F16 uncovered signature, F17 unsupported op, F19 empty set); budget boundary exact (budget == count → not exhausted; count−1 → exhausted, F20); multistep composition, number words, exact division, valid frac_of all certified correctly (F07, F08, F10, F11); distractor case honestly abstains (F09, 3 distinct → ambiguous); label-level permutation invariance holds when budget suffices (F22 8/8) while the baseline flips (negative control passed); all three module selfchecks pass (F25); candidate never treats itself as evidence (C05 guard works); absence of evidence → unknown, never contradicted (C01).

## 5. Tested vs NOT_RUN / BLOCKED (distinct classifications)

| Path | Status |
|---|---|
| 33 independent functional cases × 2 runs | **EXECUTED** (33/33 OK both runs) |
| Owner-run `NEXUS-151B/run.py` | **NOT_RUN** — advertised virtual environment missing (would fail at launch); also writes into the fork, out of scope. Dependencies verified by inspection only |
| Upstream official tests, sealed exams, training, grader, scoring | **NOT_RUN** — prohibited; not accessed; no answers read; no integrity gate bypassed; no weights changed |
| Neural candidate generation arm | **BLOCKED** — `slot151.pt` LFS pointer unfetched; no checkpoint, no fabricated substitutes |
| Semantic evidence arm | **BLOCKED** — no native provider exists; schema-only interface tests executed instead (labeled `schema_only`) |
| Phase 12 fixture regression | **NOT_RUN** — Phase 12 fixtures not read; all fixtures fresh |
| Integrated HRL/native competency retention | **BLOCKED/not claimable** — HRL not in the evaluated call path (L3); only structural selfchecks executed (F25), labeled as such |
| RAM measurement | **NOT_RUN** — not instrumented (no new dependencies); wall-clock recorded instead |

## 6. Recommendation (before any PR)

**Do not promote NEXUS-151B as-is.** It is correctly labeled by its own author as a historical baseline diagnostic, and this review's independent evidence supports that: the order-invariant comparison genuinely delivers label-level order invariance when budget suffices and honest abstention on ambiguity, but (a) `unique` is not semantic certification and demonstrably false-accepts (H1), (b) canonicalization both inflates ambiguity (H2) and collapses real distinctions (H3), (c) robustness and contract-enforcement holes exist (M1, M3), and (d) output flags overclaim (M2, M4).

**Proposed minimal fixes for a versioned NEXUS-151C (proposal only — NEXUS-151B was not edited; owner alignment required per the versioning protocol):**
1. Canonical key: include slot identity (or normalize commutative ops) so H2/H3 are resolved explicitly — decide and document whether `add(q0,q1)`≡`add(q1,q0)` and how repeated values bind roles.
2. Per-candidate try/except around dict access in `evaluate_all_candidates` (M1).
3. Make `order_invariant` conditional on `not budget_exhausted`; report "unique-so-far" under exhaustion (M2, L2).
4. Enumerate required claim types and validate provenance sub-fields in `check_certification_contract` (M3).
5. Fix `first_passing_was_order_artifact` semantics (M4); add a budget parameter to the first-passing arm or document it as unbounded.
6. Add optional confidence threshold parameter (L1); fix run.py diagnostic notes and the README venv reference (H2, L4).

**Match to the maintainer's (Dragon's) recent position:** consistent. The maintainer reports newer unpublished NEXUS-163AR1 (233/233 dev, 271/271 sealed given correct structured semantic specification; natural language worse) as unverified, and treats NEXUS-151B as a historical baseline, not the latest architecture and not a promotion candidate. This review independently confirms 151B's structural path is diagnostic-grade (88.9% precision on unique in a 9-case fresh subset, with a demonstrated false-accept mode and no runtime semantic grounding) and provides no evidence that would support promotion; nothing here duplicates or assumes the unpublished 163AR1 changes.

## 7. Artifacts (private, local only)

| Path | Content |
|---|---|
| `phase13b/PHASE13F-INDEPENDENT-FUNCTIONAL-REVIEW.md` | this report |
| `…\fixtures\phase13f_fixtures.json` | 33 fresh cases + independent ground truth (sha256 `6adc1c7f…`, manifest v2) |
| `…\harness\phase13f_harness.py` | evaluator (sha256 `06b86317…`, manifest v2) |
| `…\manifest\test_manifest.json` / `test_manifest_v2.json` | frozen pre-execution SHA256 manifests (v1 run1, v2 run2) |
| `…\output\run1\phase13f_results.json` + `phase13f_evidence.jsonl` | run1 full results + per-case evidence records |
| `…\output\run2\phase13f_results.json` + `phase13f_evidence.jsonl` | run2 (primary) full results + evidence |

**Public-draft sanitization scan (original authoring note):** no usernames/identity residuals in source files (scanned). Machine-specific absolute paths appeared in README, this report, and `output/*` (environment + module provenance); they have been stripped or generalized in this published copy — see `../SANITIZATION-AND-PROVENANCE.md` for the original-to-published hash mapping. Fork identity (tire0011/DragOOneD01) appears only where provenance requires it.

## 8. Outcome statement

**Outcome: PARTIAL.** Process exit 0; 33/33 cases executed successfully in two deterministic runs. Functional verdict on the candidate: the implemented order-invariant comparison works within its narrow documented contract (label-level invariance when budget suffices, exact-duplicate dedup, graceful structural error handling, honest abstention) — verified independently — but carries high-severity canonicalization flaws (H2, H3), a demonstrated false-accept mode for `unique` (H1), batch-abort robustness and contract-enforcement holes (M1, M3), and overclaiming output flags (M2, M4). Semantic certification remains BLOCKED (design-only schema, correctly labeled by the author). Owner-run, official, sealed, training, grading and neural paths remain NOT_RUN/BLOCKED as listed in §5. No candidate, parent, prior-worktree, or git state was modified; no pushes, comments, PRs, commits, or DCO signoff were made.

**Mailbox protocol:** no documented structured job-result protocol was found (searched local workspace directories — only maintenance scripts exist; job `job-9cbe2f7b7bb8` referenced in the tasking could not be located locally). Per instruction, no protocol was invented; the explicit outcome labels above (PASS/PARTIAL/FAIL/BLOCKED distinct from process exit) are provided as requested in the tasking itself.
