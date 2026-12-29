# Task 3 — Integrated Engine (NEXUS-078) Verification

**Date:** 2026-12-29 (UTC)
**Evaluator:** independent, read-only
**Upstream commit tested:** `9f7b6c44c44ffafa1aca1590526f924d7aa84767` (corrected; provenance fixed in Task 2)
**Previously evaluated pinned commit:** `91e14de5a00123b599ab3a6c4228b9351dd6d887`
**Status:** prepared for review — **not published**; no upstream repository modified; no GitHub comments posted.

---

## 0. Scope and authorization

This task (a) resolved the runtime dependency blockers that prevented the integrated Engine from
booting, and (b) attempted a complete native Engine initialization and read-only verification on the
**corrected** upstream commit. All work respected the owner-run convention (root `AGENTS.md` +
`NEXUS-078/agents.md`):

- **Read-only inspection/diagnosis is explicitly allowed** (rule 2). No upstream source, checkpoint, or
  manifest was modified; no integrity gate was bypassed.
- **No training, no domain expansion** (NEXUS-078 is a frozen learner). **Sealed exams stayed sealed.**
  `grader_only.json` / `sealed_acquisition.json` (answer keys) were **not read**.
- **No external LLM** was used at runtime. AI coding assistance (Mistral Vibe) was used to write the
  harness scripts and is disclosed here.
- Operations requiring explicit owner authorization are **documented as blockers with exact commands**
  (§5) rather than bypassed.

---

## 1. Headline result

> **The integrated TRIL-Nexus Engine (NEXUS-078) now boots successfully and passes its own integrity
> checks on the corrected commit `9f7b6c4`.** The two Phase-2 blockers are both resolved:
> (a) the 015H/015IR2 provenance mismatch — fixed upstream in `9f7b6c4` (Task 2); and
> (b) the undeclared `spacy`/`transformers` dependencies — resolved here by installing them in a
> dedicated isolated environment. The booted Engine's cognitive pipeline is **entirely native** — it
> does **not** use the external pretrained (DeBERTa/spaCy/NLI/QA) models, which are imported but never
> instantiated by Engine 078.

| Check | Result |
|---|---|
| Provenance gates (015H + 015IR2/015IR3) | **PASS** (independent recheck **and** Engine self-`integrity()` → `files: true`) |
| Engine boot (`Engine('cpu')`) | **PASS** (import 6.6 s, boot 0.9 s) |
| Weights unchanged / files intact | **PASS** (`weights` all true, `additional: true`, `files: true`) |
| External pretrained model used in pipeline | **NO** (native academy `NativeGrowthRelationalGrounderR3`) |
| Native open-vocabulary encoder on unseen entities | **CONFIRMED at encoding level** (§4.3) |
| Full acquisition / sealed exams / scoring | **OWNER-RUN** (§5) |

### 1.1 Demonstrated vs. not demonstrated (explicit)

This task **demonstrated initialization and integrity — not integrated cognitive behavior.**

**Demonstrated (executed, read-only, this task):**
- Engine **initialization** succeeds (`Engine('cpu')` boots; import 6.6 s, boot 0.9 s).
- **Integrity / provenance verification** passes (015H + 015IR2/015IR3 gates; Engine self-`integrity()`
  → `files: true`, `weights` unchanged).
- The cognitive pipeline is **native** (no external pretrained model instantiated).
- **Resource / parameter measurements** (576 MiB peak RSS, 39.65M params, 0 VRAM).
- The native language **encoder** yields distinct, deterministic representations for unseen entities
  (open-vocabulary *encoding*).

**NOT demonstrated (not executed — requires the owner-run protocol, §5):**
- Integrated cognitive **behavior**: acquisition of new competencies, learning, transfer to unseen
  problems, composition, contradiction handling, counterfactual reasoning, verification/recovery
  **behavior**, and any **accuracy** of the integrated pipeline.
- Semantic **grounding** of unseen entities (only encoding was tested).
- Any **sealed-exam** result or scored accuracy.

> Booting and passing integrity checks show the system **loads and self-verifies**; they do **not** show
> it **thinks or learns** correctly end-to-end. **No behavioral accuracy is claimed.**

---

## 2. Dependency resolution (Part 2)

### 2.1 Import chain
Static analysis of `NEXUS-078/native.py` reaches **239 local modules** (full transitive graph,
including lazy imports). Distinguishing **eager** (module-level, executed at boot) from **lazy**
(function-level) imports:

| Third-party package | Eager (mandatory to import) | Lazy only | Files importing (eager) |
|---|---|---|---|
| `torch` | **YES** | — | 121 modules (the DL framework) |
| `numpy` | **YES** | — | 3 (multimodal/MIDI) |
| `spacy` | **YES** | — | `nexus028r13_model.py` |
| `transformers` | **YES** | — | 6 modules (028r14, 034r2, 035, 036, 041, 042) |
| `miniaudio` | no | **YES** | `nexus060r1_midi_audio.py` (not mandatory at boot) |

