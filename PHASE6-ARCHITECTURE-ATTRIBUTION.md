# Phase 6 — Architecture & Attribution Analysis

**Tested revision:** `06fea2940a991c0231ee3426b346e583097cd8bc` · **Method:** independent read-only static code review (three parallel workstreams) + executed native-VM probes. No upstream modification; no external LLM.

---

## 1. The three lineages are architecturally distinct

The maintainer's own Discussion-#6 clarification (comment `20899271`) and `DOCS/docs/CURRENT_ARCHITECTURE.md` describe **two separate architectures plus one proposal**, which this evaluation confirms at code level:

1. **Frozen native foundation (read-only, integrity-gated):** NEXUS-078/085/086/090R3 runtime, `nexus021r1` HRL/contract composer, `nexus015g`/`015IR3` formal VM, native epistemic/memory. Enforces `core.unchanged()`, 11 NEXUS-090R1 access regressions, retention.
2. **NEXUS-125–128 bounded symbolic HRL-Selection architecture:** frozen `nexus039_frontier_core.FrozenFrontierEngine` (R7/R006 reachability) selects among candidate intermediate procedures over evidence/relation graphs. **Separate from, and not integrated with, the language model.**
3. **NEXUS-136R4–143R1 language/evidence harness:** a frozen concept-grounded Transformer (`direct-frozen/step-2048`) parses substituted utterances; an **external Python harness** owns hypothesis enumeration/update and journals; the native VM executes/verifies.
4. **Proposed (not implemented):** routing the newer acquisition hypotheses through the NEXUS-128 candidate-local HRL selection (Option A).

---

## 2. Component classification (learned neural / native symbolic / external harness / hybrid / unavailable)

### 2.1 `nexus015g.py` — native formal VM — **native symbolic (S)**
- `Library.import_def`: parses Coq-like `Fixpoint`/`Definition` source into **inert ASTs** (no `eval`/`exec`), recursively imports prerequisites (depth cap 16), records `source_sha256`/`definition_sha256` provenance.
- `VM.run`: explicit-stack interpreter; built-ins only `S`, `fst`, `snd`, `@pair`; **all arithmetic must be acquired**; step/time budgets → `Blocked` (abstain).
- `Selector`: computes pattern-binding evidence mask; default `solver=None` is a **deterministic symbolic** branch reference; optional neural callback; accepts a branch only if it matches the first-matching reference, else abstains.
- `study`: resolves an objective by **importing** the notation's definition from a trusted source.
- **Native induction / hypothesis generation: NONE** (confirmed by full read and by executed probe E1/E2). **Native revision/retraction: NONE** (executed probe F1).

### 2.2 `nexus010.py` — episodic memory — **native symbolic core (S) + learned neural pipeline (N)**
- `Journal`/`Record`: versioned, content-addressed, append-only log; explicit revision rules, tombstones, duplicate-key rejection — **pure Python (S)**, reviewed statically.
- `Index`: masked dot-product retrieval over 128-dim bipolar keys; exact-get for complete keys; calibrated thresholds for fuzzy cues.
- Full pipeline requires `torch` + `nexus009` models + `nexus010_reference.json` (LFS) — **not executed** this phase (BLOCKED/UNKNOWN).

### 2.3 `nexus039_frontier_core.FrozenFrontierEngine` — **learned neural (N), frozen**
- Loads frozen checkpoints via `nexus009.load_models`: transformer **core** (`NEXUS-007/replay/selected.pt`), frontier **head** (`NEXUS-005R7/frontier_deep/selected.pt`), learned MLP **controller** 12→48→48→3 (`NEXUS-006/controller.pt`), verifier (`NEXUS-008/verifier.pt`). Hash-pinned against `nexus009_reference.json`; `.eval().requires_grad_(False)`; BFS-supervised training provenance.
- `distances()`: `r7.encode(core)` → `r006.transitions(head)` (soft neural adjacency) → `r006.rollout(controller)` max-product frontier propagation with a **learned halting controller**. Output = predicted shortest-path distance / UNREACH(16) / ABSTAIN(−1).
- **The engine is genuinely neural. On the reported NEXUS-125–128 fixtures, the selection pipelines built around it matched deterministic reference algorithms** (fixture-bound equivalence; behavior on answer-free / out-of-distribution graphs is untested — see Phase 7A Task 3) (see §3).

