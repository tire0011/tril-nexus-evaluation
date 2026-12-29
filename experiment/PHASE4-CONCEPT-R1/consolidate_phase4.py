"""Append a Phase 4 section to TRIL-NEXUS-EVALUATION.md (preserves earlier phases)."""
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
MD = WS / 'TRIL-NEXUS-EVALUATION.md'
text = MD.read_text(encoding='utf-8')
MARKER = '## 14. Phase 4 — incremental concept learning & cognitive playground'
if MARKER in text:
    print('Phase 4 section already present; not duplicating.')
    raise SystemExit(0)

section = """
---

## 14. Phase 4 — incremental concept learning & cognitive playground

**Objectives:** (1) can TRIL incrementally acquire/retain/transfer previously unknown semantic *concepts* without retraining? (2) provide an interactive playground to teach/inspect the system. **Method:** three systems (A original / B native `nexus010` memory / C custom reference store) over a frozen synthetic-concept sequence (`daxu`, `wug`, `fido`) with hidden tests, negative controls, a real subprocess-restart persistence check, and a parser+concept integration test. **Read-only inference; no retraining; no upstream change; no external LLM.** Full detail: `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`; data: `phase4-results.json`, `phase4-evidence.jsonl`; code: `experiment/PHASE4-CONCEPT-R1/`; playground launcher: `Start-CognitivePlayground.ps1`.

**Mechanism classification (investigated first):** entity identity binding (Phase 3, works) · procedural acquisition (`nexus015g` VM, works) · episodic memory (`nexus010`, works — storage only) · **concept/class-level acquisition (isa/inheritance): NO native working mechanism** (`nexus013dar2` reads a static WordNet file; `Engine.acquire` blocked + scene-fact not class-inheritance; zero `isa/subclass/instance_of` in the clean core) · neural weight learning (owner-run only) · semantic relations (fixed contract only).

**Central result — storage ≠ learning:**

| Capability | A original | B native memory | C reference (adapter) |
|---|---|---|---|
| Store + retrieve direct fact | 0 | **Yes** | **Yes** |
| Persistence across restart | n/a | **Yes (3/3)** | **Yes (3/3)** |
| Inheritance / transfer / composition | 0 | **No** | **Yes** |
| Contradiction reconsideration | n/a | **No** (still True) | **Yes** |
| Negative controls (no false generalization) | abstain | abstain | abstain |

- **B (native TRIL memory)** stores, retrieves, retains and **persists** concept assertions but performs **no inheritance, no transfer-via-inference, and no contradiction reconsideration** — decisive evidence that **storing an assertion is not demonstrated semantic learning**.
- **C (adapter)** shows full concept learning (transitive inheritance, instance-of, contradiction/retraction with provenance) — **custom code, not a native TRIL capability**.
- **Integration PASS:** the native Phase 3 parser bound OOV `daxu` into a containment frame and the concept store confirmed `isa(daxu,container)` — combining a new concept with an existing competency.

**Conclusion:** TRIL-Nexus **cannot currently acquire/retain-and-use/transfer unknown semantic concepts (class-level isa/inheritance) without retraining.** It binds entity identities, acquires procedures, and stores episodes — but concept **inheritance/inference** is not a native, working capability.

**Playground:** local browser UI (stdlib only) — chat/parse (native), structured teach/ask, semantic-interpretation display, concept/competency/memory/provenance inspectors, execution/verification traces, uncertainty & unsupported badges, session save/reload/reset/new-test, and explicit **native-vs-adapter** labeling with a "component-level, not the integrated Engine" banner. Tested end-to-end over HTTP (live inheritance contrast: adapter=True/inherited vs native=abstain).

**Reproduce:** experiment `.\\venv\\Scripts\\python.exe -B .\\experiment\\PHASE4-CONCEPT-R1\\run_phase4.py`; playground `.\\Start-CognitivePlayground.ps1`.
"""

MD.write_text(text.rstrip() + '\n' + section, encoding='utf-8')
print('Appended Phase 4 section (## 14) to', MD)
