# Phase 9 — Cross-Domain Transfer Across Structurally Distinct Families

**Status:** EXECUTED. **Committed locally (no push).** Tested revision `06fea294`.
**Evidence:** `results/phase9-results.json` (§3); **experiment:** `experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_crossdomain.py`.

## Task families (selected before execution; held-out parameters)

| Family | Structure | Logic | Status |
|---|---|---|---|
| F1 multivariable arithmetic | `f(x,y)=x+y`, `f(x,y)=x+2y` | LIA (2 vars) | EXECUTED |
| F2 conditional arithmetic | `f(x)=\|x\|` (via `ite`) | LIA + ite + Bool nonterminal | EXECUTED |
| F3 Boolean/bitvector | `f(x)=x&1`, `f(x)=x<<1` | QF_BV (BitVec 8) | EXECUTED |
| F4 recursive/list | list transformation | — | **REPRESENTABILITY REPORT ONLY** (not executed) |

The external synthesis baseline (cvc5) is **not** restricted to TRIL's representational limits;
native representability is reported **separately**.

## Results

**F1 multivariable (LIA):** both solved. Notably, with the Int library, `x+2y` was solved as
`(+ x (double y))` — the learned `double` abstraction was **reused across a structurally different
(multivariable) task** → **positive within-sort transfer**.

**F2 conditional (LIA+ite):** `|x|` solved as `(ite (< x 0) (- 0 x) x)` with base and library.
Conditional synthesis is representable and solvable in LIA.

**F3 Boolean/bitvector (QF_BV):** `x&1` and `x<<1` solved with the base BV grammar. When the
**Int-arithmetic library was offered to the BV grammar, it was REJECTED by sort mismatch**
("argument Start has type (_ BitVec 8) not type Int") → **cross-sort transfer fails**; type
filtering is essential across sorts (contrast Sec 2, where type filtering was non-discriminating
within a single sort).

**F4 recursive/list:** **UNSUPPORTED (representability).** The native TRIL VM (`nexus015g`) is Peano
arithmetic over ints (O/S, acquired `+ - *`, structural `match`); it has **no list/datatype
constructor**. cvc5 LIA/QF_BV have no list sort without declaring datatypes. Recursive list
transformation is therefore **not representable in the current native fragment** — a representational
limitation, **not** a cognitive failure.

## Transfer summary

| Transfer | Result | Interpretation |
|---|---|---|
| Int → Int (multivariable) | **positive** (`double` reused for `x+2y`) | abstractions generalize within a sort |
| Int → conditional (ite) | neutral (solved without library) | conditionals representable |
| Int → BitVec | **rejected (sort mismatch)** | type filtering essential across sorts |
| Int → list/recursive | **not representable** | native fragment limitation |

**Conclusion:** previously acquired abstractions help **structurally different problems within the same
sort**, but do **not** transfer across sorts (rejected by type) or to unrepresentable structures
(lists). Cross-domain generalization is bounded by **sort/representation compatibility**, not just
task similarity.
