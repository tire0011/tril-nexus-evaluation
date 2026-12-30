# Phase 6 — Observed Architecture: Execution Paths, Responsibility Boundaries, Evidence Flow

**Tested revision:** `06fea294` · Derived from **code and runtime traces**, not only documentation. Classification: **N** = learned neural (frozen) · **S** = native symbolic · **E** = external deterministic harness · **U** = unavailable/absent.

## 1. Observed execution paths (three lineages + native core)

```mermaid
flowchart TD
    subgraph NATIVE["Frozen native core (read-only, integrity-gated)"]
        VM["S: nexus015g formal VM<br/>VM.run / Selector / Library.import_def"]
        MEM["S: formal memory (mem) + provenance<br/>source_sha256 / definition_sha256"]
        JRN["S: nexus010 Journal (versioning/tombstones)"]
        FE["N: FrozenFrontierEngine<br/>(core+head+controller, BFS-supervised)"]
        LM["N: NEXUS-136R4 frozen Transformer<br/>(closed 8-template micro-grammar)"]
    end

    subgraph EXT["External deterministic Python harness (E)"]
        GEN["E: hypothesis/candidate enumeration<br/>(308-AST grammar / 4-word lexicon / 12-behavior pool)"]
        GRAPH["E: evidence/relation graph construction<br/>(topology encodes the answer)"]
        SEL["E: selection readout / commit / abstain / retract"]
        REWRITE["E: pre-parse text rewrite<br/>(expand_text / replace_surface)"]
        SCORE["E: scoring vs supplied structured evidence"]
    end

    EV["E: structured evidence supplied as Python dicts<br/>(initial_world, observed_final, probe vectors)<br/>NOT extracted from unconstrained language"] --> GEN
    GEN --> GRAPH
    GRAPH --> FE
    FE -- "reachability readout (≈ deterministic witness)" --> SEL
    REWRITE -- "substituted known-word text" --> LM
    LM -- "top-1 objective (within-grammar)" --> VM
    GEN -- "candidate objective" --> VM
    VM -- "native status / answer / verification" --> SEL
    SEL --> SCORE
    VM --> MEM
    MEM --> JRN

    classDef native fill:#1f6feb,stroke:#333,color:#fff;
    classDef ext fill:#bf8700,stroke:#333,color:#fff;
    class VM,MEM,JRN,FE,LM native;
    class GEN,GRAPH,SEL,REWRITE,SCORE,EV ext;
```

## 2. Responsibility boundaries (who decides what)

| Decision | Native (S/N) | External (E) | Evidence |
|---|---|---|---|
| Execute a procedure | **S** (`VM.run`) | — | executed probe B1/B2 |
| Verify branch / abstain | **S** (`Selector`) | — | executed probe D1–D4, self-test |
| Persist + reload | **S** (`mem` JSON) | — | executed probe G1 |
| Discover prerequisites | **S** (`import_def`) | — | executed probe A1 |
| Generate hypotheses | **U** (absent) | **E** (enumeration) | executed probe E1; static SA-120/141 |
| Select among candidates | **N readout only** | **E** (topology + readout rule) | static SA-125..128 |
| Interpret evidence | — | **E** (supplied dicts) | static SA-136/141 |
| Revise / retract knowledge | **U** (absent) | **E** (Python logic) | executed probe F1; static SA-142/143 |
| Formulate learning objective | **U** (absent) | **E** | static |

## 3. Evidence flow (observed)

```
structured evidence (E, supplied) 
        │
        ▼
hypothesis enumeration (E, hand-bounded space)
        │
        ├──► pre-parse rewrite (E) ──► frozen LM (N) ──► top-1 objective
        │                                                    │
        └──► candidate objective ────────────────────────────┤
                                                             ▼
                                              native VM / Frontier (S/N) execute+verify
                                                             │
                                                             ▼
                                              external selection / commit / retract (E)
                                                             │
                                                             ▼
                                              scoring vs supplied evidence (E)
```

**Key observed property:** the semantically loaded choices (candidate space, evidence meaning, graph topology, readout rule, revision) sit in the **external (E)** layer; the native/neural layers **execute, verify, persist, or read out** structures whose topology already encodes the answer. The native VM's execution/verification/abstention/persistence is the one genuinely native, independently verified cognitive function.
