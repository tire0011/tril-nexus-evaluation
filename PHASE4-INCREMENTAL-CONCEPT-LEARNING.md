# Phase 4 — Incremental Concept Learning & Interactive Cognitive Playground

**Workspace:** `<WORKSPACE>` · **Experiment version:** `experiment/PHASE4-CONCEPT-R1` · **Repo commit:** `91e14de5a00123b599ab3a6c4228b9351dd6d887`
**Nature:** independent research. **Read-only inference on SHA-256-verified checkpoints. No retraining, no upstream modification, no external LLM, no integrity gate bypassed.** Respects the owner-run convention (only read-only inference executed).

---

## 1. Investigation of existing mechanisms (before building anything)

I inspected the Academy, associative/episodic memory, formal VM, semantic contracts, concept representations, and acquisition mechanisms, and classified each into the required six-way distinction:

| Capability | Native mechanism | Status | Classification |
|---|---|---|---|
| **Entity identity binding** | Phase 3 dynamic masking + position pointer | **Works** (inference-time) | Recognizing an entity's *role* — **not** learning its meaning |
| **Procedural acquisition** | `nexus015g` formal VM | **Works** (Phase 2) | **Symbolic procedure** import (AST defs, prerequisite discovery, persistence, transfer) — not concept learning, not neural |
| **Episodic/associative memory** | `nexus010` Journal/Index/Record | **Works** (Phase 2) | Content-addressed **storage**/retrieval over bipolar keys + persistence + validation gates — stores assertions, does **not** reason over them |
| **Concept / class-level acquisition (isa/inheritance)** | — | **No native working mechanism** | see below |
| **Neural weight learning** | owner-run training only | Not performed (frozen checkpoints) | — |
| **Semantic relationships** | parser `@possession`/`@containment` frames | Fixed contract only | No open relation acquisition |

**On concept/class-level acquisition specifically:**
- `nexus013dar2.parse_taxonomy` reads a **static** WordNet-style file (hypernym parents) — it is not *incremental learning*.
- `Engine.acquire` (`NEXUS-078/native.py:160`) acquires **scene-grounded verified facts** from bounded 4-card scenes via an HRL catalog — but it is **BLOCKED** (Phase 2: 015H/015IR2 provenance + undeclared spacy/transformers deps) and is not class-inheritance anyway.
- Academy (`nexus014academyr1`) is TF-IDF-style evidence scoring + curriculum — not concept inheritance.
- A grep for `isa / is_a / subclass_of / instance_of / parent_class` across the clean core (`nexus0*.py`) returns **zero** hits.

**Conclusion going in:** TRIL natively supports entity binding, procedural acquisition, and episodic storage+persistence — but **not** incremental class-level concept acquisition with inheritance. This phase tests that precisely.

---

## 2. Incremental concept-learning experiment

**Design.** Three systems share one interface (`tell` / `ask` / `state` / `save` / `load`) and are run over an identical frozen teaching sequence about synthetic concepts (`daxu`, `wug`, `fido`), followed by hidden test questions. Gold/expected outcomes live only in the test file; systems receive only `tell`/`ask` inputs.

- **A — Original (no acquisition):** `tell` unsupported, `ask` abstains. Reference failure baseline.
- **B — Native TRIL mechanisms:** stores assertions in the **real `nexus010` episodic memory** (native `Journal`/`Record`/`Index`, native save/restore persistence, native validation gates) and retrieves by exact address key. **No transitive/inheritance inference** — the native memory is content-addressed storage, not a reasoner. (Address→key derivation is thin, documented adapter glue; storage/retrieval/persistence/validation are native.)
- **C — Deterministic reference:** a **custom symbolic** concept store (isa-transitive closure, instance-of, capability inheritance, provenance, contradiction/retraction, JSON persistence). **Clearly labeled ADAPTER — not a native TRIL capability.** It is the reference for what genuine concept learning requires.

**Micro-language:** assertions `isa(X,Y)` · `not_isa(X,Y)` · `instance(X,C)` · `can(X,verb)` · `contains(X,item,qty)`; questions `isa?(X,Y)` · `can?(X,verb)` · `contains?(X,item)`.

