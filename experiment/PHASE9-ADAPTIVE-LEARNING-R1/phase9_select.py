"""Phase 9 Sec2/4 — clean adaptive-selection comparison with HARD subprocess timeouts.

Library = accumulated competencies with a known mix:
  - mul-helpful (log-depth): double, quad        -> build c*x in O(log c) depth
  - add-helpful (linear)   : inc, add2           -> build x+c
  - mul-distractors        : inc, add2, add3...  -> linear, CANNOT build c*x (true bloat for mul)
Utility is established from REAL past outcomes (a short learning phase solving mul &
add tasks, tracking uses + speedup vs base). Selection strategies compared on large
held-out probes with hard per-synth wall-clock timeouts (subprocess-isolated):
  A base | B hand | C complete | D adaptive top-k (utility) | Drnd random-k | Dtype type-only
Plus scalability (probe time vs library size for C vs D) and cross-family transfer.
"""
import sys, os, json, time, random, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', 'PHASE8-INTEGRATED-R1')))
import phase9_adaptive as P9
from phase9_adaptive import UtilityTracker, resolve_selection, select_random_names, select_type_names, expected

WORKER = os.path.join(HERE, "phase9_synth_worker.py")
HARD_TIMEOUT_S = 25          # hard wall-clock per synthesis (subprocess kill)
SEED = 999

def synth_ht(kind, param, library, use_sub=False, hard_s=HARD_TIMEOUT_S):
    """Synthesis with a HARD external timeout (subprocess kill). Returns (result, timed_out)."""
    spec = {"kind": kind, "param": param, "library": library,
            "timeout_ms": int(hard_s * 1000), "use_sub": use_sub}
    tf = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
    json.dump(spec, tf, default=str); tf.close()
    try:
        r = subprocess.run([sys.executable, WORKER, tf.name],
                           capture_output=True, text=True, timeout=hard_s + 8)
        for line in r.stdout.splitlines():
            if line.startswith("JSON_RESULT:"):
                return json.loads(line[len("JSON_RESULT:"):]), False
        return {"solved": False, "seconds": hard_s, "error": (r.stderr or "")[-300:]}, False
    except subprocess.TimeoutExpired:
        return {"solved": False, "seconds": hard_s, "timeout": True}, True
    finally:
        try:
            os.unlink(tf.name)
        except Exception:
            pass

# ---- library: accumulated competencies (generic functions; utility learned below) ----
def build_library():
    y = ('var', 'y')
    def L(name, body, deps=()):
        return {"name": name, "params": ["y"], "body_ast": body, "deps": list(deps),
                "provenance": {"discovered_by": "accumulated"}}
    lib = [
        L("double", ('add', y, y)),                         # mul-helpful (log-depth)
        L("quad", ('add', ('add', y, y), ('add', y, y))),   # mul-helpful (log-depth)
        L("inc", ('add', y, ('num', 1))),                   # add-helpful, mul-distractor
        L("add2", ('add', y, ('num', 2))),                  # add-helpful, mul-distractor
        L("add3", ('add', y, ('num', 3))),                  # add-helpful, mul-distractor
        L("inc2", ('add', ('add', y, ('num', 1)), ('num', 1))),  # add-helpful, mul-distractor
        L("add5", ('add', y, ('num', 5))),                  # add-helpful, mul-distractor
        L("add7", ('add', y, ('num', 7))),                  # add-helpful, mul-distractor
    ]
    return lib

def learn_utility(library, learn_seq):
    """Establish REAL utility from past outcomes: solve tasks with the complete library,
    track per-abstraction uses + speedup vs base grammar."""
    tracker = UtilityTracker()
    log = []
    for (kind, param) in learn_seq:
        base, _ = synth_ht(kind, param, [], hard_s=20)
        r, _ = synth_ht(kind, param, library, hard_s=20)
        rec = {"kind": kind, "param": param, "base_s": base.get("seconds"),
               "lib_s": r.get("seconds"), "lib_solved": r.get("solved")}
        if r.get("solved"):
            sp = (base.get("seconds", 0) / r["seconds"]) if r.get("seconds") else None
            rec["speedup"] = round(sp, 2) if sp else None
            rec["used"] = r.get("lib_used", [])
            tracker.record(r.get("lib_used", []), sp)
        log.append(rec)
    return tracker, log

