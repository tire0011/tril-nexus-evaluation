"""Phase 9 Sec3 — Cross-domain transfer across structurally distinct families.

Families (selected before execution; held-out params):
  F1 multivariable arithmetic (LIA, 2 vars): f(x,y)=x+y ; f(x,y)=x+2y
  F2 conditional arithmetic (LIA + ite):     f(x)=|x|
  F3 Boolean/bitvector (QF_BV):              f(x)=x&1 ; f(x)=x<<1
  F4 recursive/list: REPRESENTABILITY REPORT ONLY (native VM = Peano arithmetic, no
     lists; cvc5 LIA/BV need datatypes) -- documented limitation, not executed.

Cross-domain transfer test: an Int-arithmetic library (double etc.) is offered to the
BV family -- expected to be REJECTED by sort mismatch, demonstrating that type
compatibility (non-discriminating within one sort, Phase 9 Sec2) becomes essential
across sorts. Native representability is reported separately per family.
"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', 'PHASE8-INTEGRATED-R1')))
import cvc5
from phase8_lib import ast_to_cvc5, parse_cvc5_solution
K = cvc5.Kind
TIMEOUT_MS = 20000

def _solver(logic):
    tm = cvc5.TermManager(); s = cvc5.Solver(tm)
    s.setLogic(logic); s.setOption("sygus", "true"); s.setOption("tlimit", str(TIMEOUT_MS))
    return tm, s

def _add_lib_int(tm, s, rules, start, library, intSort, lib_terms):
    for lf in library:
        pvars = [tm.mkVar(intSort, p) for p in lf['params']]
        local = dict(zip(lf['params'], pvars)); local.update(lib_terms)
        body = ast_to_cvc5(tm, lf['body_ast'], local)
        if len(lf['params']) == 0:
            rules.append(body); lib_terms[lf['name']] = body
        else:
            fun = s.defineFun(lf['name'], pvars, intSort, body)
            lib_terms[lf['name']] = fun
            rules.append(tm.mkTerm(K.APPLY_UF, fun, *([start] * len(lf['params']))))

# ---- F1: multivariable LIA ----
def synth_multivar(kind, library, timeout_ms=TIMEOUT_MS):
    tm, s = _solver("LIA"); intSort = tm.getIntegerSort()
    x = tm.mkVar(intSort, "x"); y = tm.mkVar(intSort, "y"); start = tm.mkVar(intSort, "Start")
    g = tm.mkGrammar([x, y], [start])
    rules = [x, y, tm.mkInteger(0), tm.mkInteger(1),
             tm.mkTerm(K.ADD, start, start), tm.mkTerm(K.SUB, start, start)]
    lt = {}; _add_lib_int(tm, s, rules, start, library, intSort, lt)
    g.addRules(start, rules)
    f = s.synthFun("f", [x, y], intSort, g)
    u = s.declareSygusVar("u", intSort); v = s.declareSygusVar("v", intSort)
    fu = tm.mkTerm(K.APPLY_UF, f, u, v)
    if kind == "add2":    # f(u,v)=u+v
        rhs = tm.mkTerm(K.ADD, u, v)
    elif kind == "x_plus_2y":  # f(u,v)=u+2v
        rhs = tm.mkTerm(K.ADD, u, tm.mkTerm(K.ADD, v, v))
    s.addSygusConstraint(tm.mkTerm(K.EQUAL, fu, rhs))
    t0 = time.perf_counter(); res = s.checkSynth(); dt = time.perf_counter() - t0
    out = {"family": "F1-multivar", "kind": kind, "solved": bool(res.hasSolution()),
           "seconds": round(dt, 4)}
    if res.hasSolution():
        out["solution_str"] = str(s.getSynthSolution(f))
    return out

# ---- F2: conditional LIA (absolute value via ite) ----
def synth_conditional(library, timeout_ms=TIMEOUT_MS):
    tm, s = _solver("LIA"); intSort = tm.getIntegerSort(); boolSort = tm.getBooleanSort()
    x = tm.mkVar(intSort, "x")
    sI = tm.mkVar(intSort, "StartInt"); sB = tm.mkVar(boolSort, "StartBool")
    g = tm.mkGrammar([x], [sI, sB])
    zero = tm.mkInteger(0); one = tm.mkInteger(1)
    int_rules = [x, zero, one, tm.mkTerm(K.ADD, sI, sI), tm.mkTerm(K.SUB, sI, sI),
                 tm.mkTerm(K.ITE, sB, sI, sI)]
    lt = {}; _add_lib_int(tm, s, int_rules, sI, library, intSort, lt)
    g.addRules(sI, int_rules)
    bool_rules = [tm.mkTerm(K.LT, x, zero), tm.mkTerm(K.LEQ, x, zero),
                  tm.mkTerm(K.GT, x, zero), tm.mkTerm(K.GEQ, x, zero),
                  tm.mkTerm(K.EQUAL, x, zero),
                  tm.mkTerm(K.AND, sB, sB), tm.mkTerm(K.OR, sB, sB), tm.mkTerm(K.NOT, sB)]
    g.addRules(sB, bool_rules)
    f = s.synthFun("f", [x], intSort, g)
    u = s.declareSygusVar("u", intSort)
    fu = tm.mkTerm(K.APPLY_UF, f, u)
    abs_u = tm.mkTerm(K.ITE, tm.mkTerm(K.LT, u, zero), tm.mkTerm(K.SUB, zero, u), u)
    s.addSygusConstraint(tm.mkTerm(K.EQUAL, fu, abs_u))
    t0 = time.perf_counter(); res = s.checkSynth(); dt = time.perf_counter() - t0
    out = {"family": "F2-conditional", "kind": "abs", "solved": bool(res.hasSolution()),
           "seconds": round(dt, 4)}
    if res.hasSolution():
        out["solution_str"] = str(s.getSynthSolution(f))
    return out

# ---- F3: Boolean/bitvector ----
def synth_bv(kind, int_library, timeout_ms=TIMEOUT_MS):
    tm, s = _solver("QF_BV"); bv8 = tm.mkBitVectorSort(8)
    x = tm.mkVar(bv8, "x"); start = tm.mkVar(bv8, "Start")
    g = tm.mkGrammar([x], [start])
    one = tm.mkBitVector(8, 1)
    rules = [x, one, tm.mkBitVector(8, 0),
             tm.mkTerm(K.BITVECTOR_AND, start, start),
             tm.mkTerm(K.BITVECTOR_OR, start, start),
             tm.mkTerm(K.BITVECTOR_SHL, start, start)]
    # cross-domain transfer attempt: offer the Int library to the BV grammar.
    transfer = {"int_library_offered": [l["name"] for l in int_library], "accepted": [], "rejected": []}
    for lf in int_library:
        try:
            pvars = [tm.mkVar(bv8, p) for p in lf["params"]]  # WRONG sort on purpose? no: build as Int
            # Build the Int body in Int sort, then try to use in BV grammar -> sort mismatch
            intSort = tm.getIntegerSort()
            ipvars = [tm.mkVar(intSort, p) for p in lf["params"]]
            body_int = ast_to_cvc5(tm, lf["body_ast"], dict(zip(lf["params"], ipvars)))
            fun_int = s.defineFun(lf["name"] + "_int", ipvars, intSort, body_int)  # Int sort
            # try to add an Int-sorted function application to a BV-sorted grammar rule:
            rules.append(tm.mkTerm(K.APPLY_UF, fun_int, *([start] * len(lf["params"]))))
            transfer["accepted"].append(lf["name"])
        except Exception as e:
            transfer["rejected"].append({"name": lf["name"], "error": str(e)[:120]})
    try:
        g.addRules(start, rules)
        rules_ok = True
    except Exception as e:
        rules_ok = False
        transfer["grammar_error"] = str(e)[:200]
    int_lib_accepted = len(transfer["accepted"]) > 0
    out = {"family": "F3-bitvector", "kind": kind, "transfer": transfer,
           "int_lib_accepted_into_bv_grammar": int_lib_accepted,
           "int_lib_transfer_verdict": ("accepted" if int_lib_accepted else
                                        ("rejected_sort_mismatch" if transfer["rejected"] else "none_offered"))}
    if not rules_ok:
        out["solved"] = False; out["note"] = "BV grammar build failed"
        return out
    f = s.synthFun("f", [x], bv8, g)
    u = s.declareSygusVar("u", bv8)
    fu = tm.mkTerm(K.APPLY_UF, f, u)
    if kind == "and1":
        rhs = tm.mkTerm(K.BITVECTOR_AND, u, one)
    elif kind == "shl1":
        rhs = tm.mkTerm(K.BITVECTOR_SHL, u, one)
    s.addSygusConstraint(tm.mkTerm(K.EQUAL, fu, rhs))
    t0 = time.perf_counter(); res = s.checkSynth(); dt = time.perf_counter() - t0
    out["solved"] = bool(res.hasSolution()); out["seconds"] = round(dt, 4)
    if res.hasSolution():
        out["solution_str"] = str(s.getSynthSolution(f))
    return out

def main():
    # Int-arithmetic library (from Phase 8/9): double etc.
    y = ('var', 'y')
    int_lib = [{"name": "double", "params": ["y"], "body_ast": ('add', y, y), "deps": []},
               {"name": "inc", "params": ["y"], "body_ast": ('add', y, ('num', 1)), "deps": []}]
    res = {"phase": 9, "section": "3-crossdomain", "timeout_ms": TIMEOUT_MS, "families": {}}
    print("=== F1 multivariable LIA ===")
    for kind in ("add2", "x_plus_2y"):
        for libname, lib in (("base", []), ("int_lib", int_lib)):
            r = synth_multivar(kind, lib)
            res["families"]["F1_%s_%s" % (kind, libname)] = r
            print("  %-10s %-8s solved=%-5s t=%.3fs %s" % (kind, libname, r["solved"], r["seconds"], (r.get("solution_str") or "")[:50]))
    print("=== F2 conditional LIA (abs via ite) ===")
    for libname, lib in (("base", []), ("int_lib", int_lib)):
        r = synth_conditional(lib)
        res["families"]["F2_abs_%s" % libname] = r
        print("  abs %-8s solved=%-5s t=%.3fs %s" % (libname, r["solved"], r["seconds"], (r.get("solution_str") or "")[:60]))
    print("=== F3 bitvector (QF_BV) + cross-sort transfer ===")
    for kind in ("and1", "shl1"):
        r = synth_bv(kind, int_lib)
        res["families"]["F3_%s" % kind] = r
        print("  %-6s solved=%-5s int_lib_into_BV=%s verdict=%s %s" % (
            kind, r.get("solved"), r.get("int_lib_accepted_into_bv_grammar"),
            r.get("int_lib_transfer_verdict"), (r.get("solution_str") or r.get("note") or "")[:45]))
    # F4 recursive/list: representability report (not executed)
    res["families"]["F4_recursive_list"] = {
        "executed": False, "status": "UNSUPPORTED-representability",
        "reason": "native TRIL VM (nexus015g) is Peano arithmetic over ints (O/S, acquired +,-,*,match); "
                  "it has no list/datatype constructor. cvc5 LIA/QF_BV have no list sort without "
                  "declaring datatypes. Recursive list transformation is therefore not representable "
                  "in the current native fragment -- a representational limitation, not a cognitive failure."}
    print("=== F4 recursive/list: representability report (not executed) ===")
    print("  ", res["families"]["F4_recursive_list"]["status"])
    outp = os.path.join(HERE, "phase9_crossdomain_results.json")
    with open(outp, "w") as fh:
        json.dump(res, fh, indent=2, default=str)
    print("WROTE", outp)

if __name__ == "__main__":
    main()