### 2.1 Results — capability success per system (`phase4-results.json`)

| Capability tested | A original | B native memory | C reference (adapter) |
|---|---|---|---|
| Acquisition + association (direct `isa`) | 0/1 | **1/1** | **1/1** |
| Instance-fact retrieval (direct `contains`) | 0/1 | **1/1** | **1/1** |
| Retention of existing fact | 0/1 | **1/1** | **1/1** |
| **Inheritance** (`can?(daxu,contain)` via `daxu→container`) | 0/1 | **0/1** | **1/1** |
| **Class/instance + inheritance** (`isa?(fido,container)`) | 0/1 | **0/1** | **1/1** |
| **Transfer to instance** (`can?(fido,contain)`) | 0/1 | **0/1** | **1/1** |
| **Transfer + transitive** (`isa?(wug,container)`) | 0/1 | **0/1** | **1/1** |
| **Combine acquired + existing competency** (`can?(wug,contain)`) | 0/1 | **0/1** | **1/1** |
| **Contradiction handling** (after `not_isa`) | 1/1* | **0/1** | **1/1** |
| Contradiction propagates (`isa?(wug,container)`) | 1/1* | 1/1* | **1/1** |
| Negative controls ×3 (untaught relation/capability/entity) | 1/1 | 1/1 | 1/1 |

\* A (and B on propagation) "pass" only **trivially** by never committing to True — they abstain on everything, which is not demonstrated competence.

**Persistence across a real process restart** (directly-stated facts, subprocess reload): **B 3/3, C 3/3** — the native episodic memory genuinely persists stored assertions.

**Integration (parser + concept store): PASS.** The Phase 3 dynamic-binding **native parser** bound the OOV concept word in `"the daxu contains 3 apples."` into a containment frame (`owner=daxu, item=apples, quantity=3`), and the concept store confirmed `isa(daxu, container)` — combining a newly acquired concept with an existing competency.

### 2.2 The central finding — storage ≠ learning

- **System B (native TRIL memory)** demonstrates **storage + exact retrieval + retention + persistence** of concept assertions, but **no inheritance, no transfer-via-inference, and no contradiction reconsideration** (it still answers `True` after being corrected). This is the decisive evidence that **storing an assertion is not demonstrated semantic learning** — the native memory is a content-addressed store, not a reasoner.
- **System C (adapter)** demonstrates full concept learning (transitive inheritance, instance-of, capability inheritance, contradiction/retraction with provenance) — but this is **custom code, not a native TRIL capability**.
- **System A** demonstrates nothing.

So: **TRIL-Nexus cannot currently acquire, retain-and-*use*, or transfer previously unknown semantic *concepts* (class-level isa/inheritance) without retraining.** It can *store* assertions (native memory) and *bind entity identities* (Phase 3) and *acquire procedures* (native VM), but concept **inheritance/inference** is not a native, working capability. Genuine concept learning would require either the blocked integrated `Engine.acquire` loop or new (adapter/upstream) inference logic.

---

## 3. Interactive cognitive playground

A local, browser-based **component-level** playground (`experiment/PHASE4-CONCEPT-R1/playground/`), Python-stdlib only (no external deps, no external LLM).

