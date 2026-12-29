"""Robustly update TRIL-NEXUS-EVALUATION.md: keep everything before the Phase 1
'## 10. Final assessment' marker, then append the Phase 2 section, an updated
final assessment (potential vs demonstrated), and the deliverables section."""

from pathlib import Path

MD = Path(__file__).resolve().parent.parent / 'TRIL-NEXUS-EVALUATION.md'
text = MD.read_text(encoding='utf-8')
marker = '## 10. Final assessment'
idx = text.index(marker)
head = text[:idx].rstrip() + '\n\n---\n\n'

tail = """## 10. Phase 2 — native cognitive core (HLR/HRL, Frontier, memory, Academy)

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
| **015H + 015IR2 formal-memory provenance** (summary.json recorded hash vs data file) | **MISMATCH — fails closed** |

Every *model* checkpoint is intact. The **only** failures are the formal-memory *provenance* gates: both `015H` and `015IR2` `summary.json` files record `memory_sha256`/`notation_sha256` values that **do not match the committed data files** (e.g. 015H formal_memory recorded `5f6aeefc…` vs actual `e83d71aa…`). The gate **correctly fails closed** — evidence the validation mechanism is genuine — but the **full integrated runtime is not reproducible from the public snapshot alone** (the owner's local artifacts presumably match).

### 10.3 Full Engine (078) boot — BLOCKED (two independent reasons)
1. **Integrity:** the 015H/015IR2 formal-memory provenance mismatch above (gate fails closed; not bypassed).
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
<WORKSPACE>\\
├── TRIL-NEXUS-EVALUATION.md          (this report; Phase 1 + Phase 2)
├── results\\
│   ├── evaluation-results.json       (25 capabilities; Phase 1 + Phase 2 statuses)
│   ├── evidence.jsonl                (96 evidence lines)
│   ├── reproduce_nexus115.json       (Phase 1 exact reproduction)
│   ├── independent_results.json      (Phase 1 unseen-case + baseline)
│   ├── evidence_cases.jsonl          (Phase 1 per-test-case evidence)
│   ├── phase2_memory.json            (Phase 2 memory tests)
│   ├── phase2_vm.json                (Phase 2 formal-VM acquisition tests)
│   ├── phase2_hlr.json               (Phase 2 learned-core reasoning tests)
│   └── phase2_engine_boot.json       (Phase 2 Engine boot / gate result)
├── harness\\
│   ├── tril_loader.py, baseline_parser.py, reproduce_nexus115.py,
│   ├── independent_eval.py, consolidate.py, consolidate_phase2.py,
│   ├── fetch_artifacts.py, manifest_core.json, manifest_native_core.json,
│   ├── phase2_memory.py, phase2_vm.py, phase2_hlr.py, phase2_engine_boot.py,
│   ├── update_report_phase2.py
│   └── stubs\\language093.py, shims\\spacy.py, shims\\transformers.py
├── scripts\\
│   ├── 01-setup-environment.ps1
│   ├── 02-fetch-verify-checkpoints.ps1
│   ├── 03-run-independent-evaluation.ps1
│   └── 04-owner-run-commands.ps1     (single owner-run commands; NOT executed here)
└── repo\\tril-nexus\\                  (read-only clone at commit 91e14de5…)
```

**Reproduce Phase 1 (PowerShell, from `<WORKSPACE>`):**
```powershell
.\\scripts\\01-setup-environment.ps1
.\\scripts\\02-fetch-verify-checkpoints.ps1
.\\scripts\\03-run-independent-evaluation.ps1
```

**Phase 2 harness (Python, after fetching manifests):**
```powershell
.\\venv\\Scripts\\python.exe -B .\\harness\\fetch_artifacts.py .\\harness\\manifest_core.json
.\\venv\\Scripts\\python.exe -B .\\harness\\fetch_artifacts.py .\\harness\\manifest_native_core.json
.\\venv\\Scripts\\python.exe -B .\\harness\\phase2_vm.py
.\\venv\\Scripts\\python.exe -B .\\harness\\phase2_memory.py
.\\venv\\Scripts\\python.exe -B .\\harness\\phase2_hlr.py
.\\venv\\Scripts\\python.exe -B .\\harness\\phase2_engine_boot.py
.\\venv\\Scripts\\python.exe -B .\\harness\\consolidate_phase2.py
```

**Owner-run experiments (not executed here):** see `scripts/04-owner-run-commands.ps1`. The full integrated Engine boot additionally requires the owner's local formal-memory artifacts that match the 015H/015IR2 summary provenance hashes (the public snapshot's do not), and declared spacy/transformers dependencies.

---

*All quantitative claims are backed by `results/evidence.jsonl` and the referenced artifacts. Negative results are reported as observed. Phase 1 findings are preserved; Phase 2 adds the native-core evaluation.*
"""

MD.write_text(head + tail, encoding='utf-8')
print('report updated. new length:', len(head + tail), 'chars')
print('Phase 2 section inserted; final assessment updated; deliverables renumbered to 12.')
