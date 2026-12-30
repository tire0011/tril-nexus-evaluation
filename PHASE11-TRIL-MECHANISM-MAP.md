# Phase 11 — Current TRIL-Nexus Mechanism and Responsibility Map

**Status:** source-scoped audit completed locally; current integrated runtime results are limited by
artifacts. **Local only; not pushed.**  
**Current revision:** `d4a53b14714d93a7deb8ae14088c5ec6c57d5215`  
**Commit subject:** `research+academy: archive NEXUS-128R1–151A diagnostics, math curriculum, abstention, planning and semantic audit`  
**Previous revision used for Phase 10:** `06fea2940a991c0231ee3426b346e583097cd8bc`.

## 1. Audit boundaries and evidence tags

The current source was inspected in a shallow, `blob:none`, sparse clone with Git LFS smudge disabled.
It is approximately 28 MB and was clean at inspection. This is useful for source evidence but has two
important limitations:

- `*.json`, `*.jsonl`, and `*.pt` files in this checkout are unfetched LFS pointers. Their OIDs/sizes may
  be readable, but their contents and run results are not independently inspectable here.
- Directories absent from the sparse checkout (including `nexus/` and many older `NEXUS-*` directories)
  are not evidence that they are absent from the project. They exist in other local clones.

Evidence tags used below:

- **S:** direct source inspection.
- **E:** independent execution in this or an earlier phase (not necessarily rerun at the current revision).
- **M:** maintainer/upstream-authored documentation or report claim.
- **NV:** not independently verifiable from the available artifacts/session.

The requested TRIL classifications are used as `tril_status` values: `already_implemented_natively`,
`partially_implemented`, `external_diagnostic_harness`, `previously_investigated_unsuccessful`, `missing`,
and `not_independently_verifiable`. A separate `class` records learned neural, native symbolic, external
deterministic, hybrid, or unavailable responsibility. **No architecture-wide absence is inferred from one
file, one interface, or one sparse checkout.** Conversely, external/hybrid mechanisms do not disprove a
narrower integrated-native absence claim; that claim remains UNKNOWN until tested.

## 2. What changed since the previous evaluation

The current revision is newer than Phase 6/10. It adds numerous `NEXUS-128R1`–`NEXUS-151A` directories
and diagnostic reports. However, canonical Git blobs of the principal root Academy modules inspected are
byte-identical between the pinned Phase 6 and current revisions (the sparse/dirty historical worktree is
not used as byte evidence), including:

- `nexus_academy_learn.py`
- `nexus_academy_procedural.py`
- `nexus_academy_compose.py`
- `nexus_academy_organize.py`
- `nexus_academy_rules.py`
- `nexus_academy_compiler.py`
- `nexus_academy_math_baseline.py`
- `nexus_academy_a1.py`
- `acl_controller.py`
- `evaluate.py`
- `train.py`

The comparison and SHA-256 values are recorded in `results/phase11-results.json` under
`sections.3_current_tril_mechanism_map.source_audit`. Thus these root modules must not be described as
newly introduced in Phase 11 merely because they were inspected now. Newer lineage directories still
require independent classification and artifact verification; their presence is not execution evidence.

## 3. Observed execution and responsibility paths

### 3.1 Integrated Engine acquisition (NEXUS-078)

Direct source: `NEXUS-078/native.py:21-28,32-45,160-224`.

```text
public request (fixed allowed fields, four cards)
  → observe_academy (frozen Academy context; diagnostic encoding)
  → fixed CATALOG: recall → predict → investigate → trial → commit
  → hrl.graph(...) constructs readiness/dependency graph
  → core.composer.paths(...) invokes frozen HRL path scoring
  → external Python dispatches the selected operation
  → recall/predict/investigate/trial use Journal, EvidenceMemory, epistemic and feedback modules
  → commit appends a verified Record to memory.Journal when persistence is enabled
  → integrity() checks weights/files/hashes
```

Responsibility boundaries:

- `CATALOG` and `PORTS=('R','S')` bound the acquisition domain. This is not arbitrary program synthesis
  or raw-English grounding.
