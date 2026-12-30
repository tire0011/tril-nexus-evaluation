# Phase 10 — Environment & Model-Learning Assessment

**Companion to `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md`.**
**Status:** Executed locally. **Not published.**

This report documents (a) the Section 2 interactive-environment assessment and (b) the
technical details of the environment-model-learning experiments (AALpy API, assumptions,
and measured behavior).

## 1. Section 2 — Interactive environment assessment

**Task:** attempt the existing Symbolic Alchemy Python environment; if impractical, evaluate
XLand-MiniGrid; select one suitable environment; do not build a custom world or introduce
task-specific intelligence through wrappers; keep hidden rules/state/answers inaccessible.

### 1.1 Candidate environments — verified availability

| Environment | Package | On PyPI? | Import here | Verdict |
|---|---|---|---|---|
| **Symbolic Alchemy** | `dm_alchemy` | **No** (`No matching distribution`) | FAIL (not installed) | **BLOCKED** |
| **XLand-MiniGrid** | `xland-minigrid` | **No** (`No matching distribution`) | FAIL (not installed) | **BLOCKED** |
| **MiniGrid** | `minigrid` 3.4.0 | Yes | OK | Runs (smoke test) — but see fit note |
| **AALpy benchmark SULs** | `aalpy` 2.1.0 | Yes | OK | **SELECTED** |

Evidence: `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_env_probe.json` (produced by
`phase10_env_probe.py`).

- **Symbolic Alchemy (`dm_alchemy`):** not distributed on PyPI; must be built from source
  (github.com/google-deepmind/dm_alchemy), which requires DeepMind's `dm-env` / `dm-tree` /
  `absl` stack. Consistent with the Phase 7B assessment that it is impractical on a
  Windows CPU-only environment. **Blocker recorded, not reconstructed.**
- **XLand-MiniGrid (`xland-minigrid`):** not on PyPI; source build requires **JAX**. It is an
  RL *meta-learning* environment whose benchmark protocol requires **trained neural
  policies** — which conflicts with the "no external neural cognitive runtime" and
  CPU-friendly constraints. **Blocker recorded.**
- **MiniGrid 3.4.0:** installed; Gymnasium smoke test **passed** on
  `MiniGrid-Empty-8x8-v0` and `MiniGrid-DoorKey-8x8-v0` (10 steps each, `Discrete(7)`
  action space, observation keys `image`/`direction`/`mission`). **However** it is a
  *partially-observable visual* RL environment: adapting it to discrete active automata
  learning (L\*) would require an observation-discretization + determinism wrapper, which
  constitutes task-specific representation engineering (disallowed), and its "hidden rules"
  are fixed level generation rather than learnable finite-state dynamics. **Not a natural
  fit without a disallowed custom adapter.**

### 1.2 Selected environment

