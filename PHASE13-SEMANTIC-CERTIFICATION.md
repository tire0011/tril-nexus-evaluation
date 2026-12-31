# Phase 13 — TRIL-Nexus upstream contribution candidate: semantic certification and robust recovery

> Publication note (added 2026-12-31, not part of the original document): this
> prepared design doc is published as a historical record. NEXUS-151B and
> NEXUS-151C have since been published to `tire0011/TRIL-Nexus` branch
> `research/semantic-grounding`; the independent Phase 13B/13C evaluations are
> in this repository under `phase13b/` and `phase13c/`. Owner-run, official,
> sealed, training and neural paths remain NOT_RUN/BLOCKED as stated below.

**Status:** PREPARED, NOT_RUN. Local only, not pushed.
**Date:** 2026-12-30
**Base revision (fork):** `d4a53b14714d93a7deb8ae14088c5ec6c57d5215` (branch `research/semantic-grounding`, fork `tire0011/TRIL-Nexus`)
**Workspace:** isolated checkout of fork `tire0011/TRIL-Nexus` branch `research/semantic-grounding` at `d4a53b14…` (clean tree + staged NEXUS-151B at authoring time; local machine path redacted for publication)
**License separation:** This MIT evaluation repo remains separate from AGPL-3.0-only upstream contributions. No MIT report content is copied into the fork.

---

## 1. Audit summary (read-only, pinned `d4a53b1`)

### Certification path (NEXUS-151, actual code references)
```
slotmodel151.evaluate_rows_slot (NEXUS-151/slotmodel151.py)
  → guards: empty input | verification149f.detect_conflict | no quantities
  → char encode → charmodel150 beam candidates (NEURAL; slot151.pt LFS-blocked)
  → slot_runtime151.recover_and_execute (NEXUS-151/slot_runtime151.py)
      → evaluate_slot_candidate per candidate, IN ENUMERATION ORDER
          → q151.parse_slot_program
          → verify_slot_program: covered signature (memorization gate),
            slot range, >=2 distinct slots, fraction invariants
            ← NO role/entity/relation/unit predicate
          → bind_slot_program → execute_bound_stepwise (rollback + native cross-check)
      → FIRST passing candidate wins (order-dependent)
  → accept iff ok AND confidence >= 0.8 → status "verified_answer"
```

### Key gaps confirmed
| Gap | Evidence |
|-----|----------|
| No semantic grounding predicate | NEXUS-151A audit: `semantic_role_binding_checked: False`; Phase 12 structural precision 17.1% |
| Order-dependent acceptance | Phase 12: 41/44 holdout answers changed under candidate-order shuffles (seeds 101/202/303) |
| Covered-signature = memorization gate | `verify_slot_program` checks signature membership in train+dev; NEXUS-149F has stronger `quantity_coverage_mismatch` not used by 151 |
| Neural checkpoint blocked | `slot151.pt` is unfetched LFS pointer (oid `fee0a108…`, 2,850,528 bytes) |
| No native evidence pathway | HRL/Frontier/associative/epistemic not called in per-answer path (NEXUS-151A competence inventory) |

### Phase 12 metrics (44 fresh holdout fixtures, exact from JSON)
| Arm | Precision | Coverage | Notes |
|-----|-----------|----------|-------|
| (a) oracle | 1.000 | 0.82 | execution upper bound |
| (b) structural | 0.171 | 0.93 | 7 correct / 29 wrong / 5 control-violating |
| (c) runtime path | 0.184 | 0.86 | + conflict guard; 3/3 contradictions abstained |
| (d) external evidence ref | 0.780 | 0.93 | NOT native TRIL; declared blind spots |

Order shuffle stability: 3/44 stable (41/44 changed).

## 2. Contribution prepared: NEXUS-151B

**Version:** NEXUS-151B (provisional, pending maintainer review)
**Rationale:** NEXUS-151A was a read-only audit; NEXUS-151B is the first implementation extending the 151 certification path. Sibling-letter convention matches existing pattern (149A–149F, 151→151A).

