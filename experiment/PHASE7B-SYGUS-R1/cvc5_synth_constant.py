import cvc5

def synth_constant():
    """Reproduce SyGuS constant.sl: synth constant(x:Int) with constant(x)=constant(y)."""
    tm = cvc5.TermManager()
    solver = cvc5.Solver(tm)
    solver.setLogic("LIA")
    solver.setOption("sygus", "true")  # enable SyGuS synthesis
    intSort = tm.getIntegerSort()

    x = tm.mkVar(intSort, "x")          # synth-fun parameter
    start = tm.mkVar(intSort, "Start")  # grammar non-terminal
    zero = tm.mkInteger(0)
    one = tm.mkInteger(1)
    plus = tm.mkTerm(cvc5.Kind.ADD, start, start)
    minus = tm.mkTerm(cvc5.Kind.SUB, start, start)
    # grammar: Start -> x | 0 | 1 | (+ Start Start) | (- Start Start)
    grammar = tm.mkGrammar([x], [start])
    grammar.addRules(start, [x, zero, one, plus, minus])

    f = solver.synthFun("constant", [x], intSort, grammar)

    a = solver.declareSygusVar("a", intSort)
    b = solver.declareSygusVar("b", intSort)
    fa = tm.mkTerm(cvc5.Kind.APPLY_UF, f, a)
    fb = tm.mkTerm(cvc5.Kind.APPLY_UF, f, b)
    solver.addSygusConstraint(tm.mkTerm(cvc5.Kind.EQUAL, fa, fb))

    res = solver.checkSynth()
    print("checkSynth result:", res)
    print("result type:", type(res).__name__)
    print("result methods:", [m for m in dir(res) if not m.startswith('_')])
    try:
        sol = solver.getSynthSolution(f)
        print("SOLUTION:", sol)
        return str(sol)
    except Exception as e:
        print("getSynthSolution err:", e)
        return None

if __name__ == "__main__":
    synth_constant()
