# Phase 3 — Language Generalization: Can established neural NLP mechanisms improve TRIL-Nexus semantic/compositional generalization without an external LLM or HLR/HRL backbone changes?

**Workspace:** `<WORKSPACE>` · **Experiment version:** `experiment/PHASE3-LANGGEN-R1` · **Repo commit:** `91e14de5a00123b599ab3a6c4228b9351dd6d887`
**Nature:** independent research proof-of-concept. **All mechanisms are inference-time, read-only on SHA-256-verified checkpoints. No retraining, no upstream modification, no external LLM, no HLR/HRL backbone change, no integrity check bypassed.** This fully respects the repo's owner-run "you are not allowed to run anything" convention — only read-only neural inference was executed (same authorization as Phase 1/2).

---

## 1. Investigation of the existing implementation (NEXUS-115 / 116R1 / 116R2R1)

### 1.1 Mechanisms that ALREADY exist (verified from source)

| Mechanism | Where | Verdict |
|---|---|---|
| **Attention / contextual embeddings** | `TransducerR9/R8` Transformer encoder (`nexus028r9_model.py`) + factor-specific attention pools (`model113.factor_representation`) | Present |
| **Character n-gram representations** | `ngrams = EmbeddingBag(4096)` of hashed char 3/4-grams (`nexus028r8_model.char_ngram_ids`, blake2b) | Present — this is why OOV *verbs* generalized (5/5 in Phase 1) |
| **Copy / pointer mechanism** | `ptrq`/`ptrk` produce a `vocab_size + source_len` copy distribution; role pointer copies `words[argmax]` (the raw token) | **Present and sound** — a genuine Pointer-Network-style copy |
| **Argument masking** | `encode_parse115` (`model115.py`) | Present — **and this is the defect** |
| **Semantic Contract v2** | `corpus113.py` (factors × roles × constraints) | Present |
| **Beam search + verification** | `model111r1.beam_realize` + post-hoc re-parse (`beam_verified`) | Present — but verification is **post-hoc**, not incremental |

**Do-not-reimplement principle applied:** the copy/pointer mechanism and char n-grams already exist, so Variant B isolates and fixes the *masking* weakness rather than duplicating the pointer.

### 1.2 Actual cause of the unseen-entity generalization failure — CONFIRMED

`encode_parse115` normalizes only a **fixed lexicon of 31 known entity words** to a canonical `@ent` representation (`id=1, shape=1, ngrams("@ent")`). An out-of-vocabulary entity keeps its surface `shape` + char-n-grams, producing an encoder representation the role-pointer and factor heads were **never trained on**. The word-embedding id is `1` (`<unk>`) for *both* masked-known and OOV tokens — the *only* differences are `shape` and n-grams, which is exactly what breaks the learned pointer signature.

**Decisive probe** (`harness/phase3_probe.py`): normalizing the gold argument positions to `@ent` on the **same frozen checkpoint, no retraining**, makes every unseen case parse **perfectly**:

| Input | Original | Oracle-masked |
|---|---|---|
| `grace has 9 oranges.` | `@ask_owner/@who_has`, item="9" ✗ | `@statement/@subject_verb_object`, owner=grace, item=oranges, qty=9 ✓ |
| `the drawer contains 11 tokens.` | ✗ | owner=drawer, item=tokens, qty=11 ✓ |
| `there are not 15 marbles in the barrel.` | ✗ | `@there_in/@negative`, owner=barrel ✓ |
| `which green drawer contains 10 keys?` | ✗ | `@which_entity`, @type=drawer, @color=green ✓ |

**Root cause = the masking criterion, not the pointer/factor mechanisms.**

---

## 2. Established approaches → reusable principles

| Method | Principle | Reuse in TRIL |
|---|---|---|
| **Pointer Networks** (1506.03134) | Attention as a pointer to input **positions**, copying values regardless of lexical identity → handles OOV | Pointer already exists; fix *what it attends to* via dynamic masking (Variant B) |
| **ByT5** (2105.13626) | Byte/sub-word representation eliminates OOV | Char n-grams already present; tension: masking to one `@ent` destroys identity — resolved by binding via position-pointer that copies the raw surface form |
| **PICARD** (2109.05093) | **Incremental** constrained decoding — mask invalid continuations *during* beam search, not post-hoc | Variant C: contract validator + abstention (parser) — see §4 limitation on true incrementality |
| **COGS** (2010.05465) | Compositional generalization: primitive→composite, words in novel roles (strong systematicity) | Drives the frozen test-set design (reversed roles, novel combos) |

No pretrained external LM and no LLM-generated answers were used anywhere.

---

## 3. Experimental design

Four variants share the **same frozen NEXUS-115 parse checkpoint**; only the inference-time mechanism differs (controlled comparison). Gold frames are used **only for scoring** (and for the clearly-labeled `B_oracle_diag` diagnostic), never by inference.

