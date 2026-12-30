# Phase 6 — Scalability Evaluation

**Tested revision:** `06fea2940a991c0231ee3426b346e583097cd8bc` · **Subject:** native `nexus015g` competency store · **Executed** (independent probe).

---

## 1. What was measured (and what was not)

- **Measured:** *actual acquired competencies* — imported recursive procedure ASTs in an isolated native VM memory (`mem`), grown to N = 10 / 100 / 1,000 / 10,000. Metrics: persistent-storage growth, per-procedure acquisition latency, retrieval+execution latency (p50/p95/p99), JSON reload time, earliest-competency retention, post-reload re-verification.
- **Explicitly not equated:** these are **not** synthetic stored definitions and **not** raw episodic memories. They are real, separately-stored, executable procedure ASTs.
- **Scope limit:** this measures **exact-key (dict) retrieval + small-AST VM execution** scalability. It does **not** measure semantic retrieval, competency *discovery*, or multi-step *planning* scalability (those mechanisms are external/absent natively — see attribution report).

## 2. Results (executed; `results/phase6-scalability.json`)

| N | mem bytes | bytes/proc | acq p50 ms | acq p95 ms | acq p99 ms | retr+exec p50 ms | retr+exec p95 ms | reload s | retention | reload re-verify |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 2,260 | 226 | 0.058 | 0.121 | — | 0.046 | 0.067 | 0.0001 | ✅ | ✅ |
| 100 | 22,600 | 226 | 0.018 | 0.055 | — | 0.021 | 0.022 | 0.0002 | ✅ | ✅ |
| 1,000 | 226,000 | 226 | 0.038 | 0.061 | — | 0.042 | 0.060 | 0.0029 | ✅ | ✅ |
| 10,000 | 2,260,000 | 226 | 0.019 | 0.024 | — | 0.023 | 0.025 | 0.1244 | ✅ | ✅ |

(p99 per-procedure acquisition and retrieval percentiles are recorded in the JSON; sample counts support p50/p95 meaningfully, p99 only at larger N.)

## 3. Findings

1. **Memory grows O(N)** at a constant **226 bytes/procedure** (2,260 B → 2,260,000 B across 10→10,000). Linear, predictable persistent-storage growth.
2. **Per-procedure acquisition latency is consistent with flat O(1) over the measured range** (~0.02–0.06 ms p50) — importing one more procedure did not measurably slow as the library grew (dict insert + small-AST parse). Four scale points do not prove the asymptotic class.
3. **Retrieval+execution latency is consistent with flat O(1) over the measured range** (~0.02–0.05 ms p50) — exact-key dict lookup plus execution of a small recursive AST showed no measurable dependence on library size across N=10–10,000.
4. **Reload grows O(N)** — JSON deserialize + re-verify scales linearly (0.0001 s at N=10 → 0.1244 s at N=10,000). This is the only super-constant cost observed, and it is a **serialization** cost, not a retrieval cost.
5. **Retention intact:** the earliest-acquired procedure still executes correctly at every scale, and re-verifies after a fresh reload. **No catastrophic interference** observed in the native store.
6. **Extends Phase 5** (which reached N=1,000) to **N=10,000** with consistent behavior.

## 4. Does accumulated knowledge make subsequent learning faster/more accurate?

**Not demonstrable natively.** The native store scales efficiently for *storage and exact-key retrieval*, but the native architecture has **no induction/learning mechanism** (executed probe E1/E2) and **no revision mechanism** (F1). Therefore the question "does accumulated knowledge make subsequent *learning* faster/more accurate/more capable" **cannot be answered positively from native mechanisms** — there is no native learning to accelerate. The upstream "library helps later tasks" results (120–123) are produced by the **external** enumerate-and-test harness exploiting memorized whole-root solutions, not by a native learning curve.

## 5. Resource usage & budgets

- Executed on CPU (Python 3.11.9, `venv-engine`); peak RSS modest (native VM is pure Python + small ASTs); **0 VRAM**.
- Bounded budgets: VM step/time limits enforced (`Blocked` on exhaustion); scalability probe used per-run time/step caps. **Timeouts documented:** none hit at N≤10,000.
- **No claim beyond measured range** (max N=10,000). 100,000 was not reached within the local disk/CPU budget; expected linear memory (~22.6 MB) and linear reload (~1.2 s) by extrapolation, **not measured**.

## 6. Distinctions that matter for interpretation

- **Exact-key retrieval ≠ semantic retrieval ≠ competency discovery ≠ multi-step planning.** Only the first is measured here, and only it is natively O(1). The upstream scalability *claims* about "library-enabled acquisition" concern the **external** harness's search, whose cost grows with the hypothesis space (NEXUS-124 cases consumed 19,592–20,448 nodes each — discovery cost dominates).
- **Actual competencies ≠ synthetic definitions ≠ raw episodic memories.** This probe used actual executable competencies; episodic-memory (nexus010) scalability was **not** measured (BLOCKED on LFS artifacts).
