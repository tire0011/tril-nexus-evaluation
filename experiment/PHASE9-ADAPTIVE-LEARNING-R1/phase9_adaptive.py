"""Phase 9 — Adaptive knowledge selection, continual learning & scalability (Sec 2/4/6).

Reuses phase8_lib.py converters + native TRIL VM (nexus015g). Two-phase design:

  Phase 1 (continual learning): solve a DIVERSE sequence of tasks (mixed families)
    with the complete auto-grown Stitch library, tracking per-abstraction UTILITY
    from past outcomes (uses + speedup vs base grammar). Grows the library.
  Phase 2 (adaptive selection eval): freeze library+utilities; on HELD-OUT probe
    tasks compare configs:
      A  base grammar (no library)
      B  hand-supplied generic primitives
      C  COMPLETE auto library (grows unbounded)
      D  ADAPTIVE top-k by learned utility   <- the mechanism under test
      Drnd  k RANDOM abstractions (control: bounded size w/o utility)
      Dtype type-compatibility filter only (control: type != utility)
      E  D + native TRIL VM exec/verify/persist
    plus scalability (probe time vs library size for C vs D), retention,
    recovery of a previously-failed task, cross-family transfer, and
    persistence across a real process restart (save/load library+utilities).

Utility signal is domain-independent and uses ONLY past outcomes (no expected
solution): utility(a) = mean over past successful solutions that referenced `a`
of (base_grammar_time / library_grammar_time), i.e. observed speedup when used.
Inspired by DreamCoder's learned PCFG prior over library elements and Stitch's
compression-utility pruning (Sec 1 research).
"""
import sys, os, json, time, hashlib, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
P8 = os.path.abspath(os.path.join(HERE, '..', 'PHASE8-INTEGRATED-R1'))
sys.path.insert(0, P8)
from phase8_lib import *
import stitch_core as sc
import psutil

REPO = os.path.abspath(os.path.join(HERE, '..', '..', 'repo', 'tril-nexus-phase6'))
sys.path.insert(0, REPO)
import nexus015g as G

PROC = psutil.Process()
TIMEOUT_MS = 15000
HOLDOUT_X = [5, 7, 11, 13]
NATIVE_X = [0, 1, 2, 3]
NC = {"no_curried_bodies": True}
SEED = 12345

# ------------------------------------------------------------------ native mem
ADD_AST = ('match', [('var', 'n')],
           [([('num', 0)], ('var', 'm')),
            ([('succ', ('bind', 'k'))], ('call', 'S', [('call', 'add', [('var', 'k'), ('var', 'm')])]))])

def nat_definition(params, ast, deps=()):
    return dict(params=list(params), ast=ast, dependencies=list(deps),
                source_sha256='phase9',
                definition_sha256=hashlib.sha256(repr(ast).encode()).hexdigest())

def build_native_mem(library):
    mem = {'add': nat_definition(['n', 'm'], ADD_AST, [])}
    for lf in library:
        mem[lf['name']] = nat_definition(lf['params'], ast_to_native(lf['body_ast']),
                                         list(lf.get('deps', [])))
    return mem

def native_exec_solution(body_ast, param, library, x):
    mem = build_native_mem(library)
    nat = native_substitute(ast_to_native(body_ast), param, x)
    val, steps = G.VM(mem, G.Selector(), 4000000, 20).run(nat)
    return val, steps

# ------------------------------------------------------------------ task specs
def spec_term(tm, f_app, u, kind, param):
    """Build the SyGuS constraint RHS term for task (kind,param). f_app = f(u)."""
    K_ = K
    if kind == 'mul':   # f(u) = param * u  (param>=0), as repeated addition
        if param == 0:
            return tm.mkInteger(0)
        t = u
        for _ in range(param - 1):
            t = tm.mkTerm(K_.ADD, t, u)
        return t
    if kind == 'add':   # f(u) = u + param
        t = u
        for _ in range(param):
            t = tm.mkTerm(K_.ADD, t, tm.mkInteger(1))
        return t
    raise ValueError(kind)

def expected(kind, param, x):
    return param * x if kind == 'mul' else x + param

