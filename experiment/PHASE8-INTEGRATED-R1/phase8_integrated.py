"""Phase 8 — Integrated continual learning cycle: cvc5 + Stitch + native TRIL VM.

Configs (equivalent task specs, grammars, and per-task timeout across A-D):
  A  cvc5 only, base grammar, no persistent library.
  B  cvc5 + hand-supplied GENERIC primitives (double, inc, triple). Control:
     does an obvious hand-supplied primitive explain the Phase-7B speedup?
  C  cvc5 + Stitch AUTO-discovered abstractions (mechanical lambda-lifting only,
     no hand-selection, corpus = solutions solved SO FAR only).
  D  C + native TRIL VM execution/verification + provenance persistence.
  E  native TRIL only (no external synthesis / abstraction learning).

Domain: unary integer functions f_c(x)=c*x over the common representable
fragment {x,0,1,+} (non-negative; natively representable on the Peano VM).
"""
import sys, os, json, time, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phase8_lib import *
import stitch_core as sc
import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', 'repo', 'tril-nexus-phase6'))
sys.path.insert(0, REPO)
import nexus015g as G

PROC = psutil.Process()
TIMEOUT_MS = 25000
C_SEQ = [2, 3, 4, 6, 8, 12, 16, 24, 32]
HOLDOUT_X = [5, 7, 11, 13]     # independent-evaluator holdout
NATIVE_X = [0, 1, 2, 3]        # native-VM exec (small; Peano add is O(n) steps)

# ------------------------------------------------------------------ native mem
ADD_AST = ('match', [('var', 'n')],
           [([('num', 0)], ('var', 'm')),
            ([('succ', ('bind', 'k'))], ('call', 'S', [('call', 'add', [('var', 'k'), ('var', 'm')])]))])

def nat_definition(params, ast, deps=()):
    return dict(params=list(params), ast=ast, dependencies=list(deps),
                source_sha256='phase8',
                definition_sha256=hashlib.sha256(repr(ast).encode()).hexdigest())

def build_native_mem(library):
    """library: list of {name,params,body_ast}. Returns native mem dict."""
    mem = {'add': nat_definition(['n', 'm'], ADD_AST, [])}
    for lf in library:  # in order; bodies may reference earlier lib funcs
        mem[lf['name']] = nat_definition(lf['params'], ast_to_native(lf['body_ast']),
                                         [d for d in lf.get('deps', [])])
    return mem

def native_exec_solution(body_ast, param, library, x):
    mem = build_native_mem(library)
    nat = ast_to_native(body_ast)
    nat = native_substitute(nat, param, x)
    val, steps = G.VM(mem, G.Selector(), 4000000, 20).run(nat)
    return val, steps

# ------------------------------------------------------------------ cvc5 synthesis
def synth_task(c, library, timeout_ms=TIMEOUT_MS, use_sub=False):
    """Synthesize f(x)=c*x. library: list of {name,params,body_ast}."""
    tm = cvc5.TermManager(); s = cvc5.Solver(tm)
    s.setLogic("LIA"); s.setOption("sygus", "true"); s.setOption("tlimit", str(timeout_ms))
    intSort = tm.getIntegerSort()
    x = tm.mkVar(intSort, "x"); start = tm.mkVar(intSort, "Start")
    g = tm.mkGrammar([x], [start])
    rules = [x, tm.mkInteger(0), tm.mkInteger(1), tm.mkTerm(K.ADD, start, start)]
    if use_sub:
        rules.append(tm.mkTerm(K.SUB, start, start))
    env = {}
    lib_terms = {}
    for lf in library:
        pvars = [tm.mkVar(intSort, p) for p in lf['params']]
        local = dict(zip(lf['params'], pvars)); local.update(lib_terms)
        body = ast_to_cvc5(tm, lf['body_ast'], local)
        fun = s.defineFun(lf['name'], pvars, intSort, body)
        lib_terms[lf['name']] = fun
        rules.append(tm.mkTerm(K.APPLY_UF, fun, *([start] * len(lf['params']))))
    g.addRules(start, rules)
    f = s.synthFun("f", [x], intSort, g)
    u = s.declareSygusVar("u", intSort)
    def mul(u, c):
        if c == 0:
            return tm.mkInteger(0)
        t = u
        for _ in range(c - 1):
            t = tm.mkTerm(K.ADD, t, u)
        return t
    s.addSygusConstraint(tm.mkTerm(K.EQUAL, tm.mkTerm(K.APPLY_UF, f, u), mul(u, c)))
    t0 = time.perf_counter(); cpu0 = PROC.cpu_times()
    res = s.checkSynth()
    dt = time.perf_counter() - t0; cpu1 = PROC.cpu_times()
    cpu_dt = (cpu1.user + cpu1.system) - (cpu0.user + cpu0.system)
    out = {"c": c, "solved": bool(res.hasSolution()), "seconds": round(dt, 4),
           "cpu_seconds": round(cpu_dt, 4), "timeout": (not res.hasSolution() and dt >= timeout_ms / 1000.0 * 0.9),
           "result": str(res)}
    if res.hasSolution():
        sol_str = str(s.getSynthSolution(f))
        param, body_ast = parse_cvc5_solution(sol_str)
        out["solution_str"] = sol_str
        out["param"] = param
        out["body_ast"] = body_ast
        out["solution_size"] = ast_size(body_ast)
        out["uses_library"] = ast_uses_library(body_ast, {l['name'] for l in library})
    return out

