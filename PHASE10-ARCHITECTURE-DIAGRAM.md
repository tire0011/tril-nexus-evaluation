# Phase 10 — Observed Architecture: Active-Learning Execution Paths & Responsibility Boundaries

**Tested revision:** `06fea294` · Derived from **code and runtime traces** (AALpy 2.1.0 + native VM
`nexus015g` inspection). Classification: **N** = learned neural (frozen) · **S** = native symbolic ·
**E** = external deterministic/established library · **U** = unavailable/absent.

## 1. Observed execution path (autonomous environmental model learning)

```mermaid
flowchart TD
    subgraph ENV["Environment (hidden internal state)"]
        GT["U->learner: ground-truth Mealy/DFA<br/>(state + transitions hidden)"]
    end

    subgraph LEARN["Learning loop (E: AALpy 2.1.0 — external established library)"]
        SUL["E: AutomatonSUL query interface<br/>input seq -> output seq only"]
        LSTAR["E: active L* / L#<br/>observation table + membership queries"]
        EQ["E: equivalence oracle<br/>RandomWalk conformance testing (not perfect)"]
        RPNI["E: passive RPNI / Alergia<br/>(offline, prefix-closed data)"]
    end

    subgraph KNOW["Learned knowledge (E)"]
        MODEL["E: learned predictive model<br/>(Mealy/DFA transition system)"]
        STORE[("E: persistence (.dot)<br/>reload across process restarts")]
    end

    subgraph TRIL["Native TRIL-Nexus (S/N) — NOT involved in learning"]
        VM["S: nexus015g formal VM<br/>(executes term-rewriting procedures)"]
        ABSENT["U: active automata learning<br/>no query loop / observation table / eq oracle"]
    end

    GT -->|"membership queries"| SUL
    SUL --> LSTAR
    LSTAR -->|"counterexamples"| EQ
    EQ --> LSTAR
    SUL --> RPNI
    LSTAR --> MODEL
    RPNI --> MODEL
    MODEL --> STORE
    MODEL -.->|"rule change -> misprediction -> re-learn"| LSTAR
    MODEL -. "no cross-env transfer (acc 0.00)" .-> NOMETA["memorization != meta-learning"]
    VM -. "cannot perform active learning" .-> ABSENT
```

## 2. Responsibility boundaries (who does what)

| Responsibility | Component | Class | Evidence |
|---|---|---|---|
| Hide internal environment state | ground-truth automaton (evaluator-only) | U (to learner) | `phase10_aalpy.py` (gt never passed to learner) |
| Membership / equivalence queries | `AutomatonSUL` + `RandomWalkEqOracle` | **E** (AALpy) | `phase10_aalpy_results.json` |
| **Active model learning (induction)** | **L\* / L\#** | **E** (AALpy) | acc 1.00, 43–48 queries |
| Passive model learning (baseline) | RPNI / Alergia | **E** (AALpy) | acc 0.69–1.00 |
| Experiment / interaction selection | L\* observation-table strategy | **E** (AALpy) | ~6–8× fewer interactions than passive |
| Counterexample-driven refinement | L\* rounds (2–3) | **E** (AALpy) | `learning_rounds` |
| Persistence across restarts | `.dot` save/load | **E** (AALpy) | reload_ok=true |
| Rule-change detection | misprediction of cached model | **E** (eval orchestration) | acc 1.00→0.565 |
| Correction / revision | **re-learning** (not incremental patch) | **E** (AALpy) | 46 queries → 1.00 |
| Cross-environment transfer | — | **none observed** (0.00) | `transfer` |
| **Active automata learning natively** | native VM `nexus015g` | **U (absent)** | code inspection |
| Procedure synthesis / abstraction | cvc5 / Stitch (Phase 7B–9) | **E** (separate) | not integrated here (Sec 6) |

## 3. Evidence flow

- The learner sees **only** input→output query results via `AutomatonSUL`; ground-truth state ids,
  transitions, and the model itself are held only by the evaluator (hidden-information guarantee).
- Learned models are persisted as `.dot` and reloaded in a **fresh subprocess** to verify retention.
- Held-out accuracy is computed **independently** of AALpy's internal conformance check (400 unseen
  sequences), because the random-walk equivalence oracle is not perfect.

## 4. Boundary conclusion

The active-learning capability is **entirely external (AALpy)**. The native TRIL-Nexus core contributes
**no** autonomous model-learning mechanism; its native VM executes already-specified procedures but cannot
induce a predictive model from interaction. This joins native **hypothesis generation** and native
**revision** as the recurring absent native capabilities.