# ------------------------------------------------------------------ synthesis
def synth_general(kind, param, library, timeout_ms=TIMEOUT_MS, use_sub=False):
    tm = cvc5.TermManager(); s = cvc5.Solver(tm)
    s.setLogic("LIA"); s.setOption("sygus", "true"); s.setOption("tlimit", str(timeout_ms))
    intSort = tm.getIntegerSort()
    x = tm.mkVar(intSort, "x"); start = tm.mkVar(intSort, "Start")
    g = tm.mkGrammar([x], [start])
    rules = [x, tm.mkInteger(0), tm.mkInteger(1), tm.mkTerm(K.ADD, start, start)]
    if use_sub:
        rules.append(tm.mkTerm(K.SUB, start, start))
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
    f_app = tm.mkTerm(K.APPLY_UF, f, u)
    s.addSygusConstraint(tm.mkTerm(K.EQUAL, f_app, spec_term(tm, f_app, u, kind, param)))
    t0 = time.perf_counter(); cpu0 = PROC.cpu_times()
    res = s.checkSynth()
    dt = time.perf_counter() - t0; cpu1 = PROC.cpu_times()
    out = {"kind": kind, "param": param, "solved": bool(res.hasSolution()),
           "seconds": round(dt, 4),
           "cpu_seconds": round((cpu1.user + cpu1.system) - (cpu0.user + cpu0.system), 4),
           "grammar_productions": len(rules),
           "timeout": (not res.hasSolution() and dt >= timeout_ms / 1000.0 * 0.9)}
    if res.hasSolution():
        sol_str = str(s.getSynthSolution(f))
        p, body_ast = parse_cvc5_solution(sol_str)
        out["solution_str"] = sol_str; out["param_name"] = p; out["body_ast"] = body_ast
        out["solution_size"] = ast_size(body_ast)
        out["lib_used"] = sorted(ast_lib_used(body_ast, {l['name'] for l in library}))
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

def ast_lib_used(a, libnames):
    t = a[0]; used = set()
    if t == 'call':
        if a[1] in libnames:
            used.add(a[1])
        for x in a[2]:
            used |= ast_lib_used(x, libnames)
    elif t in ('add', 'sub'):
        used |= ast_lib_used(a[1], libnames); used |= ast_lib_used(a[2], libnames)
    return used

def verify_holdout(body_ast, param_name, library, kind, param):
    functions = {l['name']: (l['params'], l['body_ast']) for l in library}
    res = []
    for x in HOLDOUT_X:
        try:
            v = eval_ast(body_ast, {param_name: x}, functions)
            res.append({"x": x, "got": v, "expected": expected(kind, param, x),
                        "correct": v == expected(kind, param, x)})
        except Exception as e:
            res.append({"x": x, "error": str(e), "correct": False})
    return res

# ------------------------------------------------------------------ Stitch discovery (reuse phase8 pattern)
def stitch_discover(corpus_sexprs, library, gen, stitch_opts=None):
    stitch_opts = stitch_opts or {}
    log = {"generation": gen, "corpus_size": len(corpus_sexprs), "raw": [], "converted": [], "skipped": []}
    if len(corpus_sexprs) < 2:
        return [], log
    try:
        res = sc.compress(corpus_sexprs, iterations=4, max_arity=3, threads=1, silent=True,
                          rewrite_check=True, **stitch_opts)
    except Exception as e:
        log["error"] = str(e); return [], log
    converted = {l['name']: (l['params'], l['body_ast']) for l in library}
    existing = {repr(l['body_ast']) for l in library}
    new_abs = []
    for a in list(res.abstractions):
        s = a if isinstance(a, str) else str(a)
        log["raw"].append(s)
        try:
            name, arity, body_node = parse_abstraction_string(s)
        except Exception as e:
            log["skipped"].append({"abs": s, "reason": "parse"}); continue
        spec = lift_abstraction(name, arity, body_node, converted)
        if spec is None:
            log["skipped"].append({"abs": s, "reason": "higher-order/non-FO"}); continue
        params, body = spec
        if len(params) == 0:
            # Nullary abstraction = a constant, not a parameterized procedure.
            # The competency library stores functions (>=1 param); constants are
            # already representable in the base grammar. Domain-independent rule.
            log["skipped"].append({"abs": s, "reason": "nullary-constant"}); continue
        if repr(body) in existing:
            log["skipped"].append({"abs": s, "reason": "dup"}); continue
        ok, detail = check_conversion_fidelity(body_node, params, body, converted)
        if not ok:
            log["skipped"].append({"abs": s, "reason": "fidelity"}); continue
        newname = "lib_%d" % gen; gen += 1
        deps = sorted(ast_lib_used(body, set(converted.keys())))
        entry = {"name": newname, "params": params, "body_ast": body, "deps": deps,
                 "provenance": {"discovered_by": "stitch", "generation": gen,
                                "source_abstraction": s, "fidelity_check": detail}}
        new_abs.append(entry); converted[newname] = (params, body); existing.add(repr(body))
        log["converted"].append({"name": newname, "params": params, "from": s, "deps": deps})
    return new_abs, log

