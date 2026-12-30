# Phase 11 — Cognitive Architecture Research

**Status:** official-reference experiments executed locally; **local only, not pushed**.  
**Objective:** study established cognitive architectures and extract scientifically useful reference
mechanisms for improving TRIL-Nexus, without building a replacement architecture or introducing an
external LLM into a cognitive runtime.  
**Current TRIL source revision inspected:** `d4a53b14714d93a7deb8ae14088c5ec6c57d5215`.

## 1. Evidence rules

This report uses four distinct evidence tags:

- **S — source:** direct inspection of official source or documentation.
- **E — executed:** independent local execution with a recorded command/result artifact.
- **M — maintainer/author claim:** a project report, manual, README, or docstring assertion that was not
  independently reproduced here.
- **NV — not verified:** the available artifacts do not permit independent behavioral verification.

A successful official example is evidence for that example and implementation only. It is not evidence
of general intelligence, of TRIL capability, or of a benefit after integration. Likewise, a mechanism
visible in source is not promoted to an executed capability without a runtime result.

## 2. Official implementations and revisions

| Architecture | Official source / revision | License checked | Local execution | Status |
|---|---|---|---|---|
| **Soar** | https://github.com/SoarGroup/Soar — `6956c1942254c5b3f428bdd634a2a071511fe4c3` | BSD-2-Clause (`LICENSE.md`) | `soar-sml 9.6.5`; official Blocks World chunking demo and ablation | **PASS / VERIFIED** for the executed demo |
| **OpenNARS for Applications** | https://github.com/opennars/OpenNARS-for-Applications — `dc4efd0abd520cdb79bf53bfa3c285ebb24f2e8a` | MIT (`LICENSE`) | Separate static Linux/musl `NAR` build under WSL2; C tests and four official NAL examples | **PASS / VERIFIED** for those tests/examples |
| **ICARUS** | Official manual: http://www.isle.org/~langley/papers/manual.pdf | Not established for an implementation | Hashed retrieval receipt `icarus_manual_receipt.json`; no official implementation obtained | **NOT_RUN / UNKNOWN** |
| **OpenCog Hyperon** | https://github.com/trueagi-io/hyperon-experimental — `3f76dc460da6961f57f69f6c3e550c59c74ada83` | MIT (`LICENSE`) | `hyperon 0.2.10`; four official Metta scripts and two Python unittest suites | **PASS / VERIFIED** for smoke/tests; project is pre-alpha |

Build tooling was isolated as well: `ziglang 0.17.1` was used for the separate OpenNARS build. Its
Python wrapper is MIT-licensed; bundled toolchain/components retain separate licenses and notices.
Soar's upstream license likewise references included software. No official clone was edited. The
evaluation repository does not redistribute these source trees, binaries, environments, or datasets.

## 3. Soar — executed chunking evidence

### 3.1 Official agent and controlled ablation

The unmodified agent was:

```text
UnitTests/SoarTestAgents/Chunking/tests/
ChunkingDemoTests_Demo_Blocks_World_Operator_Subgoaling.soar
```

The official reference is `UnitTests/SoarUnitTests/ChunkingDemoTests.cpp`,
`Demo_Blocks_World_Operator_Subgoaling` (six decisions, one expected chunk). The experimental setting
was applied **after** sourcing because the agent sets its own learning policy while loading. Fresh
kernels were used for each arm.

| Measurement | `chunk always` | `chunk never` |
|---|---:|---:|
| Productions sourced | 20 | 20 |
| Decision cycles executed (budget 6) | 5 | 5 |
| Production firings | 55 | 55 |
| New productions after run | **1** | **0** |
| Total productions after run | 21 (20 user + 1 chunk) | 20 |
| New production begins | `sp {chunk*blocks-world*apply*operator*move-block*change-ontop*t4-1` | — |

The recorded comparison is `chunking_caused_new_production: true` and `pass: true`. PASS now requires
both arms to be valid, equal sourced-production/decision/firing controls, and the official expected
1-versus-0 chunk difference; two merely error-free runs are insufficient. `Justifications learned 1`
was also reported in the disabled arm; justifications are not counted as learned productions.
This ablation supports a **causal chunking effect in this official demo**, not a general learning claim.

### 3.2 Source/documentation boundary

