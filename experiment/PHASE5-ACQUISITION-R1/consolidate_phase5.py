"""Append a Phase 5 section to the workspace consolidated report (preserves earlier phases)."""
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
MD = WS / 'TRIL-NEXUS-EVALUATION.md'
text = MD.read_text(encoding='utf-8')
MARKER = '## 15. Phase 5 — autonomous competency acquisition & continual learning'
if MARKER in text:
    print('Phase 5 section already present; not duplicating.')
    raise SystemExit(0)

section = """
---

## 15. Phase 5 — autonomous competency acquisition & continual learning

**Question:** can TRIL autonomously identify a missing competency, acquire it from examples, verify it, retain it, and transfer it to unseen problems — without an external LLM? **Method:** controlled comparison of A (native only) / B (native + minimal induction adapter) / C (pure-Python reference) / D (ablations) over frozen scenarios A (rule induction), C (composition), D (active learning/correction), E (scalability), plus a real subprocess-restart persistence check. Hidden holdouts; negative controls. **Read-only inference; no retraining; no upstream change; no external LLM.** Full detail: `PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md`; data: `phase5-results.json`, `phase5-evidence.jsonl`; code: `experiment/PHASE5-ACQUISITION-R1/`; reproduce: `scripts/06-run-phase5.ps1`.

**Mechanism finding:** the native formal VM (`nexus015g`) **imports/executes pre-written procedures** (`Library`/`import_def`/`study`) with provenance + abstention, but has **no inductive synthesis** (zero induce/synthesize/hypothesize in native code). Native acquisition is import-based.

**Results:**
- **Scenario A (rule induction):** native-only **cannot induce (0/5)**; native **import** of a pre-written definition works (but that is import, not induction); **native+adapter induces 5/5 with holdout generalization 1.0**; reference (no TRIL) also 5/5; unsupported target (n²) **abstains**.
- **Scenario C (composition):** target 2n+1 fits **no single base hypothesis** (composition required); the unique composition **succ∘double** is discovered and generalizes (1.0); inexpressible target (3n) **abstains**.
- **Scenario D (active learning/correction):** ambiguity **detected** and a **disagreeing input queried**, resolution answer-dependent (both correct); ablation without ambiguity handling picks a **wrong** rule (holdout 0.0); correction **revises** double→mul3 (correct); conflicting evidence → **abstains**; broken native Selector → **abstains** (no fabrication).
- **Scenario E (scalability):** memory **O(N)**, retrieval/acquisition **~O(1)** at N=10/100/1000, retention intact.
- **Persistence:** acquired rule **correct after a real process restart**.

**Central finding:** native TRIL **cannot discover/induce** new competencies from examples — that capability is **adapter-provided** (hypothesis generation + search). Native TRIL provides execution, branch verification, abstention, and provenance-tracked persistence, which the adapter reuses. Genuine autonomous learning would require a **native hypothesis-generation / program-synthesis component** plus native objective-formulation, evidence-request, composition-discovery, and revoke — integrated with (not replacing) the existing backbone, and resolution of the Phase 2 Engine blockers.

**AI-assistance disclosure:** experimental code was developed with AI coding assistance (Mistral Vibe), as permitted and disclosed by the Phase 5 constraints.
"""

MD.write_text(text.rstrip() + '\n' + section, encoding='utf-8')
print('Appended Phase 5 section (## 15) to', MD)
