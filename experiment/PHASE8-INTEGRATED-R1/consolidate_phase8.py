"""Consolidate Phase 8 raw results into results/phase8-results.json and
results/phase8-evidence.jsonl with the dual-axis evaluation taxonomy."""
import json, os, hashlib, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
RES = os.path.join(ROOT, 'results')
os.makedirs(RES, exist_ok=True)

integ = json.load(open(os.path.join(HERE, 'phase8_integrated_results.json')))
scal = json.load(open(os.path.join(HERE, 'phase8_scaling_results.json')))

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

EV = []
def ev(eid, cap, prov, summary, refs, attribution, limiting=""):
    EV.append({"evidence_id": eid, "phase": 8, "capability_status": cap,
               "provenance_status": prov, "summary": summary,
               "evidence_refs": refs, "capability_attribution": attribution,
               "limitations": limiting,
               "tested_revision": "06fea2940a991c0231ee3426b346e583097cd8bc"})

# ---- evidence records ----
ev("P8-E1", "PASS", "VERIFIED",
   "Integrated cycle (config D) runs end-to-end: cvc5 synthesizes f_c(x)=c*x, independent "
   "holdout evaluator verifies, native TRIL VM (nexus015g) executes and confirms, competency "
   "persisted with provenance, Stitch discovers abstractions, mechanical lambda-lifting converts "
   "them (fidelity-checked), and later tasks synthesize faster. All 9 tasks solved; all holdout "
   "and native checks correct.",
   ["experiment/PHASE8-INTEGRATED-R1/phase8_integrated_results.json",
    "experiment/PHASE8-INTEGRATED-R1/phase8_competency_journal_D.json"],
   "discovery=cvc5+Stitch(external); execution/verification=native VM+independent evaluator; "
   "persistence=JSON journal; native branch selection=classical structural matcher (default Selector)")

ev("P8-E2", "PASS", "VERIFIED",
   "B-vs-C control at Phase-7B scale ({x,0,1,+,-}, 3 reps): hand-supplied double alone gives "
   "~919x speedup on c=32 (31.43s->0.034s); Stitch AUTO-discovers double (lib_0(x)=x+x) from "
   "solved-so-far programs and gives ~179x (31.43s->0.175s). Automatic discovery is genuine but "
   "~5x less efficient than optimal hand-selection (library bloat from redundant add-like abstractions).",
   ["experiment/PHASE8-INTEGRATED-R1/phase8_scaling_results.json"],
   "speedup magnitude attributable to the double primitive; automatic discovery (Stitch) "
   "autonomously finds it but adds redundant abstractions that enlarge the search space",
   "absolute times vary with machine load (~2x); ratios stable across runs")

ev("P8-E3", "PASS", "VERIFIED",
   "Mechanical Stitch->cvc5 conversion is lossy but sound. Default Stitch yields curried/"
   "higher-order abstractions (e.g. (+ x), (lam ...)) that do NOT port (config C_default: only 1 "
   "add-like abstraction). no_curried_bodies=True yields first-order-convertible abstractions "
   "including a clean double. Free-var lambda-lifting preserves variable-sharing when a var repeats "
   "(lib_0(x)=x+x correct) but adds trailing params for context-capturing abstractions (lib_2(p0,x)=x+p0). "
   "All admitted conversions pass a behavior-preservation fidelity check (0 failures).",
   ["experiment/PHASE8-INTEGRATED-R1/phase8_integrated_results.json",
    "experiment/PHASE8-INTEGRATED-R1/phase8_lib.py"],
   "conversion=mechanical lambda-lifting (domain-independent); rejection of higher-order/curried "
   "abstractions is principled, not task-specific")

ev("P8-E4", "FAIL", "VERIFIED",
   "Native TRIL VM cannot synthesize procedures from specifications/examples (config E: no induction "
   "interface; study() with empty source acquires nothing). It CAN execute and verify supplied/"
   "synthesized procedures correctly (all native exec checks pass). Native VM is an execution/"
   "verification/persistence substrate, not a synthesis engine.",
   ["experiment/PHASE8-INTEGRATED-R1/phase8_integrated_results.json"],
   "native VM (nexus015g) execution+verification correct; synthesis capability absent")

ev("P8-E5", "PASS", "VERIFIED",
   "Acquired knowledge improves future learning WITHIN the external pipeline: config C/D solve later "
   "(harder) tasks faster as the Stitch-discovered library grows (library-enabled acceleration). "
   "But the improvement is produced by cvc5+Stitch, not by native TRIL learning.",
   ["experiment/PHASE8-INTEGRATED-R1/phase8_integrated_results.json"],
   "library-learning benefit is real but externally mediated (cvc5 synthesis + Stitch abstraction)")

# ---- build results dict ----
def task_strip(t):
    return {k: t[k] for k in ("c", "solved", "seconds", "cpu_seconds", "timeout",
            "library_size_at_task", "uses_library", "holdout_all_correct",
            "native_all_correct", "solution_size") if k in t} | \
           {"solution_str": (t.get("solution_str") or "")[:80]}

