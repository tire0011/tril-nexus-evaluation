# Phase 13C — Independent functional review of NEXUS-151C (EXECUTED)

> Publication note (added 2026-12-31): published under `phase13c/` on branch
> `research/phase13-publication` of `tire0011/tril-nexus-evaluation`. Absolute
> local machine paths are generalized in this copy; original private hashes
> are preserved in `../SANITIZATION-AND-PROVENANCE.md`. Holdout fixtures are
> byte-identical to the executed originals; harness, regression adaptation,
> manifests and output JSONs differ only in generalized path strings.

**Outcome: BOUNDED_PASS (structural robustness fixes verified); semantic certification remains BLOCKED/UNKNOWN by design**
**Date:** 2026-12-31 · **Evaluator repo:** `phase13c/` in `tire0011/tril-nexus-evaluation` (MIT, original material only)
**Evaluated candidate:** `NEXUS-151C/semantic_certification151c.py` sha256 `e4d74ece5f1c204eb99d0fdeda20b9df9b288fe0b0143f291b9bffdfaf5d5f57` in fork `tire0011/TRIL-Nexus` checkout, branch `research/semantic-grounding` (AGPL-3.0-only, imported in place read-only; no AGPL code copied into this repo)
**Baseline contrasts:** NEXUS-151B `semantic_certification151b.py` sha256 `a488c20b…` (unchanged) and NEXUS-151 parent `slot_runtime151.recover_and_execute`
**Base verified:** HEAD = `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` = upstream `DragOOneD01/TRIL-Nexus` main HEAD (re-verified via GitHub API at authoring time; no newer upstream revision exists — the earlier web-search claim of a newer commit was inaccurate). Git status before and after: exactly the 5 staged `NEXUS-151B/*` files (unchanged) plus untracked new `NEXUS-151C/`; zero modifications; no remotes; no `__pycache__`/`.pyc` written into the fork.

---

## 1. What was executed

- **Harness:** `harness/phase13c_harness.py` (sha256 `d8ed2d25…` executed original, frozen in manifest v3; published copy generalized — see publication note), any Python 3.10+ interpreter (verified with Python 3.14.0), stdlib only, CPU only. Each of 74 cases ran in a worker **subprocess with 60 s hard wall-clock timeout**; bytecode writes disabled three ways (`-B`, `PYTHONDONTWRITEBYTECODE=1`, `sys.dont_write_bytecode`). Candidate sets bounded by construction (≤ 8 candidates), bounding CPU per worker.
- **Suites:**
  - **Holdout (41 fresh cases):** `fixtures/phase13c_holdout_fixtures.json` (sha256 `b3221dae…`), authored and SHA-256-frozen **before any NEXUS-151C code existed** (manifest v1), covering every H/M/L finding with positive and negative controls.
  - **Regression (33 cases):** the Phase 13B cases read from `phase13b/fixtures/phase13f_fixtures.json` in this repository (published location; originally read in place from the private Phase 13B review workspace, sha256 `6adc1c7f…`, read-only, untouched), with adapted expectations in `fixtures/phase13b_regression_adaptation.json` (executed-original sha256 `09838d10…`; published copy generalized — see publication note), each adaptation justified per case against the explicit 151C contract.
- **Arms per case:** `c151c` (NEXUS-151C), `c151b` (NEXUS-151B baseline candidate), `parent_first` (NEXUS-151 first-passing). Headline results come from the ACTUAL functions imported in place — no mocks. Contract probes are labeled `schema_only` (synthetic claims = interface conformance tests, not native evidence).
- **Runs:** formal `output/run1` and `output/run2` against frozen manifest v3: **74/74 workers OK both runs; 475/475 expectation checks matched both runs (289 holdout + 186 regression); run1 and run2 results byte-identical modulo timestamps/durations (deterministic reproduction verified)**. Total wall ≈ 17–31 s per run.
- **Instrument corrections (fully documented in manifest v1→v2→v3):** one pre-run evaluator arithmetic error (H17: −2 not 2) and, after a preserved pre-correction run (`output/run0-precorrection`), one harness bug (unhashable content-check signature crashing the H18 worker) plus one evaluator expectation-semantics error (H17 `c151b.answer_sets` only). **No 151C-arm expectation was ever altered, no holdout question/candidate/ground-truth content changed, and no candidate code was modified.** All 258 evaluable 151C-arm expectations matched even in the pre-correction run.

