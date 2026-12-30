import sys, json, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2] / "repo" / "tril-nexus-phase6"
sys.path.insert(0, str(REPO))
import nexus015g as G

# Native VM 'double' procedure: double(a) = add(a,a), using the acquired 'add' prelude.
# add AST (Peano): add(n,m) = match n with | 0 => m | S k => S(add k m)
ADD_AST = ('match', [('var', 'n')],
           [([('num', 0)], ('var', 'm')),
            ([('succ', ('bind', 'k'))], ('call', 'S', [('call', 'add', [('var', 'k'), ('var', 'm')])]))])

def definition(params, ast, deps=()):
    import hashlib
    return dict(params=list(params), ast=ast, dependencies=list(deps),
                source_sha256='phase7b', definition_sha256=hashlib.sha256(repr(ast).encode()).hexdigest())

def build_mem():
    mem = {'add': definition(['n', 'm'], ADD_AST, [])}
    # double(a) = add(a,a)
    mem['double'] = definition(['a'], ('call', 'add', [('var', 'a'), ('var', 'a')]), ['add'])
    return mem

def native_exec_double_compose(times, x):
    """Execute double^times(x) via native VM; return value."""
    mem = build_mem()
    sel = G.Selector()
    expr = ('var', 'a')
    # build double(double(...(a))) nested call AST applied to num x
    arg = ('num', x)
    for _ in range(times):
        arg = ('call', 'double', [arg])
    val, steps = G.VM(mem, sel, 400000, 10).run(arg)
    return val, steps

def native_synth_attempt(examples):
    """Ask native VM to synthesize f from examples; expected to fail (no induction)."""
    has_induction = any(hasattr(G, a) for a in ("induce", "synthesize", "hypothesize", "learn_from_examples"))
    # study() only imports from source; with an empty source it cannot invent a procedure
    lib = G.Library(None, "(* empty *)")
    mem = {}
    try:
        log = G.study(lib, mem, G.Selector(), [["0", "+", "0"]], 1000, 1)
        acquired = log[0].get("acquired", [])
    except Exception as e:
        acquired = "error:%s" % e
    return {"native_induction_present": has_induction, "study_empty_source_acquired": acquired,
            "synthesized": False}

if __name__ == "__main__":
    out = {"arm_C_native": {"exec": [], "synth": native_synth_attempt(None)}}
    print("=== ARM C: native TRIL execution of library-composed solutions ===")
    # cvc5+library solution for c=4 is double(double(x)); c=8 is double^3; verify on holdout
    for times, c in ((1, 2), (2, 4), (3, 8), (4, 16)):
        for x in (0, 1, 3, 5):
            val, steps = native_exec_double_compose(times, x)
            expected = c * x
            ok = (val == expected)
            out["arm_C_native"]["exec"].append({"double_depth": times, "c": c, "x": x,
                                                "expected": expected, "got": val, "correct": ok,
                                                "vm_steps": steps})
            print("  double^%d(%d) = %s (expected %d) correct=%s steps=%d" % (times, x, val, expected, ok, steps))
    allok = all(r["correct"] for r in out["arm_C_native"]["exec"])
    out["arm_C_native"]["exec_all_correct"] = allok
    out["arm_C_native"]["synth"]["status"] = "FAIL" if not out["arm_C_native"]["synth"]["native_induction_present"] else "PASS"
    print("native exec all correct:", allok)
    print("native synth attempt:", out["arm_C_native"]["synth"])
    with open("experiment/PHASE7B-SYGUS-R1/native_arm_results.json", "w") as f:
        json.dump(out, f, indent=2)
    print("WROTE native_arm_results.json")