- **A — Original baseline:** stock `parse_factors` (fixed-lexicon masking). Also run on the NEXUS-116R1 composed checkpoint (`A116R1_composed`).
- **B — Dynamic entity binding:** replace the fixed entity lexicon with a **dynamic closed-class-exclusion** criterion (mask every token that is not a function word or known verb to `@ent`) and bind arguments through the **existing** position pointer (which copies the raw token). `B_oracle_diag` masks gold positions (diagnostic upper bound only).
- **C — Constrained semantic decoding:** stock parse + a **Semantic Contract v2 structural validator** that **abstains** (returns no commitment, preserves the raw utterance) when the frame is structurally invalid.
- **D — Combined:** B + C.
- **Negative control:** the deterministic rule baseline (`harness/baseline_parser.py`).

**Frozen test set** (`src/frozen_tests.py`, 45 cases): seen sanity · unseen names · unseen object labels · unseen quantities · unseen colors/types · reversed entity roles (COGS strong systematicity) · novel relation combinations (held-out combos) · multiple entities+constraints · negation · ambiguous statements · unsupported concepts (negative controls) · COGS-inspired primitive→composite. `in_scope=False` marks cases exceeding Semantic Contract v2 scope (reported separately).

---

## 4. Results

### 4.1 Headline metrics (`phase3-results.json → headline`)

| Variant | In-scope exact (n=33) | Unseen subset (n=22) | Retention (seen) | Neg-ctrl abstain (n=10) | Neg-ctrl false-accept |
|---|---|---|---|---|---|
| **A original** | 8/33 = **0.242** | 1/22 = **0.045** | 7/7 | 0/10 | **8/10** |
| A 116R1 composed | 8/33 = 0.242 | 1/22 = 0.045 | 7/7 | 0/10 | 8/10 |
| **B dynamic** | **32/33 = 0.970** | **22/22 = 1.000** | 7/7 | 0/10 | 6/10 |
| B oracle (diag) | 32/33 = 0.970 | 22/22 = 1.000 | 7/7 | — | — |
| **C constrained** | 8/33 = 0.242 | 1/22 = 0.045 | 7/7 | 2/10 | 8/10 |
| **D combined** | **32/33 = 0.970** | **22/22 = 1.000** | 7/7 | **4/10** | 6/10 |
| **deterministic baseline** | **32/33 = 0.970** | **22/22 = 1.000** | 7/7 | **9/10** | **1/10** |

**The single in-scope miss shared by B, B-oracle and the baseline** is `the bag has 2 stones.` — a surface-cue-conflict case (article "the"+owner "bag" signal containment; verb "has" signals possession) whose gold is debatable; all systems independently chose containment. It is a genuine ambiguity, not a Variant-B defect.

### 4.2 Per-category parse (in-scope exact/n)

| Category | A | B dynamic | D combined | baseline |
|---|---|---|---|---|
| A_seen | 7/7 | 7/7 | 7/7 | 7/7 |
| B_unseen_names | 0/5 | **5/5** | **5/5** | 5/5 |
| C_unseen_items | 0/4 | **4/4** | **4/4** | 4/4 |
| D_unseen_constraints | 0/4 | **4/4** | **4/4** | 4/4 |
| E_novel_combos | 0/3 | 2/3 | 2/3 | 2/3 |
| F_reversed_roles | 1/3 | 2/3 | 2/3 | 2/3 |
| G_multi_constraint | 0/2 | **2/2** | **2/2** | 2/2 |
| H_negation | 1/4 | **4/4** | **4/4** | 4/4 |
| K_cogs_compositional | 0/4 | 3/4 | 3/4 | 3/4 |

### 4.3 Realization roundtrip — improved parsing restores verification

The realizer can already *emit* unseen entities (copy mechanism), but Phase 1 showed the parser could not *verify* them (asymmetry). With Variant B/D parsing:

| Frame | Realizer top text | A verifies | B verifies | D verifies |
|---|---|---|---|---|
| seen | `alice possesses 3 apples` | Y | Y | Y |
| unseen | `grace possesses 9 oranges` | **n** | **Y** | **Y** |
| unseen neg | `jack does not possess 13 marbles` | **n** | **Y** | **Y** |
| unseen containment neg (116R1) | `there are not 15 marbles in the barrel` | **n** | **Y** | **Y** |
| unseen containment neg (115, truncated) | `there are not 15 marbles` | n | n | n |

The last row is important: when the realizer genuinely truncates (115), **no** variant falsely verifies it — improved parsing does not fabricate verification. When 116R1 produces the correct full text, B/D now verify it (A could not).

### 4.4 Negative controls — honest limitation

Neural variants still **fabricate contract-valid frames** for unsupported input (`what is 2+2?`, `alice likes 3 apples.`, `bob wants 2 books.`) — false-accept 6–8/10 vs baseline 1/10. The Contract v2 validator (C/D) catches **structurally malformed** fabrications (e.g. missing quantity → abstain) but **cannot** catch well-formed-but-semantically-unsupported ones. Per the evaluation rule, *a structurally valid but semantically incorrect output counts as a failure* — so C/D are **PARTIAL** on abstention, and ambiguity is not preserved (neural variants commit to one reading; the baseline abstains).