**One-line reproduction (PowerShell):**
```
Set-Location phase13c; $env:PYTHONDONTWRITEBYTECODE="1"; $env:PHASE13C_FORK_ROOT="<FORK_CHECKOUT>"; & python -B harness\phase13c_harness.py --manifest manifest\phase13c_manifest_v3.json --out output\run1
```
(Run twice with `--out output\run1` / `output\run2` to confirm determinism.)

## 2. Headline metrics (run2 = run1, n=35 standard cases across both suites, denominators explicit)

| Metric | NEXUS-151C | NEXUS-151B (baseline) |
|---|---|---|
| Classification distribution | unique 20, ambiguous 7, none 8 | unique 18, ambiguous 9, none 8 |
| Structural precision on unique-with-GT | 18/20 = 90.0% | 16/18 = 88.9% |
| Structural false accepts | 2/20 (H02, F04 — both intentional H1 probes) | 2/18 (same cases) |
| **Semantic certifications issued** | **0** (semantic outcome always UNKNOWN) | n/a (151B had no separation; its `unique` was consumable as certification) |
| Permutation stability (3 matched cases × 8 seeds) | 3/3 stable | 3/3 stable |
| Parent first-passing stability (negative control) | 0/3 stable (answers flip) — harness detects order-dependence | same |
| Module selfchecks (H41/F25) | quantities151, slot_runtime151, math_runtime149b, 151B, 151C: all `all_ok=true` | same |
| Expectation checks | 475/475 matched | (arms evaluated within same cases) |

The two structural false accepts (H02, F04) are the **demonstrated H1 mode**: a structurally unique but semantically wrong interpretation. In 151C these are reported as `structural_classification=unique` + `conditional_output` (labeled `conditional_provisional_not_semantically_certified`) + `semantic_certification.status=unknown, certified=false` — counted honestly as structural false accepts, and **never presented as semantic certification**. Semantic coverage is 0 because no evidence producer exists — this is not "100% accuracy"; it is honest UNKNOWN.

## 3. Fix verification (all demonstrated functionally, run2 evidence, with 151B baseline contrast)

| Finding | Fix | Demonstrating cases (151C vs 151B observed) |
|---|---|---|
| H1 uniqueness ≠ semantic certification | Output separates structural classification / conditional output / semantic certification (always UNKNOWN) | H02, F04: `semantic_status=unknown`, `semantic_certified=false`, conditional labeled; `semantic_certified_count_c151c=0` across all 74 cases |
| H2 commutative blindness | Canonical key = normalized slot tree; add/mul operand order normalized (recursive); sub/div/frac_of order-preserved | H03, H04, F05: 151C unique/1 vs 151B ambiguous/2; H05 multistep commuted: 151C unique/1 vs 151B ambiguous/2; H17: 151C 2 distinct keys vs 151B 3 |
| H2 guards | sub/div direction preserved; same-output different ops never collapse; key never uses answers | H06 (answers −5 vs 5, distinct=2), H07, H08 (add vs mul both = 4, distinct=2) |
| H3 value-collapse | Slot identity preserved in key; exact duplicates dedup with equivalent-rank provenance | H09, F06: [5,5] sub direction reversal → 151C ambiguous/2 vs 151B unique/1 (collapse reproduced as contrast); H11, F02: duplicates dedup, provenance retained |
| M1 batch abort | Per-candidate isolation with reason metadata; batch-level integrity errors raise visibly | H23, H24, F18: mixed valid+malformed → 151C no raise, valid results preserved, `candidate_error_count=1` vs 151B KeyError/TypeError; H25: covered=None/quantities=None/bad budget → 151C raises TypeError/ValueError upfront (negative control) |
| M2 false invariance claim | `order_invariant` true ONLY when enumeration completed; exact completion detection; partial evidence retained | H18, F20: budget==count → complete, `order_invariant=true`, distinct=6 (151B: 8, flag hardcoded true even at budget 0); budget<count → `unresolved_budget_exhausted`, `order_invariant=false`, `partial_classification` retained; content varies across seeds while label stable; H19: budget>count not exhausted, evaluations=2; H20/H21/H22/F21: empty set complete, budget 0 exhausted, duplicates consume budget with unique-so-far retained |
| M3 contract holes | Required claim types + full provenance + scope + conflict/duplicate handling | H26, C02: single full-provenance claim → 151C `abstain_unknown` (missing types listed) vs 151B `certified`; H27, C08: bare provenance → 151C `invalid_schema` vs 151B `certified`; H28: complete set → `contract_satisfied` labeled interface-only; H31: conflict → `blocked_by_conflict` (151B: `blocked_by_contradiction`); H32: duplicates dedup+noted; H33–H37: candidate-derived/missing/invalid-status/empty-scope/empty all correct |
| M4 mislabeled artifact flag | Field removed; factual fields only | H39, F23: 151C `has_artifact_flag_any=false` (order_a first=13, order_b first=5=GT recorded factually) vs 151B flag true even when first answer correct and under exhaustion |
| L1 confidence ignored | Optional `min_confidence` (default None = 151B behavior) | H40: default unique/8; with threshold 0.5 → none, evaluations=0, below_threshold_count=1 |
| L3 no HRL path | `hrl_integration='not_wired'` in every result; documented connection points | Import chain verified at runtime via module provenance: 151C → quantities151/slot_runtime151 → math_runtime149b (NEXUS-149BR1 copy `a0decd4b…` confirmed loaded); no HRL module present; no integration claimed |
| L4 docs | Accurate requirements; corrected run.py notes | 151C README states Python 3.10+ stdlib, no venv (the previously advertised local virtual environment was absent in the workspace, confirmed); 151B itself untouched per versioning protocol |

