# Phase 14B — Public teaching-set pilot (COGS train/dev only)

Date: 2026-12-31 (UTC). Local-only, evaluator-original. **No gen/test or other exam
gold was accessed, created, or published.** Independent examination protocol only —
no secret test exists yet.

## 1. Inputs (pinned, license-verified)

| Input | Source | Integrity |
|---|---|---|
| `data/cogs_train.tsv` (24,155 rows) | najoungkim/COGS @ `165a7b66…`, MIT | git blob `eb101d5755415c4eea7071fb37d32ed56e610ef8` verified; sha256 in manifest |
| `data/cogs_dev.tsv` (3,000 rows) | same commit, MIT | git blob `a1b43fa194defad85fe8e3bbcfbae2f6d10e56ee` verified |
| `data/COGS-LICENSE`, `data/COGS-README.md` | same commit | captured for license/provenance |

Held out and never touched: `gen.tsv`, `test.tsv`, `gen_cases_to_paper_sections.json`
(enforced by runtime guard + static test, see §5).

## 2. What supervision this pilot offers (stated plainly)

- `pilot/out/items.jsonl` — the **observable evidence**: the surface sentence only
  (`observable` field), plus item id / competency label.
- `pilot/out/annotations.jsonl` — the **supplied semantic annotation**: the COGS
  logical form, explicitly tagged `"supervision": "supplied_semantic_annotation"`.
- Therefore the pilot offers **supervised semantic parsing** supervision over public
  COGS train data: paired (sentence → logical form) examples. It does **not** ground
  COGS in any environment, does **not** provide interaction/feedback evidence, and
  does **not** simulate native TRIL acquisition. COGS remains a supervised semantic
  parsing benchmark; turning it into grounding evidence would require a valid
  environment that does not exist yet.

## 3. Competency grouping (proposed, aligned with the Phase 14A DAG)

Deterministic, derived from each item's LF/surface; most complex construction wins:

| Stage | Competency | Train count | Selected |
|---|---|---|---|
| 0 | W1_intransitive | 1,637 | 40 |
| 1 | C2_transitive | 2,739 | 40 |
| 2 | C2_ditransitive | 5,348 | 40 |
| 3 | C2_passive | 5,531 | 40 |
| 4 | C1_pp_relation (nmod: in/on/beside) | 4,716 | 40 |
| 5 | C2_embedded_clause (ccomp/xcomp) | 3,481 | 40 |
| 6 | Q2_quantification | 703 | 40 |

Stages 0–6 form a legal prerequisite-respecting order (argument structure →
modification → embedding → quantification).

## 4. Arms and controls (pre-registered)

- **arm_curriculum**: the 280 items in stage order (`out/arm_curriculum.jsonl`).
- **arm_matched_shuffle**: the *identical multiset* shuffled with documented seed
  `20261231` (`out/arm_matched_shuffle.jsonl`) — the matched-order control.
- **Fixed equal exposure**: each arm exposes exactly the same 280 items, each once
  (exposure count = 280 per arm; asserted by test).
- `out/manifest.json` records: input blob SHAs + sha256, generator sha256, seeds,
  arm definitions, competency stats, supervision statement, and the list of
  never-accessed held-out files.

## 5. Tests (all passing, 6/6)

`pilot/test_pilot.py` —
1. generator source contains no gen/test data path outside the explicit guard list;
2. runtime guard refuses any input path matching gold patterns;
3. arms have identical item multisets, equal counts, no duplicate exposure,
   curriculum arm stage-monotonic, control arm actually reorders;
4. items ↔ annotations alignment (observable separate from annotation);
5. manifest hashes/blob SHAs recompute correctly;
6. dev-split row-count and identity smoke check (3000/3000). **Review correction:**
   test_pilot.py sets `back = A`, so this is not an independent conversion-fidelity
   test; the six-test pass count is preserved, but the sixth test has limited evidential value.

Reproduce:

```bash
cd phase14c/phase14b-reference  # from public review branch; place train/dev in ../data/
python3 make_pilot.py     # regenerate out/ + manifest
python3 test_pilot.py     # 6/6 PASS
```

## 6. Limitations and what must be agreed with Dragos

- The pilot is a **public teaching set + curriculum generator**, not a learner run:
  no TRIL-native arm executed (the native staged teaching interface — init/reset
  isolated learner memory, incremental teaching evidence, save/reload, raw English
  query with legitimately observable context, external scoring, no gold — was
  requested in Discussion #6 comment 20950691 and **has not been supplied yet**).
- Order-control arms are generated and verified, but running them requires that
  owner-run interface; nothing was simulated natively.
- English Profile remains the curricular breadth reference; COGS supplies
  systematic lexical/structural generalization items (train/dev only).
- R169-A/B remain immutable maintainer-reported results.
- The independent examination protocol (evaluator-only scoring, custody log,
  per-artifact SHA-256) is design-only; no secret test was created or published.