**Crucially, there are ZERO module-level model-loading calls** (`from_pretrained` / `spacy.load`) in
the eager chain — pretrained model **artifacts** load only lazily (inside functions/`__init__`).

`requirements.txt` pins **only** `torch==2.7.1+cu118` and `numpy==2.2.6` — `spacy`/`transformers`
are **undeclared**, confirming the Phase-2 "undeclared dependencies" finding.

### 2.2 Installed environment (dedicated, isolated)
Created `venv-engine` on **Python 3.11.9** (the system Python is 3.14, which has no torch 2.7.1 wheel).
Installed and frozen (`results/task3-engine-venv-freeze.txt`, 57 packages):

| Package | Version | Role |
|---|---|---|
| `torch` | 2.7.1+cpu | DL framework (CPU wheel; CUDA unavailable on this wheel) |
| `numpy` | 2.2.6 | numerics |
| `spacy` | 3.8.21 | imported by `nexus028r13_model` (POS/DEP/Lemma) |
| `transformers` | 4.57.6 | imported by 6 modules (DeBERTa/NLI/QA) |
| `tokenizers` | 0.22.2 | transformers dep |
| `huggingface-hub` | 0.36.2 | transformers dep |
| `safetensors` | 0.8.0 | transformers dep |
| `thinc` / `blis` | 10.0.0 / 1.3.4 | spacy deps |
| `psutil` | 7.2.2 | resource measurement |

### 2.3 Pretrained model artifacts referenced (all lazy)
| Model id | Loaded via | Module | Role |
|---|---|---|---|
| `en_core_web_sm` | `spacy.load` | `nexus028r13_model.py` | UD POS/DEP/Lemma features |
| `microsoft/deberta-v3-small` | `AutoModel/AutoTokenizer.from_pretrained` | `nexus028r14_model`, `nexus034r2_ephemeral_graph`, `nexus041_router_train`, `nexus042_code_train` | contextual bidirectional encoder (44M params) |
| `cross-encoder/nli-deberta-v3-small` | `AutoModelForSequenceClassification` | `nexus035_nli_bridge.py` | NLI entailment/contradiction/neutral |
| `deepset/tinyroberta-squad2` | `AutoModelForQuestionAnswering` | `nexus036_unified.py` | extractive QA |

### 2.4 Are external pretrained LMs mandatory? Do they participate?
- **Packages (`spacy`, `transformers`): MANDATORY to import** — they are module-level imports in the
  eager chain; without them `import native` raises `ModuleNotFoundError` (the Phase-2 blocker).
- **Model artifacts: NOT mandatory for Engine-078 boot, and NOT used in its cognitive pipeline.**
  `NATIVE_HOST_RESPONSIBILITIES.md` lists Engine-078 participants as 005R6/007/008/009/010/012R6/
  015H/015IR3/019R1/021R1/Academy/076R2 — **none is spaCy/Transformers**. `academy.Context.encode`
  uses the native `sem.words` tokenizer + `gr71r3.token_features` + a native checkpoint. The boot
  succeeded with **no model downloads**.
- **Participation in parsing/reasoning/learning/decision-making (Engine 078): NONE.** The pretrained
  models appear only in *standalone* experiment modules (028/034/035/036/041/042), which Engine 078
  imports but does not exercise.
- **Tension with owner rule 6 ("no external LLM dependency"):** the broader codebase *does* use
  external pretrained models in those standalone experiments. The maintainer's docstrings frame them as
  "non-LLM bidirectional encoders" using the permitted "methods of learned language communication."
  This is flagged for owner clarification; it does not affect Engine 078.

---

## 3. Provenance gates (Part 3)

Replicated the exact gate logic with raw-byte SHA-256 (`harness/verify_engine_gates.py` →
`results/task3-gate-verification.json`), and confirmed via the Engine's own `integrity()` during boot:

| Gate | Location | Result |
|---|---|---|
| **015H** | `nexus021.Runtime.__init__` | **PASS** — `memory_sha256`/`notation_sha256` match, status `SYSTEM_CURRICULUM_DISCOVERY_PASS`, `protected_unchanged`, all gates, multiplication available |
| **015IR2 + 015IR3** | `nexus076r2.restore_formal_memory` | **PASS** — statuses `SYSTEM_PERSISTENT_INVESTIGATION_PASS` / `SYSTEM_GLOBAL_INVESTIGATION_PASS`, all gates, 015IR2 memory+notation hashes match |
| **Engine self-integrity** | `Engine.integrity()` during boot | **`files: true`, `weights` all true, `additional: true`** |

