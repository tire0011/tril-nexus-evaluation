"""Append a Phase 3 section to TRIL-NEXUS-EVALUATION.md (preserves Phase 1/2 verbatim)."""
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
MD = WS / 'TRIL-NEXUS-EVALUATION.md'
text = MD.read_text(encoding='utf-8')

MARKER = '## 13. Phase 3 — language generalization (inference-time mechanisms)'
if MARKER in text:
    print('Phase 3 section already present; not duplicating.')
    raise SystemExit(0)

section = """
---

## 13. Phase 3 — language generalization (inference-time mechanisms)

**Question:** can established neural NLP mechanisms (Pointer Networks, ByT5, PICARD, COGS principles) improve semantic/compositional generalization **without** an external LLM and **without** modifying the HLR/HRL backbone? **Method:** four variants share the *same frozen* NEXUS-115 parse checkpoint; only the inference-time mechanism differs. **All read-only inference on SHA-256-verified checkpoints — no retraining, no upstream change, no external LLM** (respects the owner-run convention). Full detail: `PHASE3-LANGUAGE-GENERALIZATION.md`; data: `phase3-results.json`, `phase3-evidence.jsonl`; code: `experiment/PHASE3-LANGGEN-R1/`.

**Root cause of the Phase 1 unseen-entity failure — CONFIRMED:** `encode_parse115` normalizes only a fixed 31-word entity lexicon to a canonical `@ent`; OOV entities keep surface shape+n-grams the pointer/factor heads never trained on. Normalizing argument spans to `@ent` on the *same frozen checkpoint* parses every unseen case perfectly (probe: `harness/phase3_probe.py`). The copy/pointer mechanism itself is sound.

**Headline result (in-scope exact parse, n=33; unseen subset n=22):**

| Variant | In-scope | Unseen | Neg-ctrl abstain | Neg-ctrl false-accept |
|---|---|---|---|---|
| A original | 8/33 (0.242) | 1/22 (0.045) | 0/10 | 8/10 |
| **B dynamic binding** | **32/33 (0.970)** | **22/22 (1.000)** | 0/10 | 6/10 |
| C constrained decode | 8/33 (0.242) | 1/22 (0.045) | 2/10 | 8/10 |
| **D combined** | **32/33 (0.970)** | **22/22 (1.000)** | 4/10 | 6/10 |
| deterministic baseline | 32/33 (0.970) | 22/22 (1.000) | 9/10 | 1/10 |

- **Variant B (dynamic entity binding)** — replace the fixed entity lexicon with a dynamic closed-class-exclusion mask and bind via the *existing* position pointer — lifts unseen-entity parsing from **0.045 → 1.000**, matching the deterministic baseline, **with no retraining and ~0 added parameters** (1,343,034 unchanged; 283 MiB RSS; 3.8 s; CPU). Retention preserved (7/7 seen).
- **Variant B also restores realize→verify for unseen entities**: the realizer already emitted correct unseen-entity text, but only B/D parsing can *verify* it (A could not) — without fabricating verification when the realizer genuinely truncates.
- **Variant C (Contract v2 validator + abstention)** adds partial abstention on structurally-malformed output but does **not** improve generalization alone, and still **false-accepts structurally-valid-but-semantically-unsupported** input (6–8/10 vs baseline 1/10). Ambiguity is not preserved (neural variants commit; baseline abstains). Honest limitation.
- The single in-scope miss shared by B, B-oracle and baseline (`the bag has 2 stones.`) is a surface-cue-conflict case with a debatable gold — genuine ambiguity, not a Variant-B defect.

**Assessment:** established pointer-style dynamic binding measurably improves generalization at inference time and keeps the system compact and LLM-independent; constrained decoding adds only partial abstention. Open-vocabulary semantic *meaning*, multi-turn understanding, fabrication-on-well-formed-input, and the OOV-verb tradeoff remain unsolved. Native HLR/HRL access remains BLOCKED (Phase 2), so end-to-end integration was not re-executed.

**Reproduce:** `.\\scripts\\05-run-phase3.ps1`.
"""

MD.write_text(text.rstrip() + '\n' + section, encoding='utf-8')
print('Appended Phase 3 section (## 13) to', MD)
