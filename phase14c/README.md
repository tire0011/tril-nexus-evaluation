# Phase 14C — Educational contract v0.1 DRAFT — review bundle

Status: **DRAFT v0.1 (`0.1-draft`)** published on branch
`research/phase14-contract-review` for joint review with the maintainer (Dragos).
Review-only scope: no PR, no upstream changes, no public comments. Owner-run native
learner tests have **not** been performed; there is **no FCG/Babel learning result** and
none is claimed anywhere in this bundle.

## Contents

```
phase14c/
├── README.md                                  # this file
├── PHASE14C-EDUCATIONAL-CONTRACT-REVIEW.md    # review report (main document)
├── schemas/
│   ├── common.defs.json                       # envelope, ids, budgets, status taxonomy
│   └── ops/{reset,teach,observe,feedback,query,save,reload,inspect}.schema.json  (8 ops)
├── transport/mock_transport.py                # TEST TRANSPORT ONLY (not a learner)
├── fixtures/
│   ├── make_fixtures.py                       # deterministic, synthetic-only generator
│   ├── valid/     (8 request fixtures, one per op)
│   └── negative/  (15 negative controls)
├── tests/run_conformance.py                   # tier-separated conformance runner
├── repro/run-phase14c.sh                      # reproduction script (this layout)
├── results.json                               # machine-readable results (41/0/1 of 42)
├── evidence.jsonl                             # per-test evidence lines (42)
└── phase14b-reference/                        # Phase 14B public pilot reference
    ├── README.md                              # sanitized methodology/results + provenance
    ├── PHASE14B-PUBLIC-CURRICULUM-PILOT.md
    ├── make_pilot.py / test_pilot.py          # pilot generator + 6/6 guard tests
    └── manifest.json                          # pinned COGS commit, blob/sha256, held-out list
```

## Verified claims (reproduced 2026-12-31, deterministic byte-identical outputs)

- Phase 14C conformance: **41 pass, 0 fail, 1 skipped of 42** — 23 syntax-tier
  (8 valid accepted; 8 syntax-negative rejected; 7 lifecycle-negative syntax-valid as
  designed), 18 lifecycle-tier (mock-transport invariants), 1 learner-integrity SKIPPED
  (requires the native adapter; not supplied, not simulated).
- Phase 14B pilot guard tests re-verified: **6/6 PASS** (gold-access static + runtime
  guards, arm multiset equality + equal 280 exposure + legal order, item/annotation
  alignment, manifest hashes, and a dev-row-count/identity smoke check).
  **Review correction:** the sixth check assigns `back = A`; it does not independently
  reconstruct the logical form or reproduce Phase 14A conversion fidelity.

## Limitations (read before reviewing)

- The mock transport checks **lifecycle/protocol invariants** (replay, isolation,
  read-only query hash, save/reload identity, status taxonomy). Its outputs are
  deterministic placeholders by design; these tests are **not learner tests** and prove
  nothing about native TRIL cognition. Tier 3 (learner integrity) is SKIPPED.
- JSON Schema enforces structure only; it cannot detect semantic leakage inside allowed
  free-text fields (e.g. `negative/query_text_carries_gold.json` is syntax-valid and is
  caught only by the lifecycle tripwire / procedural review). See report §A.3.
- Schemas are a negotiable v0.1-draft proposal, not an accepted final API.
- Read-only query claim is scoped to the protocol/simulation layer only.
- Supervision in the Phase 14B pilot is **supervised semantic parsing** over public COGS
  train/dev (supplied `supplied_semantic_annotation`), not grounding and not
  interaction; order-control arms are generated and verified but require the owner-run
  native interface to execute.
- No held-out COGS `gen.tsv`/`test.tsv`/`gen_cases_to_paper_sections.json`, no exam gold,
  no answer keys, no sealed materials were read, staged, or published.

## Reproduce

```bash
# from the repository root (branch research/phase14-contract-review)
python3 phase14c/fixtures/make_fixtures.py     # 8 valid, 15 negative (deterministic)
python3 phase14c/tests/run_conformance.py       # 41 pass, 0 fail, 1 skipped; rewrites results.json/evidence.jsonl
# or: bash phase14c/repro/run-phase14c.sh
# Phase 14B reference (requires COGS train/dev, see phase14b-reference/README.md):
python3 phase14c/phase14b-reference/make_pilot.py && python3 phase14c/phase14b-reference/test_pilot.py  # 6/6
```

Requires Python 3 with `jsonschema` (4.25.1 used, Draft 2020-12) and `referencing`.

## Omissions (deliberate)

- Raw COGS `train.tsv`/`dev.tsv` and the generated 280-item arm files are **not**
  bundled; exact provenance, commit, blob/sha256 hashes, and regeneration commands are
  in `phase14b-reference/README.md` and `manifest.json`.
- Local research KB / journal artifacts are not dumped here; only the review report
  relevant to this draft is included.

## Attribution and licenses

- All Phase 14C artifacts are evaluator-original, published under the repository's
  MIT license (see top-level `LICENSE`). The separately obtained upstream
  TRIL-Nexus project is AGPL-3.0-only.
- COGS dataset: najoungkim/COGS @ `165a7b669eade971fa47bf568a2e51925360fed8`, MIT —
  referenced by provenance only, not redistributed (see THIRD-PARTY-NOTICES.md).
- Babel/FCG: external reference only (Apache-2.0), never a TRIL runtime component; no
  Babel execution or learning result is claimed.
- See top-level `THIRD-PARTY-NOTICES.md` for the full third-party attribution.