## 4. Verified strengths retained (regression)

Exact-duplicate dedup (F02, H11); genuine inequivalent pairs detected (F03, H06–H08); all structural error paths graceful and classified `none` (F12–F17, H13); multistep composition, number words, exact division, valid frac_of correct (F07, F08, F10, F11, H12, H14, H15); distractor abstention (F09); label-level permutation invariance when budget suffices (F22, H16, H17 — 8/8 seeds stable) while the parent baseline flips (negative control passed in all 3 permutation cases); budget boundary exactness (F20, H18, H19); memorization gate intact (F16); module selfchecks all pass (F25, H41).

## 5. Tested vs NOT_RUN / BLOCKED

| Path | Status |
|---|---|
| 74 independent cases (41 holdout + 33 regression) × 2 deterministic runs, 3 arms | **EXECUTED** — 74/74 OK, 475/475 expectations matched both runs |
| NEXUS-151C module selfcheck | **EXECUTED** (within H41/F25 workers) — all checks true |
| Owner-run `NEXUS-151C/run.py` | **NOT_RUN** — writes into the fork; out of independent-evaluator scope; command provided in 151C README (requirements verified accurate: stdlib-only Python 3.10+) |
| Upstream official tests, sealed exams, training, grader, scoring | **NOT_RUN** — prohibited; not accessed; no answer keys read |
| Neural candidate generation arm | **BLOCKED** — `slot151.pt` LFS pointer unfetched; no checkpoint, no substitutes |
| Semantic evidence arm (runtime) | **BLOCKED** — no native provider exists; runtime semantic outcome UNKNOWN by design; contract probes executed as labeled `schema_only` interface-conformance tests only |
| Integrated HRL/native competency retention | **BLOCKED/not claimable** — HRL not in call path (L3); structural selfchecks only, labeled as such |
| Correct claim-set via real trusted pathway | **BLOCKED** — no real trusted pathway exists to prove; H28 exercised the interface with synthetic claims, labeled as such |
| RAM measurement | **NOT_RUN** — not instrumented (no new dependencies); wall-clock per case recorded |

## 6. Known limitations (honest)

1. **Structural uniqueness still does not imply semantic correctness** — the conditional output can be wrong (H02/F04 mode, 2/20 = 10% structural false-accept rate on unique-with-GT in this small fresh set). It is labeled conditional and the semantic outcome is UNKNOWN; this is the irreducible gap until a native evidence provider exists.
2. **The contract validator cannot detect forged provenance** (H38 demonstrated: a provider claiming independence while deriving from the candidate passes structural validation). No trust oracle was invented; provider trust remains a maintainer decision.
3. **Commutative normalization is documented for add/mul only**; whether operand order carries discourse role in specific language contexts is a semantic question reserved for a future authorized provider. Structural equivalence ≠ semantic equivalence.
4. **Staleness of evidence is not automatable** without provider-supplied timestamps.
5. **Parent first-passing arm is unbounded** (parent API has no budget parameter) — documented in 151C output.
6. Small fresh sample (35 standard cases); precision figures are indicative, not statistical proof.
7. Applicability limited to the historical NEXUS-151/151B/151C lineage at base `d4a53b14`; **no claims about the unpublished NEXUS-163AR1 architecture** (Dragon reports strong structured-spec results there; natural-language gap acknowledged). Nothing here duplicates or assumes those unpublished changes.

## 7. Integrity verification (before/after)

