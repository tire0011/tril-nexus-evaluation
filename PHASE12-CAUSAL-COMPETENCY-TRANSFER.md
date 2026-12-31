# Phase 12 — Causal competency transfer and verified derivation chunking (secondary)

**Status:** Gate 0 EXECUTED (source-scoped); **native chunking test BLOCKED** on interface
absence in the runnable lineages plus unavailable checkpoints. External prototype **proposed
but not implemented** (outstanding item, explicitly marked). Local only, not pushed.
**Tested revision:** `d4a53b1` (pinned read-only clone, clean).

## 1. Gate 0 — source and interface audit (executed)

Script: `experiment/PHASE12-SEMANTIC-GROUNDING-R1/phase12_gate0_audit.py`; output:
`output/gate0_audit.json`. Scoped to the runnable lineages inspected in Phase 12 A
(`nexus015g.py`, `NEXUS-151`, `NEXUS-149BR1`, `NEXUS-149D`, `NEXUS-149F`, `NEXUS-150`) plus the
root Academy modules mapped in Phase 11; 25 files scanned with exact file:line references for
chunk / macro-operator / memoization / derivation-trace / library-rewrite / persistence /
provenance patterns.

Gate 0 answers (evidence S = direct source inspection):

| Gate 0 question | Answer |
|---|---|
| Native execution/trace interface | **Found**: `nexus015g.py` solver keeps `self.trace` + `self.cache` (memoization); `slot_runtime151.execute_bound_stepwise` returns a stepwise rollback trace |
| Chunk construction from a verified trace | **Not found**: every "chunk" hit in the scanned files is a tensor batch slice (`chunk = dev_src[start:start+batch_size]`), not Soar-style chunking; `Library.open`/`import_def` import trusted source definitions (import ≠ discovery) |
| Semantic equivalence interface for candidate procedures | **Not found** in the runnable lineages (Phase 12 arm (a) cross-checks execution against an external independent evaluator instead) |
| Persistence interface | Found (Library/serialization, JSON run artifacts); restart persistence verified only for specific components in earlier phases |
| Integrity/provenance gates | Found and left enabled/untouched (lineage hash checks, 149BR1 module pinning assertion, Engine `integrity()`) |
| Equivalent mechanism previously investigated | Yes: Phase 11 classified procedural learning/chunking as `external_diagnostic_harness` (Academy LGG is external Python); no Soar-like native chunk creation verified |

**Classification:** `missing_in_runnable_interfaces` (S) — **not** an architecture-wide absence
claim (sparse/LFS-limited clone; other lineages not executed; unfetched artifacts not
inspectable).

## 2. Decision

Per the Phase 11 proposal's Gate 0 rules: no equivalent native mechanism exists in the runnable
interfaces, so the native verified-derivation chunking test is **BLOCKED** on (a) interface
absence (no trace→chunk construction, no procedure-equivalence checker) and (b) unavailable
neural checkpoints (LFS pointers). The alternative revision-provenance experiment was not run
either: its prerequisites (integrated Journal/EvidenceMemory revision runtime with available
artifacts) are equally artifact-blocked in this clone, and Phase 11 already records NEXUS-142's
revision report as FAIL (M).

## 3. Concrete next step (proposed, NOT implemented — outstanding item)

A minimal **isolated external evaluation prototype** tied to the concrete, runnable
`slot_runtime151` interface, clearly labeled external/harness (no upstream changes):

1. **Acquisition:** from verified `execute_bound_stepwise` traces of train-split problems,
   extract a recurring typed subderivation (e.g., `mul(groups, per_group)` → group total) as a
   candidate chunk with a typed interface.
2. **Equivalence:** independent check on bounded holdout rebindings (no formal proof interface
   exists — report bounded holdouts only, per the proposal's own rule).
3. **Persistence:** JSON store with parent-trace provenance; cold reload in a fresh process.
4. **Reuse:** structurally different held-out compositions (the Phase 12 `comp_*` fixtures are
   already built for exactly this).
5. **Ablations (preregistered):** full library vs dependency-closed removal of the relevant
   chunk vs sham (unrelated) removal vs exact-input memoization vs supplied primitive vs invalid
   chunk (must be rejected) vs restore. Same held-out specs, budgets, candidate search, and
   execution mechanism; measure acquisition cost, search steps, wall time, precision,
   invalidation.
6. **Causal claim rule:** claim transfer only if the preregistered ablation degrades new-task
   outcome/cost, sham does not, and restoration recovers it; avoid fixture design encoding the
   winner.

Estimated effort: small (reuses the Phase 12 fixture/world-model infrastructure); requires
owner approval before any patch proposal touches upstream interfaces.

## 4. Relationship to A

B was not forced to depend on A's success. A's findings sharpen B's design: the covered-
signature memorization gate and the absence of any procedure-level semantic equivalence check
(both measured in A) are exactly the interfaces a chunking mechanism would need, so the Gate 0
result and the A3 arm-(b2) diagnostic (gate inert under first-passing acceptance) jointly
motivate the proposal in §3 rather than contradicting it.

## 5. Reproducibility

`phase12_gate0_audit.py` (read-only grep audit, pinned revision asserted), output
`output/gate0_audit.json`; consolidated in `results/phase12-results.json` (`b_gate0`) and
`results/phase12-evidence.jsonl` record P12-E08. Runner: `scripts/15-run-phase12.ps1`.