- HRL supplies path/scheduling scores; Python owns graph construction, readiness, operation dispatch,
  evidence handling, and commit policy.
- `Journal`/`Record` storage is native symbolic; several evidence, feedback, and neural components are
  hybrid or learned.
- `acquire` calls `reconsider.feedback_route` in the feedback path; the full NEXUS-075R3 recovery loop was
  not demonstrated in this acquisition path.
- `integrity()` is a provenance/weight/file gate, not evidence that the cognitive behavior generalized.

### 3.2 Academy and newer diagnostic lineages

Direct source includes `nexus_academy_procedural.py`, `nexus_academy_organize.py`,
`nexus_academy_learn.py`, `nexus_academy_compiler.py`, `NEXUS-141`, `NEXUS-142`, `NEXUS-128R1`,
`NEXUS-147B-1`, `NEXUS-149D`, `NEXUS-150`, `NEXUS-151`, and `NEXUS-151A`.

- **Procedural induction:** `generalize()` implements least-general generalization over observed ground
  transformation pairs; `induce()` enumerates bounded rules; `one_step()`/`solve()` perform bounded term
  rewriting. The file explicitly says the external hypothesis generator and executor are not neural
  learning (`nexus_academy_procedural.py:1-6,35-98`).
- **Organization/active study:** `organize()` selects a skill/resource, acquires material, re-probes, and
  updates external `ResourceExperience`. Shortlists include distractors and are capped at five. The model
  is frozen; learning is external study memory/organization, not neural plasticity
  (`nexus_academy_organize.py:71-180,248-250`).
- **Curriculum/retention:** stage DAGs, prerequisite gates, mastery floors, replay, rollback, and
  distillation toward a frozen teacher are visible. Competence fields in the compiler are literal
  `UNASSESSED`; the compiler does not compute a competence level
  (`nexus_academy_compiler.py:118,205,264-279`; `nexus_academy_learn.py:180-216`).
- **Newer slot/planning lineages:** source contains char/slot models, fixed program signatures, stepwise
  execution, rollback, and structural verification. Fixed-signature coverage and structural validity are
  not open-ended abstraction discovery or semantic justification.

### 3.3 Formal VM and memory

`nexus015g` remains a native symbolic parser/default selector/explicit-stack VM/import/serialization
component in the inspected lineage. It is hybrid when a neural solver is supplied, and `Library.open` has
an external source/harness dependency. Examples-to-rule induction and procedure revise/retract are absent
**in that component/interface only**; `study` imports trusted source definitions rather than discovering
prerequisites by induction.

Memory is hybrid across the architecture:

- `nexus010.Journal`/`Record` and formal AST storage: native symbolic.
- `Index`: deterministic torch numeric retrieval, not a learned semantic encoder by itself.
- Academy `StudyMemory`, `ResourceExperience`, and progressive journals: external Python/JSON.
- Full pipelines may invoke frozen learned neural models.

Source presence does not prove current restart persistence, retrieval accuracy, or semantic transfer.

## 4. Mechanism classification matrix

The full machine-readable version, including exact source references and runtime limitations, is in
`results/phase11-results.json` and `experiment/PHASE11-COGNITIVE-ARCH-R1/phase11_mechanism_map.py`.
The table's evidence tags are summaries only; the JSON declares a separate `tril_status` namespace
and maps source/executed/maintainer/unverified evidence to specific fields through `evidence_by_claim`.

