# Phase 11 — TRIL Improvement Proposal

**Status:** proposal only; **NOT_RUN / UNKNOWN**. No upstream source, checkpoint, integrity mechanism, or
cognitive runtime was modified.  
**Objective:** improve TRIL-Nexus through the smallest scientifically meaningful experiment supported by
Phase 11 evidence, not develop an independent replacement architecture.

## 1. Recommendation

**Prioritize a source-gated native verified-derivation chunking experiment in the existing TRIL formal VM.
Do not prioritize broader HRL routing or reference-assisted Adaptive L# as the next step on current
evidence.**

The reason is not that Soar proves TRIL should copy Soar. It is that Phase 11 provides:

- executed, controlled evidence that Soar chunking can create a new reusable production in an official
  demo (`chunk always` versus `chunk never`);
- executed OpenNARS examples showing why goal/evidence context and expectation-sensitive selection must
  be measured separately from execution;
- a corrected AALpy audit showing that apparent learning/revision advantages can be accounting artifacts;
- current TRIL source showing execution, verification, persistence, bounded proposal, and revision
  mechanisms in several lineages, but no independently demonstrated integrated native open-ended
  hypothesis-generation path.

A chunking experiment is small enough to attribute causally: the input is a native verified derivation
trace, the output is a candidate reusable procedure, and independent semantic equivalence plus reuse
can be measured without confusing import, memoization, or external synthesis with native discovery.

## 2. Evidence-to-design mapping

| Evidence | Design consequence |
|---|---|
| Soar official ablation: 1 new production with chunking, 0 without; same 20 sourced productions, 5 decisions, 55 firings | Use a no-chunk ablation and count actual new reusable procedures, not just justifications or invocations. |
| OpenNARS official examples: goal-directed operations, active questioning, truth/expectation values | Keep goal/evidence selection, execution, and verification as separate responsibilities; do not infer semantic competence from structural success. |
| AALpy paired re-audit: no meaningful active advantage at matched total interactions | Count all actions, resets, membership queries, conformance interactions, cache effects, and evaluator-only queries separately. |
| AALpy adaptation re-audit: complete relearning and no consistent Adaptive L# savings | Do not call reference-assisted relearning incremental revision without evidence of reused state and lower total cost. |
| Current TRIL source: fixed Engine CATALOG, external Academy LGG, hybrid HRL/memory/verification, revision mechanisms in several lineages | First identify the exact missing interface; do not implement a replacement for mechanisms that already exist. |
| Current upstream reports: NEXUS-128R1/142 FAIL, NEXUS-141 IMPLEMENTED_NOT_RUN, NEXUS-151A maintainer audit | Treat current HRL/revision/semantic claims as non-promotable until independently executed with artifacts. |

## 3. Gate 0 — mandatory source and interface audit

Before any implementation, inspect the **complete current upstream clone**, not only the sparse Phase 11
checkout, for existing derivation tracing, chunking, macro-operator, rule compilation, memoization,
library rewriting, and provenance interfaces. Record:

1. exact commit and artifact hashes;
2. the native execution/trace interface and its responsibility boundary;
3. whether a chunk can be constructed solely from native verified trace data;
4. whether semantic equivalence and persistence already have supported interfaces;
5. existing integrity/provenance gates and their expected hashes;
6. whether an equivalent mechanism has already been investigated unsuccessfully.

If an equivalent native mechanism exists, **test that mechanism instead of implementing a new one**. If
the gap is instead revision provenance, use the alternative experiment in Section 8. This gate prevents
a reference-inspired feature list from becoming redundant work.

## 4. Proposed conceptual interfaces

These are acceptance-test interfaces for a future owner-approved change, not code added in Phase 11:

```text
trace = vm.derive_with_trace(problem, resource_budget)
proof = independent_verifier.verify_trace(trace, problem)
chunk = native_chunker.from_verified_trace(trace, proof)
result = vm.apply(chunk, unseen_input)
store.persist(chunk, provenance=trace/proof/parent_dependencies)
restored = store.restore_after_process_restart()
integrity = system.integrity()
```

Required properties:

- `derive_with_trace` exposes only legitimate native operations and evidence; it must not expose hidden
  targets, grader data, or expected answers.
- `from_verified_trace` must reject an unverified or externally supplied answer/rule. If this operation
  is implemented in external Python, the result is an **external chunking harness**, not native discovery.