# ------------------------------------------------------------------ utility tracker
class UtilityTracker:
    """Domain-independent per-abstraction utility from PAST outcomes only."""
    def __init__(self):
        self.stats = {}   # name -> {uses, speedup_sum, speedup_n}
    def record(self, used_names, speedup):
        for n in used_names:
            st = self.stats.setdefault(n, {"uses": 0, "speedup_sum": 0.0, "speedup_n": 0})
            st["uses"] += 1
            if speedup and speedup > 0:
                st["speedup_sum"] += speedup; st["speedup_n"] += 1
    def utility(self, name):
        st = self.stats.get(name)
        if not st or st["uses"] == 0:
            return 0.0
        mean_speedup = (st["speedup_sum"] / st["speedup_n"]) if st["speedup_n"] else 1.0
        return st["uses"] * mean_speedup
    def topk_names(self, library, k):
        scored = sorted(library, key=lambda lf: -self.utility(lf['name']))
        return {lf['name'] for lf in scored[:k]}
    def to_json(self):
        return {n: dict(st, utility=round(self.utility(n), 3)) for n, st in self.stats.items()}
    @classmethod
    def from_json(cls, d):
        t = cls()
        for n, st in d.items():
            t.stats[n] = {"uses": st["uses"], "speedup_sum": st["speedup_sum"], "speedup_n": st["speedup_n"]}
        return t

# ------------------------------------------------------------------ selection controls
def dependency_closure(names, lib_by_name):
    """Expand a set of abstraction names to include all transitive prerequisites.
    Required because an abstraction's body may call earlier library functions."""
    result, stack = set(), list(names)
    while stack:
        n = stack.pop()
        if n in result:
            continue
        result.add(n)
        lf = lib_by_name.get(n)
        if lf:
            stack.extend(lf.get("deps", []))
    return result

def resolve_selection(names, library):
    """Dependency-closed, library-ordered subset (library order is a valid
    topological order: deps always point to earlier-discovered abstractions)."""
    lib_by_name = {lf['name']: lf for lf in library}
    closed = dependency_closure(names, lib_by_name)
    return [lf for lf in library if lf['name'] in closed]

def select_random_names(library, k, rng):
    return {lf['name'] for lf in rng.sample(library, min(k, len(library)))}

def select_type_names(library, task_in_sort="Int", task_out_sort="Int"):
    """Type-compatibility filter: keep abstractions whose params/return are Int.
    Within a single-sort (all-Int) domain this is NON-discriminating (= complete);
    it only discriminates across sorts (e.g. Int vs Bool) in cross-domain tests."""
    return {lf['name'] for lf in library}  # all first-order Int abstractions qualify here

