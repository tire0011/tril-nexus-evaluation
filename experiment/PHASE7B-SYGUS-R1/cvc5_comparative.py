import cvc5, time, json

K = cvc5.Kind

def make_solver(logic="LIA", timeout_ms=15000):
    tm = cvc5.TermManager()
    s = cvc5.Solver(tm)
    s.setLogic(logic)
    s.setOption("sygus", "true")
    s.setOption("tlimit", str(timeout_ms))
    return tm, s

def synth_coeff(c, use_library, timeout_ms=15000):
    """Synthesize f(x) = c*x. Base grammar {x,0,1,+,-}; library adds 'double' helper."""
    tm, s = make_solver(timeout_ms=timeout_ms)
    intSort = tm.getIntegerSort()
    x = tm.mkVar(intSort, "x")
    start = tm.mkVar(intSort, "Start")
    g = tm.mkGrammar([x], [start])
    zero = tm.mkInteger(0); one = tm.mkInteger(1)
    add = tm.mkTerm(K.ADD, start, start)
    sub = tm.mkTerm(K.SUB, start, start)
    rules = [x, zero, one, add, sub]
    double_fun = None
    if use_library:
        # define reusable abstraction 'double(y)=y+y' (learned by Stitch as fn_0=(+ a a))
        y = tm.mkVar(intSort, "y")
        double_fun = s.defineFun("double", [y], intSort, tm.mkTerm(K.ADD, y, y))
        # allow grammar to call double(Start)
        rules.append(tm.mkTerm(K.APPLY_UF, double_fun, start))
    g.addRules(start, rules)
    f = s.synthFun("f", [x], intSort, g)
    u = s.declareSygusVar("u", intSort)
    # expected c*u built from additions
    def mul_const(tm, u, c):
        if c == 0:
            return tm.mkInteger(0)
        term = u
        for _ in range(c - 1):
            term = tm.mkTerm(K.ADD, term, u)
        return term
    fapp = tm.mkTerm(K.APPLY_UF, f, u)
    s.addSygusConstraint(tm.mkTerm(K.EQUAL, fapp, mul_const(tm, u, c)))
    t0 = time.perf_counter()
    res = s.checkSynth()
    dt = time.perf_counter() - t0
    solved = res.hasSolution()
    sol = str(s.getSynthSolution(f)) if solved else None
    return {"c": c, "library": use_library, "solved": solved, "seconds": round(dt, 4),
            "solution": (sol[:60] if sol else None), "result": str(res)}


if __name__ == "__main__":
    coeffs = [1, 2, 4, 8, 16, 32]
    out = {"arm_A_base": [], "arm_B_library": []}
    print("=== ARM A: cvc5 base grammar {x,0,1,+,-} ===")
    for c in coeffs:
        r = synth_coeff(c, use_library=False)
        out["arm_A_base"].append(r)
        print("  c=%-3d solved=%-5s time=%.3fs %s" % (c, r["solved"], r["seconds"], (r["solution"] or "")[:45]))
    print("=== ARM B: cvc5 + library {double} ===")
    for c in coeffs:
        r = synth_coeff(c, use_library=True)
        out["arm_B_library"].append(r)
        print("  c=%-3d solved=%-5s time=%.3fs %s" % (c, r["solved"], r["seconds"], (r["solution"] or "")[:45]))
    with open("experiment/PHASE7B-SYGUS-R1/cvc5_comparative_results.json", "w") as fh:
        json.dump(out, fh, indent=2)
    print("WROTE cvc5_comparative_results.json")
