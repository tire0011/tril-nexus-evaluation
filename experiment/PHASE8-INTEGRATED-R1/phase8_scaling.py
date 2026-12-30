"""Phase 8 supplementary scaling arm — reproduce the Phase-7B blowup magnitude
on the {x,0,1,+,-} fragment and run the B-vs-C control with repeated trials.

A2: base grammar {x,0,1,+,-}, no library.
B2: + hand-supplied generic primitive double(y)=y+y.
C2: + Stitch AUTO-discovered library (no_curried_bodies), built ONLY from
    warmup tasks solved so far (c in WARMUP), then frozen for the hard tests.

Hard test tasks c in C_TEST, R repeated trials each; report mean/sd/min/max.
"""
import sys, os, json, time, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phase8_lib import *
import phase8_integrated as P

HERE = os.path.dirname(os.path.abspath(__file__))
WARMUP = [2, 3, 4, 6, 8]
C_TEST = [16, 32]
REPS = 3
TIMEOUT_MS = 45000
NC = {"no_curried_bodies": True}

def build_auto_library():
    """Solve warmup tasks with base grammar, run Stitch (nocurry), return library."""
    corpus = []
    lib = []
    gen = [0]
    for c in WARMUP:
        r = P.synth_task(c, [], timeout_ms=20000, use_sub=True)
        assert r["solved"], "warmup c=%d failed" % c
        corpus.append(ast_to_stitch(r["body_ast"], r["param"]))
        new_abs, _ = P.stitch_discover(corpus, lib, gen[0], stitch_opts=NC)
        gen[0] += len(new_abs)
        lib.extend(new_abs)
    return lib, corpus

def hand_library():
    y = ('var', 'y')
    return [{"name": "double", "params": ["y"], "body_ast": ('add', y, y),
             "provenance": {"discovered_by": "manual"}}]

def time_it(c, lib, reps):
    ts = []
    solved = 0
    sol = None
    for _ in range(reps):
        r = P.synth_task(c, lib, timeout_ms=TIMEOUT_MS, use_sub=True)
        ts.append(r["seconds"])
        if r["solved"]:
            solved += 1
            sol = r["solution_str"]
    return {"c": c, "reps": reps, "solved": solved,
            "mean_s": round(statistics.mean(ts), 4),
            "sd_s": round(statistics.stdev(ts), 4) if len(ts) > 1 else 0.0,
            "min_s": round(min(ts), 4), "max_s": round(max(ts), 4),
            "all_times": [round(t, 4) for t in ts],
            "sample_solution": (sol[:70] if sol else None)}

def main():
    print("Building auto library from warmup c=%s ..." % WARMUP)
    auto_lib, corpus = build_auto_library()
    print("  auto library:")
    for l in auto_lib:
        print("    %s params=%s from %s" % (l["name"], l["params"],
              l["provenance"].get("source_abstraction", "")[:60]))
    hand_lib = hand_library()
    out = {"warmup": WARMUP, "c_test": C_TEST, "reps": REPS, "timeout_ms": TIMEOUT_MS,
           "auto_library": [{"name": l["name"], "params": l["params"],
                             "from": l["provenance"].get("source_abstraction", "")} for l in auto_lib],
           "arms": {}}
    for arm, lib in (("A2_base", []), ("B2_hand_double", hand_lib), ("C2_auto_stitch", auto_lib)):
        print("=== %s (lib size %d) ===" % (arm, len(lib)))
        out["arms"][arm] = []
        for c in C_TEST:
            r = time_it(c, lib, REPS)
            out["arms"][arm].append(r)
            print("  c=%-3d solved=%d/%d mean=%.4fs sd=%.4f min=%.4f max=%.4f  %s" % (
                c, r["solved"], REPS, r["mean_s"], r["sd_s"], r["min_s"], r["max_s"],
                (r["sample_solution"] or "")[:50]))
    # speedup ratios on c=32
    def mean_of(arm, c):
        for r in out["arms"][arm]:
            if r["c"] == c:
                return r["mean_s"]
    for c in C_TEST:
        a = mean_of("A2_base", c); b = mean_of("B2_hand_double", c); cc = mean_of("C2_auto_stitch", c)
        out.setdefault("speedup_vs_A2", {})["c=%d" % c] = {
            "B2_x": round(a / b, 1) if b > 0 else None,
            "C2_x": round(a / cc, 1) if cc > 0 else None}
    print("speedup vs A2:", out["speedup_vs_A2"])
    outp = os.path.join(HERE, "phase8_scaling_results.json")
    with open(outp, "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print("WROTE", outp)

if __name__ == "__main__":
    main()