### 2.4 NEXUS-136R4 concept-grounded language model — **learned neural (N), frozen**
- `Factor136`: 128-dim, 2-layer Transformer, 4 heads, FF 256, dropout 0.10, max_len 32; `ConceptMemory` prototypes over 22 concept IDs; action/item/attribute heads + owner/quantity copy pointers; `top_candidates` (top-2/slot ×5 → top-6) and `select_objective` (top-1). Optional `HRLAdapter` (trainable arms only).
- **Checkpoints not published** (sidecars only) → not executed.

### 2.5 External deterministic harness (E) — present in every lineage
- Candidate/hypothesis **enumeration**, **ordering**, **selection readout**, **evidence/relation/graph construction**, **library management**, **commit/abstain/retraction logic**, **journals**, **scoring** — all external Python (`synth120.py`, `tasks*.py`, `frontier12x.py`, `relational12x.py`, `binding13x.py`, `induce14x.py`, `progressive142.py`, `probes*.py`, `run.py`).

---

## 3. Attribution verdicts (causal responsibility)

| Lineage | Claimed cognitive act | Genuinely responsible component | Verdict |
|---|---|---|---|
| 120–124 | "synthesis / library learning / discovery" | external enumerate-and-test + whole-root memorization; VM executes | **External harness**; native = executor only |
| 125 | "HRL selects by utility" | Python `sorted(utility_key)`; rank→path-length encoding read back | **Precomputed by Python** (conceded in 126 DESIGN) |
| 126 | "HRL structural selection" | equivalent to **direct edge counting** (own 126R1 audit) | **Deterministic equivalent** |
| 127 | "HRL multi-hop relational selection" | equivalent to **Python BFS**; anti-correlates with transfer | **Deterministic equivalent** |
| 128 | "HRL candidate-local selection" | equivalent to **counting B-evidence**; strawman direct-witness | **Deterministic equivalent** |
| 139R1/140 | "lexical binding" | external dictionary + pre-parse rewrite | **External harness** |
| 141 | "semantic induction" | external pattern-match over 4-word lexicon | **External harness** |
| 142R2 | "progressive confirmation/retraction" + "HRL-planned" | external enumeration/update (identical both arms); HRL = operation scheduler | **External harness**; HRL scheduling only |
| 143R1 | "role-aware differentiation" | external hypothesis spaces + substitution; native VM verifies | **External harness** (VM verification real) |
| native VM | execution / transfer / abstention / persistence | `nexus015g` | **Native symbolic (VERIFIED, executed)** |

**Cross-cutting principle confirmed:** in every lineage, the **semantically loaded decisions** (what candidates exist, what counts as evidence, how the graph is built, how the winner is read out) are made by **external Python**; the native/neural components **execute, verify, or read out** structures whose topology already encodes the answer. The single exception is the **native VM's execution/verification/abstention/persistence**, which is genuinely native and independently verified.

---

## 4. Responsibility boundaries & evidence flow (observed)

See `PHASE6-ARCHITECTURE-DIAGRAM.md` for the diagram. In brief:

- **Evidence** originates as **structured, supplied data** (Python dicts: `initial_world`, `observed_final`, probe vectors) — **not extracted from unconstrained language** (disclosed in every Scope-and-limits).
- **Hypothesis space** is **hand-bounded** (4 actions / 4 attributes / 6 items / 308-AST grammar / 12-behavior pool).
- **Selection** reduces to a **deterministic function of host-constructed structures**; the frozen neural Frontier/LM provide **readouts**, not decisive judgments.
- **Abstention/retraction** are **harness-side fail-closed logic**, not learned model behavior (136R4 has no abstention head; forced commits on ambiguous probes).

---

## 5. Provenance & integrity

- Native source hashes recorded (`results/phase6-evidence.jsonl`): `nexus015g.py`, `nexus015c.py`, `nexus015f.py`, `nexus010.py`.
- No integrity gate bypassed; no upstream file modified; no sealed exam/answer key read.
- **Provenance gap (non-promotable):** upstream run artifacts and checkpoints are largely unpublished (REPORT.md-only; `.sha256` sidecars without tensors). Affected claims carry **UNKNOWN/MISMATCH** provenance and remain non-promotable until the owner publishes machine-readable artifacts.