**Launch (one command):**
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-CognitivePlayground.ps1
# then open http://127.0.0.1:8137/   (add -OpenBrowser to auto-open; -Port to change)
```

**Features (all present and tested over HTTP):**
- **Chat / parse mode** — natural language through the **native** NEXUS-115 parser + Phase 3 dynamic entity binding (binds OOV words like `daxu`/`grace`). Possession/containment only — other intents are flagged unsupported.
- **Structured native-input mode** — Teach (`isa(...)`, `can(...)`, `instance(...)`, `contains(...)`) and Ask (`isa?(...)`, `can?(...)`, `contains?(...)`).
- **Semantic interpretation display** — shows the parsed frame + contract-validity.
- **Knowledge/concept inspector**, **acquired-competency inspector** (native VM procedures), **memory inspector** (native nexus010 records), **provenance display**, **execution/verification trace** log.
- **Explicit uncertainty & unsupported-operation indicators** (badges: `invalid`, `abstained`, `uncertain`, `unsupported`).
- **Persistent session storage** (save/reload), **restart/reload**, and a **separate test-session reset**.
- **Native vs adapter labeling** throughout (green = native TRIL, amber = adapter/custom), plus a persistent banner: *"COMPONENT-LEVEL playground — NOT the fully reproduced integrated TRIL Engine (blocked: 015H/015IR2 provenance + undeclared deps)."*

**Live demonstration of the Phase 4 finding:** teaching `isa(daxu, container)` + `can(container, contain)`, then asking `can?(daxu, contain)` returns **adapter = True (inherited)** but **native memory = abstain ("no native inheritance")** — shown side-by-side in the UI.

**Native vs adapter separation (enforced in code and UI):**
- *Native TRIL:* language parser (NEXUS-115 + dynamic binding), episodic memory (nexus010), formal VM (nexus015g).
- *Adapter (custom, not native):* concept store (isa/inheritance), structured concept teaching. The native parser does **not** understand "X is a Y" concept statements, so concept teaching is structured-input only — clearly disclosed.

---

## 4. Learning evaluation summary (A vs B vs C)

| Metric | A original | B native | C reference (adapter) |
|---|---|---|---|
| Acquisition success (store+retrieve direct fact) | 0 | **Yes** | **Yes** |
| Transfer to unfamiliar situations (via inference) | 0 | **No** | **Yes** |
| Correct generalization / inheritance | 0 | **No** | **Yes** |
| Persistence across restart | n/a | **Yes (3/3)** | **Yes (3/3)** |
| Contradiction handling (reconsider) | n/a | **No** (still True) | **Yes** (retracts) |
| False generalization (negative controls) | none (abstains) | none (abstains) | none (abstains) |
| Appropriate abstention | yes | yes | yes |
| Retention of existing capabilities | n/a | yes | yes |
| Resource consumption | — | ~255 MiB RSS, ~3–8 s, CPU | same |

**Storing an assertion vs verifying a fact vs behavioral competence:** B *stores and retrieves* assertions (and persists them) but cannot *verify* new facts by inference or *demonstrate new behavioral competence* (inheritance/transfer). Only C (adapter) demonstrates behavioral competence — which is precisely why it must not be mistaken for a native TRIL capability.

---

## 5. Constraints honored

No external LLM · no upstream modification (0 `.py` changed) · original artifacts & integrity gates preserved (none bypassed) · no silent substitution of missing native mechanisms (the concept store is loudly labeled adapter) · all experimental code versioned & isolated (`experiment/PHASE4-CONCEPT-R1/`) · owner-run conventions respected (read-only inference only) · bounded runtime (seconds, CPU) · no GitHub posts/PRs.

---

## 6. Deliverables

- `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md` (this file)
- `phase4-results.json` · `phase4-evidence.jsonl`
- `experiment/PHASE4-CONCEPT-R1/` — versioned code: `src/concept_core.py` (systems A/B/C), `src/concept_tests.py` (frozen scenarios), `run_phase4.py`, `playground/` (server + UI), `MANIFEST.md`
- `Start-CognitivePlayground.ps1` (one-command launcher)
- `PHASE4-EXAMPLE-SCENARIOS.md` (interaction scenarios & instructions)
- Consolidated into `TRIL-NEXUS-EVALUATION.md` (§14), earlier phases preserved.

## 7. Honest limitations & follow-up

- **No native concept inheritance** — the central negative result. Follow-up would require the owner to unblock/repair the integrated `Engine.acquire` loop (015H/015IR2 provenance; declare/isolate spacy+transformers) or to approve new upstream inference logic.
- Concept teaching is **structured-input only** (the native parser doesn't understand "X is a Y"); natural-language concept acquisition is unsupported.
- The playground is **component-level**, not the integrated Engine.
- The concept store (C) is a **reference/adapter**, included to define what genuine learning requires — not evidence of a TRIL capability.

*All quantitative claims are backed by `phase4-evidence.jsonl` and `phase4-results.json`. Negative results are reported as observed.*