**AALpy's own established benchmark SULs** were selected as the interactive environment:
- the **Angluin DFA** (`get_Angluin_dfa`) — a classic active-learning benchmark; and
- **randomly generated Mealy machines** via AALpy's `AutomatonGenerators
  .generate_random_mealy_machine` — the standard random-benchmark methodology in active
  automata learning.

**Justification:** these are the *established* benchmarks for the exact research question
(active model learning of unknown stateful systems). They are **deterministic** and
**resettable** (matching L\*'s assumptions), they **genuinely hide internal state** from the
learner (the learner only sees input/output queries via `AutomatonSUL`), and they require
**no custom world and no task-specific adapter**. This satisfies the constraint to reuse
established implementations rather than build a custom benchmark.

**Hidden-information guarantee:** the ground-truth automaton, its transition structure, and
its state ids are held only by the evaluator. The learning algorithm receives only the
`AutomatonSUL` query interface (input sequence → output sequence). No hidden target,
grading information, or expected answer is exposed to the learner.

## 2. Environment-model-learning technical details

### 2.1 AALpy interface used (verified)

- `AutomatonSUL(automaton)` wraps a MealyMachine/DFA as a system-under-learning.
  - `sul.query(seq)` → output list (auto-resets via `pre()`); `sul.pre()` / `sul.post()`;
    `sul.step(inp)` → single output; counters `sul.num_queries`, `sul.num_steps`.
  - Note: `AutomatonSUL` has **no** `.state` attribute and `MealyMachine` has **no**
    `.reset()`; state traversal for evaluation is done on the ground-truth automaton
    directly (`state.output_fun[inp]`, `state.transitions[inp]`).
- `run_Lstar(alphabet, sul, eq_oracle, automaton_type='mealy'|'dfa', return_data=True)` →
  `(model, data)`. `data` keys include `queries_learning`, `queries_eq_oracle`,
  `steps_learning`, `learning_rounds`, `learning_time`, `total_time`.
- `run_RPNI(data, automaton_type, algorithm='gsm', input_completeness=None)` — passive.
  - **Mealy data must be prefix-closed** `[(input_prefix, last_output), ...]`; otherwise
    `createPTA` raises `ValueError`. We build prefix-closed data by enumerating all prefixes
    of random traces with their last-output labels.
  - RPNI models can be **input-incomplete**; querying an unobserved input raises `KeyError`.
- `RandomWalkEqOracle(alphabet, sul, num_steps=..., reset_after_cex=True, reset_prob=0.09)`
  — random-walk conformance testing (alphabet first). **Not** a perfect oracle.
- `generate_random_mealy_machine(num_states, input_alphabet, output_alphabet,
  ensure_minimality=True)`.
- Persistence: `model.save(path_without_ext, file_type='dot')`;
  `load_automaton_from_file(path, automaton_type='mealy')`.

### 2.2 Assumptions verified empirically

| Assumption | How verified |
|---|---|
| L\* needs deterministic + resettable SUL | L\* succeeded on deterministic resettable Mealy/DFA SULs (all seeds). |
| L\* needs complete output observation | `AutomatonSUL.query` returns the full output sequence; used throughout. |
| Equivalence = conformance testing, not perfect oracle | `RandomWalkEqOracle` used; independent held-out accuracy reported separately. |
| RPNI is offline, no reset during learning | RPNI ran on a pre-collected prefix-closed dataset with no SUL interaction. |
| RPNI Mealy data must be prefix-closed | Non-prefix-closed data raised `ValueError` in `createPTA`; prefix-closed data worked. |
| Passive models may be input-incomplete | Some RPNI models raised `KeyError` on unseen inputs (counted as generalization failure). |

### 2.3 Measured model-learning behavior (summary)

- **Active L\*:** correct model (held-out acc 1.00) in 43–48 membership queries, 2 rounds,
  ~0.005 s, on every seed. Interaction-efficient.
- **Passive RPNI:** 0.69–0.99 acc at matched budget; needs ~8× data for 1.00; sometimes
  input-incomplete.
- **Random exploration:** 0.75–1.00 transition coverage at matched query count.
- **Persistence:** 470-byte model reloads in a fresh subprocess (4 states + alphabet).
- **Adaptation:** rule change → old acc 0.565 (detected); re-learn 46 queries → 1.00.
- **Transfer:** 0.00 on a different environment (no transfer).

Full numbers: `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_aalpy_results.json` and
`results/phase10-results.json`.

## 3. What this does and does not show

- **Shows:** an established active learner (AALpy L\*) autonomously builds accurate
  predictive models of unknown deterministic stateful systems through interaction, far more
  interaction-efficiently than passive or random baselines; models persist; rule changes are
  detected and corrected by re-learning.
- **Does not show:** any native TRIL-Nexus learning capability (none exists for active
  automata learning); planning, reward optimization, or abstraction discovery; transfer or
  meta-learning across environments (transfer was 0.00); scalability to large state spaces.

## 4. Reproducibility

- `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_aalpy.py` (model-learning harness)
- `experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_env_probe.py` (environment assessment)
- `scripts/13-run-phase10.ps1` (runner)
- Fixed seeds: Part 2 = 11/22/33/44; Part 3 = 99; transfer target = 177.
- AALpy 2.1.0, Python 3.11.9 (`venv-engine`).
