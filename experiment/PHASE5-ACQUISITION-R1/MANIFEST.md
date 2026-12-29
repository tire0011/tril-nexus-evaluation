# PHASE5-ACQUISITION-R1 — version manifest

**Experiment:** Phase 5 — autonomous competency acquisition & continual learning.
**Version:** R1 (initial). **Date:** 2026-12-29.
**Upstream commit evaluated:** `91e14de5a00123b599ab3a6c4228b9351dd6d887` (read-only; not modified).
**Authorization:** read-only inference on SHA-256-verified checkpoints. No retraining, no external
LLM, no integrity-gate bypass. AI coding assistance (Mistral Vibe) used during development — disclosed.

## Central distinction
- **Native TRIL** formal VM (`nexus015g`) IMPORTS/EXECUTES pre-written procedures
  (`Library`/`import_def`/`study`) with provenance + abstention. It does **NOT** induce rules
  from I/O examples (no induce/synthesize/hypothesize in native code).
- **Adapter (this directory)** adds ONLY hypothesis generation + enumerate-and-test search +
  active-learning orchestration. Execution/branch-verification/abstention = native VM/Selector;
  persistence = native `mem` format with provenance fields.

## Contents
- `src/synthesis.py` — hypothesis space (distinct unary int->int procedures as native-VM AST +
  pure-Python equivalent), NativeEngine (native VM execution), PythonEngine (no-TRIL reference),
  `induce` (enumerate-and-test), `disagree_query` (active learning), `verify_holdout`,
  `acquire_into_mem` (native persistence), composition candidates + `induce_composition`.
- `src/scenarios.py` — frozen scenarios A (rule induction), C (composition), D (active
  learning/correction), E (scalability), persistence; hidden holdouts + negative controls.
- `run_phase5.py` — runner comparing A (native only) / B (native+adapter) / C (reference) /
  D (ablations); writes `phase5-results.json` / `phase5-evidence.jsonl`.
- `MANIFEST.md` — this file.

## Systems compared
- **A_native**: original native TRIL (VM+mem), no hypothesis generation. `A_induce` (examples
  only -> cannot acquire) and `A_import` (pre-written source -> native study() imports it).
- **B_adapter**: native VM/Selector/mem + minimal induction adapter.
- **C_reference**: pure-Python inducer (no TRIL), same hypothesis space + search.
- **D_ablation**: B without ambiguity handling; B with broken native Selector.

## Reproduce
`.\venv\Scripts\python.exe -B .\experiment\PHASE5-ACQUISITION-R1\run_phase5.py`
(or `.\scripts\06-run-phase5.ps1`)

## Key result
Native TRIL **cannot induce** competencies from examples (A_induce 0/5); its acquisition is
import-based. Native + minimal adapter **can** induce, verify on holdout, persist across
restarts, compose acquired procedures, detect ambiguity and request informative examples,
revise on correction, abstain on conflicting/unsupported evidence, and scale efficiently
(memory O(N), retrieval/acquisition ~O(1) at N=10/100/1000). The induction itself is
adapter-provided, not a native capability.
