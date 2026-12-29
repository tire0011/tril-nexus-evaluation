# PHASE4-CONCEPT-R1 — version manifest

**Experiment:** Phase 4 — incremental concept learning + interactive cognitive playground.
**Version:** R1 (initial). **Date:** 2026-12-28.
**Repo commit evaluated:** `91e14de5a00123b599ab3a6c4228b9351dd6d887` (read-only; not modified).
**Authorization:** read-only inference only (owner-run convention). No retraining. No external LLM.

## Contents
- `src/concept_core.py` — systems A (original/no-acquisition), B (native nexus010 episodic memory storage/retrieval/persistence, no inheritance), C (CUSTOM deterministic symbolic concept store with isa/inheritance — ADAPTER, not native). Shared tell/ask/state/save/load interface + micro-language parsing.
- `src/concept_tests.py` — frozen teaching sequence + hidden questions + negative controls + contradiction steps + persistence questions. Gold/expected live here only.
- `run_phase4.py` — runner: executes A/B/C over the frozen sequence, scores capabilities, real subprocess-restart persistence check, parser+concept integration test. Writes `phase4-results.json` / `phase4-evidence.jsonl`.
- `playground/playground_server.py` — local HTTP backend (Python stdlib only). Wires native parser (NEXUS-115 + Phase 3 dynamic binding), native episodic memory (nexus010), native formal VM (nexus015g), and the adapter concept store. Clear native-vs-adapter labeling.
- `playground/index.html` — browser UI: chat/parse, structured teach/ask, VM, inspectors (concepts/memory/competencies/provenance/traces), uncertainty/unsupported badges, session save/reload/reset/new-test.
- `MANIFEST.md` — this file.

## Native vs adapter (enforced)
- Native TRIL: language parser, episodic memory (nexus010), formal VM (nexus015g).
- Adapter (custom, NOT native): concept store (isa/inheritance), structured concept teaching.

## Immutability / integrity
- Upstream repo and checkpoints read-only; checkpoints SHA-256-verified via `harness/tril_loader.py`.
- No integrity gate bypassed; no mock substituted for a native mechanism; no external LLM; no HLR/HRL change.
- Frozen test scenarios must not be edited between runs; changes require a new version directory (R2, …).

## Reproduce
- Experiment: `.\venv\Scripts\python.exe -B .\experiment\PHASE4-CONCEPT-R1\run_phase4.py`
- Playground: `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-CognitivePlayground.ps1`

## Key result
Native mechanisms (B) store/retrieve/persist assertions but do NOT inherit/transfer/reconsider — storage ≠ learning. Full concept inheritance is demonstrated only by the adapter reference (C). No native class-level concept-acquisition mechanism exists in the working core.