The official manual describes chunking as experience-based procedural learning that summarizes
substate processing into new productions, with potential speed-up and transfer
(`SoarGroup.github.io/docs/soar_manual/04_ProceduralKnowledgeLearning.md`, especially lines 5–36).
The same official documentation set contains reinforcement learning, semantic memory, and episodic
memory chapters (`05_ReinforcementLearning.md`, `06_SemanticMemory.md`, `07_EpisodicMemory.md`), and the
source tree contains corresponding kernel directories. Those mechanisms were **not** executed in this
phase; no unexecuted Soar memory/RL behavior is claimed as an experimental result.

**TRIL relevance:** Soar provides a concrete reference question—can a verified multi-step derivation be
converted into a reusable, semantically equivalent procedure using only native trace information?—but
does not supply a TRIL implementation or prove that such a mechanism is absent/present upstream.

## 4. OpenNARS — executed official examples

A separate build copy produced a statically linked x86-64 Linux/musl `NAR` (approximately 2.8 MB).
The official C tests returned 0 and printed:

```text
All C tests ran successfully, run python3 evaluation.py for more comprehensive evaluation!
```

The output also included `Sequence Test successful` and `UDPNAR test successful`. Four official examples
were rerun with expected-operation checks:

| Example | Executed evidence | What it supports (limited to example) |
|---|---|---|
| `example2.nal` | `^pick executed with args ({SELF} * duck)` and `^go executed with args ({SELF} * away)`; anchored actual operation lines | Goal-directed operation selection from learned/event knowledge |
| `activequestion.nal` | `^go executed with args ({SELF} * bedroom)` and `^say executed with args ({SELF} * bedroom)`; anchored actual operation lines | Active questioning in the official scenario |
| `avoid.nal` | `decision expectation=0.545723`; implication `<(a &/ ^right) =/> G>` with truth `frequency=0.700000 confidence=0.900000`; `^right executed` | Expectation/truth-sensitive choice in this example |
| `plandeep.nal` | 118 output lines; `decision expectation=0.540624`; implication `<(a &/ ^left) =/> b>`; `^left executed` | Multi-step goal/plan behavior in this example |

Validation uses line-anchored actual-output patterns, exact expected counts, exit-code checks, and
explicit error-marker rejection; `Comment:`/`Input:` text cannot satisfy an operation check. The quoted
`avoid`/`plandeep` expectation, implication, and truth values are required on the same actual output line. OpenNARS
and Hyperon runs are partitioned into separate architecture records in the consolidated JSON.
All verification commands returned 0. These are not independent benchmarks of OpenNARS learning,
belief revision, or general cognition. In particular, active questioning is not automatically optimal
information-gain experiment selection, and structural plan execution is not proof of semantic grounding.

## 5. Hyperon — executed smoke/tests, pre-alpha boundary

The official project describes itself as **pre-alpha**. With `hyperon 0.2.10`:

- `a1_symbols.metta`: 7 output lines, return 0.
- `b1_equal_chain.metta`: 8 output lines, return 0.
- `c3_pln_stv.metta`: 5 output lines, return 0.
- `e2_states.metta`: 14 output lines, return 0.
- Official `test_run_metta`: **5 tests, OK**, return 0.
- Official `test_examples`: **8 tests, OK**, return 0.

The script output consisted of `[()]` assertion-style results. These runs verify installation and the
existing examples, not learned cognition, scalable reasoning, or a TRIL contribution. Ad hoc Python
expressions investigated during setup produced misleading API results and are excluded from evidence.

## 6. ICARUS — documentation only

The official manual was reachable with HTTP 200, 285,890 bytes, SHA-256
`cb4a4885698c9b5773f6bb7e41c01ea955ed554e0c46808c658d3fa441684e0e`; these retrieval facts are staged
in `icarus_manual_receipt.json`, while the manual itself is not redistributed.
It describes hierarchical concepts and skills, teleoreactive execution, means-ends problem solving,
learning new skills, incremental learning interleaved with performance, and monotonic addition of new
symbolic structures to long-term memory. These are **author documentation claims (M)**.

No official implementation was obtained. The documented `http://www.isle.org/icarus/icarus-3.0.zip`
returned 404; the HTTPS variant failed TLS negotiation; the HTTP site returned 403. No unofficial mirror
was substituted as though it were official. Therefore ICARUS receives **NOT_RUN / UNKNOWN**, not a
negative cognitive verdict.

## 7. Cross-architecture mechanism matrix

`Executed` means a bounded local result is cited above. `Source/docs` means official code or documentation
was inspected but the behavior was not independently benchmarked. `Not obtained` means no official
implementation was available to this evaluation.

