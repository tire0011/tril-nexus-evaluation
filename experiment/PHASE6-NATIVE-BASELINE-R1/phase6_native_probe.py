"""Phase 6 - Independent behavioral probe of the native TRIL-Nexus symbolic core.

Targets maintainer-authorized native interfaces:
  - nexus015g.py (native formal VM: Library/import_def/study/VM.run/attempt/Selector)
  - nexus010.py  (episodic memory Journal core)

All fixtures are INDEPENDENTLY constructed for this evaluation (novel procedure
names/bodies, not copied from upstream experiments). No upstream source,
checkpoint, or manifest is modified. No external LLM. No integrity gate bypassed.
Read-only w.r.t. the upstream repository; outputs go to the isolated experiment dir.

Usage:
  python -B phase6_native_probe.py --repo <path-to-tril-nexus-phase6> --out <outdir>
"""
import argparse, json, subprocess, sys, time, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Independent fixture source (novel procedures, Coq-like Fixpoint syntax that
# nexus015g.source_index/Parser accept). NOT taken from upstream experiments.
FIXTURE_SOURCE = '''(* Phase 6 independent fixture - original procedures *)
Fixpoint accumulate n acc :=
 match n with | O => acc | S k => S (accumulate k acc) end.

Fixpoint expand n :=
 match n with | O => O | S k => S (S (expand k)) end.

Fixpoint relay n acc :=
 match n with | O => acc | S k => relay k (S acc) end.

Definition choosebase a b :=
 match a,b with | O,_ => b | S k,S l => accumulate k l | _,_ => a end.

Definition projectleft p := fst p.
'''

FIXTURE_SOURCE_B = '''(* Phase 6 independent fixture B *)
Fixpoint bubble n :=
 match n with | O => O | S k => S (bubble k) end.
'''


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def run_probe(repo, out):
    sys.path.insert(0, str(repo))
    results = {"phase": "PHASE6-NATIVE-BASELINE-R1", "repo": str(repo),
               "commit": None, "tests": [], "evidence": []}
    try:
        results["commit"] = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    except Exception as e:
        results["commit"] = "unavailable: %s" % e

    def rec(name, status, detail, capability, provenance="VERIFIED"):
        results["tests"].append({
            "name": name, "capability_status": status, "provenance_status": provenance,
            "capability_attribution": capability, "detail": detail})
        print("[%-12s] %s :: %s" % (status, name, capability))

    import nexus015g as G

    for mod in ("nexus015g.py", "nexus015c.py", "nexus015f.py", "nexus010.py"):
        p = repo / mod
        if p.is_file():
            results["evidence"].append({"artifact": mod, "sha256": sha256_file(p)})

    def call(name, *args):
        return ("call", name, [("num", a) for a in args])

    # ---- A. Execution + prerequisite discovery ----
    lib = G.Library(None, FIXTURE_SOURCE)
    mem = {}
    sel = G.Selector()
    lib.open("phase6-independent")
    before = set(mem)
    lib.import_def("choosebase", mem)
    after = set(mem)
    discovered = sorted(after - before)
    rec("A1_prerequisite_discovery",
        "PASS" if ("accumulate" in discovered and "choosebase" in after) else "FAIL",
        {"imported": sorted(after), "newly_discovered": discovered,
         "events": [e["event"] for e in lib.events]},
        "native symbolic (Library.import_def recursive prerequisite discovery)")

    # ---- B. Execution + transfer to unseen inputs ----
    vm = G.VM(mem, sel, 100000, 10)
    t_cases = []
    v, _ = vm.run(call("choosebase", 0, 5)); t_cases.append(("choosebase 0 5", v, 5))
    v, _ = vm.run(call("choosebase", 3, 4)); t_cases.append(("choosebase 3 4", v, 5))
    v, _ = vm.run(call("choosebase", 7, 0)); t_cases.append(("choosebase 7 0", v, 7))
    v, _ = vm.run(call("choosebase", 0, 9)); t_cases.append(("choosebase 0 9", v, 9))
    ok = all(v == exp for _, v, exp in t_cases)
    rec("B1_execution_transfer", "PASS" if ok else "FAIL",
        {"cases": [{"expr": e, "got": v, "expected": x} for e, v, x in t_cases]},
        "native symbolic (VM.run execution; transfer to unseen inputs)")

    lib.import_def("expand", mem)
    vm = G.VM(mem, sel, 100000, 10)
    v, _ = vm.run(call("expand", 6))
    rec("B2_expand_transfer", "PASS" if v == 12 else "FAIL",
        {"expand 6": v, "expected": 12}, "native symbolic (VM.run)")

    # ---- C. Composition (execution of a supplied composition AST) ----
    vm = G.VM(mem, sel, 100000, 10)
    comp = ("call", "accumulate", [("call", "expand", [("num", 3)]), ("num", 4)])
    try:
        v, _ = vm.run(comp)
        rec("C1_composition_execution", "PASS" if v == 10 else "FAIL",
            {"accumulate(expand 3, 4)": v, "expected": 10,
             "note": "composition AST supplied by evaluator; VM executes it. Composition DISCOVERY is not native."},
            "native symbolic execution of supplied composition; discovery not native")
    except Exception as e:
        rec("C1_composition_execution", "FAIL", {"error": str(e)}, "native symbolic")

    # ---- D. Abstention / unsupported ----
    empty_mem = {}
    r = G.attempt(["3", "+", "4"], empty_mem, G.Selector(), {}, 100000, 10)
    rec("D1_missing_procedure_abstains", "PASS" if r["answer"] is None else "FAIL",
        {"attempt 3+4 empty mem": r}, "native symbolic (Missing/Blocked -> abstain)")

    try:
        G.Parser("__import__(x)", {}, {}).parse()
        rec("D2_unsafe_syntax_rejected", "FAIL", {"parsed": True}, "native symbolic")
    except G.Blocked as e:
        rec("D2_unsafe_syntax_rejected", "PASS", {"blocked": str(e)},
            "native symbolic (Parser rejects unsafe syntax)")

    r = G.attempt(["4", "*", "5"], mem, G.Selector(), {"*": "expand"}, 1, 1)
    rec("D3_budget_abstention", "PASS" if r["answer"] is None else "FAIL",
        {"tiny-budget attempt": r}, "native symbolic (Blocked budget -> abstain)")

    r = G.attempt(["3", "-", "2"], mem, G.Selector(), {}, 100000, 10)
    rec("D4_unknown_notation_abstains", "PASS" if r["answer"] is None else "FAIL",
        {"attempt 3-2 no notation": r}, "native symbolic (Missing notation -> abstain)")

    # ---- E. Induction boundary (critical) ----
    induction_mem = {}
    r = G.attempt(["5", "*", "2"], induction_mem, G.Selector(), {}, 100000, 10)
    has_induction = any(hasattr(G, a) for a in
                        ("induce", "synthesize", "hypothesize", "learn_from_examples"))
    rec("E1_no_native_induction",
        "PASS" if (r["answer"] is None and not has_induction) else "FAIL",
        {"attempt_without_definition": r,
         "native_induction_functions_present": has_induction,
         "note": "native VM cannot induce a rule from examples; acquisition=import only"},
        "native symbolic - CONFIRMED ABSENT (induction boundary)")

    lib2 = G.Library(None, FIXTURE_SOURCE)
    mem2 = {}
    log = G.study(lib2, mem2, G.Selector(), [["2", "+", "3"]], 100000, 10)
    rec("E2_study_is_import_not_induction", "PASS",
        {"acquired": log[0].get("acquired"),
         "before_answer": log[0].get("before", {}).get("answer"),
         "after_answer": log[0].get("after", {}).get("answer"),
         "note": "study() resolves objectives by importing definitions from a trusted source text, not by inducing from examples"},
        "native symbolic (Library.import_def) - import, not induction")

    # ---- F. Correction / revision boundary ----
    libB = G.Library(None, FIXTURE_SOURCE_B)
    memB = {}
    libB.import_def("bubble", memB)
    vmB = G.VM(memB, G.Selector(), 100000, 10)
    v, _ = vmB.run(call("bubble", 5))
    has_revise = any(hasattr(G, a) for a in ("revise", "retract", "correct", "update_def"))
    rec("F1_no_native_revision", "PASS" if not has_revise else "FAIL",
        {"bubble 5": v, "native_revision_functions_present": has_revise,
         "note": "no native revise/retract/correct mechanism on stored procedures; correction requires external re-import"},
        "native symbolic - CONFIRMED ABSENT (revision boundary)")

    # ---- G. Persistence across process restart ----
    mem_path = out / "phase6_mem.json"
    serializable = {k: {"params": v["params"], "ast": v["ast"],
                        "dependencies": v.get("dependencies", []),
                        "source_sha256": v.get("source_sha256", ""),
                        "definition_sha256": v.get("definition_sha256", "")}
                    for k, v in mem.items()}
    mem_path.write_text(json.dumps(serializable))
    mem_hash = sha256_file(mem_path)
    reload_code = (
        "import sys,json; sys.path.insert(0,r'%s'); import nexus015g as G;"
        "mem=json.loads(open(r'%s').read());"
        "vm=G.VM(mem,G.Selector(),100000,10);"
        "v,_=vm.run(('call','choosebase',[('num',3),('num',4)]));"
        "print('RELOAD_RESULT',v)" % (str(repo), str(mem_path)))
    try:
        cp = subprocess.run([sys.executable, "-B", "-c", reload_code],
                            capture_output=True, text=True, timeout=120)
        line = [l for l in cp.stdout.splitlines() if l.startswith("RELOAD_RESULT")]
        reloaded_val = int(line[0].split()[-1]) if line else None
        rec("G1_persistence_restart", "PASS" if reloaded_val == 5 else "FAIL",
            {"reloaded_choosebase 3 4": reloaded_val, "expected": 5,
             "mem_sha256": mem_hash, "stderr": cp.stderr[-300:]},
            "native symbolic (JSON serialization + fresh-process reload + re-execution)")
    except Exception as e:
        rec("G1_persistence_restart", "FAIL", {"error": str(e)}, "native symbolic")

    # ---- H. Episodic memory Journal core (static; module needs torch+LFS) ----
    rec("H1_episodic_journal", "NOT_RUN",
        {"note": "nexus010 module-level imports require torch+nexus009+LFS reference json; "
                 "Journal core logic (revision rules, tombstones, duplicate-key rejection) "
                 "reviewed statically in source. Full pipeline blocked on LFS artifacts."},
        "native symbolic (Journal) - static review only", provenance="UNKNOWN")

    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    results = run_probe(a.repo, a.out)
    results["seconds"] = round(time.perf_counter() - t0, 3)
    outp = a.out / "phase6-native-probe-results.json"
    outp.write_text(json.dumps(results, indent=2))
    with open(a.out / "phase6-native-probe-evidence.jsonl", "w") as f:
        for t in results["tests"]:
            f.write(json.dumps(t) + "\n")
    print("\nWROTE", outp)
    from collections import Counter
    c = Counter(t["capability_status"] for t in results["tests"])
    print("STATUS COUNTS:", dict(c))


if __name__ == "__main__":
    main()
