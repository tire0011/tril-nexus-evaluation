"""Phase 9 Sec6 — TRIL architectural contribution: with vs without TRIL (objective).

Verifies/executes the SAME synthesized procedure (double^5(x)=32x) three ways and
compares objectively on correctness, time, memory, and persistence-across-restart:
  (a) native TRIL VM (nexus015g)      -- Peano arithmetic, acquired 'add'+'double'
  (b) independent Python evaluator    -- plain int arithmetic over the same AST
  (c) cvc5 simplify                    -- SMT-based evaluation of the same term
Also reports natively-absent axes (reasoning/synthesis/revision) honestly.
"""
import sys, os, json, time, subprocess, tempfile, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', 'PHASE8-INTEGRATED-R1')))
import psutil, cvc5
from phase8_lib import eval_ast, ast_to_native, native_substitute
import phase9_adaptive as P9
import nexus015g as G

PROC = psutil.Process()
K = cvc5.Kind
XS = [0, 1, 2, 3, 5, 7]

# solution AST: double^5(x)  (double(y)=y+y ; computes 32*x)
Y = ('var', 'y')
DOUBLE = {"name": "double", "params": ["y"], "body_ast": ('add', Y, Y), "deps": []}
def make_solution(depth):
    a = ('var', 'x')
    for _ in range(depth):
        a = ('call', 'double', [a])
    return a
SOL = make_solution(5)   # 32*x

def rss_mb():
    return round(PROC.memory_info().rss / (1024 * 1024), 1)

# ---- (a) native TRIL VM ----
def run_native():
    mem = P9.build_native_mem([DOUBLE])
    res = []; t0 = time.perf_counter(); m0 = rss_mb()
    for x in XS:
        nat = native_substitute(ast_to_native(SOL), 'x', x)
        val, steps = G.VM(mem, G.Selector(), 4000000, 20).run(nat)
        res.append({"x": x, "got": val, "expected": 32 * x, "correct": val == 32 * x, "vm_steps": steps})
    return {"engine": "native TRIL VM (nexus015g)", "results": res,
            "all_correct": all(r["correct"] for r in res),
            "seconds": round(time.perf_counter() - t0, 4),
            "rss_delta_mb": round(rss_mb() - m0, 2),
            "total_vm_steps": sum(r["vm_steps"] for r in res)}

# ---- (b) independent Python evaluator ----
def run_python():
    functions = {"double": (DOUBLE["params"], DOUBLE["body_ast"])}
    res = []; t0 = time.perf_counter(); m0 = rss_mb()
    for x in XS:
        v = eval_ast(SOL, {'x': x}, functions)
        res.append({"x": x, "got": v, "expected": 32 * x, "correct": v == 32 * x})
    return {"engine": "independent Python evaluator", "results": res,
            "all_correct": all(r["correct"] for r in res),
            "seconds": round(time.perf_counter() - t0, 6),
            "rss_delta_mb": round(rss_mb() - m0, 2)}

# ---- (c) cvc5 simplify ----
def run_cvc5():
    tm = cvc5.TermManager(); s = cvc5.Solver(tm); intSort = tm.getIntegerSort()
    yv = tm.mkVar(intSort, "y")
    double_fun = s.defineFun("double", [yv], intSort, tm.mkTerm(K.ADD, yv, yv))
    def build(term_ast, env):
        t = term_ast[0]
        if t == 'var':
            return env[term_ast[1]]
        if t == 'num':
            return tm.mkInteger(term_ast[1])
        if t == 'add':
            return tm.mkTerm(K.ADD, build(term_ast[1], env), build(term_ast[2], env))
        if t == 'call' and term_ast[1] == 'double':
            # inline double(arg)=arg+arg so simplify fully evaluates to a numeral
            arg = build(term_ast[2][0], env)
            return tm.mkTerm(K.ADD, arg, arg)
        raise ValueError(t)
    res = []; t0 = time.perf_counter(); m0 = rss_mb()
    for x in XS:
        term = build(SOL, {'x': tm.mkInteger(x)})
        val = s.simplify(term).getIntegerValue()
        res.append({"x": x, "got": val, "expected": 32 * x, "correct": val == 32 * x})
    return {"engine": "cvc5 simplify", "results": res,
            "all_correct": all(r["correct"] for r in res),
            "seconds": round(time.perf_counter() - t0, 4),
            "rss_delta_mb": round(rss_mb() - m0, 2)}