| Mechanism | Soar | OpenNARS for Applications | ICARUS | Hyperon |
|---|---|---|---|---|
| Procedural learning / chunking | **Executed:** one new chunk in official demo; ablation controlled | Source/examples: goal-directed procedures; no chunking claim tested | **M:** manual describes learning hierarchical skills | Not demonstrated by smoke scripts |
| Hierarchical competency acquisition | Source/docs and operator subgoaling demo; no broad competency curriculum tested | `plandeep` executes a plan; learned hierarchy not established | **M:** hierarchical concepts/skills | Not demonstrated |
| Goal decomposition / selection | Source/docs; official subgoaling agent executed | **Executed:** operation/goal selection in four examples | **M:** goal stacks and means-ends analysis | Not demonstrated |
| Reasoning under uncertainty | RL/uncertainty docs not executed | **Executed:** truth values and decision expectations printed in examples | **M:** manual only | `c3_pln_stv` executes; reasoning quality not independently evaluated |
| Experience-based belief revision | Not evaluated | Source mechanisms exist; no independent revision benchmark | **M:** incremental symbolic additions described; revision not tested | Not demonstrated |
| Active experimentation | Not evaluated | **Executed:** active-question example; optimality not established | **M:** interactive architecture described | Not demonstrated |
| Attention / knowledge selection | Production matching/source; no comparative attention benchmark | Priority/expectation source and example traces; no ablation | **M:** goal/skill selection described | Not demonstrated |
| Episodic / semantic memory | Official chapters/source present; **not executed** | Concept memory source; episodic/semantic distinction not benchmarked | **M:** long-term memory organization described | `e2_states` smoke only; no memory benchmark |
| Retention / transfer | Chunking manual claims potential transfer; not measured here | Not measured | **M:** incremental learning described; not measured | Not measured |
| Resource consumption | Decisions/firings/productions recorded for one demo | Return codes/output sizes recorded; no rigorous memory/CPU percentiles | No implementation measurements | Smoke timings only; pre-alpha |

## 8. Implications for TRIL-Nexus

1. **Reuse the question, not the architecture.** Soar's controlled chunk ablation and OpenNARS's
   expectation-sensitive examples suggest measurable reference experiments, but importing either
   architecture would violate the objective of improving TRIL rather than replacing it.
2. **Do not infer a TRIL gap from a reference feature list.** Current TRIL source must be checked for an
   equivalent mechanism first; see `PHASE11-TRIL-MECHANISM-MAP.md`.
3. **Do not prioritize HRL integration solely because it exists.** Current documentation describes the
   NEXUS-125–128 architecture as separate and the next integration as proposed, not implemented; prior
   causal evidence is reachability-specific.
4. **Do not prioritize Adaptive L# as a proven revision win.** The Phase 10 re-audit found no consistent
   total-cost advantage and no demonstrated incremental-revision semantics.
5. **Smallest candidate:** a native verified-derivation chunking experiment in the existing TRIL formal
   VM, with independent semantic-equivalence checks, reuse measurements, persistence, ablations, and
   negative controls. The full acceptance protocol is in `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`.

## 9. Reproducibility and artifacts

- Soar: `experiment/PHASE11-COGNITIVE-ARCH-R1/soar_smoke.py`,
  `soar_chunking_ablation.py`, and their JSON results.
- OpenNARS/Hyperon: `official_architecture_verify.py`, `official_architecture_verify.json`,
  `sanitize_phase11_evidence.py`, complete sanitized `.txt` traces, and `trace-extracts.jsonl`
  (selected exact lines with separate raw-workspace and sanitized-publication hashes). The central
  sanitizer refreshes standalone nested sanitized-text hashes after writing the final publication
  header; the builder fails if those standalone references are stale instead of silently replacing them.
- Environments: `xminigrid_smoke_results.json`, `alchemy_symbolic_smoke_results.json`,
  `alchemy_reproduction_audit.json`, and the independently verified `alchemy_run_historical_tests.py`
  runner/log (88/88 official tests OK).
- Consolidated machine-readable results: `results/phase11-results.json` and
  `results/phase11-evidence.jsonl`.
- Runner: `scripts/14-run-phase11.ps1`.
- Frozen-run receipt: `phase11_run_context.json` plus its final `phase11_run_context.sha256` sidecar.
  The builder requires a non-null run ID and a `READY_FOR_BUILD` context; skipped or unscoped inputs
  cannot produce a promotable package. Publication validation recursively checks every nested
  sanitized-text path/digest pair and the finalized context sidecar, closing the file-level-manifest
  blind spot found during independent review.

All resource measurements are bounded smoke/ablation measurements. No p50/p95/p99, asymptotic scaling,
or general-intelligence claim is made from them.