# ------------------------------------------------------------------ synthetic distractors
def make_distractors(n):
    """Generic synthetic first-order Int abstractions (CLEARLY LABELED), representing
    realistic library bloat: valid, natively-representable (+,vars,consts) functions
    that are NOT useful for the probe tasks and have NO learned utility (never used in
    any past successful solution). This is an irrelevant-information control (like the
    irrelevant-node controls in Phase 7A), NOT task-specific intelligence: the selector
    is not told which entries are distractors -- it only sees utility scores."""
    y = ('var', 'y'); a = ('var', 'a'); b = ('var', 'b'); c = ('var', 'c')
    one = ('num', 1); two = ('num', 2); three = ('num', 3)
    pool = [
        ("u_triple", ["y"], ('add', y, ('add', y, y))),
        ("u_quad", ["y"], ('add', ('add', y, y), ('add', y, y))),
        ("u_inc2", ["y"], ('add', ('add', y, one), one)),
        ("u_double_inc", ["y"], ('add', ('add', y, y), one)),
        ("u_add3c", ["y"], ('add', y, three)),
        ("u_add2c", ["y"], ('add', y, two)),
        ("u_3y_plus1", ["y"], ('add', ('add', y, ('add', y, y)), one)),
        ("u_2y_plus2", ["y"], ('add', ('add', y, y), two)),
        ("u_y_plus_y1", ["y"], ('add', y, ('add', y, one))),
        ("b_add3", ["a", "b"], ('add', ('add', a, b), a)),
        ("b_add_ab2", ["a", "b"], ('add', a, ('add', b, b))),
        ("b_mix", ["a", "b"], ('add', ('add', a, a), ('add', b, b))),
        ("b_add_const", ["a", "b"], ('add', ('add', a, b), two)),
        ("b_2a_plus_b", ["a", "b"], ('add', ('add', a, a), b)),
        ("b_a_plus_2b", ["a", "b"], ('add', a, ('add', b, b))),
        ("t_add3", ["a", "b", "c"], ('add', ('add', a, b), c)),
        ("t_mix", ["a", "b", "c"], ('add', ('add', a, a), ('add', b, c))),
        ("u_y2_plus_3", ["y"], ('add', ('add', y, y), three)),
        ("b_a2_b2_plus1", ["a", "b"], ('add', ('add', ('add', a, a), ('add', b, b)), one)),
        ("u_4y", ["y"], ('add', ('add', ('add', y, y), ('add', y, y)), ('num', 0))),
    ]
    out = []
    for i in range(min(n, len(pool))):
        nm, params, body = pool[i]
        out.append({"name": "distractor_%d" % i, "params": params, "body_ast": body, "deps": [],
                    "provenance": {"discovered_by": "synthetic_distractor",
                                   "note": "generic irrelevant abstraction added as a library-bloat control"}})
    return out

# ------------------------------------------------------------------ Phase 1: continual learning
def phase1_learn(task_seq, stitch_opts=NC, log_every=True):
    library, corpus, tracker = [], [], UtilityTracker()
    gen = [0]; learn_log = []; t_start = time.time()
    rss_start = PROC.memory_info().rss / (1024 * 1024)
    for (kind, param) in task_seq:
        base = synth_general(kind, param, [], timeout_ms=TIMEOUT_MS)          # base grammar
        r = synth_general(kind, param, library, timeout_ms=TIMEOUT_MS)        # current library
        rec = {"kind": kind, "param": param, "lib_size": len(library),
               "base_s": base["seconds"], "base_solved": base["solved"],
               "lib_s": r["seconds"], "lib_solved": r["solved"]}
        if r["solved"]:
            speedup = (base["seconds"] / r["seconds"]) if r["seconds"] > 0 else None
            rec["speedup"] = round(speedup, 2) if speedup else None
            rec["lib_used"] = r.get("lib_used", [])
            tracker.record(r.get("lib_used", []), speedup)
            corpus.append(ast_to_stitch(r["body_ast"], r["param_name"]))
            new_abs, slog = stitch_discover(corpus, library, gen[0], stitch_opts=stitch_opts)
            gen[0] += len(new_abs); library.extend(new_abs)
            rec["new_abstractions"] = [a["name"] for a in new_abs]
            rec["lib_size_after"] = len(library)
        learn_log.append(rec)
        if log_every:
            print("  learn %-3s %-3s base=%.3fs lib=%.3fs libsize=%d->%d used=%s" % (
                kind, param, base["seconds"], r["seconds"], rec["lib_size"],
                rec.get("lib_size_after", rec["lib_size"]), rec.get("lib_used")))
    rss_end = PROC.memory_info().rss / (1024 * 1024)
    return {"library": library, "tracker": tracker, "corpus": corpus, "log": learn_log,
            "learn_wall_s": round(time.time() - t_start, 2),
            "rss_start_mb": round(rss_start, 1), "rss_end_mb": round(rss_end, 1),
            "final_lib_size": len(library)}