results = {
  "phase": 8,
  "title": "Integrated Continual Learning and Abstraction Discovery (cvc5 + Stitch + native TRIL VM)",
  "date_utc": datetime.datetime.utcnow().isoformat() + "Z",
  "tested_revision": "06fea2940a991c0231ee3426b346e583097cd8bc",
  "objective": "Determine whether cvc5 + Stitch + native TRIL VM form a resource-efficient continual "
               "learning system; run the B-vs-C control to test whether the Phase-7B ~800x speedup "
               "reflects genuine automatic library learning or an obvious hand-supplied primitive.",
  "domain": {
    "primary": "f_c(x)=c*x over {x,0,1,+} (natively representable fragment; config D native execution is total)",
    "scaling": "f_c(x)=c*x over {x,0,1,+,-} (Phase-7B fragment; reproduces ~800x magnitude)",
    "note": "The {-} operator is excluded from the primary domain because the native Peano VM does not "
            "represent negative results (Phase 6 finding). This is a documented, principled restriction, "
            "not a silent simplification; the scaling arm re-includes {-} to reproduce the Phase-7B scale."
  },
  "taxonomy": {
    "capability_status": ["PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT_RUN", "UNSUPPORTED"],
    "provenance_status": ["VERIFIED", "UNKNOWN", "MISMATCH"],
    "rule": "UNKNOWN/MISMATCH provenance is non-promotable; an unresolved provenance issue is not a capability failure."
  },
  "configs_primary": {
    "A": {"desc": "cvc5 only, base grammar {x,0,1,+}, no persistent library",
          "capability_status": "PASS", "provenance_status": "VERIFIED",
          "tasks": [task_strip(t) for t in integ["configs"]["A"]["tasks"]]},
    "B": {"desc": "cvc5 + hand-supplied generic primitives {double,inc,triple} (control)",
          "capability_status": "PASS", "provenance_status": "VERIFIED",
          "tasks": [task_strip(t) for t in integ["configs"]["B"]["tasks"]]},
    "C_default": {"desc": "cvc5 + Stitch auto (default options)",
          "capability_status": "PARTIAL", "provenance_status": "VERIFIED",
          "final_library": [l["name"] for l in integ["configs"]["C_default"]["library"]],
          "tasks": [task_strip(t) for t in integ["configs"]["C_default"]["tasks"]]},
    "C_nocurry": {"desc": "cvc5 + Stitch auto (no_curried_bodies=True)",
          "capability_status": "PASS", "provenance_status": "VERIFIED",
          "final_library": [l["name"] for l in integ["configs"]["C_nocurry"]["library"]],
          "tasks": [task_strip(t) for t in integ["configs"]["C_nocurry"]["tasks"]]},
    "D": {"desc": "C_nocurry + native TRIL VM execution/verification + provenance persistence",
          "capability_status": "PASS", "provenance_status": "VERIFIED",
          "final_library": [l["name"] for l in integ["configs"]["D"]["library"]],
          "tasks": [task_strip(t) for t in integ["configs"]["D"]["tasks"]]},
    "E": {"desc": "native TRIL only (no external synthesis/abstraction)",
          "capability_status": "FAIL", "provenance_status": "VERIFIED",
          "native_synthesis": integ["configs"]["E"]["native_synthesis_attempt"],
          "native_exec_supplied_all_correct": integ["configs"]["E"]["native_exec_all_correct"]},
  },
  "configs_scaling": {
    "desc": "Phase-7B fragment {x,0,1,+,-}, 3 repeated trials, warmup c=%s then hard test c=%s" % (scal["warmup"], scal["c_test"]),
    "auto_library": scal["auto_library"],
    "arms": scal["arms"],
    "speedup_vs_A2": scal["speedup_vs_A2"],
    "capability_status": "PASS", "provenance_status": "VERIFIED",
  },
  "b_vs_c_control": {
    "question": "Does the Phase-7B ~800x speedup reflect genuine automatic library learning or an obvious hand-supplied primitive?",
    "finding": "BOTH, nuanced. Hand-supplied double alone reproduces ~919x (B2). Stitch autonomously "
               "rediscovers double (lib_0) and achieves ~179x (C2) with NO hand-selection. So automatic "
               "library learning is genuine, but (a) the dramatic magnitude is mostly the obvious primitive, "
               "and (b) automatic discovery is ~5x less efficient than optimal hand-selection because the "
               "auto-library carries redundant add-like abstractions that enlarge the search space.",
    "hand_double_speedup_c32": scal["speedup_vs_A2"].get("c=32", {}).get("B2_x"),
    "auto_stitch_speedup_c32": scal["speedup_vs_A2"].get("c=32", {}).get("C2_x"),
    "capability_status": "PASS", "provenance_status": "VERIFIED",
  },
  "attribution": {
    "procedure_discovery": "cvc5 (synthesis) + Stitch (abstraction discovery) -- EXTERNAL",
    "abstraction_conversion": "mechanical lambda-lifting (domain-independent converter, phase8_lib.py)",
    "execution": "native TRIL VM (nexus015g)",
    "verification": "independent Python evaluator (holdout) + native VM + Stitch rewrite_check + conversion fidelity check",
    "persistence": "JSON competency journal with provenance (discovered_by/verified_by/executed_by)",
    "native_branch_selection": "classical structural matcher (default Selector, solver=None) -- NOT learned HRL",
    "native_synthesis": "ABSENT (config E FAIL)",
  },
  "evidence": EV,
  "artifact_hashes": {
    "phase8_integrated_results.json": sha(os.path.join(HERE, 'phase8_integrated_results.json')),
    "phase8_scaling_results.json": sha(os.path.join(HERE, 'phase8_scaling_results.json')),
    "phase8_lib.py": sha(os.path.join(HERE, 'phase8_lib.py')),
    "phase8_integrated.py": sha(os.path.join(HERE, 'phase8_integrated.py')),
  },
}

with open(os.path.join(RES, 'phase8-results.json'), 'w') as f:
    json.dump(results, f, indent=2, default=str)
with open(os.path.join(RES, 'phase8-evidence.jsonl'), 'w') as f:
    for e in EV:
        f.write(json.dumps(e, default=str) + "\n")
print("WROTE", os.path.join(RES, 'phase8-results.json'))
print("WROTE", os.path.join(RES, 'phase8-evidence.jsonl'), "(%d records)" % len(EV))
