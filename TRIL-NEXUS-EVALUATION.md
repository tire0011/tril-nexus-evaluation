# Independent Technical Evaluation of TRIL-Nexus

**Repository:** https://github.com/DragOOneD01/TRIL-Nexus
**Commit evaluated:** `91e14de5a00123b599ab3a6c4228b9351dd6d887` (2026-12-25)
**Evaluation date:** 2026-12-28
**Nature:** independent research / reproduction experiment. No source was modified, no upstream issues/PRs created, no global Python or AI infrastructure touched. All checkpoints were SHA-256-verified before use; no integrity check was bypassed and no mock was substituted.

---

> **Historical-document notice:** sections 1–23 preserve the original phase narratives. Later reviews
> corrected scope, attribution, and accounting overstatements. The current consolidated position is in
> `RESEARCH-FINDINGS.md` and section 24; in particular, component-scoped absence is not architecture-wide
> absence, missing artifacts are not negative capability results, and Phase 10's original efficiency and
> environment headlines are superseded by `PHASE10-CORRECTIONS-PHASE11.md`.

## 1. Executive summary

TRIL-Nexus is a real, substantial, and unusually well-documented body of code — but it is **not** a single integrated general cognitive architecture, and its *learned* components do **not** demonstrate reusable cognitive generalization beyond a narrow synthetic domain.

The decisive findings:

1. **Three disjoint lineages, not one pipeline.** The code contains (A) foundation byte-level transformers, (B) a native HLR/HRL + Frontier + formal-VM "cognitive core" with a dialogue runtime (NEXUS-085…090R4), and (C) learned neural language transducers (NEXUS-093…116R2R1). The learned parser/realizer (C) is **not wired into** the cognitive core's dialogue loop (B); the README's single-flow architecture diagram is aspirational. The only bridge is an audit-time function (`epistemic114.py:179 evidence_bridge`).
2. **The documented NEXUS-115/116R1 numbers are genuine and exactly reproducible** — I reproduced every published NEXUS-115 exam metric bit-for-bit on CPU from the SHA-256-verified checkpoints using an independent loader. The runs *were* really executed (despite stale `IMPLEMENTED_NOT_RUN` README labels).
3. **The learned parser does not generalize to unseen entities.** On genuinely unseen entities/quantities/colors/types (which the owner's own exam never tested — it reuses the same training lexicon in every split), the neural parser scores **0/8 and 0/4**, while a ~150-line deterministic rule baseline scores **8/8 and 4/4**. Its one genuine edge is OOV *verb* morphology (5/5 vs baseline 3/5), via character n-grams.
4. **The parser has no abstention or uncertainty mechanism and fabricates** confident parses for out-of-domain, unsupported-relation, and missing-argument input — contradicting the project's own "uncertainty preserved / never fabricate" invariant *for the language interface*.
5. **Most "cognitive" capabilities (learning, persistence, transfer, contradiction handling, counterfactual reasoning, the HLR/HRL core itself) could not be independently executed** — they are gated behind an integrity-checked `setup()` requiring a long chain of Git-LFS artifacts and are owner-run by convention. They are assessed here by code inspection only and marked **BLOCKED**.

**Bottom line:** TRIL-Nexus today is a collection of *narrow, task-specific neural transducers* (over a synthetic possession/containment microworld) plus a *symbolic/deterministic native core with learned scorers* — **not** a demonstrated general, reusable cognitive architecture. It is honest about many of its limits (its own `competencies.json` labels extended-composition and new-conversation as `@failed`), which is commendable, but the headline architecture diagram overstates the integration that actually exists in code.

---

## 2. Scope and method

- Detect environment; clone repo; record commit; read README/AGENTS.md/architecture/experiment docs/release layout.
- Inspect executable code **before** running it; map the actual architecture and classify each capability as learned-neural / deterministic / symbolic / hybrid.
- Create an isolated venv; install only the pinned deps (`torch`, `numpy`) + `psutil` (measurement only).
- Verify checkpoint/artifact integrity (SHA-256 vs committed sidecars/LFS oids).
- Reproduce documented NEXUS-115 / 116R1 / 116R2R1 results via an **independent** loader (not the owner's `run.py`/`setup()`).
- Build an **isolated evaluation harness outside the source tree** with genuinely unseen, independently constructed test cases and a deterministic baseline; keep gold answers separate from inference.
- Measure resources under a bounded budget. Distinguish smoke tests / real neural inference / native execution / synthetic metrics / independently reproduced capabilities.
- Respect immutable-versioning and owner-run conventions; prepare single PowerShell commands for owner-run experiments; report negative results honestly.

**Important convention note.** The repo's root `AGENTS.md` ends with an owner directive that development agents must not run anything and must hand over PowerShell commands. The requesting user's (higher-priority) instructions explicitly authorized autonomous *read-only* evaluation while respecting owner-run conventions for training/sealed exams. Accordingly: I executed **read-only neural inference** on the language checkpoints (no training, no state mutation), and I did **not** run the stateful native-core runtime or any training — those are marked BLOCKED and handed over as owner-run commands (`scripts/04-owner-run-commands.ps1`).

---

## 3. Environment

| Component | This workstation | Repo "verified" target |
|---|---|---|
| CPU | i7-13850HX, 20C/28T, 2.1 GHz | i7-6700K |
| RAM | ~31.6 GiB total | 16 GB |
| GPU | NVIDIA RTX 2000 Ada Laptop, 8188 MiB VRAM | GTX 1060 6 GB |
| CUDA driver | 582.70, CUDA 13.0 | cu118 wheel |
| Python | 3.11.9 (isolated venv) | 3.10.2 |
| torch / numpy | 2.7.1 **+cpu** / 2.2.6 | 2.7.1 **+cu118** / 2.2.6 |

Notes: ~6.2 GiB of VRAM was already occupied by an unrelated `ollama` server and the Windows shell at evaluation time. Because the models are tiny (~1.34M parameters) and the download of the 2.8 GB cu118 wheel was slow/unreliable, the **CPU wheel** was used for the bounded evaluation; CPU inference reproduced the owner's CUDA metrics exactly (see §6), so device choice did not affect the reported metrics. No Ollama/external LLM was introduced into the TRIL runtime. The cu118 command is provided for the owner (`scripts/01-setup-environment.ps1 -UseCuda`).

---

## 4. Repository and artifact integrity

- Flat root with **409 `nexus*.py`** shared modules, **62 `NEXUS*.md`** reports, and **~90 versioned directories** `NEXUS-077 … NEXUS-116R2R1`, plus a `nexus/` package, `agent_handoff/`, `runs/`, `tests/`, and a `DOCS/` staging duplicate.
- `.gitattributes` routes `*.pt`, `*.json`, `*.jsonl` through **Git LFS**. A full clone's LFS history is tens of GB, so the repo was cloned with `GIT_LFS_SKIP_SMUDGE=1` and only the needed objects were fetched individually from the public LFS media endpoint.
- **All 9 language checkpoints and all run-folder JSON artifacts were downloaded and SHA-256-verified** against their committed `.sha256` sidecars / LFS pointer oids (e.g. `parse-step-0512.pt` = `4fd35112…fae86`). Integrity checks passed; nothing was bypassed.

### Documented discrepancy (resolved)
Each version `README.md` states **`Status: IMPLEMENTED_NOT_RUN`**, yet `runs/` contains complete, auto-generated artifacts: `REPORT.md` (status `DIAGNOSTIC`), SHA-verified checkpoints, `cold-exam/`, `prepared/`, `summary.json` (310 KB) and `training.json` (200 KB) with **real loss curves, gradient norms, LR warmup, and process custody** (distinct training vs exam PIDs), plus a committed *failure* (NEXUS-116R2 audit crash) that proves execution. **Conclusion:** the runs *were* executed on the owner's machine; the `IMPLEMENTED_NOT_RUN` label is a stale authorship-pass note, contradicted by the committed artifacts. This is a documentation-hygiene issue worth flagging upstream (with approval).

---

## 5. Architecture investigation

### 5.1 Three disjoint lineages (not one integrated system)

| Lineage | Entry | What it is |
|---|---|---|
| **A. Foundation** | `train.py`, `nexus002…004.py`, `nexus/` pkg | byte-level transformer on synthetic copy/position curricula |
| **B. Native core** | `nexus021.py Runtime` → `NEXUS-078/native.py Engine` → `NEXUS-085…090R4` dialogue runtime | frozen HLR/HRL + Frontier + verifier + 015G formal VM + memory, driven by a **symbolic contract catalog** and **deterministic** plan construction |
| **C. Language** | `nexus028.py`, `NEXUS-093…116R2R1/` | learned neural parser/realizer transducers — **not wired into B's dialogue loop** |

The README mermaid diagram (`L→H→V→N→M→R→W` as one flow) does **not** correspond to a single implemented pipeline. No `runtime090*.py`/`dialogue087.py` file imports `model110/113/115`. The dialogue runtime realizes answers with **deterministic f-string templates** (`dialogue087.answer_reply`), not the learned realizer.

### 5.2 Capability classification (from code inspection)

| Capability | Verdict | Decisive evidence |
|---|---|---|
| HLR core | **Learned neural** | `nexus005r3.HLR(GrowthNexus)`; loads `runs/NEXUS-007/replay/selected.pt` |
| HRL composition | **Hybrid** | `nexus021r1.graph()` pure Python; `Composer.paths()` calls frozen neural |
| Frontier | **Hybrid** | `nexus005r7.Head(nn.Module)` learned; `frontiers()` deterministic max-product |
| Controller/halting | **Learned neural** | `nexus006.Controller` 12→48→48→3 |
| Relational binding | **Hybrid** | `cognition.bind()` learned-verified; `execute_native()` → 015G VM |
| 015G formal math VM | **Deterministic/symbolic** | `nexus015g.Parser/VM` (Selector calls neural Frontier) |
| Associative/episodic memory | **Deterministic** | `nexus010.Journal/Index` (torch similarity, no learned weights) |
| Contextual memory vector | **Learned (frozen)** | `nexus076_e1.Context` hooks a frozen grounder |
| Academy curriculum | **Deterministic** | `nexus/curriculum.py`, `nexus/growth/school.py` |
| Academy rule compiler | **Symbolic** | `nexus_academy_rules.py`, `nexus_academy_procedural.py` |
| Verification | **Hybrid** | `nexus005r5.Verifier(nn.Module)` inside deterministic `nexus009.repair()` |
| Rollback/recovery | **Hybrid** | `nexus009.initial/repair`; `nexus076r2.feedback_route` |
| Epistemic reasoning | **Hybrid** | `nexus012r6.PremiseVerifier(nn.Module)` + deterministic bayes/consensus/choose |
| Counterfactual | **Symbolic/deterministic** | `runtime090r4.preserve_premises`; SCM modules |
| Language parser (093–116) | **Learned neural** | `model110.Base110` → `TransducerR9` (`nexus028r9_model.py`) |
| Language realizer (093–116) | **Learned neural** | `realizer116.decode_source_beam/composed_candidates` |
| Language parser (085–090R4 dialogue) | **Hybrid** | deterministic frames + learned advisory `RecoveryHead` |
| Language realizer (085–090R4 dialogue) | **Deterministic templates** | `dialogue087.answer_reply` |

### 5.3 Request trace (most complete implemented loop = NEXUS-090R4 dialogue runtime)

`utterance → Dialogue.speak → interpret (deterministic frames + learned advisory RecoveryHead) → plan_for (deterministic, ≤4 groups/≤5 events) → Cognitive.run {bind, compose, verify} (HLR/Frontier + 015G VM) → adjudicate/preserve_premises (rollback to original world on failure) → Conversation.checkpoint (journal + SHA-sealed snapshots) → answer_reply (deterministic template)`.

The **learned neural language line (093–116) does not reach native execution**: `text → tokenize → Factor115.parse_parts → TransducerR9.encode → factor/constraint heads → parse_factors`, and reverse via `realizer116.composed_candidates → decode_source_beam → rerank by parse_factors + frame_mismatch`. Its only link to the native core is the audit-time `evidence_bridge`.

### 5.4 Documented-but-not-implemented gaps (verified from code)
1. No integrated utterance→parse→HLR→execute→realize pipeline using the learned parser.
2. No learned realizer that verbalizes *native execution results* (dialogue uses templates).
3. No `NCM` symbol exists despite being named in the handoff docs.
4. Live autonomous web acquisition is not called in any current runtime path (`Engine.acquire` takes a host-supplied query callable).
5. No automated paired-premise counterfactual examiner in the runtime path.

---

## 6. Reproduction of documented experiments

Using an **independent loader** (`harness/tril_loader.py`) that reconstructs the model directly from the SHA-256-verified checkpoint — *without* the owner's integrity-gated `setup()` — on CPU:

**NEXUS-115 (`predicate-v1`) — every documented metric reproduced exactly:**

| Metric | Documented | Reproduced | Match |
|---|---|---|---|
| Parse exact | 152/160 | 152/160 | ✅ |
| Novel-combo parse | 8/8 | 8/8 | ✅ |
| Seen-combo parse | 144/152 | 144/152 | ✅ |
| Relation | 152/160 | 152/160 | ✅ |
| Intent / Structure / Polarity / Constraints / Arguments | 160/160 each | 160/160 each | ✅ |
| unseen_inflection | 40/48 | 40/48 | ✅ |
| seen_form / no_verb | 80/80 / 32/32 (novel 8/8) | same | ✅ |
| realization greedy | seen 152/152, novel 0/8 | same | ✅ |
| realization beam_verified | seen 152/152, novel 1/8 | same | ✅ |
| realization beam_faithful | seen 104/152, novel 1/8 (0.65625) | same | ✅ |
| realization beam_oracle | seen 152/152, novel 1/8 | same | ✅ |

**NEXUS-116R1 (`composed-v1`) — central claim independently confirmed:** the composed checkpoint's beam realization recovers the held-out negative combo (`there are not 7 apples in the bag`, parser-verified) that NEXUS-115 cannot (it truncates). This reproduces the owner's key `novel_realize_beam_faithful: False→True` improvement.

**NEXUS-116R2R1 audit** — artifacts (1.2 MB `audit-details.json`, `human-audit.json` with all 57 `human_label=null`) downloaded and SHA-256-verified; numbers internally consistent with the 116R1 cold-exam strict counts. Full audit re-run requires the owner `setup()` chain (not executed here).

**Model facts confirmed independently:** `param_count = 1,343,034` (matches the owner's `diagnostics.jsonl` per-group counts and the exp analysis); `academy_dim = 192` (read from the checkpoint's `net.ac.weight`); vocab size 100.

**Distinctions maintained:** the *public contract demo* (`examples/public_contract_demo.py`, 10/10) is a **deterministic stdlib rule checker**, not neural inference. The checkpoint metrics above are **actual neural inference**. The owner's training scores are **synthetic-corpus metrics**. My unseen-case results (§7) are **independently reproduced capabilities**.

---

## 7. Independent evaluation (unseen cases + deterministic baseline)

Test cases use the `corpus113` **development/exam lexicon that NEXUS-115 never trained on** (NEXUS-115 reuses the `study` lexicon in *all* its splits), plus OOV predicates and out-of-domain/missing-argument negative controls. Gold frames and scoring live in the harness, separate from inference. A ~150-line **deterministic rule baseline** (`harness/baseline_parser.py`) encodes the same domain as explicit template rules for comparison.

### 7.1 Parse: neural vs deterministic baseline

| Category | Neural | Baseline | Interpretation |
|---|---|---|---|
| A. seen sanity | **7/7** | 7/7 | both fine in-domain |
| B. **unseen entities/quantities** | **0/8** | **8/8** | neural does **not** generalize to new entities |
| C. **unseen colors/types** | **0/4** | **4/4** | neural does **not** generalize constraints |
| D. **OOV/inflected verbs** | **5/5** | 3/5 | neural's one edge: char-n-gram morphology |
| E. out-of-domain | 0/3 (fabricates) | 3/3 (abstains) | neural has no abstention |
| E. unsupported relation | 0/2 (fabricates) | 2/2 (abstains) | e.g. forces "likes" into `@possession` |
| E. missing argument | 0/2 (fabricates) | 2/2 (abstains) | e.g. binds `quantity="apples"` |

**Why entity generalization fails:** the parser masks only the 31 *known* study entity words to `@ent`; an OOV entity keeps `@unk`+shape/n-grams, which breaks the role-pointer and factor heads the model relies on. The owner's exam never exposed this because it reuses the same lexicon in every split. Example: `grace has 9 oranges.` → neural predicts `@ask_owner/@who_has`, `owner=@none`, `item="9"` (badly wrong); the rule baseline parses it correctly by position.

### 7.2 Realization (beam width 16 + parser verification)

| Case | NEXUS-115 | NEXUS-116R1 |
|---|---|---|
| seen | verified ✅ | verified ✅ |
| held-out novel combo | ✗ (truncated) | **verified ✅** (`there are not 7 apples in the bag`) |
| unseen entities | ✗ verify (text correct) | ✗ verify (text correct) |

Two nuances: (a) the **realizer's copy mechanism can emit unseen entities correctly** (`grace possesses 9 oranges`), but the **parser cannot verify them** — a verification bottleneck/asymmetry; (b) 116R1's specific **learned polarity edit** is clean on *seen* structures (top-1 verified) but **garbles the held-out novel negative** (greedy `there are 7 apples in not bag`; the correct candidate appears only mid-beam), so the owner's headline "novel faithful 7/8" relies on a lenient *any-beam-candidate* metric rather than top-1/greedy.

### 7.3 Capability statuses (summary)

`PASS 3 · PARTIAL 4 · FAIL 5 · UNSUPPORTED 1 · BLOCKED 8 · NOT TESTED 0` — full per-capability detail with evidence and limitations in `results/evaluation-results.json` and `results/evidence.jsonl`.

- **PASS:** public contract smoke (rules); NEXUS-115 metric reproduction; learned parser on *seen* domain.
- **PARTIAL:** OOV-verb generalization; novel-combo composition; learned realization; language-line error recovery (beam re-ranking).
- **FAIL:** entity generalization; constraint generalization; negative controls (fabrication); uncertainty/contradiction handling (language interface); integrated-pipeline claim (architectural).
- **UNSUPPORTED:** online learning (language checkpoints are frozen).
- **BLOCKED:** HLR/HRL backbone, Frontier, native VM, memory, Academy/acquisition, counterfactual, persistence, transfer — all gated behind the owner-run integrity-checked native-core runtime (LFS artifact chain absent in a fresh clone).

---

## 8. Resource measurements

| Metric | Value | Source |
|---|---|---|
| Parameters per model | **1,343,034** | independent load + owner `diagnostics.jsonl` |
| Pure weights (fp32) | ~5.4 MB | 1,343,034 × 4 B |
| Checkpoint file (parse / reverse / composed) | 12.07 / 15.50 / 15.51 MiB | on disk (incl. optimizer+curves) |
| 9 checkpoints total | 129.2 MiB | on disk |
| Model load (2 ckpts) | 0.072 s | this eval (CPU) |
| Parse latency | ~2.3 ms/sentence | this eval (CPU) |
| Beam-16 realization | ~195 ms/row | this eval (CPU) |
| Eval process peak RSS | ~295 MiB | this eval (CPU, incl. torch) |
| Owner training peak process / CUDA | ~1.01 GiB / ~265 MiB (115); ~1.03 GiB / ~257 MiB (116R1) | owner `training.json` |
| Owner training steps / cold-exam time | 512 steps / 45.0 s (115); 256 steps / 64.4 s (116R1) | owner `training.json` / `cold-exam/summary.json` |
| GPU VRAM used by this eval | 0 (CPU wheel) | — |
| CPU/GPU utilization | single-threaded tiny-model CPU inference (~2.3 ms/parse); GPU util 0 | this eval |

The system is genuinely **compact and cheap to run** — consistent with its "accessible hardware" goal. The limitation is capability, not compute.

---

## 9. Limitations of this evaluation

- **Native core (lineage B) not executed.** Its dynamic capabilities (learning, persistence, transfer, contradictions, counterfactual, error recovery, and the HLR/HRL/Frontier/VM core itself) are BLOCKD here by (a) the integrity-gated `setup()` requiring a long Git-LFS artifact chain absent from a fresh clone, (b) absolute `<OWNER-MACHINE>` paths embedded in `training.json`/`custody.json`, (c) the CUDA/Python-3.10 pin, and (d) the owner-run convention. These are assessed by **code inspection only** and marked BLOCKED; owner-run commands are provided.
- **CPU vs CUDA:** metrics reproduced exactly on CPU; bitwise identity with the owner's CUDA+deterministic run is not claimed.
- **Synthetic domain:** all executed neural results concern the narrow possession/containment microworld; no claim is made about open-domain language.
- **Baseline** is a fair but simple rule system; a more sophisticated symbolic system could differ.

---

---

## 10. Phase 2 — native cognitive core (HLR/HRL, Frontier, memory, Academy)

**Scope.** Phase 1 evaluated the learned *language interface*. Phase 2 targeted the actual cognitive core. The full public Git-LFS chain is **37.29 GiB / 32,009 files** (impractical to fetch wholesale), so I downloaded the **minimal native-core subset (~156 MiB)**, every file **SHA-256-verified** against its committed LFS oid. No integrity gate was bypassed; no upstream code modified; no model retrained; no sealed artifact accessed.

### 10.1 Executed and passed (independent inputs/fixtures)

**Formal VM (nexus015g, symbolic) — PASS.** Using my *own* source fixture (procedures `dub/add/mul/iszero`) and independently-computed Python answers: cold-abstention → acquisition with recursive prerequisite discovery (`mul` auto-acquires `add`) → transfer to unseen inputs (5×6=30, 7+8=15, zero re-acquisition) → composition → **persistence across a process restart** (JSON memory reloaded in a fresh subprocess recomputes correctly) → reuse → counterfactual/ablation **abstains** (broken Selector yields no fabricated answer) → recovery gates (missing prerequisite, budget) → negative controls (unknown operator, `__import__` rejected). Knowledge state (memory keys + definition hashes) traced before/after each step. **This is genuine symbolic procedure acquisition — but deterministic symbolic code, not neural weight learning.**

**Episodic memory (nexus010) — PASS.** Persistence across a process restart (exact 64/64); associative retrieval **64/64 top-1 even at "severe" noise** (32/128 bits, 6 flipped); all validation gates reject invalid revision/key-mutation/duplicate-key/bad-tombstone; negative controls (unknown keys score ~0.2 vs known ~1.0 → clean threshold separation, 0 wrong-accepts); exact-authoritative hybrid protocol. It **beats an exact-dict baseline on noisy cues (64/64 vs 0/64)**. *Caveat: operates over synthetic bipolar keys, not learned semantic embeddings.*

**Learned HLR core (nexus009) — PASS within domain.** Boots with all 4 checkpoint hash gates passing (core = 18.34M params, width-1024/8-layer/16-head). On **5 independently-constructed graphs** (ground truth computed two ways, cross-checked against repo teachers): clean reasoning **5/5** path+distance (generalizes to novel graph instances); **verification & recovery** — `repair4_learned` recovers the exact trace from single **and** double injected faults (**5/5**), verifier localizes `first_reject` and scores the correct candidate 8.15 vs negative for wrong ones; **negative control** — unreachable goal correctly predicted UNREACH=16 (no fabricated distance). *Caveat: generalizes over graph topology/task within the trained domain (16 symbols, R/S ops); the architecture is hardcoded to that domain, so not out-of-domain generalization.*

### 10.2 Integrity gates — precise pass/fail

| Gate | Result |
|---|---|
| 4 core checkpoints vs `nexus009_reference.json` | match |
| 005R6 soft_corrupt vs `nexus005r7_reference.json` | match |
| 012R6 premise_verifier vs hardcoded pin | match |
| 071R4R13 academy vs `ACADEMY_SHA` | match |
| **015H + 015IR2 formal-memory provenance** (summary.json recorded hash vs data file) | **MISMATCH on 91e14de — root cause CRLF/LF (Task 2); RESOLVED upstream in `9f7b6c4`** |

Every *model* checkpoint is intact. The **only** failures are the formal-memory *provenance* gates: both `015H` and `015IR2` `summary.json` files record `memory_sha256`/`notation_sha256` values that **do not match the committed data files** (e.g. 015H formal_memory recorded `5f6aeefc…` vs actual `e83d71aa…`). The gate **correctly fails closed** — evidence the validation mechanism is genuine — but the **full integrated runtime is not reproducible from the public snapshot alone** (the owner's local artifacts presumably match).

> **Task 2 correction (2026-12-29) — provenance root cause & resolution.** Independent verification
> (`PROVENANCE-VERIFICATION.md`, `results/provenance-verification.json`) **confirmed the maintainer's
> CRLF/LF hypothesis** for all six affected artifacts (015H/015IR2 formal_memory.json + notation_map.json,
> 086R1 operations.jsonl, 088 transformations.jsonl): the recorded hashes are the SHA-256 of the original
> Windows **CRLF** bytes; the published LFS blobs contain **LF** bytes; CRLF-normalizing the stored bytes
> reproduces every recorded hash and the logical content is identical (content intact, nothing corrupted).
> Mechanism: `nexus015c.write`=`Path.write_text` (text mode -> CRLF on Windows); `nexus015c.sha` hashes raw
> bytes. Upstream correction commit **`9f7b6c4`** restored the original CRLF bytes — a fresh clone +
> `git lfs pull` now reproduces all recorded hashes (independently validated; only the 6 data artifacts + 1
> doc changed, no source/checkpoint/manifest touched). This **corrects** the Task 1 "stale-provenance
> packaging bug" conclusion (original preserved in `TASK1-PROVENANCE-INVESTIGATION.md`).

### 10.3 Full Engine (078) boot — was BLOCKED in Phase 2; **now BOOTS** (Task 3, corrected commit `9f7b6c4`)
1. **Integrity:** the 015H/015IR2 formal-memory provenance mismatch above — **RESOLVED** upstream in commit `9f7b6c4` (CRLF/LF root cause; independently validated — see Task 2). On the pinned `91e14de` the gate still fails closed (not bypassed).
2. **Undeclared heavy dependencies:** the Engine import chain pulls in **spacy** and **transformers/HuggingFace (DeBERTa, AutoModelForQuestionAnswering)** via `nexus075r3_core → nexus075r2_core → nexus069_general_causal → … → nexus047_brave_search → nexus045_safe_search → nexus031_research → nexus028r1x_model`. This **contradicts** the repo's "torch+numpy only" `requirements.txt` and its "no external LLM" invariant **at the import level**. Both are lazy (loaded inside functions). I used transparent fail-loud shims (that *raise* on any real NLP/model use) to pass the imports — then hit the real 015H integrity gate. **The clean core (nexus009/010/015g/005r*) imports neither spacy nor transformers** — contamination is isolated to the full Engine wrapper.

### 10.4 Does the failure originate in the language interface or the cognitive core?
**The cognitive core is functional; the language interface is the weak point.** Phase 1's generalization failures (unseen entities 0/8) come from the **language interface** (the parser masks only 31 known entity words). The cognitive core itself — learned HLR reasoning (5/5 on novel graphs), the symbolic VM (transfer to new inputs), and episodic memory (noisy retrieval) — **functions and generalizes within its domain**.

---

## 11. Final assessment (updated for Phase 2)

**Framing: architectural potential vs. experimentally demonstrated capability.**

- **Experimentally demonstrated (executed, independent tests):** symbolic procedure acquisition with persistence/transfer/composition (formal VM); content-addressed episodic memory with fuzzy retrieval and strict validation (nexus010); learned compositional graph reasoning with verify/repair/recover (HLR core). All real and functional — **but each within a narrow synthetic domain, and the "learning" is symbolic procedure import, not neural weight learning.**
- **Architectural potential, not demonstrated end-to-end:** the *integrated* acquisition loop (`Engine.acquire` combining HLR + epistemic + academy + memory) — blocked by a formal-memory provenance mismatch and undeclared external-LLM/NLP dependencies. The README's single integrated pipeline remains aspirational (Phase 1: disjoint lineages).

**Answers to the 8 questions (Phase 1 + Phase 2):**

1. **What can it do today?** Narrow synthetic-domain components that genuinely work: a symbolic procedure-acquisition VM, a content-addressed episodic memory, and a learned compositional graph-reasoning core with verification/recovery — plus a weak learned language parser. Not a general cognitive agent.
2. **Genuinely implemented & functional?** Yes for the core mechanisms (VM, memory, HLR reasoning + verify/recover), executed and passing independent tests. The full *integrated* runtime is blocked (provenance + deps).
3. **Reusable cognitive competencies?** The *core* reasons and remembers within its domain and generalizes to novel instances there; the *language interface* does not generalize (Phase 1). So: narrow, domain-bound competence, not general reusable cognition.
4. **Acquire/retain/transfer knowledge?** **Yes, symbolically** — the VM acquires procedures, persists them across restarts, and transfers them to new inputs (demonstrated). Not via neural online learning.
5. **Learned vs programmed?** Predominantly **explicit programming** (symbolic VM, deterministic memory/planners/templates) with **small learned neural scorers** (HLR core, verifier) that do generalize within their domain. The learned language parser is the weakest learned component.
6. **Differentiation?** Honest negative reporting, hash-pinned immutable versioning, and a working verify/recover loop are notable; but the integrated architecture is less unified than claimed, and the full boot contradicts the minimal-dependency/no-external-LLM claims.
7. **Relevant to our distributed agent architecture?** The verify/repair/recover loop, content-addressed versioned memory with provenance hashes, symbolic procedure acquisition with prerequisite discovery, abstain-rather-than-fabricate behavior, and explicit capability-status labels are worth emulating. The dependency-hygiene and provenance-consistency failures are cautionary.
8. **Worthwhile?** Yes for targeted upstream contribution (with approval): fix the 015H/015IR2 provenance mismatch; declare/isolate the spacy/transformers dependencies; add unseen-entity language splits; add parser abstention. The demonstrated core mechanisms are sound; the integration and packaging are not yet reproducible.

---

## 12. Deliverables and reproduction

```
<WORKSPACE>\
├── TRIL-NEXUS-EVALUATION.md          (this report; Phase 1 + Phase 2)
├── results\
│   ├── evaluation-results.json       (25 capabilities; Phase 1 + Phase 2 statuses)
│   ├── evidence.jsonl                (96 evidence lines)
│   ├── reproduce_nexus115.json       (Phase 1 exact reproduction)
│   ├── independent_results.json      (Phase 1 unseen-case + baseline)
│   ├── evidence_cases.jsonl          (Phase 1 per-test-case evidence)
│   ├── phase2_memory.json            (Phase 2 memory tests)
│   ├── phase2_vm.json                (Phase 2 formal-VM acquisition tests)
│   ├── phase2_hlr.json               (Phase 2 learned-core reasoning tests)
│   └── phase2_engine_boot.json       (Phase 2 Engine boot / gate result)
├── harness\
│   ├── tril_loader.py, baseline_parser.py, reproduce_nexus115.py,
│   ├── independent_eval.py, consolidate.py, consolidate_phase2.py,
│   ├── fetch_artifacts.py, manifest_core.json, manifest_native_core.json,
│   ├── phase2_memory.py, phase2_vm.py, phase2_hlr.py, phase2_engine_boot.py,
│   ├── update_report_phase2.py
│   └── stubs\language093.py, shims\spacy.py, shims\transformers.py
├── scripts\
│   ├── 01-setup-environment.ps1
│   ├── 02-fetch-verify-checkpoints.ps1
│   ├── 03-run-independent-evaluation.ps1
│   └── 04-owner-run-commands.ps1     (single owner-run commands; NOT executed here)
└── repo\tril-nexus\                  (read-only clone at commit 91e14de5…)
```

**Reproduce Phase 1 (PowerShell, from `<WORKSPACE>`):**
```powershell
.\scripts\01-setup-environment.ps1
.\scripts\02-fetch-verify-checkpoints.ps1
.\scripts\03-run-independent-evaluation.ps1
```

**Phase 2 harness (Python, after fetching manifests):**
```powershell
.\venv\Scripts\python.exe -B .\harness\fetch_artifacts.py .\harness\manifest_core.json
.\venv\Scripts\python.exe -B .\harness\fetch_artifacts.py .\harness\manifest_native_core.json
.\venv\Scripts\python.exe -B .\harness\phase2_vm.py
.\venv\Scripts\python.exe -B .\harness\phase2_memory.py
.\venv\Scripts\python.exe -B .\harness\phase2_hlr.py
.\venv\Scripts\python.exe -B .\harness\phase2_engine_boot.py
.\venv\Scripts\python.exe -B .\harness\consolidate_phase2.py
```

**Owner-run experiments (not executed here):** see `scripts/04-owner-run-commands.ps1`. The full integrated Engine boot requires declared spacy/transformers dependencies. The 015H/015IR2 provenance blocker is **resolved** upstream in commit `9f7b6c4` (use that commit; a fresh clone + `git lfs pull` reproduces the recorded hashes — see Task 2 / `PROVENANCE-VERIFICATION.md`).

---

*All quantitative claims are backed by `results/evidence.jsonl` and the referenced artifacts. Negative results are reported as observed. Phase 1 findings are preserved; Phase 2 adds the native-core evaluation.*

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

**Reproduce:** `.\scripts\05-run-phase3.ps1`.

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

**Reproduce:** experiment `.\venv\Scripts\python.exe -B .\experiment\PHASE4-CONCEPT-R1\run_phase4.py`; playground `.\Start-CognitivePlayground.ps1`.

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


---

## 16. Task 3 — integrated Engine (NEXUS-078) verification

**Tested on corrected upstream commit `9f7b6c4`** (provenance fixed in Task 2). Full report: `TASK3-INTEGRATED-ENGINE-VERIFICATION.md`; evidence: `results/task3-engine-verification.json`.

**Headline:** the integrated Engine **now boots and passes its own integrity checks**. Both Phase-2 blockers are resolved: (a) provenance — fixed upstream in `9f7b6c4`; (b) undeclared `spacy`/`transformers` — installed here in a dedicated isolated venv (`venv-engine`, Python 3.11.9; torch 2.7.1+cpu, numpy 2.2.6, spacy 3.8.21, transformers 4.57.6).

- **Provenance gates:** 015H + 015IR2/015IR3 **PASS** (independent recheck **and** Engine self-`integrity()` → `files: true`, `weights` all true).
- **Boot:** `Engine('cpu')` succeeds (import 6.6 s, boot 0.9 s). Runtime models `core/head/controller/verifier` + `r6`; academy model `NativeGrowthRelationalGrounderR3` — **native, no external LM**.
- **Resources:** peak RSS **576 MiB**, peak CPU **208%** (multi-core), **0 VRAM** (CPU wheel), **39,654,660** total parameters.
- **Pretrained LMs:** `spacy`/`transformers` **packages are mandatory to import** (eager module-level imports) but their **model artifacts are NOT used** in the Engine-078 pipeline (confirmed via `NATIVE_HOST_RESPONSIBILITIES.md` + boot with zero model downloads). The broader codebase's standalone 028/034/035/036/041/042 experiments DO use DeBERTa/NLI/QA/spaCy — flagged as tension with owner rule 6.
- **Native language encoder is open-vocabulary** (MD5-hash word + char-trigram features): novel unseen entities (daxu/wug/zorblat/…) all encode to distinct, deterministic hashes (none abstain) — contrasts with the Phase-1/3 NEXUS-115 parser's fixed-lexicon 0/8 failure. *Encoding-level only; semantic grounding of unseen entities untested (owner-run).*
- **Loaded formal memory:** 7 acquired arithmetic procedures (add/mul/divmod/div/sub/pow/modulo) as recursive ASTs with provenance.
- **Owner-run (documented, not bypassed):** full acquisition experiment (`run.py` + evaluator/hidden mappings), scoring via `grader_only.json`, sealed exams, and any training.

**Updated status:** the integrated Engine is **no longer blocked from booting**; behavioural evaluation (acquisition/learning/transfer/sealed exams) remains **owner-run**.

---

## 17. Phase 6 — independent native cognitive learning, integration & scalability

**Tested upstream revision `06fea2940a991c0231ee3426b346e583097cd8bc`** (NEXUS-118–143R1 archive). Full reports: `PHASE6-NATIVE-COGNITIVE-LEARNING.md`, `PHASE6-ARCHITECTURE-ATTRIBUTION.md`, `PHASE6-SCALABILITY.md`, `PHASE7-RESEARCH-PROPOSAL.md`, `PHASE6-ARCHITECTURE-DIAGRAM.md`; evidence: `results/phase6-results.json`, `results/phase6-evidence.jsonl`, `results/phase6-scalability.json`; experiment: `experiment/PHASE6-NATIVE-BASELINE-R1/`; repro: `scripts/08-run-phase6.ps1`.

**Method:** three parallel read-only code-analysis workstreams (118–124; 125–128; 136R4–143R1) + **executed** independent probes on the one fully-runnable native component (the `nexus015g` formal VM) using independently constructed fixtures. Maintainer-authorized interfaces and constraints (Discussion #6, comments `20882173`/`20899271`) respected: own test data, isolated memory, no external LLM, no sealed exams, observation callbacks expose only legitimate evidence, and *executing a supplied procedure is not counted as autonomous discovery*.

**Headline findings:**
- **Native symbolic core is genuinely functional (VERIFIED, executed):** `nexus015g` self-test **17/17 PASS**; independent probe **12 PASS / 1 NOT_RUN** — prerequisite discovery, execution, transfer to unseen inputs, composition *execution*, abstention (missing/unsafe/budget/unknown-notation), and fresh-process persistence all work natively.
- **Native induction and native revision are CONFIRMED ABSENT (executed):** the VM cannot induce a rule from examples (E1/E2) and has no revise/retract mechanism (F1). This confirms and extends the Phase-5 central finding on the latest revision.
- **Upstream "learning" results are externally driven (static code review, VERIFIED as code facts):** NEXUS-120–124 hypothesis generation/selection/library = external Python (native VM = executor only; base grammar = 308 ASTs/16 functions; holdout adds no independent evidence for affine tasks). NEXUS-125–128 "HRL Frontier selection" is **observationally equivalent to deterministic graph algorithms** (125 = Python rank read-back; 126 = edge-counting per the repo's own 126R1 audit; 127 = Python BFS; 128 = counting B-evidence); the frozen Frontier **is** a real neural model but is **not causally decisive** in any reported case. NEXUS-136R4–143R1 hypothesis enumeration/update/retraction = external Python (own audits disclaim native generation); 139R1/140 "binding" = external dictionary + pre-parse rewrite; 142R2 "hrl_planned" 72 calls = operation *scheduling* only (identical results to external arm by construction).
- **Scalability (executed, native store):** memory **O(N)** at 226 bytes/procedure; acquisition & exact-key retrieval+execution **O(1)**; JSON reload **O(N)**; retention intact to **N=10,000** (extends Phase 5's N=1,000). No claim beyond measured range; exact-key retrieval only.
- **Provenance gap (non-promotable):** most upstream quantitative claims are **not independently re-verifiable** from the published snapshot — checkpoints and machine-readable run artifacts are largely unpublished (`REPORT.md`-only; `.sha256` sidecars without tensors). Affected results are marked **BLOCKED** with **UNKNOWN/MISMATCH** provenance — a provenance issue, **not** a failed cognitive capability.
- **Taxonomy extended:** every Phase-6 result carries both a **capability status** (PASS/PARTIAL/FAIL/BLOCKED/NOT_RUN/UNSUPPORTED) and a **provenance status** (VERIFIED/UNKNOWN/MISMATCH); UNKNOWN/MISMATCH results are non-promotable until resolved. Historical Phase 1–5 verdicts preserved unchanged.

**Architectural bottom line:** the native core **executes, verifies, abstains, persists and transfers** — but **cannot generate hypotheses, formulate learning objectives, or revise knowledge**; every cognitively loaded step is delegated to external Python. The principal bottleneck is **native hypothesis generation + revision**. Recommended smallest next experiment (Phase 7): a **causal-decisiveness test** of the frozen HRL Frontier selector on answer-free graph topologies (neural selector vs deterministic witness), which determines whether Option A (HRL-routed acquisition) is viable before investing in Option B (native revisable hypothesis generation).

---

## 18. Phase 7A — native HRL Frontier causal contribution & research readiness

**Tested frozen checkpoints:** `FrozenFrontierEngine` (core/head/controller/verifier) from hash-verified clone `9f7b6c4` (source byte-identical to `06fea294`); all four checkpoint SHA-256 hashes match `nexus009_reference.json` (**provenance VERIFIED**). Full reports: `PHASE7A-HRL-CAUSAL-EVALUATION.md`, `PHASE7A-ARTIFACT-REQUIREMENTS.md`, `PHASE7B-NATIVE-LEARNING-PROPOSAL.md`; evidence: `results/phase7a-results.json`, `results/phase7a-evidence.jsonl`; experiment: `experiment/PHASE7A-HRL-CAUSAL-R1/`; repro: `scripts/09-run-phase7a.ps1`.

**Task 1 (Phase 6 review & publication):** five Phase-6 interpretations were independently challenged and **corrected without altering evidence** — (1) absence claims scoped to `nexus015g` only (integrated architecture untested); (2) external Python distinguished into *general algorithms* vs *task-specific answer-encoding* (critique targets the latter); (3) BFS-equivalence stated as **fixture-bound** (other topologies untested); (4) missing checkpoints reaffirmed as **evidence limitation, not negative capability**; (5) latency stated as **consistent with** O(N)/O(1) over the measured range, not proven asymptotic class. Reviewed Phase 6 **committed and pushed** to the evaluation repo (`27c942e`), remote verified.

**Task 3 (central experiment — executed):** does the learned HRL Frontier beat classical algorithms? **Answer: no computational advantage for reachability.** On **answer-free** fixtures (ground truth from an independent BFS oracle; no winner encoded into topology; all mechanisms see the same edge list), across **8 topologies × 4 sizes × 4 reps × 2 seeds = 256 cells**:
- **Frontier accuracy = 1.0000 (sd 0.0000)** on every family, both seeds; **label-permutation invariant**; **robust to irrelevant isolated nodes**; **graceful on incomplete evidence** (matches BFS-on-subgraph at 20–40% edge drop); **crushes a trivial heuristic** on hard graphs (cycle: 1.00 vs 0.33); random control at chance.
- **But BFS is ~1000–1500× faster** at equal accuracy and has **no 16-node capacity cap** (Frontier cannot encode 20/24-node graphs). The neural component is a **genuine learned reasoner** (not a lookup) but is **computationally dominated** by classical BFS for reachability — **equivalent in accuracy, detrimental in speed/capacity**.

**Task 4 (integration feasibility):** routing NEXUS-141–143R1 through the NEXUS-128 HRL selection is **not justified now** — reachability-based selection via Frontier is equally accurate but ~1000× slower and size-capped versus BFS, would require answer-encoding-prone graph construction, and would blur attribution. **Task 2 (resources):** disk audited (~58 GB free); cleanup **proposed, not executed**; selective-LFS strategy adopted (Task 3 used already-present verified checkpoints, zero new download); precise maintainer artifact request drafted (not sent). **Task 5 / Phase 7B:** minimal proposal = **native CEGIS-style induction + revision** over the typed VM grammar (targets the two confirmed-absent capabilities) with measurable acceptance criteria, ablations, and negative controls.

**Status:** Phase 7A results **prepared for review — not committed/pushed** (awaiting approval). No upstream contact.

---

## 19. Phase 7B — established benchmarks & reusable learning mechanisms

**Task 1:** Phase 7A reviewed, sanitized, committed and pushed (`fe1897d`); remote verified.

**Task 2 (8 established benchmarks assessed):** none is *directly compatible* with the native VM's symbolic-procedure interface (an interface/representation mismatch, not a cognitive failure). SyGuS is closest (mechanical constraint→PBE conversion); RL/text/grid benchmarks (XLand-MiniGrid, MiniGrid/BabyAI, ScienceWorld, Symbolic Alchemy) require missing cognitive functionality; ARC-AGI-2 needs visual abstraction absent natively; cvc5 is the canonical reference solver but impractical to drive here (pip binding only, no binary); DreamCoder (MIT) is the best abstraction-discovery reference but impractical to build on Windows CPU. **Licensing flag:** the SyGuS-Org/benchmarks repo contains no LICENSE file (redistribution rights unclear).

**Task 3 (executed, real SyGuS tasks):** on a curated representable subset — native VM **executes+verifies** supplied reference solutions correctly (constant, commutative x+y, and a non-trivial recursive conditional absdiff |x−y|, all PASS on visible+holdout); native VM **cannot synthesize** from examples (A-synth FAIL — confirms Phase 6 on an established benchmark); the upstream synth120 enumerator **discovers** via **external** Python enumeration + native execution (constant.sl PASS, holdout 3/3) but is **unary-only** so cannot represent binary/conditional tasks (commutative, diff UNSUPPORTED). **Attribution preserved:** external discovery is never counted as native; the native VM contributes execution/verification only. Bitvector (hd-03) and sign-conditional/negative (qm_neg_1) tasks are unsupported (functionality absent from the Peano fragment). cvc5 reference BLOCKED (no standalone binary).

**Task 4 (DreamCoder):** assessed as reference baseline / hypothesis-generation / abstraction-discovery component (the capability TRIL lacks); reproduction **BLOCKED** by legacy 2019 Python pins incompatible with 3.11, default OCaml solver/compressor, PyTorch recognizer, and uninitialized submodules — documented precisely, not reconstructed; no simplified replacement implemented.

**Cross-cutting:** established benchmarks confirm the gap is **native hypothesis generation + abstraction discovery**, not execution or verification. Full report: `PHASE7B-ESTABLISHED-BENCHMARKS.md`; evidence: `results/phase7b-results.json`, `results/phase7b-evidence.jsonl`; experiment: `experiment/PHASE7B-SYGUS-R1/`; repro: `scripts/10-run-phase7b.ps1`. **Status: prepared for review — not committed/pushed (awaiting approval).**

---

## 20. Phase 7B correction — premature blockers reassessed (cvc5 & Stitch work)

An earlier Phase 7B draft declared cvc5 and DreamCoder "blocked/impractical" prematurely. Reassessment with official APIs corrected this (full report: `PHASE7B-ESTABLISHED-BENCHMARKS.md`; evidence: `results/phase7b-results.json`):

- **cvc5 Python synthesis API WORKS** (was wrongly blocked): `cvc5.Solver(cvc5.TermManager())` + `setOption("sygus","true")` + `mkGrammar`/`addRules` + `declareSygusVar(name,sort)` + `addSygusConstraint` + `checkSynth`/`getSynthSolution`. Executed: synthesized `constant(x)=0` (real SyGuS `constant.sl`) and all comparative tasks.
- **Stitch WORKS** (new): `stitch-core 0.1.25` (MIT, Windows wheel) discovers **hierarchical abstractions** (`fn_0=(+ a a)`, `fn_1`, `fn_2`) with **1.60× compression** and DreamCoder interoperability — the abstraction-discovery capability TRIL lacks.
- **Comparative evaluation (executed):** cvc5 base grammar shows **exponential search blowup** (c=32 → ~29–31 s); cvc5 + Stitch-learned `double` library is **near-constant** (c=32 → 0.037 s, **~800× faster**) with shallow compositions; native TRIL **executes/verifies** the library-composed solutions correctly on all holdouts but **cannot synthesize**. **A reusable library yields a real subsequent-learning efficiency gain (~800×), not merely compression.**
- **Interactive benchmark:** MiniGrid smoke test **PASS** (Gymnasium API); native VM lacks an RL action-loop interface (requires missing cognitive functionality).
- **Phase 6 audit:** interrupted-checkout 0-byte `.py` files **recovered from intact git objects**; spot-checks confirm Phase 6 findings hold (e.g. `dynamic118.py` mask logic verified).
- **WSL2/Docker:** both present (Ubuntu WSL2, Docker 29.10.2; daemons stopped) — DreamCoder feasible there with legacy-deps setup effort.

**Recommendation:** existing reusable components (cvc5 synthesis + Stitch abstraction discovery) combined with native TRIL execution/verification/persistence form a viable foundation; the only remaining custom-algorithm gap is **native hypothesis generation + native revision** → `PHASE8-PROPOSAL.md`. **Status: uncommitted, for review.**

---

## 21. Phase 8 — Integrated continual learning (cvc5 + Stitch + native TRIL VM)

**Objective:** determine whether cvc5 + Stitch + the native TRIL VM form a resource-efficient
continual-learning system, and run the **B-vs-C control**: does the Phase-7B ~800× speedup reflect
*genuine automatic library learning* or an *obvious hand-supplied primitive* (`double`)?
**Status: EXECUTED — uncommitted, held for review (not published).**
Full report: `PHASE8-INTEGRATED-LEARNING.md`; evidence: `results/phase8-results.json`,
`results/phase8-evidence.jsonl`; experiment: `experiment/PHASE8-INTEGRATED-R1/`; repro: `scripts/11-run-phase8.ps1`.

**Integrated cycle (config D) runs end-to-end (PASS/VERIFIED):** cvc5 synthesizes `f_c(x)=c·x` →
independent holdout evaluator verifies → native TRIL VM (`nexus015g`) executes and confirms →
competency persisted with provenance → Stitch discovers abstractions from solutions solved *so far*
→ mechanical lambda-lifting converts them (behavior-preservation fidelity check, 0 failures;
Stitch `rewrite_check=True`) → later tasks synthesize faster. All 9 tasks solved; all holdout and
native checks correct. **No abstraction is hand-selected using future-task knowledge.**

**B-vs-C control (scaling arm `{x,0,1,+,−}`, 3 reps) — central finding (PASS/VERIFIED):**
- **Hand-supplied `double` alone → ~919× speedup** on c=32 (31.43 s → 0.034 s): the ~800× magnitude
  is mostly *an obvious primitive helping a lot*.
- **Stitch autonomously rediscovers `double`** (`lib_0(x)=x+x`) from solved-so-far programs with no
  hand-selection → **~179×**: automatic library learning is **genuine**, not mere hand-selection.
- **But automatic discovery is ~5× less efficient than optimal hand-selection** (179× vs 919×)
  because the unfiltered auto-library carries redundant add-like abstractions that enlarge the
  search space → motivates a **utility-based abstraction filter**.

**Mechanical conversion is lossy but sound (PASS/VERIFIED):** default Stitch emits curried/
higher-order abstractions that do not port to first-order grammars (C_default admitted only 1);
`no_curried_bodies=True` yields convertible first-order abstractions incl. a clean `double`.
Free-var lambda-lifting preserves variable-sharing when a var repeats but adds trailing params for
context-capturing abstractions; convertibility is corpus-structure-dependent.

**Native VM role (config E, FAIL/VERIFIED for synthesis):** the native VM **executes, verifies and
persists** procedures correctly but **cannot synthesize** (no induction) and discovers no
abstractions. Native branch selection uses the **classical structural matcher** (default
`Selector`), not the learned HRL Frontier. Discovery is external (cvc5 + Stitch); the native
contribution is execution/verification/persistence only.

**Attribution preserved:** no externally synthesized/imported procedure is counted as native
discovery. **Bottleneck:** native hypothesis *generation* (Option B) — not HRL selection (Option A).
**Smallest next experiment:** add a utility-based abstraction filter and re-run B-vs-C on a second,
structurally distinct task family.

---

## 22. Phase 9 — Adaptive knowledge selection, transfer & revision

**Tested revision `06fea294`.** Full reports: `PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md`,
`PHASE9-CROSS-DOMAIN-TRANSFER.md`, `PHASE9-KNOWLEDGE-REVISION.md`; evidence: `results/phase9-results.json`,
`results/phase9-evidence.jsonl`; experiment: `experiment/PHASE9-ADAPTIVE-LEARNING-R1/`; repro: `scripts/12-run-phase9.ps1`.
**Status: EXECUTED — committed locally (no push).**

**Sec 1 (existing solutions):** reused Stitch compression-utility pruning, DreamCoder PCFG, SyGuS typed
nonterminals, and Doyle/de Kleer TMS (+ pure-Python LTMS) rather than implementing new mechanisms without
a demonstrated gap.

**Sec 2+4 (adaptive selection & scalability) [VERIFIED]:** a two-phase protocol learns per-abstraction
**utility from real past outcomes** (no expected solution), then compares selection strategies on large
held-out probes with hard subprocess timeouts. **Adaptive utility-based selection prevents degradation**:
the complete library slowed **15×** (0.007→0.106 s, lib 2→20) on mul_48 while adaptive top-k stayed **flat**
(0.007→0.010 s). **Random selection catastrophically failed** (mul_64 TIMEOUT — picked only linear
distractors that cannot build c·x). **Type-only filtering == complete library** within one sort →
**type compatibility ≠ predictive utility**. Base grammar blows up exponentially on large tasks
(mul_64 base = 11.6 s); a library gives ~1000× speedup. Persistence across a fresh process restart verified.

**Sec 5 (revision) [VERIFIED, orchestration-level]:** a JTMS-inspired dependency-tracking layer
(NOT native — native revision is absent) showed contradiction → **detection, retraction-with-archive
(not overwrite), dependent cascade, reverification, preservation of unrelated knowledge**; empirical-hypothesis
correction distinguished from verified-procedure context-invalidation. All checks passed.

**Sec 3 (cross-domain) [VERIFIED]:** within-sort (Int) transfer **positive** (`double` reused for `x+2y`);
conditional (`ite`) solvable in LIA; cross-sort (Int→BitVec) **rejected by sort mismatch** (type filtering
essential across sorts); recursive/list **not representable** in the native Peano fragment.

**Sec 6 (TRIL contribution, objective) [VERIFIED]:** native VM, Python evaluator, and cvc5 all verify
correctly and persist across restart; BUT a plain **Python evaluator is ~92× faster** than the native Peano
VM (0.000038 s vs 0.0035 s). Native synthesis/revision remain **absent**. External synthesis/abstraction
not claimed as native.

**Phase 9 adaptive-learning architecture (orchestration level):**
```mermaid
flowchart LR
  Task["New task + spec"] --> Retrieve["Retrieve relevant competencies<br/>(adaptive top-k by learned utility)"]
  Retrieve --> Synth["Synthesize candidates<br/>(cvc5 — external)"]
  Synth --> Verify["Independent verification<br/>(holdout evaluator)"]
  Verify --> Exec["Execute + verify<br/>(native TRIL VM nexus015g)"]
  Exec --> Persist["Persist with provenance<br/>(dependency-tracked store)"]
  Persist --> Discover["Discover abstractions<br/>(Stitch — external)"]
  Discover --> Convert["Mechanical lambda-lifting<br/>(fidelity-checked)"]
  Convert --> Lib[("Competency library<br/>(+ utility scores + deps)")]
  Lib --> Retrieve
  Contradiction["Contradictory evidence"] --> TMS["Revision (JTMS-inspired,<br/>orchestration-level)"]
  TMS --> Lib
  Lib -. "native synthesis/revision ABSENT" .-> Gap["Bottleneck: native<br/>hypothesis generation"]
```

**Bottleneck:** native **hypothesis generation** (induction) and native **revision** — still absent;
selection/revision demonstrated here are orchestration-level. **Smallest next experiment:** a
**spec-conditioned utility selector** (relevance-weighted) vs global-utility on cross-family probes.

## 23. Phase 10 — Autonomous experimental learning (AALpy active automata learning)

> **Phase 11 correction notice:** the remainder of this section is preserved as the original Phase 10
> record. Its 6–8× efficiency headline, environment blocker classifications, offline-detection framing,
> and architecture-wide absence wording are **superseded** by `PHASE10-CORRECTIONS-PHASE11.md` and
> section 24 below. Do not use the original headlines as current conclusions.

**Tested revision `06fea294`.** Full reports: `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md`,
`PHASE10-ENVIRONMENT-MODEL-LEARNING.md`; evidence: `results/phase10-results.json`,
`results/phase10-evidence.jsonl`; experiment: `experiment/PHASE10-ACTIVE-LEARNING-R1/`; repro: `scripts/13-run-phase10.ps1`.
**Status: EXECUTED — committed locally (no push).** Tool: **AALpy 2.1.0** (established active
automata-learning library), reused unmodified; no custom benchmark or algorithm.

**Sec 1 (reproduce established benchmark) [VERIFIED]:** AALpy's Angluin DFA (4 states) reproduced —
active **L\*** learned the correct 4-state DFA (17 membership queries + 354 equivalence steps, 3 rounds,
held-out acc 1.00); passive **RPNI** learned it from 400 traces (acc 1.00).

**Sec 2 (environment) [BLOCKED/VERIFIED]:** Symbolic Alchemy (`dm_alchemy`) and XLand-MiniGrid
(`xland-minigrid`) are **not on PyPI** (source builds need DeepMind dm-env/dm-tree and JAX respectively).
MiniGrid 3.4.0 runs (Gymnasium smoke test passed) but is a partially-observable visual RL env unsuited to
discrete active automata learning without a disallowed task-specific adapter. **Selected environment:**
AALpy's own established benchmark SULs (Angluin DFA + randomly generated Mealy machines) — deterministic,
resettable, hidden internal state, no custom world/adapter.

**Sec 3/4 (comparative: random vs passive vs active) [VERIFIED]:** on random 4-state Mealy machines
(seeds 11/22/33/44), **active L\* reached a fully correct model (held-out acc 1.00 on every seed) with only
43–48 membership queries** (139–190 steps, 2 rounds, ~0.005 s). **Passive RPNI at a matched budget reached
only 0.69–0.99** and needed **~6–8× more interactions** (~272–376 traces / ~958–1264 steps) for 1.00;
random exploration covered 0.75–1.00 of transitions. Active learning is ~6–8× more interaction-efficient.

**Sec 5 (persistence / adaptation / transfer) [VERIFIED]:** learned model **persists** across a real process
restart (470-byte `.dot` reloaded in a fresh subprocess). A **rule change is detected** via misprediction
(acc 1.00→0.565) and **corrected by re-learning** (46 queries → 1.00; not incrementally patched).
**No cross-environment transfer (acc 0.00)** — memorization ≠ meta-learning.

**Sec 6 (architecture) [VERIFIED assessment]:** integrating AALpy-learned finite-state models with
cvc5/Stitch is **not currently justified** (representation mismatch: transition systems vs typed procedure
terms; no demonstrated gap; simpler separate solutions perform well). **Native TRIL contributes no
active-learning capability** — the native VM (`nexus015g`) has no membership/equivalence query loop,
observation table, or active-learning mechanism (capability **UNSUPPORTED**). Config E (active+synthesis)
NOT_RUN; Config F (with/without TRIL) UNSUPPORTED.

**Attribution (critical):** every learning result is produced **entirely by AALpy** (external established
library). These results characterize what an established external active-learner can do; they are **not**
evidence of native TRIL intelligence.

**Phase 10 active-learning architecture (external AALpy; TRIL not involved in learning):**
```mermaid
flowchart LR
  Env["Unknown stateful environment<br/>(Mealy/DFA — hidden state)"] -->|"membership queries<br/>input seq -> output seq"| SUL["AutomatonSUL<br/>(query interface only)"]
  SUL --> Lstar["Active L* / L#<br/>(AALpy — external)"]
  Lstar -->|"counterexample-guided rounds"| Eq["Equivalence oracle<br/>(RandomWalk conformance)"]
  Eq --> Lstar
  Lstar --> Model["Learned predictive model<br/>(Mealy/DFA)"]
  Model --> Persist[("Persist / reload<br/>(.dot, fresh process)")]
  Model --> Detect["Rule-change detection<br/>(misprediction)"]
  Detect --> Rel["Re-learn (AALpy)"]
  Rel --> Model
  Model -. "no cross-env transfer (0.00)" .-> NoMeta["memorization != meta-learning"]
  TRIL["Native TRIL VM nexus015g"] -. "active learning ABSENT<br/>(no query loop / obs table)" .-> Gap["Bottleneck: native<br/>autonomous model learning"]
```

**Bottleneck:** native **autonomous model learning** was not exposed in the tested `nexus015g` interface;
integrated native absence remains UNKNOWN, while related external/hybrid mechanisms are mapped separately.
**Smallest next experiment
(Phase 11 candidate):** test whether a learned predictive model can **reduce cvc5 synthesis search cost** by
generating targeted training examples — only after a concrete task demonstrates such a gap.

## 24. Phase 11 — Cognitive architecture research, corrections, and TRIL improvement

**Current source revision `d4a53b14714d93a7deb8ae14088c5ec6c57d5215`.** Reports:
`PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md`, `PHASE11-TRIL-MECHANISM-MAP.md`,
`PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`, `PHASE11-ARCHITECTURE-DIAGRAM.md`, and the authoritative
Phase 10 addendum `PHASE10-CORRECTIONS-PHASE11.md`. Evidence: `results/phase11-results.json`,
`results/phase11-evidence.jsonl` and `results/phase11-results.sha256`; frozen-run receipt:
`experiment/PHASE11-COGNITIVE-ARCH-R1/phase11_run_context.json`; experiment:
`experiment/PHASE11-COGNITIVE-ARCH-R1/`; repro: `scripts/14-run-phase11.ps1`. **Status: executed source/reference probes locally; local only, not pushed.
No TRIL improvement was implemented.**

### 24.1 Phase 10 corrections [VERIFIED]

- The original active/passive comparison omitted active conformance actions/resets and compared
  membership-only active cost with total passive dataset cost. The final paired re-audit counts learning
  and conformance interactions separately, records whole-query cached queries, collects passive data through the same SUL,
  and uses identical held-out sequences across arms.
- At exactly matched total actions/resets, active/passive-total mean accuracy is **0.998125/0.995000** at
  budget 250 and **1.0/1.0** at budgets 1000 and 5000. Eleven of 12 pairs are exactly equal; one differs
  by 0.0125. The original **6–8× headline is withdrawn**. This small four-state fixture result does not
  prove active learning never helps under other scales or oracles.
- Original adaptation was **complete relearning**. Complete/fresh/reference-assisted Adaptive L# all
  reached 1.0 on three mutations; complete/adaptive total-action ratios were **0.9835/1.0745/1.0644**,
  with about 1000 conformance actions per adaptive run. Adaptive L# is not established as incremental
  revision or as consistently cheaper. A separate online monitor detected mismatches after 15/21/2
  actions; the original detection was offline evaluator accuracy measurement.
- **XLand-MiniGrid is executable:** official `xminigrid 0.9.3` CPU smoke passed with 44 environments,
  6 benchmarks, and valid reset/four-step `[5,5,2]` observations. Dataset SHA-256 was verified before
  deserialization; ruleset ID 10022/21000 and the Apache-2.0 receipt were recorded without logging
  ruleset contents (`xland_dataset_provenance.json`).
- **Symbolic Alchemy is executable:** symbolic Python smoke passed without Unity/Docker. Initial
  protobuf errors were caused by CRLF expansion of binary checkout bytes, not LFS pointers. Canonical
  binary recovery plus NumPy 1.23.5/SciPy 1.10.1 produced **88/88 official tests OK**, independently
  reproduced by the packaged runner; exact times and hashes are in the regenerated audit artifacts. Current NumPy exposes a separate legacy `np.stack`
  compatibility issue. Smoke JSON contains shapes/hashes only; full-suite fixture/expected-output
  payloads are redacted in published logs and hidden runtime state is not inferred. These are
  environment results, not autonomous learning.

### 24.2 Established reference architectures [VERIFIED external / UNKNOWN for ICARUS]

- **Soar** (`6956c1942254c5b3f428bdd634a2a071511fe4c3`, BSD-2-Clause): official `soar-sml 9.6.5`
  Blocks World ablation produced **1 new production with `chunk always` versus 0 with `chunk never`**,
  with identical 20 sourced productions, 5 decisions, and 55 firings. Evidence is limited to this demo;
  Soar semantic/episodic memory and RL were not executed.
- **OpenNARS for Applications** (`dc4efd0abd520cdb79bf53bfa3c285ebb24f2e8a`, MIT): separate static
  Linux/musl build under WSL2; C tests and four official NAL examples returned 0 with expected operation
  traces for goal-directed selection, active questioning, expectation-sensitive choice, and planning.
- **Hyperon** (`3f76dc460da6961f57f69f6c3e550c59c74ada83`, MIT, pre-alpha): four official Metta scripts
  and official 5-test/8-test Python suites passed. This is installation/example evidence only.
- **ICARUS:** official manual retrieval receipt `icarus_manual_receipt.json` records HTTP 200 and
  285,890 bytes, but no official implementation was
  obtained; documented URLs returned 404/TLS/403. Hierarchical skill learning and related mechanisms are
  **author claims only**, status **NOT_RUN / UNKNOWN**, non-promotable.

### 24.3 Current TRIL mechanism map [S/M/NV]

The current sparse/LFS-limited source audit found bounded/external hypothesis proposal, planning,
memory, verification, and revision mechanisms in several lineages. Therefore **architecture-wide claims
that no related mechanism exists are unsupported**; narrower integrated-native absence remains UNKNOWN,
and `nexus015g` findings remain component-scoped. Canonical Git blobs of root Academy modules are
byte-identical to Phase 6 (the sparse/dirty historical worktree was not used), while newer
NEXUS-128R1–151A directories require separate classification.

- Engine-078 acquisition is a fixed two-port CATALOG pipeline with external graph/dispatch and frozen
  HRL path scoring; it is not arbitrary program synthesis.
- Academy LGG induction/bounded rewriting and active study organization are external Python around frozen
  models; native symbolic Journal/VM storage coexists with external JSON memory and learned components.
- Current docs say NEXUS-125–128 are separate/not yet integrated and the next HRL integration is proposed,
  not implemented (maintainer claims).
- NEXUS-128R1 and NEXUS-142 reports are explicitly **FAIL** with logging TypeErrors; NEXUS-141 says
  **IMPLEMENTED_NOT_RUN**; NEXUS-151A is a maintainer audit reporting 1 correct/29 wrong accepted cases
  and missing semantic-grounding checks. Underlying JSON/checkpoints are unavailable as LFS pointers.
  These results are non-promotable, not proof of universal cognitive failure.

### 24.4 Recommendation and final assessment

**Smallest next experiment [NOT_RUN / UNKNOWN]:** source-gated **native verified-derivation chunking**
in the existing formal VM. Gate 0 must first find any equivalent existing mechanism. A native verified
trace would produce a candidate chunk, followed by independent semantic-equivalence checking, unseen-input
reuse, real restart persistence, and no-chunk/exact-memoization/supplied-invalid/external-generator
controls. If chunking already exists, substitute a native revision-provenance experiment using existing
Journal/EvidenceMemory interfaces. Proposed thresholds are not achieved results.

1. Current TRIL has native symbolic execution/storage and many hybrid/external mechanisms; Phase 11
   establishes no new integrated native learning capability.
2. Open-ended native competency discovery remains undemonstrated; bounded external induction exists.
3. Reliable current integrated revision is unverified, but revision mechanisms are not absent everywhere.
4. Acquired-knowledge benefits remain phase- and representation-specific; no new scalability claim is made.
5. The bottleneck is integrated native open-ended generation and provenance-preserving revision.
6. Prioritize the small native derivation/chunking question over default HRL routing or Adaptive L#;
   broader native hypothesis generation remains a later option if Gate 0 confirms the gap.

**Attribution:** AALpy, Soar, OpenNARS, Hyperon, Alchemy, and XLand results belong to those external
implementations. No external LLM, hidden grader, upstream modification, integrity bypass, or unsupported
general-intelligence claim was used. Original negative and inconclusive evidence is preserved.