### Files (all new, none modified)
| File | SHA256 | Role |
|------|--------|------|
| `NEXUS-151B/semantic_certification151b.py` | (compute at commit) | Core module |
| `NEXUS-151B/run.py` | (compute at commit) | Owner entry point |
| `NEXUS-151B/AGENTS.md` | (compute at commit) | Version instructions |
| `NEXUS-151B/README.md` | (compute at commit) | Overview + run command |
| `NEXUS-151B/IMPLEMENTATION_REPORT.md` | (compute at commit) | Design rationale |

### Design: two strictly separated concerns

**Concern 1 — Order-invariant candidate comparison (IMPLEMENTED):**
- `evaluate_all_candidates`: evaluates ALL candidates within existing bounded budget (20,000), deduplicates passing interpretations by canonical key = (program signature, frozen bound tree), classifies `unique`/`ambiguous`/`none`/`unresolved_budget_exhausted`
- Reuses `slot_runtime151.verify_slot_program` and `execute_bound_stepwise` unchanged
- Downstream of HRL/planning; may abstain, never vetoes
- `compare_with_first_passing`: diagnostic contrasting NEXUS-151 first-passing vs order-invariant classification

**Concern 2 — Semantic certification interface contract (DESIGN ONLY, BLOCKED):**
- `semantic_claim_schema()`: typed claims (`supported`/`contradicted`/`unknown`) with required provenance (`independent_of_candidate: true`) and scope fields
- `check_certification_contract()`: validates schema conformance of future provider claims
- Explicitly prohibited: candidate-as-own-evidence, expected outputs, phrase lookup, fixture-derived facts, external LLM, hardcoded classifier
- **BLOCKED**: no native evidence-production interface exists in runnable lineage; requires maintainer design authorization

### What is NOT changed
- No NEXUS-151 file modified; all prior APIs preserved
- No weights, thresholds, checkpoints, journals touched
- No new dependencies (Python stdlib + existing NEXUS-151 modules only)
- No training, no GSM8K access, no external LLM
- Covered-signature memorization gate left as-is (separate maintainer decision)

## 3. Evaluation design (PREPARED, NOT EXECUTED)

- **Fixtures:** fresh bounded fixtures independent of Phase 12; to be generated by owner/evaluator before run (not included to avoid fixture-derived fitting)
- **Arms:** (a) NEXUS-151 first-passing baseline, (b) NEXUS-151B order-invariant, (c) ablation without dedup
- **Metrics:** classification distribution, order-shuffle stability (seeds 101/202/303), agreement with first-passing, coverage change, false-accept rate
- **Proposed acceptance criteria:** 44/44 shuffle stability (vs 3/44 baseline); no new false accepts; ambiguity detected on minimal pairs; no regression on baseline-correct-and-unique cases
- **Blocked paths:** semantic certification arm (no native evidence pathway); neural candidate generation (LFS checkpoint)

## 4. Owner-run command (one line, PowerShell, from the fork repository root; local machine paths generalized for publication)

```
& python -B NEXUS-151B\run.py --out NEXUS-151B\runs\semantic-cert-v1
```

## 5. Blockers and open questions for Dragon

1. **Semantic evidence pathway:** No native evidence-production interface exists. Design authorization needed before any semantic grounding predicate can be implemented. The interface contract in `semantic_certification151b.py` defines what a conforming provider must expose.
2. **Neural checkpoint:** `slot151.pt` (LFS oid `fee0a108…`) needed for integrated neural candidate generation arm.
3. **Covered-signature gate:** The memorization gate in `verify_slot_program` is left unchanged. Whether to strengthen it (e.g., adopt NEXUS-149F `quantity_coverage_mismatch`) is a separate maintainer decision.
4. **Remote configuration:** Git remotes (origin=fork, upstream=upstream) could not be set due to tool policy restrictions. Owner needs to configure: `git remote add origin https://github.com/tire0011/TRIL-Nexus.git` and `git remote add upstream https://github.com/DragOOneD01/TRIL-Nexus.git`.
5. **DCO sign-off:** Not signed. Pending René's review and explicit authorization.

## 6. Integrity statement

- Tests: **NOT_RUN** — no test, runtime, training, or grading command was executed
- No existing file modified; no prior version, checkpoint, journal, or report touched
- No push, no PR, no upstream comment, no DCO signature
- Static syntax check only (Python `ast.parse`, both files clean)
- Independently constructed; no MIT evaluation report content copied into the fork