---

## 5. Metrics summary

- **Exact semantic parsing accuracy:** A 0.242 → B/D **0.970** (in-scope); unseen subset A 0.045 → B/D **1.000**.
- **Unseen-entity binding accuracy:** A 0.045 → B/D **1.000** (owner/item/quantity/constraints bound correctly).
- **Compositional generalization:** novel combos 0→2/3, COGS-compositional 0→3/4 (matches baseline).
- **Semantic realization accuracy (roundtrip verify):** unseen frames verified by B/D but not A (§4.3).
- **Invalid semantic output rate:** A 12/45, B 4/45, C 0/45 (abstains instead), D 0/45.
- **False acceptance / abstention:** §4.4 — neural variants lag the baseline on unsupported input.
- **Retention of existing competencies:** 7/7 seen across all variants (no regression).
- **Model parameter count:** **1,343,034 — unchanged** (inference-time mechanisms add ~0 learned params; the validator/masker are deterministic code).
- **Resources:** peak RSS **283 MiB**, total runtime **3.8 s**, CPU, **0 VRAM**, parse latency ~ms/case. Compact and LLM-independent.

---

## 6. Final questions

1. **Can TRIL process unknown entities without retraining for every new label?** **Yes.** Variant B binds unseen names/items/quantities/colors/types at **22/22** (vs A's 1/22) using the **same frozen checkpoint** — no retraining — by normalizing argument spans dynamically and binding via the existing position pointer. *Caveat:* it binds entity **identity** (the surface span), not entity **meaning**.
2. **Can familiar semantic structures be combined in genuinely unseen ways?** **Partially.** B lifts novel-combination and COGS-compositional cases to baseline level (2/3, 3/4), but genuinely out-of-contract combinations (e.g. possession+`there_in`) remain unsupported, and surface-cue-conflict cases stay ambiguous.
3. **Which improvement provides measurable benefit?** **B (dynamic entity binding)** provides the large gain (in-scope 0.242→0.970). **C (constrained decoding/abstention)** alone does not improve generalization (stays 0.242) but adds partial abstention; **D** combines both (best neural: 0.970 + some abstention). B is the decisive mechanism.
4. **Is the resulting architecture still compact and independent of external LLMs?** **Yes.** Same 1,343,034 params, inference-time only, 283 MiB RSS, 3.8 s, CPU, no external model.
5. **Does improved language processing preserve access to native cognitive competencies?** **At the language interface, yes** — the validator abstains on the *commitment* while preserving the raw utterance (`raw_text_preserved`), consistent with the project's permanent gate that no parser/validator may veto HLR access to evidence; and B restores realize→verify for unseen entities (§4.3). *Caveat:* full HLR/HRL integration remains **BLOCKED** from Phase 2 (015H/015IR2 provenance + undeclared spacy/transformers deps), so end-to-end native access was not re-executed here.
6. **What remains unsolved?** (a) **Open-vocabulary semantic meaning** — B binds *who/what* occupies a role but not *what the entity means*; (b) **multi-turn / discourse understanding** — not tested, single-utterance only; (c) **fabrication on structurally-valid-but-unsupported input** (false-accept 6–8/10) and **ambiguity preservation**; (d) **OOV-verb tradeoff** — B's closed-class verb list means unseen *verbs* may be masked and mis parsed (the original handled OOV verbs via n-grams), so B and the original have complementary strengths; (e) true **incremental** PICARD-style decoding during beam search (C here is a post-hoc validator + abstention, not token-level incremental masking).

---

## 7. Reproduce

```powershell
cd <WORKSPACE>
.\scripts\05-run-phase3.ps1            # runs the full Phase 3 evaluation (read-only inference)
```

Or directly:
```powershell
.\venv\Scripts\python.exe -B .\experiment\PHASE3-LANGGEN-R1\run_phase3.py
.\venv\Scripts\python.exe -B .\experiment\PHASE3-LANGGEN-R1\augment_headline.py
```

**Deliverables:** `PHASE3-LANGUAGE-GENERALIZATION.md` (this file) · `phase3-results.json` · `phase3-evidence.jsonl` · `experiment/PHASE3-LANGGEN-R1/` (versioned source + frozen tests) · `scripts/05-run-phase3.ps1`.

**Owner-run follow-up (optional, NOT executed):** retraining a model that handles *both* unseen entities *and* OOV verbs simultaneously would require training — which the repo reserves for the owner. See `scripts/04-owner-run-commands.ps1`. It is **not required** for the Phase 3 result, which is obtained at inference time.

---

*All quantitative claims are backed by `phase3-evidence.jsonl` (one line per case×variant) and `phase3-results.json`. Negative results (fabrication, ambiguity, OOV-verb tradeoff) are reported as observed. Phase 1/2 findings are preserved in `TRIL-NEXUS-EVALUATION.md`.*