| Mechanism | TRIL status | Class | Evidence | Responsibility and limitation |
|---|---|---|---|---|
| Language encoding / semantic grounding | `partially_implemented` | hybrid | S/E/M/NV | Frozen learned encoder/binding components exist; Engine uses Academy diagnostically. Prior encoding-level results do not establish current open-domain grounding. |
| Evidence extraction | `external_diagnostic_harness` | external deterministic | S/M/NV | Structured observations and evidence updates are external capability code; unconstrained conversation extraction is not demonstrated. |
| Hypothesis generation / enumeration | `external_diagnostic_harness` | hybrid | S/M/NV | Bounded LGG/rule induction and fixed-catalog proposals exist; inspected Academy induction/executor is external Python. Open-ended native induction is undemonstrated, not proven absent everywhere. |
| Hypothesis selection | `partially_implemented` | hybrid | S/E/M/NV | Frozen HLR/HRL/semantic scoring is combined with external graphs, shortlists, uniqueness rules and readout. NEXUS-125 details must not be generalized to 126–128. |
| Planning / scheduling | `partially_implemented` | hybrid | S/M/NV | Fixed DAGs and external schedulers coexist with HRL operation scheduling in NEXUS-142R2; goal content remains external. |
| Verification | `partially_implemented` | hybrid | S/E/M/NV | Native symbolic checks/replay, learned verifiers, and external comparisons are distinct. Structural/executable validity is not necessarily semantic validity. |
| Memory management / persistence | `partially_implemented` | hybrid | S/E/M/NV | Native Journal/AST storage plus deterministic numeric retrieval and external JSON memory; current restart/retrieval behavior not proven by source alone. |
| Competency acquisition / composition | `partially_implemented` | hybrid | S/E/M/NV | Engine is a bounded two-port association with fixed CATALOG; Academy composition is explicit external rule/fact composition. Import/execution is not discovery. |
| Learning-objective formulation | `not_independently_verifiable` | hybrid | S/M/NV | Docs say a frozen concept-grounded model supplies candidate objectives; inspected goal/evidence-gap schedulers are external Python. Autonomous open-ended formulation is not verified. |
| Contradiction detection / revision | `partially_implemented` | hybrid | S/E/M/NV | Journal revisions/tombstones, EvidenceMemory revision, feedback routes, rollback, retraction flags and external progressive mechanisms exist in several lineages. Current integrated behavior is NV; NEXUS-142's report is FAIL. |
| Procedural learning / chunking | `external_diagnostic_harness` | hybrid | S/M/NV | Academy LGG is external symbolic Python; newer char/slot lineages use learned neural candidates over fixed signatures plus external execution/verification. No Soar-like native chunk creation was verified in the inspected interfaces/revisions; integrated native absence remains UNKNOWN. |
| Active experimentation / attention | `external_diagnostic_harness` | hybrid | S/M/NV | Select/acquire/re-probe loops, distractor shortlists, empirical resource utility and abstention taxonomies are external control around frozen networks/native checks. |
| Retention / transfer | `partially_implemented` | hybrid | S/E/M/NV | Replay, mastery floors, distillation and holdouts are visible; reported outcomes are maintainer claims with unavailable LFS artifacts, not independent current results. |

No row labeled `missing` is asserted for the whole architecture. Where a capability is not demonstrated,
the accurate status is generally `not_independently_verifiable` or `partially_implemented`, with the
specific interface and artifact limitation stated.

## 5. HRL/Frontier and integration status

`DOCS/docs/CURRENT_ARCHITECTURE.md` states (M):

- the external diagnostic harness owns hypothesis enumeration/update, isolated journals, and query
  consensus;
- a frozen concept-grounded model supplies candidate objectives;
- the native core executes/verifies candidate objectives;
- NEXUS-142R2 HRL only schedules external capability operations;
- NEXUS-125–128 are a separate bounded architecture and **not yet integrated**;
- Section 3, potential next integration, is **proposed, not implemented**.

These are maintainer documentation claims, not independent runtime proof. Prior Phase 7A execution is
specific to reachability fixtures and does not establish HRL utility for every planning/selection task.
Current candidate-local checkpoints and run JSON are not available in the sparse clone. Therefore HRL
integration is **NOT_RUN / UNKNOWN** here, not a confirmed success or a confirmed cognitive failure.

## 6. Upstream report conflicts that block promotion

