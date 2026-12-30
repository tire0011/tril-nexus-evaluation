"""Phase 7B Task 3 - Independent synthesis benchmark using official SyGuS tasks.

Uses REAL SyGuS-Org/benchmarks tasks (github.com/SyGuS-Org/benchmarks), curated by
explicit representability criteria against the native nexus015g VM fragment
(non-negative Peano arithmetic: O/S, acquired +,-,*, structural match).

Arms:
  A-exec  : native VM executes+verifies a supplied reference solution (native execution).
  A-synth : native VM asked to SYNTHESIZE from examples (expected: abstains - no induction).
  B       : upstream NEXUS-120 synth120 enumerator (external discovery + native execution).
  C       : cvc5 reference-solver status (canonical SyGuS solver; blocker documented).

Attribution: for every result record which component DISCOVERED the procedure and which
EXECUTED/VERIFIED it. An externally synthesized procedure imported into TRIL is NEVER
counted as native discovery.

Read-only w.r.t. upstream and the SyGuS repo. No external LLM. CPU.

Usage:
  python -B phase7b_sygus.py --repo <tril-clone> --sygus <sygus-clone> --out <outdir>
"""
import argparse, json, sys, time, hashlib
from pathlib import Path


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(65536), b''):
            h.update(c)
    return h.hexdigest()


# Native-VM reference-solution AST for absdiff(n,m)=|n-m| over naturals (recursive).
ABSDIFF_AST = (
    'match', [('var', 'n')],
    [
        ([('num', 0)], ('var', 'm')),
        ([('succ', ('bind', 'k'))],
         ('match', [('var', 'm')],
          [
              ([('num', 0)], ('call', 'S', [('var', 'k')])),
              ([('succ', ('bind', 'j'))], ('call', 'absdiff', [('var', 'k'), ('var', 'j')])),
          ])),
    ],
)


def build_tasks():
    """Curated real SyGuS tasks + representability metadata + PBE conversion."""
    return [
        {
            "id": "constant.sl",
            "sygus_path": "lib/General_Track/from_2018/constant.sl",
            "logic": "LIA", "arity": 1,
            "semantics": "synthesize constant(x) with constant(x)=constant(y) for all x,y (a constant function)",
            "representable": True,
            "representation": "unary constant over naturals; PBE examples f(x)=0",
            "reference_solution": {"name": "constant", "params": ["a"], "ast": ("num", 0)},
            "visible": [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)],
            "holdout": [(5, 0), (7, 0), (11, 0)],
            "unary_for_synth120": True,
        },
        {
            "id": "commutative.sl",
            "sygus_path": "lib/General_Track/from_2018/commutative.sl",
            "logic": "LIA", "arity": 2,
            "semantics": "synthesize comm(x,y) over {x,y,+,-} with comm(x,y)=comm(y,x)",
            "representable": True,
            "representation": "binary; simplest solution x+y (commutative); native VM executes via acquired add",
            "reference_solution": {"name": "comm", "params": ["x", "y"], "ast": ("call", "add", [("var", "x"), ("var", "y")])},
            "visible": [(0, 0, 0), (1, 2, 3), (2, 3, 5), (3, 1, 4), (4, 4, 8)],
            "holdout": [(5, 5, 10), (2, 6, 8), (7, 1, 8)],
            "unary_for_synth120": False,
            "note": "examples are (x,y,expected); comm(x,y)=x+y satisfies commutativity",
        },
        {
            "id": "diff.sl",
            "sygus_path": "lib/CLIA_Track/from_2018/diff.sl",
            "logic": "LIA", "arity": 2,
            "semantics": "synthesize f(x,y) with f(x,y)=f(y,x) and f(x,y)=x-y or y-x  =>  |x-y|",
            "representable": True,
            "representation": "binary + structural conditional; native VM executes recursive absdiff",
            "reference_solution": {"name": "absdiff", "params": ["n", "m"], "ast": ABSDIFF_AST},
            "visible": [(0, 0, 0), (1, 2, 1), (3, 5, 2), (5, 3, 2), (4, 4, 0)],
            "holdout": [(2, 6, 4), (6, 2, 4), (7, 7, 0)],
            "unary_for_synth120": False,
            "note": "examples are (x,y,expected=|x-y|)",
        },
        {
            "id": "hd-03-d0-prog.sl",
            "sygus_path": "lib/General_Track/from_2018/hd-03-d0-prog.sl",
            "logic": "BV", "arity": 1,
            "semantics": "synthesize f(x)=x & (-x) over BitVec(32) (isolate lowest set bit)",
            "representable": False,
            "representation": "UNSUPPORTED: bitvector ops (bvand/bvneg) absent from Peano native VM",
            "reference_solution": None, "visible": [], "holdout": [],
            "unary_for_synth120": False,
            "unsupported_operators": ["bvand", "bvneg", "BitVec(32)"],
        },
        {
            "id": "qm_neg_1.sl",
            "sygus_path": "lib/General_Track/from_2018/qm_neg_1.sl",
            "logic": "LIA", "arity": 1,
            "semantics": "synthesize qm-foo(x)=ite(x<0,1,0) using sign conditional and negatives",
            "representable": False,
            "representation": "UNSUPPORTED: sign conditional (x<0) and negative ints absent from non-negative Peano VM",
            "reference_solution": None, "visible": [], "holdout": [],
            "unary_for_synth120": False,
            "unsupported_operators": ["ite-on-sign", "negative-int", "<"],
        },
    ]