The Engine's own boot-time hash log records 015H `formal_memory.json` = `5f6aeefc…` (the recorded CRLF
hash) — direct confirmation that the Task-2 correction resolved the gate inside the real runtime.

---

## 4. Native Engine boot and read-only diagnostics (Part 3)

### 4.1 Boot
`Engine('cpu')` initializes the full native stack: `nexus021.Runtime` (009 models `core/head/
controller/verifier` + 005R6 `r6` + 015H gate) → `reconsider.restore_formal_memory` (015IR2/015IR3
gate) → `academy.Context` (071R4R13 checkpoint) → 012R6 premise verifier.

- **import:** 6.6 s (includes `spacy`/`transformers` module imports)
- **boot (`Engine.__init__`):** 0.9 s
- **runtime models:** `controller, core, head, verifier` + `r6`; academy model class
  **`NativeGrowthRelationalGrounderR3`** (native — no external LM)

### 4.2 Resources and parameters
| Metric | Value |
|---|---|
| Peak RSS | **576 MiB** |
| Peak CPU | **208 %** (multi-core) |
| VRAM | **0** (CPU-only wheel) |
| Total parameters | **39,654,660** |
| — `rt.core` / `rt.r6` | 18,335,776 each (the two 73 MB checkpoints = 18.34M × 4 B float32) |
| — `academy.model` | 2,754,302 |
| — `rt.head` / `rt.verifier` / `rt.controller` / 012R6 verifier | 193,201 / 27,761 / 3,123 / 4,721 |

### 4.3 Native language encoder is open-vocabulary (revisits Phase 1/3)
`observe_academy()` on **novel, completely unseen entities** (read-only encoder test):

| Utterance | Result |
|---|---|
| `A daxu contains three apples.` | tokens=6, hash `b4a20793…` |
| `A wug contains three apples.` | tokens=6, hash `87baf3a4…` (different entity → different hash) |
| `The zorblat holds seven plums.` | tokens=6, hash `c6af6c51…` |
| `A daxu contains three apples.` (repeat) | tokens=6, hash `b4a20793…` (**identical** → deterministic) |
| `Nine flibbertigibbets surround two quorps.` | tokens=6, hash `a01b1b4e…` |

**None abstained; none crashed.** The native encoder (`nexus071r3_grounder.token_features`) uses
MD5-hash word + char-trigram features (`h_word, p3, s3, is_num, is_cap`) — **open-vocabulary by
construction**. This is architecturally different from the Phase-1/3 NEXUS-115 parser (fixed 31-word
entity lexicon → 0/8 unseen entities).

**Caveat (honest):** this confirms open-vocabulary *encoding* (distinct, deterministic representations
for unseen words). It does **not** by itself prove the encoder semantically *grounds* unseen entities
correctly in the cognitive task — that requires the owner-run acquisition protocol (§5).

### 4.4 Loaded formal memory (native persistent/acquired competencies)
The booted Engine loads **7 acquired arithmetic procedures** — `add, mul, divmod, div, sub, pow,
modulo` — stored as recursive ASTs with `params`/`dependencies`/`source_sha256`/`definition_sha256`
provenance, plus a notation map (`+→add, *→mul, -→sub, ^→pow, /→div, mod→modulo`). E.g. `add` is
recursive Peano arithmetic (`add(n,m) = match n | 0 ⇒ m | succ p ⇒ S(add(p,m))`). This is the native
persistent competency store, retained across the publication lineages.

---

## 5. Owner-run restrictions, exact commands, and proposed behavioral tests

### 5.1 Remaining owner-run restrictions (concise)
| # | Restricted operation | Why it requires the owner |
|---|---|---|
| R1 | Full NEXUS-078 acquisition experiment (`run.py`) | Launches `evaluator.py` (hidden meaning mappings), acquisition arms, sealing, grading. Owner convention: no training / no domain expansion; evaluator + hidden state are owner-controlled. |
| R2 | Scoring `frozen_apply` / acquisition outputs | Requires `grader_only.json` (answer key) — forbidden to read; scoring is a post-seal grader step. |
| R3 | Sealed examinations | Sealed until checkpoints/selection are finalized. |
| R4 | Any training / weight updates / domain expansion | Owner-run only (root `AGENTS.md`; NEXUS-078 `agents.md`). |
| R5 | Reading `grader_only.json` / `sealed_acquisition.json` | Answer keys / sealed artifacts — must not be read by an independent evaluator. |

### 5.2 Exact commands (one line each, per owner rule 10)
Run from the workspace root **after** `.\scripts\07-run-task3-engine.ps1` has prepared `venv-engine` and the corrected clone:

