# Phase 14B public pilot — methodology/results reference (sanitized)

Short reference for understanding the Phase 14C draft. Full local report:
`PHASE14B-PUBLIC-CURRICULUM-PILOT.md` (included, sanitized — contains no mailbox,
worker, or personal details). Raw Phase 14B session `results.json` is deliberately
**not** bundled (it contains an internal mailbox reference); the pilot-relevant results
are summarized here.

## What was done (2026-12-31, re-verified same day)

- Public teaching-set pilot over **COGS train/dev only**: 280 items = 40 per each of 7
  competency stages; two arms with identical multiset and equal exposure (280 each):
  curriculum (stage order) vs matched shuffle (seed `20261231`).
- Guard tests `test_pilot.py`: **6/6 PASS** on re-run — generator never references
  held-out paths, runtime guard blocks gold paths, arms equal multiset/exposure/legal
  order, items↔annotations alignment (observable vs supplied annotation), manifest
  hashes recompute, dev-row-count/identity smoke check (3,000 rows). **Review correction:**
  the sixth check compares an atom list with itself (`back = A`), so the 3,000/3,000
  count does not independently establish a conversion round trip. Five other tests
  address data preparation and guards.
- Supervision declared: observable = surface sentence; annotation = COGS logical form
  tagged `supplied_semantic_annotation`. This is **supervised semantic parsing**, not
  grounding, not interaction feedback, not native TRIL acquisition.

## Provenance (dataset not redistributed)

- Dataset: https://github.com/najoungkim/COGS @ commit
  `165a7b669eade971fa47bf568a2e51925360fed8`, license **MIT**.
- Download: `git clone https://github.com/najoungkim/COGS.git && git checkout 165a7b66…`,
  then place the two files at `phase14c/data/cogs_train.tsv` and
  `phase14c/data/cogs_dev.tsv` (the sibling `data/` directory relative to this folder).
- Integrity (pinned in `manifest.json`):
  - train: git blob sha1 `eb101d5755415c4eea7071fb37d32ed56e610ef8`, sha256
    `220b3804b562c0156ee986eff1bdd15c27e52142549362a64f57baf86e304c78`, 24,155 rows
  - dev: git blob sha1 `a1b43fa194defad85fe8e3bbcfbae2f6d10e56ee`, sha256
    `ab66388a309c7ac1ad210c781a6a0ce12281a9ef24619a12422a752cef61bc21`, 3,000 rows
- Held out and never accessed (enforced by guard + test): `data/gen.tsv`,
  `data/test.tsv`, `data/gen_cases_to_paper_sections.json`.

## Reproduce the 6/6

```bash
# from this folder, with data files in ../data/ (see above)
python3 make_pilot.py     # regenerates out/ + manifest.json (deterministic)
python3 test_pilot.py     # expect: 6/6 passed
```

## Omissions (deliberate)

- Raw COGS TSVs, `COGS-LICENSE`/`COGS-README.md` copies, and the generated
  `out/items.jsonl`, `out/annotations.jsonl`, `out/arm_curriculum.jsonl`,
  `out/arm_matched_shuffle.jsonl` are **not bundled** (regenerate with the commands
  above; all hashes in `manifest.json`). Only `manifest.json` is included.
- No native/learner run was executed in Phase 14B either; Babel/FCG execution remained
  blocked by owner approval policy (see Phase 14C report §C).