def run(repo, sygus, out):
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / "NEXUS-120"))
    import nexus015g as G
    import synth120 as S

    results = {"phase": "PHASE7B-SYGUS-R1", "repo": str(repo), "sygus": str(sygus),
               "commit": None, "sygus_commit": None, "tasks": [], "arm_names": ["A-exec", "A-synth", "B", "C"]}
    try:
        import subprocess as sp
        results["commit"] = sp.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        results["sygus_commit"] = sp.check_output(["git", "-C", str(sygus), "rev-parse", "HEAD"], text=True).strip()
    except Exception as e:
        results["commit"] = "unavailable: %s" % e

    # record SyGuS task file hashes (provenance)
    results["sygus_file_hashes"] = {}
    tasks = build_tasks()
    for t in tasks:
        p = sygus / t["sygus_path"]
        if p.is_file():
            results["sygus_file_hashes"][t["id"]] = sha256_file(p)

    selector = G.Selector()

    for t in tasks:
        rec = {"id": t["id"], "logic": t["logic"], "arity": t["arity"],
               "semantics": t["semantics"], "representable": t["representable"],
               "representation": t["representation"], "arms": {}}
        if not t["representable"]:
            rec["arms"]["A-exec"] = {"status": "UNSUPPORTED", "reason": t["representation"],
                                     "unsupported_operators": t.get("unsupported_operators")}
            rec["arms"]["A-synth"] = {"status": "UNSUPPORTED", "reason": "task not representable"}
            rec["arms"]["B"] = {"status": "UNSUPPORTED", "reason": "task not representable"}
            rec["attribution"] = {"discovered_by": None, "executed_verified_by": None,
                                  "note": "unsupported representation; no cognitive claim"}
            results["tasks"].append(rec)
            print("[UNSUPPORTED] %s :: %s" % (t["id"], t["representation"]))
            continue

        # ---- build native VM memory with reference solution ----
        mem = S.base_memory()  # contains 'add' prelude
        sol = t["reference_solution"]
        mem[sol["name"]] = S._definition(sol["params"], sol["ast"], "reference",
                                         sorted(S._call_names(sol["ast"]) - {"S", "add"}))
        # for absdiff, ensure self-reference is in mem
        if sol["name"] == "absdiff":
            mem["absdiff"] = S._definition(sol["params"], sol["ast"], "reference", ["absdiff"])

        # ---- A-exec: native VM executes+verifies reference solution ----
        def exec_solution(examples):
            out = []
            for row in examples:
                *inputs, expected = row
                args = [("num", int(v)) for v in inputs]
                try:
                    val, _ = G.VM(mem, selector, 200000, 3).run(("call", sol["name"], args))
                    out.append({"inputs": inputs, "expected": expected, "got": val,
                                "correct": (val == expected)})
                except G.Blocked as e:
                    out.append({"inputs": inputs, "expected": expected, "got": None,
                                "correct": False, "blocked": str(e)})
            return out

        vis = exec_solution(t["visible"])
        hol = exec_solution(t["holdout"])
        a_exec = {
            "status": "PASS" if all(r["correct"] for r in vis + hol) else "FAIL",
            "visible_correct": sum(r["correct"] for r in vis), "visible_total": len(vis),
            "holdout_correct": sum(r["correct"] for r in hol), "holdout_total": len(hol),
            "detail": {"visible": vis, "holdout": hol},
            "executed_verified_by": "native nexus015g VM",
        }
        rec["arms"]["A-exec"] = a_exec

        # ---- A-synth: native VM asked to synthesize from examples ----
        # The native VM exposes no example->procedure induction. Demonstrate via its
        # actual interfaces: attempt()/study() only import from a source; none consume examples.
        has_induction = any(hasattr(G, a) for a in ("induce", "synthesize", "hypothesize", "learn_from_examples"))
        # try study() with no source fixture that defines the target: it cannot invent one
        try:
            empty_lib = G.Library(None, "(* empty source: no definitions *)")
            mem_empty = {}
            log = G.study(empty_lib, mem_empty, G.Selector(), [["0", "+", "0"]], 1000, 1)
            study_acquired = log[0].get("acquired", [])
        except Exception as e:
            study_acquired = "error: %s" % e
        rec["arms"]["A-synth"] = {
            "status": "FAIL" if not has_induction else "PASS",
            "native_induction_functions_present": has_induction,
            "study_from_empty_source_acquired": study_acquired,
            "note": "native VM exposes no example->procedure induction; study()/import_def only import from a source text",
            "discovered_by": None,
        }

        # ---- B: upstream synth120 enumerator (external discovery + native execution) ----
        if t["unary_for_synth120"]:
            # synth120 is unary over variable 'a'; examples are (x, expected)
            uni_visible = [(r[0], r[-1]) for r in t["visible"]]
            uni_holdout = [(r[0], r[-1]) for r in t["holdout"]]
            memB = S.base_memory()
            selB = G.Selector()
            solB = S.solve_task(uni_visible, [], memB, selB)
            if solB["found"]:
                hold = S.evaluate_holdout(solB["ast"], uni_holdout, memB, selB)
                rec["arms"]["B"] = {
                    "status": "PASS" if hold["correct"] == hold["total"] else "PARTIAL",
                    "found": True, "size": solB["size"], "nodes": solB["nodes"],
                    "seconds": round(solB["seconds"], 4),
                    "holdout_correct": hold["correct"], "holdout_total": hold["total"],
                    "ast": repr(solB["ast"]),
                    "discovered_by": "external Python enumerator (synth120._expressions_by_size)",
                    "executed_verified_by": "native nexus015g VM (synth120._eval_expr)",
                }
            else:
                rec["arms"]["B"] = {"status": "FAIL", "found": False, "reason": solB["reason"],
                                    "nodes": solB["nodes"],
                                    "discovered_by": None, "executed_verified_by": "native nexus015g VM"}
        else:
            rec["arms"]["B"] = {
                "status": "UNSUPPORTED",
                "reason": "upstream synth120 grammar is UNARY (variable 'a' only); cannot represent arity-%d task" % t["arity"],
                "discovered_by": None, "executed_verified_by": None,
            }

        # ---- attribution summary ----
        rec["attribution"] = {
            "discovered_by": rec["arms"]["B"].get("discovered_by") if rec["arms"]["B"].get("status") in ("PASS", "PARTIAL") else None,
            "executed_verified_by": "native nexus015g VM",
            "native_discovery": False,
            "note": "reference solution supplied by evaluator for A-exec; A-synth confirms no native induction; B discovery is external Python",
        }
        results["tasks"].append(rec)
        print("[%s] %s  A-exec=%s A-synth=%s B=%s" % (
            t["id"], "REP" if t["representable"] else "UNSUP",
            rec["arms"]["A-exec"]["status"], rec["arms"]["A-synth"]["status"],
            rec["arms"]["B"]["status"]))

    # ---- C: cvc5 reference-solver status ----
    cvc5_status = {"solver": "cvc5", "role": "canonical established SyGuS reference solver (BSD-3)"}
    try:
        import cvc5
        cvc5_status["python_package_version"] = getattr(cvc5, "__version__", "unknown")
        cvc5_status["python_package_present"] = True
        try:
            s = cvc5.Solver()
            cvc5_status["solver_constructs"] = True
        except Exception as e:
            cvc5_status["solver_constructs"] = False
            cvc5_status["constructor_issue"] = str(e)
    except Exception as e:
        cvc5_status["python_package_present"] = False
        cvc5_status["issue"] = str(e)
    cvc5_status["standalone_binary_present"] = False
    cvc5_status["status"] = "BLOCKED"
    cvc5_status["blocker"] = ("pip cvc5 is a Python binding with no standalone binary; the 1.5.0 "
                              "Python API constructor is non-standard and SyGuS synthesis via API is "
                              "not driven here. cvc5 remains the recommended reference solver; a "
                              "standalone cvc5 binary (MSYS2/MinGW build) is required to use it directly.")
    results["arm_C_cvc5"] = cvc5_status

    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--sygus", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    res = run(a.repo, a.sygus, a.out)
    res["seconds"] = round(time.perf_counter() - t0, 2)
    outp = a.out / "phase7b-sygus-results.json"
    outp.write_text(json.dumps(res, indent=2))
    print("\nWROTE", outp, "in", res["seconds"], "s")


if __name__ == "__main__":
    main()