```powershell
# R1 — full acquisition experiment (owner only):
cd .\repo\tril-nexus-fresh-9f7b6c4\NEXUS-078; & ..\..\..\venv-engine\Scripts\python.exe -B run.py --device cpu; cd ..\..\..

# R1b — mechanism-only variant (if the owner permits a reduced run):
cd .\repo\tril-nexus-fresh-9f7b6c4\NEXUS-078; & ..\..\..\venv-engine\Scripts\python.exe -B run.py --device cpu --mechanism-only; cd ..\..\..

# R2 — frozen apply/reload inference (produces answers; scoring is separate + owner-only):
cd .\repo\tril-nexus-fresh-9f7b6c4\NEXUS-078; & ..\..\..\venv-engine\Scripts\python.exe -B native.py --device cpu --journal <run>\semantic_memory.jsonl --observation-only-journal <run>\observation_only_memory.jsonl --public <run>\public_reload_requests.json --output <out>.json; cd ..\..\..
```

### 5.3 Proposed independent behavioral tests (require maintainer authorization)
Once the owner authorizes a behavioral run, the following independent, unseen tests would determine whether
the integrated Engine demonstrates genuine cognitive behavior (distinct from the init/integrity shown here).
Each would use frozen checkpoints, hidden holdout inputs, and negative controls, with expected answers kept
strictly separate from runtime inference:

1. **Unseen-entity acquisition** — teach a novel entity/procedure via the native interface; test recall +
   application on held-out scenes (does open-vocabulary encoding become correct grounding?).
2. **Composition** — require combining two independently acquired competencies on an unseen combination.
3. **Contradiction / correction** — present conflicting evidence; test reconsideration vs. abstention (no fabrication).
4. **Counterfactual** — alter one premise; test whether the conclusion changes appropriately.
5. **Verification & recovery** — inject a fault; test detect/repair/recover and abstain-rather-than-fabricate.
6. **Negative controls** — unsupported tasks and missing information; test appropriate abstention (no fabricated success).
7. **Persistence & transfer** — restart the process; test retained knowledge applied in a new context.

*These are proposals only; none were executed in Task 3.*

---

## 6. Comparison vs component-level results (Phases 1–5)

| Capability | Phase 1–5 (component-level) | Task 3 (integrated Engine) |
|---|---|---|
| Formal VM procedure execution | PASS standalone (015g) | Loaded in integrated runtime (7 procedures) |
| Episodic memory | PASS standalone (010) | Loaded (`memory.Journal`) |
| HLR reasoning + verify/recover | PASS standalone (009) | Loaded (`core/head/controller/verifier` + `r6`) |
| Full integrated Engine | **BLOCKED** (provenance + deps) | **BOOTS, integrity PASS** |
| Language generalization (unseen entities) | NEXUS-115 parser **FAILED** 0/8 (fixed lexicon); Phase-3 adapter fixed it | Native academy encoder is **open-vocabulary** (encoding-level confirmed) |
| External pretrained LM in pipeline | suspected (undeclared deps) | **Confirmed absent** from Engine-078 pipeline |

---

## 7. Reproducibility

One command (from the workspace root): `.\scripts\07-run-task3-engine.ps1`

Key harness scripts (read-only): `harness/trace_engine_imports.py`, `harness/trace_eager_imports.py`,
`harness/verify_engine_gates.py`, `harness/boot_engine_inner.py`, `harness/consolidate_task3.py`.

Evidence: `results/task3-engine-verification.json` (consolidated), `results/task3-gate-verification.json`,
`results/task3-boot-inner.json`, `results/task3-import-trace.json`, `results/task3-eager-imports.json`,
`results/task3-engine-venv-freeze.txt`.

---

## 8. Limitations

- Boot + encoder test are **read-only diagnostics**; the full acquisition/learning/transfer behaviour
  was **not** exercised (owner-run). No accuracy is claimed for the integrated pipeline.
- Resource figures are from a CPU-only wheel on this workstation; CUDA behaviour not measured.
- The open-vocabulary encoder result is at the *encoding* level only; semantic grounding of unseen
  entities is untested.
- The spaCy/Transformers vs rule-6 tension in the broader codebase is flagged, not resolved.

---

## 9. Conclusion

The integrated TRIL-Nexus Engine is **no longer blocked**: on the corrected commit `9f7b6c4` it boots,
passes all provenance gates (independently and by its own integrity check), and runs a **fully native**
cognitive pipeline with no external pretrained models. The two Phase-2 blockers are resolved. What
remains owner-run is the **behavioural** evaluation — the full acquisition experiment, sealed exams,
and scoring — which the owner-run convention reserves. The native language encoder is open-vocabulary
at the encoding level, contrasting with the Phase-1/3 parser's fixed-lexicon failure, but its semantic
grounding of unseen entities remains to be demonstrated under the owner-run protocol.
