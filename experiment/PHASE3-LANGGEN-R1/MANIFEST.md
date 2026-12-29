# PHASE3-LANGGEN-R1 — version manifest

**Experiment:** Phase 3 language generalization (inference-time mechanisms).
**Version:** R1 (initial). **Date:** 2026-12-28.
**Repo commit evaluated:** `91e14de5a00123b599ab3a6c4228b9351dd6d887` (read-only; not modified).
**Authorization:** read-only neural inference only (repo owner-run convention: "you are not allowed to run anything"). No retraining performed or required for the reported result.

## Contents
- `src/phase3_core.py` — Semantic Contract v2 structural validator (Variant C), dynamic entity-binding masker + pluggable-encoder parser (Variant B), variant entry points A/B/C/D. Gold never enters inference.
- `src/frozen_tests.py` — frozen independent test set (45 cases, 11 categories) with gold frames; `in_scope` flags mark out-of-contract cases.
- `run_phase3.py` — main runner: loads SHA-256-verified checkpoints via `harness/tril_loader.py`, evaluates all variants + deterministic baseline, writes `phase3-results.json` / `phase3-evidence.jsonl`.
- `augment_headline.py` — computes headline aggregate metrics into `phase3-results.json`.
- `MANIFEST.md` — this file.

## Immutability / integrity
- Upstream repo and checkpoints are read-only; every checkpoint SHA-256-verified against its committed sidecar before load (via `tril_loader`).
- No integrity gate bypassed; no mock substituted; no external LLM; no HLR/HRL backbone change.
- Frozen test set must not be edited between runs; any change requires a new version directory (R2, ...).

## Variants (same frozen NEXUS-115 parse checkpoint; only inference mechanism differs)
- A_original / A116R1_composed — stock parse (fixed-lexicon masking).
- B_dynamic — dynamic closed-class-exclusion masking + existing position pointer.
- B_oracle_diag — DIAGNOSTIC only (gold positions masked); proves root cause; not a realistic variant.
- C_constrained — stock parse + Contract v2 validator with abstention (raw utterance preserved).
- D_combined — B + C.
- baseline_deterministic — rule-based negative control (`harness/baseline_parser.py`).

## Reproduce
`powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\05-run-phase3.ps1`