def ast_size(a):
    t = a[0]
    if t in ('num', 'var', 'ivar'):
        return 1
    if t in ('add', 'sub'):
        return 1 + ast_size(a[1]) + ast_size(a[2])
    if t in ('call', 'partial'):
        return 1 + sum(ast_size(x) for x in a[2])
    return 1

def ast_uses_library(a, libnames):
    t = a[0]
    if t == 'call' and a[1] in libnames:
        return True
    if t in ('add', 'sub'):
        return ast_uses_library(a[1], libnames) or ast_uses_library(a[2], libnames)
    if t in ('call', 'partial'):
        return any(ast_uses_library(x, libnames) for x in a[2])
    return False

# ------------------------------------------------------------------ verification
def verify_holdout(body_ast, param, library, c):
    functions = {l['name']: (l['params'], l['body_ast']) for l in library}
    res = []
    for x in HOLDOUT_X:
        try:
            v = eval_ast(body_ast, {param: x}, functions)
            res.append({"x": x, "got": v, "expected": c * x, "correct": v == c * x})
        except Exception as e:
            res.append({"x": x, "error": str(e), "correct": False})
    return res

# ------------------------------------------------------------------ Stitch discovery
def stitch_discover(corpus_sexprs, library, gen, stitch_opts=None):
    """Run Stitch on corpus; lambda-lift convertible abstractions; add NEW ones
    to library (dedup by normalized body). Returns (new_abstractions, log)."""
    stitch_opts = stitch_opts or {}
    log = {"generation": gen, "corpus_size": len(corpus_sexprs), "raw": [], "converted": [], "skipped": [],
           "stitch_opts": stitch_opts}
    if len(corpus_sexprs) < 2:
        return [], log
    try:
        res = sc.compress(corpus_sexprs, iterations=4, max_arity=3, threads=1, silent=True,
                          rewrite_check=True, **stitch_opts)
    except Exception as e:
        log["error"] = str(e)
        return [], log
    log["rewrite_check"] = True
    converted = {l['name']: (l['params'], l['body_ast']) for l in library}
    existing_bodies = {repr(l['body_ast']) for l in library}
    new_abs = []
    for a in list(res.abstractions):
        s = a if isinstance(a, str) else str(a)
        log["raw"].append(s)
        try:
            name, arity, body_node = parse_abstraction_string(s)
        except Exception as e:
            log["skipped"].append({"abs": s, "reason": "parse:%s" % e})
            continue
        spec = lift_abstraction(name, arity, body_node, converted)
        if spec is None:
            log["skipped"].append({"abs": s, "reason": "higher-order/non-FO"})
            continue
        params, body = spec
        if repr(body) in existing_bodies:
            log["skipped"].append({"abs": s, "reason": "duplicate-body"})
            continue
        # Step-8: verify lambda-lifting is behavior-preserving before admitting.
        ok, detail = check_conversion_fidelity(body_node, params, body, converted)
        if not ok:
            log["skipped"].append({"abs": s, "reason": "fidelity-fail: %s" % detail})
            continue
        newname = "lib_%d" % gen
        gen += 1
        entry = {"name": newname, "params": params, "body_ast": body,
                 "provenance": {"discovered_by": "stitch", "generation": gen,
                                "source_abstraction": s,
                                "conversion": "mechanical lambda-lifting (free vars -> trailing params)",
                                "fidelity_check": detail,
                                "rewrite_check": "stitch rewrite_check=True passed"}}
        new_abs.append(entry)
        converted[newname] = (params, body)
        existing_bodies.add(repr(body))
        log["converted"].append({"name": newname, "params": params, "from": s, "fidelity": detail})
    return new_abs, log