def probe_compare(library, tracker, probes, k=2, seed=SEED):
    rng = random.Random(seed)
    B = [{"name": "double", "params": ["y"], "body_ast": ('add', ('var', 'y'), ('var', 'y')), "deps": []}]
    out = {}
    for (kind, param) in probes:
        key = "%s_%s" % (kind, param)
        selD = resolve_selection(tracker.topk_names(library, k), library)
        cfgs = {}
        for tag, sel in [("A_base", []), ("B_hand", B), ("C_complete", list(library)),
                         ("D_adaptive", selD),
                         ("Drnd_random", resolve_selection(select_random_names(library, k, rng), library)),
                         ("Dtype_typeonly", resolve_selection(select_type_names(library), library))]:
            r, to = synth_ht(kind, param, sel)
            cfgs[tag] = {"solved": r.get("solved"), "seconds": r.get("seconds"),
                         "timeout": to or r.get("timeout", False),
                         "sel_size": len(sel), "used": r.get("lib_used", []),
                         "prods": r.get("grammar_productions")}
        out[key] = cfgs
        print(" probe %-8s " % key + " ".join(
            "%s=%s%.3fs" % (tag, "" if c["solved"] else ("TO" if c["timeout"] else "X"), c["seconds"])
            for tag, c in cfgs.items()))
    return out

def scalability(library, tracker, probe, sizes, k=2):
    kind, param = probe
    out = []
    for n in sizes:
        if n > len(library):
            continue
        sub = library[:n]
        rC, toC = synth_ht(kind, param, sub)
        selD = resolve_selection(tracker.topk_names(sub, k), sub)
        rD, toD = synth_ht(kind, param, selD)
        row = {"lib_size": n,
               "C_s": rC.get("seconds"), "C_solved": rC.get("solved"), "C_to": toC,
               "C_prods": rC.get("grammar_productions"),
               "D_s": rD.get("seconds"), "D_solved": rD.get("solved"), "D_to": toD,
               "D_prods": rD.get("grammar_productions"), "D_sel": len(selD)}
        out.append(row)
        print("   lib=%-2d C=%s%.3fs(prod=%s) D=%s%.3fs(prod=%s,sel=%d)" % (
            n, "TO" if toC else ("" if rC.get("solved") else "X"), rC.get("seconds", -1), rC.get("grammar_productions"),
            "TO" if toD else ("" if rD.get("solved") else "X"), rD.get("seconds", -1), rD.get("grammar_productions"), len(selD)))
    return out

def main():
    t0 = time.time()
    random.seed(SEED)
    library = build_library()
    # Learning phase: establish real utility on BOTH families (small tasks, fast).
    learn_seq = [("mul", 4), ("mul", 6), ("mul", 8), ("add", 3), ("add", 4), ("add", 5),
                 ("mul", 10), ("add", 6)]
    print("--- learning phase (establish real utility) ---")
    tracker, learn_log = learn_utility(library, learn_seq)
    print("utilities:", json.dumps(tracker.to_json()))
    # Large held-out probes (base grammar is slow here -> library effect measurable).
    probes = [("mul", 48), ("mul", 64), ("add", 40)]
    print("--- probe comparison (large held-out tasks, hard timeout=%ds) ---" % HARD_TIMEOUT_S)
    cmp = probe_compare(library, tracker, probes, k=2)
    print("--- scalability: mul_48 time vs library size (C vs D) ---")
    # grow library by appending more linear distractors
    y = ('var', 'y')
    extra = [{"name": "addx%d" % i, "params": ["y"], "body_ast": ('add', y, ('num', i)), "deps": [],
              "provenance": {"discovered_by": "accumulated"}} for i in range(9, 9 + 12)]
    big_lib = library + extra
    scal = scalability(big_lib, tracker, ("mul", 48), [2, 4, 8, len(big_lib)], k=2)
    out = {"phase": 9, "section": "2/4-select", "seed": SEED, "hard_timeout_s": HARD_TIMEOUT_S,
           "library": [l["name"] for l in library], "k": 2,
           "learn_log": learn_log, "utilities": tracker.to_json(),
           "probes": probes, "comparison": cmp, "scalability": scal,
           "total_wall_s": round(time.time() - t0, 2)}
    outp = os.path.join(HERE, "phase9_select_results.json")
    with open(outp, "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print("WROTE", outp, "wall=%.1fs" % (time.time() - t0))

if __name__ == "__main__":
    main()