- `apply` must execute the candidate through the existing native VM, not a replacement evaluator.
- Persistence must retain parent dependencies and provenance so later contradiction/revision can identify
  affected chunks.
- Existing integrity gates must remain enabled and be checked before and after execution.

## 5. Experimental fixtures and information controls

Use independently generated, answer-free fixtures compatible with the existing native term/VM
representation. Select development and held-out fixtures **before** running the system.

Include, where representable:

1. multi-step derivations with a reusable subderivation;
2. unseen constants/entities and unseen but type-compatible inputs;
3. compositions requiring the same subderivation in a new context;
4. tasks with no reusable subderivation (negative transfer control);
5. unrelated knowledge that must remain unchanged;
6. malformed, unverified, or semantically inequivalent chunk candidates (negative controls);
7. a fresh-process restart and a second independent session.

Do not encode the expected chunk or winner into fixture topology, names, ordering, or input construction.
Use an independent symbolic oracle for semantic equivalence. Keep evaluator answers outside learner and
chunker inputs. Do not add task-specific intelligence to the orchestration layer.

## 6. Configurations and attribution

| Configuration | Purpose | Attribution rule |
|---|---|---|
| **A. Native baseline, no chunk** | Measure ordinary native derivation/execution cost and accuracy | Native VM only |
| **B. Native trace-derived chunk** | Test whether a verified native trace yields a reusable procedure | Native only if trace-to-chunk conversion is also native; otherwise label hybrid/external |
| **C. Exact-input memoization control** | Distinguish reuse of a derivation from mere cache lookup | Must not be counted as abstraction discovery |
| **D. Supplied/invalid chunk negative control** | Test verification and false-acceptance behavior | Supplied procedures are import, not discovery; invalid chunks must be rejected |
| **E. External Python chunk generator control** | Measure whether orchestration, rather than native machinery, produces the benefit | Report separately; never promote as native |
| **F. Fresh versus restored store** | Test persistence and retention across a real process restart | Persistence is not itself semantic generalization |
| **G. Optional existing HRL arm** | Only if a supported current interface exists | HRL invocation frequency alone is not causal evidence |

## 7. Pre-registered acceptance criteria and measurements

The following are **proposed thresholds for a future run**, not achieved Phase 11 results. Final thresholds
must be frozen before seeing held-out outcomes.

### Correctness and provenance

- 100% of accepted chunks pass independent semantic-equivalence checks on all development and held-out
  eligible inputs; any mismatch rejects the chunk.
- 0 false acceptances for malformed, unverified, or deliberately inequivalent candidates.
- Every accepted chunk has a trace/proof/parent-dependency record and passes the unchanged integrity gates.
- At least 20 held-out fixtures per selected family, with repeated independent seeds where stochastic
  components exist; report counts and uncertainty rather than only a headline percentage.

### Genuine reuse and benefit

- The chunk is used on previously unseen eligible inputs, not only on the exact training input.
- Suggested minimum benefit: **≥30% reduction in median native VM execution steps** on eligible held-out
  tasks at equal correctness, with latency reported separately. If step reduction is not a valid cost
  measure for the chosen interface, freeze an alternative cost metric before execution.
- Compare against both no-chunk and exact-memoization controls. A benefit over no-chunk alone is
  insufficient if exact memoization explains it.
- No catastrophic regression on unrelated retained knowledge; report positive and negative transfer
  separately.

### Persistence and revision

- Restored chunks produce identical verified behavior after a real process restart.
- A contradiction affecting a parent derivation identifies dependent chunks for reverification; unrelated
  chunks remain intact. This revision check may be a separate arm if the current interface does not yet
  support dependency tracking.

### Resource bounds and scalability

- CPU-only, bounded per-task timeout and memory budget, fixed before the run; document every timeout.
- Measure graph/trace construction, chunk construction, verification, native execution, retrieval, and
  persistence separately.
- Measure library sizes 10, 100, and 1,000 initially; larger sizes only if feasible. Record memory,
  storage, startup/reload, retrieval and acquisition latency, candidate count, and retention.
- Distinguish exact-key retrieval from semantic retrieval and multi-step composition. Do not claim
  asymptotic scalability beyond measured ranges; use p50/p95/p99 only when sample sizes support them.

## 8. Alternative if the source gate finds chunking already exists

Run a **native revision-provenance experiment** using the existing Journal/EvidenceMemory/revision
interfaces rather than building a new truth-maintenance system:

1. commit a verified procedure and a dependent composition;
2. introduce legitimate contradictory evidence through the documented observation interface;
3. test detection, archival/retraction rather than silent overwrite, dependent identification,
   reverification, and preservation of unrelated knowledge;
4. compare cumulative evidence with recency-only evidence and fresh versus persistent memory;
5. distinguish correction of an empirical hypothesis from invalidation of a formally verified procedure
   whose assumptions/context changed.

This alternative directly tests a current integrated responsibility boundary and avoids redundant
implementation. It remains **NOT_RUN / UNKNOWN** until executed.

## 9. Alternatives not prioritized now

- **Route more acquisition through NEXUS-128 HRL selection:** current documentation calls integration
  proposed/not implemented; prior causal evidence is reachability-specific; current artifacts are
  incomplete. HRL may be tested later with answer-free candidate-local fixtures, but it is not the
  smallest justified next step.
- **Adaptive L# as the revision mechanism:** three tested mutations showed no consistent total-cost
  advantage and still roughly 1000 conformance actions per adaptive run.
- **A new external synthesis/abstraction engine:** cvc5, Stitch, AALpy, Soar, and OpenNARS already provide
  reference implementations. A concrete native interface gap must be demonstrated first.
- **A replacement cognitive architecture:** explicitly outside the objective.

## 10. Final independent assessment

1. **What can current TRIL genuinely learn natively?** Phase 11 did not establish a new native learning
   capability. Earlier phase-specific execution/persistence/import results remain valid within their
   interfaces. Current source contains native symbolic storage/execution and hybrid mechanisms, but
   integrated open-ended native learning is not independently demonstrated.
2. **Which capabilities depend on externally programmed intelligence?** Inspected Academy LGG induction,
   bounded rewriting, hypothesis enumeration/update, graph construction, active study scheduling, and
   several revision/readout paths are external Python or hybrid. External code must be judged by whether
   it implements general algorithms or encodes task-specific answers, not dismissed categorically.
3. **Can it discover new competencies instead of selecting/importing them?** Bounded external induction
   exists in source; open-ended native discovery is not independently verified. Importing or executing a
   supplied procedure is not discovery.
4. **Does acquired knowledge improve future learning?** Earlier external library experiments found
   phase-specific benefits; Phase 11 does not establish a current integrated native improvement. The
   proposed chunking test is designed to measure this causally.
5. **Does competency composition generalize beyond predefined families?** Only bounded/representation-
   specific evidence is available. Fixed CATALOGs, signatures, sorts, and grammars remain important limits.
6. **Can it revise incorrect knowledge reliably?** Revision-related source mechanisms exist in several
   lineages, so an architecture-wide claim that no related mechanism exists is unsupported. A narrower
   integrated-native absence claim remains UNKNOWN. Reliable current integrated revision is not
   independently verified; AALpy adaptation was complete/reference-assisted relearning, not proven
   incremental revision.
7. **How do performance and resources evolve as knowledge grows?** Phase 11 adds no new scalability
   series. Earlier measurements remain limited to their tested ranges; no new asymptotic claim is made.
8. **What is the principal architectural bottleneck?** The lack of an integrated, independently
   demonstrated native path for open-ended hypothesis generation and revisable, provenance-preserving
   knowledge—not the total absence of mechanisms.
9. **Should we prioritize HRL integration or native hypothesis generation?** Prioritize the source-gated
   native derivation/chunking question first. Broader native hypothesis generation remains a longer-term
   option if the gate confirms the gap; HRL routing is not justified as the default next step.
10. **What is the smallest meaningful next experiment?** One native verified trace → one candidate chunk
    → independent equivalence proof → unseen-input reuse → restart persistence, with no-chunk,
    exact-memoization, supplied/invalid-chunk, and external-generator controls. If chunking already
    exists, substitute the native revision-provenance experiment in Section 8.

## 11. Reproducibility

The proposal is linked to `results/phase11-results.json`, `results/phase11-evidence.jsonl`,
`PHASE11-COGNITIVE-ARCHITECTURE-RESEARCH.md`, `PHASE11-TRIL-MECHANISM-MAP.md`, and
`PHASE10-CORRECTIONS-PHASE11.md`. The Phase 11 runner is `scripts/14-run-phase11.ps1`. No proposal
acceptance criterion is reported as met until a future frozen-revision experiment supplies its own
artifacts and hashes.