# ------------------------------------------------------------------ config runners
def run_config_A():
    lib = []
    return run_cvc5_config("A", lib, use_stitch=False, use_native=False)

def run_config_B():
    y = ('var', 'y')
    lib = [
        {"name": "double", "params": ["y"], "body_ast": ('add', y, y),
         "provenance": {"discovered_by": "manual", "note": "hand-supplied generic primitive"}},
        {"name": "inc", "params": ["y"], "body_ast": ('add', y, ('num', 1)),
         "provenance": {"discovered_by": "manual", "note": "hand-supplied generic primitive"}},
        {"name": "triple", "params": ["y"], "body_ast": ('add', y, ('add', y, y)),
         "provenance": {"discovered_by": "manual", "note": "hand-supplied generic primitive"}},
    ]
    return run_cvc5_config("B", lib, use_stitch=False, use_native=False)

def run_config_C(tag="C", stitch_opts=None):
    return run_cvc5_config(tag, [], use_stitch=True, use_native=False, stitch_opts=stitch_opts)

def run_config_D(journal_path, stitch_opts=None):
    return run_cvc5_config("D", [], use_stitch=True, use_native=True, journal_path=journal_path,
                           stitch_opts=stitch_opts)

def run_cvc5_config(tag, library, use_stitch, use_native, journal_path=None, stitch_opts=None):
    library = list(library)
    corpus = []           # Stitch program strings from solutions solved SO FAR
    tasks = []
    stitch_log = []
    journal = []
    gen = [0]
    for c in C_SEQ:
        rss0 = PROC.memory_info().rss / (1024 * 1024)
        r = synth_task(c, library)
        rss1 = PROC.memory_info().rss / (1024 * 1024)
        rec = {"config": tag, "c": c, "solved": r["solved"], "seconds": r["seconds"],
               "cpu_seconds": r["cpu_seconds"], "timeout": r["timeout"],
               "library_size_at_task": len(library),
               "rss_mb": round(rss1, 1), "rss_delta_mb": round(rss1 - rss0, 2)}
        if r["solved"]:
            rec["solution_str"] = r["solution_str"]
            rec["solution_size"] = r["solution_size"]
            rec["uses_library"] = r["uses_library"]
            hv = verify_holdout(r["body_ast"], r["param"], library, c)
            rec["holdout"] = hv
            rec["holdout_all_correct"] = all(h["correct"] for h in hv)
            # add to corpus for Stitch (solution solved SO FAR)
            corpus.append(ast_to_stitch(r["body_ast"], r["param"]))
            if use_native:
                nat = []
                for x in NATIVE_X:
                    try:
                        val, steps = native_exec_solution(r["body_ast"], r["param"], library, x)
                        nat.append({"x": x, "got": val, "expected": c * x,
                                    "correct": val == c * x, "vm_steps": steps})
                    except Exception as e:
                        nat.append({"x": x, "error": str(e), "correct": False})
                rec["native_exec"] = nat
                rec["native_all_correct"] = all(n.get("correct") for n in nat)
                # persist competency with provenance
                comp = {"task": "f(x)=%d*x" % c, "config": tag,
                        "solution_str": r["solution_str"],
                        "discovered_by": "cvc5", "verified_by": "independent-evaluator+nativeVM",
                        "executed_by": "native TRIL VM (nexus015g)",
                        "library_used": [l["name"] for l in library],
                        "holdout_all_correct": rec["holdout_all_correct"],
                        "native_all_correct": rec["native_all_correct"],
                        "solution_sha256": hashlib.sha256(r["solution_str"].encode()).hexdigest()}
                journal.append(comp)
        tasks.append(rec)
        # Stitch discovery after solving (corpus = solved so far)
        if use_stitch and r["solved"]:
            new_abs, slog = stitch_discover(corpus, library, gen[0], stitch_opts=stitch_opts)
            gen[0] += len(new_abs)
            library.extend(new_abs)
            slog["library_size_after"] = len(library)
            stitch_log.append(slog)
    if journal_path and journal:
        with open(journal_path, "w") as fh:
            json.dump(journal, fh, indent=2, default=str)
    return {"config": tag, "tasks": tasks, "stitch_log": stitch_log,
            "final_library_size": len(library),
            "library": [{"name": l["name"], "params": l["params"],
                         "provenance": l.get("provenance", {})} for l in library]}

