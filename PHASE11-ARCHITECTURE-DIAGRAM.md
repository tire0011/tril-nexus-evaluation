# Phase 11 — Architecture and Evidence-Flow Diagrams

**Status:** source- and execution-scoped diagrams; local only, not pushed.  
**Legend:** `S` direct source inspection · `E` independent execution · `M` maintainer/author claim ·
`NV` not independently verifiable. Dashed arrows are proposed, diagnostic, or non-integrated paths;
solid arrows are inspected or executed paths as labeled. Diagrams are not proof of unobserved runtime
behavior.

## 1. Current TRIL responsibility boundaries

```mermaid
flowchart LR
  subgraph INPUT["Legitimate public evidence only"]
    Req["Request / structured observations"]
  end

  subgraph TRIL["TRIL-Nexus — current source revision d4a53b1"]
    Engine["NEXUS-078 Engine [S]"]
    Academy["Frozen Academy encoder/context<br/>learned neural + host [S/M/NV]"]
    Graph["CATALOG graph / readiness / dispatch<br/>external deterministic Python [S]"]
    HRL["Frozen HRL / Frontier path scores<br/>learned neural + hybrid host [S/E/NV]"]
    Ops["Recall / predict / investigate / trial / commit<br/>hybrid responsibilities [S]"]
    VM["Formal VM and native symbolic checks [S/E]"]
    Memory[("Journal / EvidenceMemory / AST<br/>native symbolic [S]")]
    ExtMem[("JSON study memory / external journals<br/>external deterministic [S]")]
    Gates["Integrity / provenance gates [S/E]"]
  end

  Req --> Engine
  Engine --> Academy
  Engine --> Graph
  Graph --> HRL
  HRL --> Ops
  Graph --> Ops
  Academy -. "diagnostic encoding" .-> Ops
  Ops --> VM
  Ops --> Memory
  Ops --> ExtMem
  VM --> Gates
  Memory --> Gates
  ExtMem --> Gates

  subgraph EXTERNAL["Separate diagnostic lineages — not automatically integrated"]
    Induce["Bounded LGG / hypothesis enumeration<br/>external Python [S]"]
    Revise["Retraction / rollback / feedback routes<br/>native + external hybrid [S/M/NV]"]
    Reports["Upstream reports<br/>M; some explicitly FAIL"]
  end
  Induce -. "separate bounded path" .-> Ops
  Revise -. "interface-dependent path" .-> Memory
  Reports -. "not independent execution" .-> Gates

  Proposal["Native verified-derivation chunking<br/>PROPOSED / NOT_RUN"] -. "future test only" .-> VM
```

## 2. Corrected Phase 10 interaction-accounting flow

```mermaid
flowchart LR
  Env["Hidden deterministic Mealy environment"] --> SUL["Counting SUL<br/>actions + resets + explicit queries"]
  SUL --> Cache["AALpy cache boundary<br/>whole-query cached queries recorded separately"]
  Cache --> Active["Active L* / L#<br/>learning membership + conformance"]
  Cache --> Passive["Passive RPNI data collection<br/>same SUL interface"]
  Active --> Eq["RandomWalkEqOracle<br/>conformance actions + resets"]
  Eq --> Active
  Active --> Models["Learned finite-state models"]
  Passive --> Models
  Models --> Eval["Independent evaluator<br/>400 held-out sequences"]
  Eval -. "excluded from learning totals" .-> Metrics["Paired metrics<br/>actions / resets / queries / cache / accuracy"]
  Metrics --> Conclusion["No 6–8x advantage at matched total budget<br/>small-fixture result only"]
  Models --> Monitor["Separate online mismatch monitor<br/>diagnostic detection only"]
  Monitor -. "not incremental revision" .-> Revision["Complete or reference-assisted relearning<br/>costs reported separately"]
```

## 3. Reference mechanisms to proposed TRIL experiment

```mermaid
flowchart LR
  Soar["Official Soar chunking ablation [E]<br/>1 chunk vs 0"] --> Question["Reusable procedure from verified experience?"]
  OpenNARS["Official OpenNARS examples [E]<br/>goals / expectations / active questions"] --> Boundaries["Separate selection, execution,<br/>verification and evidence"]
  AALpy["Paired AALpy re-audit [E]<br/>total interaction accounting"] --> Controls["Matched budgets and negative controls"]
  Current["Current TRIL source audit [S/M/NV]<br/>hybrid and external mechanisms present"] --> Gate["Gate 0: find existing native interface"]
  Question --> Gate
  Boundaries --> Gate
  Controls --> Gate
  Gate --> Chunk["Native verified trace → candidate chunk<br/>PROPOSED / NOT_RUN"]
  Chunk --> Equiv["Independent semantic equivalence"]
  Equiv --> Reuse["Unseen-input reuse vs no-chunk<br/>and exact memoization"]
  Reuse --> Persist["Restart persistence + provenance"]
  Persist --> Decision["Promote only with verified attribution<br/>otherwise preserve negative result"]
  HRL["Broader HRL integration"] -. "not default next step" .-> Decision
```

## 4. Evidence-package map

```mermaid
flowchart LR
  Scripts["experiment/PHASE11-COGNITIVE-ARCH-R1/*.py"] --> Raw["JSON results + bounded raw logs<br/>workspace only"]
  Raw --> Sanitized["sanitized evidence copies<br/>identity/payload redaction + generic case IDs"]
  Raw --> Frozen["phase11_run_context.json<br/>run ID + frozen input hashes"]
  Sanitized -->|"refresh standalone nested hashes"| Frozen
  Frozen --> Results["results/phase11-results.json<br/>+ SHA-256 sidecar"]
  Frozen --> Evidence["results/phase11-evidence.jsonl<br/>hashed before results manifest"]
  Sanitized --> Results
  Sanitized --> Evidence
  Sanitized --> Extracts["trace-extracts.jsonl<br/>selected safe lines + SHA-256"]
  Frozen --> Receipt["phase11_run_context.sha256<br/>final COMPLETED context digest"]
  Results --> Reports["Phase 11 reports + consolidated evaluation"]
  Evidence --> Reports
  Extracts --> Reports
  Receipt --> Review["Recursive nested-hash + receipt validation<br/>local review/commit only; no push or upstream comments"]
  Reports --> Review
```

The machine-readable artifacts, rather than the diagrams alone, carry the exact measurements,
limitations, capability statuses, provenance statuses, and attribution decisions.