- All protected file SHA-256 identical before and after all runs: 151B (5 files, incl. `semantic_certification151b.py` `a488c20b…`), 151 (`quantities151.py` `0e51a929…`, `slot_runtime151.py` `8a215588…`, `slotmodel151.py`, `nlsynth151.py`, `run.py`), 151A (`audit151.py` `cb52a469…`).
- Git: HEAD unchanged `d4a53b14…`; staged 151B state exactly as before (5 files, `A` status); new `NEXUS-151C/` untracked (5 new files only); zero modifications; no remotes; no `__pycache__`/`.pyc` in the fork.
- Phase 13B review directory read-only throughout (fixtures hash re-verified `6adc1c7f…` at every run startup).
- New files: fork `NEXUS-151C/{semantic_certification151c.py, run.py, README.md, IMPLEMENTATION_REPORT.md, AGENTS.md}`; eval dir `harness/phase13c_harness.py`, `fixtures/*`, `manifest/*` (v1/v2/v3), `output/run0-precorrection`, `output/run1`, `output/run2`, this report, LICENSE, README.

## 8. Recommendation and follow-up for Dragon

1. **The tested reusable mechanism is the structural robustness layer**: slot-identity canonical keys with documented commutative normalization, exact completion detection with fail-closed exhaustion, per-candidate error isolation, and strict structural/semantic output separation. These are portable contract patterns, independent of the 151 lineage's specifics.
2. **Share as portable contract, not as promotion**: provide Dragon the failure/fix table (§3) and the harness design; request updated source/checkpoint/provenance for 163AR1 if he wants these contract checks adapted to the new architecture. Align before any PR; no public changes, no DCO signing made here.
3. **Do not promote 151C as a semantic system**: semantic certification remains BLOCKED (no native evidence provider). The honest deliverable is structural robustness + an explicitly UNKNOWN semantic outcome.
4. **Do not add a standalone semantic reasoning system** to fill the gap (per tasking and AGENTS.md rule 7); the evidence pathway needs maintainer design authorization and available artifacts.
5. If any fundamental change is required to wire a real evidence provider, stop at the tested structural mechanism and escalate to the maintainer.

## 9. Artifacts

| Path | Content |
|---|---|
| `phase13c/PHASE13C-INDEPENDENT-FUNCTIONAL-REVIEW.md` | this report |
| `…\harness\phase13c_harness.py` | evaluator (executed-original sha256 `d8ed2d25…`, manifest v3; published copy generalized) |
| `…\fixtures\phase13c_holdout_fixtures.json` | 41 fresh holdout cases (sha256 `b3221dae…`, byte-identical) |
| `…\fixtures\phase13b_regression_adaptation.json` | 33 adapted regression expectations (executed-original sha256 `09838d10…`; published copy generalized) |
| `…\manifest\phase13c_manifest.json` / `_v2` / `_v3` | frozen pre-execution SHA-256 manifests with documented corrections (recorded hashes unchanged; external-input key generalized) |
| `…\output\run0-precorrection\` | preserved pre-correction instrument-debugging run |
| `…\output\run1\`, `…\output\run2\` | formal results JSON + evidence JSONL (identical modulo timestamps; path strings generalized) |
| fork `tire0011/TRIL-Nexus` branch `research/semantic-grounding`, `NEXUS-151C/` | candidate source + docs (AGPL-3.0-only, SPDX in source) |

**Sanitization note (original authoring note, updated for publication):** machine-specific absolute paths appeared in this report, README, and outputs; they have been stripped or generalized in this published copy — see `../SANITIZATION-AND-PROVENANCE.md` for the original-to-published hash mapping.

## 10. Outcome statement

**Outcome: BOUNDED_PASS for the structural robustness fixes; semantic certification BLOCKED/UNKNOWN by design.** All ten Phase 13B findings (H1–H3, M1–M4, L1, L3, L4) were fixed in the new versioned NEXUS-151C and **independently verified functionally**: 74 cases × 2 deterministic runs × 3 arms, 475/475 frozen expectations matched, every fix demonstrated with the 151B baseline contrast reproducing the original defect, negative controls passed (parent order-instability detected; batch-integrity errors still visible; evaluator tamper check via manifest hash verification passed at every startup). Zero semantic certifications were issued (correct behavior — no evidence provider exists). Prior work (151B, 151, 151A, Phase 13B review directory, git state) verified byte-for-byte intact. No push, PR, public comment, commit, or DCO signoff was made. Owner-run and official/sealed/training paths remain NOT_RUN/BLOCKED as listed in §5. No claim of native semantic learning, HRL integration, or NEXUS-163AR1 behavior is made.