def run_config_E():
    """Native TRIL only: attempt synthesis (expected fail) + execute supplied proc."""
    out = {"config": "E", "native_synthesis_attempt": None, "native_exec_supplied": []}
    has_induction = any(hasattr(G, a) for a in ("induce", "synthesize", "hypothesize", "learn_from_examples"))
    lib = G.Library(None, "(* empty *)")
    try:
        log = G.study(lib, {}, G.Selector(), [["0", "+", "0"]], 1000, 1)
        acquired = log[0].get("acquired", [])
    except Exception as e:
        acquired = "error:%s" % e
    out["native_synthesis_attempt"] = {"native_induction_present": has_induction,
                                       "study_empty_source_acquired": acquired,
                                       "synthesized": False,
                                       "status": "FAIL" if not has_induction else "PASS"}
    # native CAN execute a supplied procedure (double composition)
    mem = build_native_mem([{"name": "double", "params": ["a"],
                             "body_ast": ('add', ('var', 'a'), ('var', 'a'))}])
    for times, c in ((1, 2), (2, 4), (3, 8)):
        for x in (0, 1, 3):
            arg = ('num', x)
            for _ in range(times):
                arg = ('call', 'double', [arg])
            val, steps = G.VM(mem, G.Selector(), 400000, 10).run(arg)
            out["native_exec_supplied"].append({"double_depth": times, "c": c, "x": x,
                                                "expected": c * x, "got": val,
                                                "correct": val == c * x, "vm_steps": steps})
    out["native_exec_all_correct"] = all(r["correct"] for r in out["native_exec_supplied"])
    return out

# ------------------------------------------------------------------ main
def main():
    t_start = time.time()
    results = {"phase": 8, "domain": "f_c(x)=c*x over {x,0,1,+}",
               "c_seq": C_SEQ, "timeout_ms": TIMEOUT_MS,
               "holdout_x": HOLDOUT_X, "native_x": NATIVE_X,
               "configs": {}}

    def show(tag):
        for t in results["configs"][tag]["tasks"]:
            print("  c=%-3d solved=%-5s t=%7.3fs lib=%d uses_lib=%-5s ho=%-5s %s" % (
                t["c"], t["solved"], t["seconds"], t["library_size_at_task"],
                t.get("uses_library"), t.get("holdout_all_correct"),
                (t.get("solution_str") or "")[:38]))

    print("=== Config A: cvc5 only (base grammar) ===")
    results["configs"]["A"] = run_config_A(); show("A")
    print("=== Config B: cvc5 + manual generic primitives {double,inc,triple} ===")
    results["configs"]["B"] = run_config_B(); show("B")
    print("=== Config C_default: cvc5 + Stitch auto (default options) ===")
    results["configs"]["C_default"] = run_config_C("C_default", stitch_opts={}); show("C_default")
    print("=== Config C_nocurry: cvc5 + Stitch auto (no_curried_bodies=True) ===")
    NC = {"no_curried_bodies": True}
    results["configs"]["C_nocurry"] = run_config_C("C_nocurry", stitch_opts=NC); show("C_nocurry")
    for tag in ("C_default", "C_nocurry"):
        print("  %s stitch generations:" % tag)
        for sl in results["configs"][tag]["stitch_log"]:
            print("    corpus=%d raw=%d conv=%d skip=%d lib_after=%d" % (
                sl["corpus_size"], len(sl["raw"]), len(sl["converted"]),
                len(sl["skipped"]), sl.get("library_size_after", -1)))
        print("  %s final library: %s" % (tag, [l["name"] for l in results["configs"][tag]["library"]]))
    print("=== Config D: C_nocurry + native TRIL VM exec/verify/persist ===")
    jpath = os.path.join(HERE, "phase8_competency_journal_D.json")
    results["configs"]["D"] = run_config_D(jpath, stitch_opts=NC); show("D")
    print("=== Config E: native TRIL only ===")
    results["configs"]["E"] = run_config_E()
    print("  native synthesis:", results["configs"]["E"]["native_synthesis_attempt"])
    print("  native exec supplied all correct:", results["configs"]["E"]["native_exec_all_correct"])
    results["total_wall_seconds"] = round(time.time() - t_start, 2)
    outp = os.path.join(HERE, "phase8_integrated_results.json")
    with open(outp, "w") as fh:
        json.dump(results, fh, indent=2, default=str)
    print("WROTE", outp)

if __name__ == "__main__":
    main()