| Artifact | Direct observation | Correct interpretation |
|---|---|---|
| `NEXUS-128R1/runs/hrl-selection-v1/REPORT.md` | Title `# NEXUS-128R1 — FAIL`; logging `TypeError` at `run.py:354` | Candidate-local HRL source exists, but this report is not successful executed evidence. |
| `NEXUS-142/runs/progressive-v1/REPORT.md` | Title `# NEXUS-142 — FAIL`; logging `TypeError` at `run.py:417` | Retraction narrative in the same report is not demonstrated output. |
| `NEXUS-141/IMPLEMENTATION_REPORT.md` | Says `IMPLEMENTED_NOT_RUN`; a separate `runs/induction-v1/REPORT.md` calls itself diagnostic | Conflicting provenance; underlying summary JSON is unavailable as an LFS pointer. Do not promote either narrative as independent verification. |
| `NEXUS-151A/runs/audit-v1/REPORT.md` | Maintainer audit reports 1 correct/29 wrong accepted diagnostic cases, high wrong-answer confidences, and no HRL/associative/epistemic/core calls in the per-answer path | High-value maintainer counter-evidence (M/NV), not an independent rerun. It shows why structural certification must not be equated with semantic competence. |
| `NEXUS-150/runs/planning-v1/REPORT.md` | Reports retention numbers and an exploratory transfer probe with 0/12 correct and 12 abstentions | Maintainer-reported outcomes only; underlying JSON is unavailable here. |

These conflicts preserve negative and inconclusive evidence. They do not justify deleting source
mechanisms or claiming that every upstream result is false.

## 7. Corrections to earlier conclusions

1. **“Absence in `nexus015g` proves absence throughout TRIL” — rejected.** Revision, hypothesis proposal,
   planning, verification, and memory mechanisms occur in several other lineages.
2. **“External Python is inherently task-specific intelligence” — rejected as a blanket statement.**
   The inspected Python includes general algorithms (LGG, DAG scheduling, bounded rewriting, replay),
   but each result still requires checking for task-specific answer encoding and attribution.
3. **“Equivalence to BFS on existing fixtures proves the Frontier has no useful contribution” — too
   strong.** It establishes no measured advantage on those fixtures, not universal uselessness.
4. **“Missing checkpoints are a negative capability result” — rejected.** They are an evidence limitation
   (`UNKNOWN`/non-promotable), not a failed cognitive capability.
5. **“Latency measurements prove asymptotic complexity” — rejected.** Only measured ranges and bounded
   resource budgets are reported.

## 8. Observed responsibility/evidence-flow diagram

```mermaid
flowchart LR
  Req["Public request / structured evidence"] --> Engine["NEXUS-078 Engine<br/>fixed CATALOG and ports"]
  Engine --> Academy["Frozen Academy encoder/context<br/>learned neural + host code"]
  Engine --> Graph["External Python graph/readiness<br/>CATALOG and evidence state"]
  Graph --> HRL["Frozen HRL/Frontier path scores<br/>learned neural + hybrid host"]
  HRL --> Dispatch["External Python operation dispatch"]
  Dispatch --> Ops["Recall / predict / investigate / trial / commit"]
  Ops --> VM["Native symbolic VM/checks<br/>plus learned/external verifiers"]
  Ops --> Mem[("Journal / EvidenceMemory / JSON study memory<br/>native symbolic + external hybrid")]
  VM --> Integrity["Integrity and provenance gates"]
  Mem --> Integrity
  Academy -. "diagnostic encoding; not a universal veto" .-> Ops
  HRL -. "scheduling/selection only in inspected arms" .-> Dispatch
  Ext["External diagnostic harness<br/>bounded induction, enumeration, revision"] -. "separate lineages; not automatically integrated" .-> Ops
  Proposal["Proposed native verified-derivation chunking"] -. "NOT IMPLEMENTED" .-> VM
```

## 9. Principal bottleneck and next step

The evidence does **not** support a simple statement that TRIL has no learning mechanisms. The stronger
supported bottleneck is the lack of an **integrated, independently demonstrated native path for
open-ended hypothesis generation and revisable knowledge with end-to-end provenance**, while many useful
mechanisms remain bounded, external, hybrid, or artifact-unverifiable.

The smallest proposed improvement experiment is therefore not another broad architecture integration.
It is a source-gated **native verified-derivation chunking** test in the existing formal VM: derive a
chunk only from a native verified trace, prove semantic equivalence independently, measure reuse on
unseen inputs, persist/reload it, and compare against no-chunk, exact-memoization, and invalid-chunk
controls. See `PHASE11-TRIL-IMPROVEMENT-PROPOSAL.md`; no implementation was performed in Phase 11.