# ------------------------------------------------------------------ Phase 2: evaluation
def run_probe(kind, param, sel, use_native=False, tag=""):
    """sel: already-resolved (dependency-closed) list of library entries."""
    r = synth_general(kind, param, sel, timeout_ms=TIMEOUT_MS)
    rec = {"tag": tag, "kind": kind, "param": param, "sel_size": len(sel),
           "solved": r["solved"], "seconds": r["seconds"],
           "grammar_productions": r["grammar_productions"]}
    if r["solved"]:
        rec["solution_str"] = r["solution_str"]
        rec["lib_used"] = r.get("lib_used", [])
        hv = verify_holdout(r["body_ast"], r["param_name"], sel, kind, param)
        rec["holdout_all_correct"] = all(h["correct"] for h in hv)
        if use_native:
            nat = []
            for x in NATIVE_X:
                try:
                    val, steps = native_exec_solution(r["body_ast"], r["param_name"], sel, x)
                    nat.append({"x": x, "got": val, "expected": expected(kind, param, x),
                                "correct": val == expected(kind, param, x), "vm_steps": steps})
                except Exception as e:
                    nat.append({"x": x, "error": str(e), "correct": False})
            rec["native_all_correct"] = all(n.get("correct") for n in nat)
    return rec

def phase2_eval(library, tracker, probes, k=3, seed=SEED, use_native_E=True):
    rng = random.Random(seed)
    B_LIB = [{"name": "double", "params": ["y"], "body_ast": ('add', ('var', 'y'), ('var', 'y')), "deps": []},
             {"name": "inc", "params": ["y"], "body_ast": ('add', ('var', 'y'), ('num', 1)), "deps": []}]
    results = {}
    for (kind, param) in probes:
        key = "%s_%s" % (kind, param)
        selD = resolve_selection(tracker.topk_names(library, k), library)
        results[key] = {
            "A_base": run_probe(kind, param, [], tag="A"),
            "B_hand": run_probe(kind, param, B_LIB, tag="B"),
            "C_complete": run_probe(kind, param, list(library), tag="C"),
            "D_adaptive": run_probe(kind, param, selD, tag="D"),
            "Drnd_random": run_probe(kind, param, resolve_selection(select_random_names(library, k, rng), library), tag="Drnd"),
            "Dtype_typeonly": run_probe(kind, param, resolve_selection(select_type_names(library), library), tag="Dtype"),
        }
        if use_native_E:
            results[key]["E_adaptive_native"] = run_probe(kind, param, selD, use_native=True, tag="E")
    return results

# ------------------------------------------------------------------ scalability
def scalability_probe(library, tracker, probe, sizes, k=3, seed=SEED):
    """Measure probe synthesis time vs library size for C (complete) vs D (adaptive top-k)."""
    kind, param = probe
    out = []
    for n in sizes:
        if n > len(library):
            continue
        sub = library[:n]  # first n (discovery order)
        rC = synth_general(kind, param, sub, timeout_ms=TIMEOUT_MS)
        selD = resolve_selection(tracker.topk_names(sub, k), sub)
        rD = synth_general(kind, param, selD, timeout_ms=TIMEOUT_MS)
        out.append({"lib_size": n,
                    "C_complete_s": rC["seconds"], "C_solved": rC["solved"],
                    "C_grammar_prods": rC["grammar_productions"],
                    "D_adaptive_s": rD["seconds"], "D_solved": rD["solved"],
                    "D_grammar_prods": rD["grammar_productions"],
                    "D_sel_size": len(selD)})
    return out

# ------------------------------------------------------------------ persistence (fresh process)
def subprocess_reload_probe(ppath, probe, k):
    """Reload the persisted library+utilities in a FRESH subprocess and re-probe,
    testing persistence across a real process restart."""
    kind, param = probe
    script = os.path.join(HERE, "phase9_reload_probe.py")
    try:
        r = subprocess.run([sys.executable, script, ppath, kind, str(param), str(k)],
                           capture_output=True, text=True, timeout=180)
    except Exception as e:
        return {"error": str(e)}
    for line in r.stdout.splitlines():
        if line.startswith("JSON_RESULT:"):
            return json.loads(line[len("JSON_RESULT:"):])
    return {"error": (r.stderr or r.stdout)[-600:]}

# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    random.seed(SEED)
    learn_seq = ([("mul", c) for c in (2, 3, 4, 6, 8)] +
                 [("add", c) for c in (1, 2, 3, 4, 5)] +
                 [("mul", c) for c in (5, 7, 10, 12)] +
                 [("add", c) for c in (6, 7, 8)])
    probes = [("mul", 16), ("mul", 20), ("add", 9)]
    K = 3
    N_DISTRACT = 9   # unary-only distractors (pool indices 0-8): linear grammar growth, no combinatorial hang
    print("=== Phase 9 Sec2/4/6: adaptive selection + continual learning ===")
    print("--- Phase 1: continual learning over %d tasks ---" % len(learn_seq))
    p1 = phase1_learn(learn_seq)
    natural_lib, tracker = p1["library"], p1["tracker"]
    print("Phase 1 done: natural_lib=%d wall=%.1fs rss=%.1f->%.1f MB" % (
        p1["final_lib_size"], p1["learn_wall_s"], p1["rss_start_mb"], p1["rss_end_mb"]))
    print("Natural library:", [l["name"] for l in natural_lib])
    print("Utilities:", json.dumps(tracker.to_json()))

    # Augment with clearly-labeled generic synthetic distractors (library bloat control).
    distractors = make_distractors(N_DISTRACT)
    aug_lib = list(natural_lib) + distractors
    print("Augmented library size: %d (natural=%d + distractors=%d)" % (
        len(aug_lib), len(natural_lib), len(distractors)))

    print("--- Phase 2a: eval on NATURAL library only (small, no bloat) ---")
    p2_natural = phase2_eval(natural_lib, tracker, probes, k=K)
    for key, cfgs in p2_natural.items():
        line = " ".join("%s=%.3fs%s" % (tag, r["seconds"], "" if r["solved"] else "(FAIL)")
                        for tag, r in cfgs.items())
        print("  %-8s %s" % (key, line))

    print("--- Phase 2b: eval on AUGMENTED library (with bloat) ---")
    p2_aug = phase2_eval(aug_lib, tracker, probes, k=K)
    for key, cfgs in p2_aug.items():
        print(" probe %s:" % key)
        for tag, r in cfgs.items():
            print("   %-16s solved=%-5s t=%7.3fs sel=%-2d prods=%-2d used=%s ho=%s nat=%s" % (
                tag, r["solved"], r["seconds"], r.get("sel_size", -1),
                r.get("grammar_productions", -1), r.get("lib_used"),
                r.get("holdout_all_correct"), r.get("native_all_correct")))

    print("--- Scalability: probe(mul,16) time vs library size (C vs D) on augmented lib ---")
    sizes = sorted(set([0, len(natural_lib), 6, len(aug_lib)]))
    sizes = [s for s in sizes if s <= len(aug_lib)]
    scal = scalability_probe(aug_lib, tracker, ("mul", 16), sizes, k=K)
    for row in scal:
        print("   lib=%-2d C=%.3fs(prod=%-2d,solved=%s) D=%.3fs(prod=%-2d,sel=%-2d,solved=%s)" % (
            row["lib_size"], row["C_complete_s"], row["C_grammar_prods"], row["C_solved"],
            row["D_adaptive_s"], row["D_grammar_prods"], row["D_sel_size"], row["D_solved"]))

    # Persistence: save library+utilities, reload in a FRESH subprocess, re-probe.
    print("--- Persistence across process restart (fresh subprocess reload) ---")
    persist = {"library": [{"name": l["name"], "params": l["params"],
                            "body_ast": l["body_ast"], "deps": l.get("deps", []),
                            "provenance": l.get("provenance", {})} for l in aug_lib],
               "utilities": tracker.to_json()}
    ppath = os.path.join(HERE, "phase9_library_persist.json")
    with open(ppath, "w") as fh:
        json.dump(persist, fh, default=str)
    persist_check = subprocess_reload_probe(ppath, ("mul", 16), K)

    out = {"phase": 9, "section": "2/4/6", "seed": SEED, "timeout_ms": TIMEOUT_MS,
           "learn_seq": learn_seq, "probes": probes, "k": K, "n_distractors": N_DISTRACT,
           "phase1": {"log": p1["log"], "learn_wall_s": p1["learn_wall_s"],
                      "rss_start_mb": p1["rss_start_mb"], "rss_end_mb": p1["rss_end_mb"],
                      "final_natural_lib_size": p1["final_lib_size"],
                      "natural_library": [l["name"] for l in natural_lib],
                      "utilities": tracker.to_json()},
           "augmented_lib_size": len(aug_lib),
           "phase2_natural": p2_natural, "phase2_augmented": p2_aug,
           "scalability": scal, "persistence": persist_check,
           "persist_path": ppath,
           "total_wall_s": round(time.time() - t0, 2)}
    outp = os.path.join(HERE, "phase9_adaptive_results.json")
    with open(outp, "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print("WROTE", outp)

if __name__ == "__main__":
    main()