# ---- persistence across a real process restart ----
def persistence_check():
    # native VM memory persisted as JSON, reloaded in a fresh subprocess
    mem = P9.build_native_mem([DOUBLE])
    pth = os.path.join(HERE, "phase9_native_mem_persist.json")
    with open(pth, "w") as fh:
        json.dump(mem, fh, default=str)
    code = (
        "import sys,json; sys.path.insert(0,r'%s'); sys.path.insert(0,r'%s');"
        "import nexus015g as G; from phase8_lib import ast_to_native,native_substitute;"
        "mem=json.load(open(r'%s'));"
        "SOL=%r;"
        "nat=native_substitute(ast_to_native(SOL),'x',3);"
        "print('JSON_RESULT:'+json.dumps({'got':G.VM(mem,G.Selector(),4000000,20).run(nat)[0]}))"
        % (os.path.abspath(os.path.join(HERE, '..', '..', 'repo', 'tril-nexus-phase6')),
           os.path.abspath(os.path.join(HERE, '..', 'PHASE8-INTEGRATED-R1')),
           pth, SOL))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    native_reload = None
    for line in r.stdout.splitlines():
        if line.startswith("JSON_RESULT:"):
            native_reload = json.loads(line[len("JSON_RESULT:"):])
    # python evaluator persisted via pickle
    functions = {"double": (DOUBLE["params"], DOUBLE["body_ast"])}
    pkl = os.path.join(HERE, "phase9_pyfuncs_persist.pkl")
    with open(pkl, "wb") as fh:
        pickle.dump(functions, fh)
    code2 = ("import pickle,sys; sys.path.insert(0,r'%s'); from phase8_lib import eval_ast;"
             "f=pickle.load(open(r'%s','rb')); SOL=%r;"
             "print('JSON_RESULT:'+__import__('json').dumps({'got':eval_ast(SOL,{'x':3},f)}))"
             % (os.path.abspath(os.path.join(HERE, '..', 'PHASE8-INTEGRATED-R1')), pkl, SOL))
    r2 = subprocess.run([sys.executable, "-c", code2], capture_output=True, text=True, timeout=60)
    py_reload = None
    for line in r2.stdout.splitlines():
        if line.startswith("JSON_RESULT:"):
            py_reload = json.loads(line[len("JSON_RESULT:"):])
    return {"native_vm_reload_fresh_process": native_reload,
            "native_vm_reload_correct": (native_reload or {}).get("got") == 96,
            "python_reload_fresh_process": py_reload,
            "python_reload_correct": (py_reload or {}).get("got") == 96}

def main():
    out = {"phase": 9, "section": "6-tril-contribution", "solution": "double^5(x)=32x", "xs": XS}
    print("=== (a) native TRIL VM ===");  a = run_native();  out["native_vm"] = a
    print("  all_correct=%s seconds=%.4f rss_delta=%.2f MB steps=%d" % (a["all_correct"], a["seconds"], a["rss_delta_mb"], a["total_vm_steps"]))
    print("=== (b) independent Python evaluator ==="); b = run_python(); out["python_eval"] = b
    print("  all_correct=%s seconds=%.6f rss_delta=%.2f MB" % (b["all_correct"], b["seconds"], b["rss_delta_mb"]))
    print("=== (c) cvc5 simplify ==="); c = run_cvc5(); out["cvc5"] = c
    print("  all_correct=%s seconds=%.4f rss_delta=%.2f MB" % (c["all_correct"], c["seconds"], c["rss_delta_mb"]))
    print("=== persistence across fresh process ==="); p = persistence_check(); out["persistence"] = p
    print("  native_reload_correct=%s python_reload_correct=%s" % (p["native_vm_reload_correct"], p["python_reload_correct"]))
    out["natively_absent_axes"] = {
        "synthesis/induction": "ABSENT (confirmed Phase 6/8)",
        "revision/retraction": "ABSENT natively (confirmed Phase 6); demonstrated only at orchestration level (Sec5)",
        "reasoning_over_graphs": "learned HLR core works within domain but dominated by BFS (Phase 7A)"}
    outp = os.path.join(HERE, "phase9_tril_contribution_results.json")
    with open(outp, "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print("WROTE", outp)

if __name__ == "__main__":
    main()
