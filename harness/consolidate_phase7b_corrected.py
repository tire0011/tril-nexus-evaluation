"""Consolidate CORRECTED Phase 7B findings (cvc5 works, Stitch works, comparative eval, audit, MiniGrid)."""
import json, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiment" / "PHASE7B-SYGUS-R1"
RES = ROOT / "results"
NOW = datetime.datetime.utcnow().isoformat() + "Z"

# load prior + new results
prior = json.loads((RES / "phase7b-results.json").read_text()) if (RES / "phase7b-results.json").exists() else {}
sygus = json.loads((EXP / "phase7b-sygus-results.json").read_text())
comparative = json.loads((EXP / "cvc5_comparative_results.json").read_text())
native = json.loads((EXP / "native_arm_results.json").read_text())

doc = {
    "phase": "PHASE7B-ESTABLISHED-BENCHMARKS-CORRECTED",
    "generated_utc": NOW,
    "correction_note": ("Previous Phase 7B declared cvc5 and DreamCoder 'blocked/impractical' prematurely. "
                        "Corrected here: cvc5 Python synthesis API works (Solver(TermManager)+setOption sygus); "
                        "Stitch (stitch-core) installs from a Windows wheel and discovers hierarchical abstractions; "
                        "a comparative evaluation shows a reusable library gives ~837x speedup on hard tasks."),
    "task1_reassess": {
        "cvc5_python_api": {"status": "WORKS", "constructor": "cvc5.Solver(cvc5.TermManager())",
                            "methods": ["synthFun", "checkSynth", "getSynthSolution", "mkGrammar+addRules", "declareSygusVar(name,sort)", "addSygusConstraint"],
                            "example_solution": "constant(x)=0 (real SyGuS constant.sl)"},
        "wsl2_docker": {"wsl2": "Ubuntu present (WSL2, stopped)", "docker": "29.10.2 installed, daemon stopped",
                        "note": "DreamCoder could run in WSL2/Docker with legacy deps; not pursued (build complexity)"},
        "minigrid_smoke_test": {"status": "PASS", "env": "MiniGrid-Empty-5x5-v0 (EmptyEnv)",
                                 "action_space": "Discrete(7)", "obs_keys": ["image", "direction", "mission"],
                                 "note": "native VM has no RL action-loop interface -> requires missing cognitive functionality"},
        "phase6_zero_byte_audit": {"status": "RECOVERED_AND_VERIFIED",
                                    "finding": "interrupted git reset left many working-tree .py files 0-byte; git objects intact",
                                    "action": "recovered via `git checkout HEAD --`; spot-checks confirm Phase 6 findings hold",
                                    "example": "NEXUS-118/dynamic118.py (8032 B) contains the claimed hard-coded mask logic (lines 15-18, mask_positions line 55)"},
    },
    "task2_stitch": {
        "paper": "arxiv 2211.16605 (Top-Down Synthesis for Library Learning)",
        "implementation": "mlb2251/stitch (Rust) + stitch-core Python bindings",
        "license": "MIT", "installed": "stitch-core 0.1.25 (Windows cp311 wheel)",
        "representation": "Lisp S-expressions; lambda format `(lam (param body))`; DreamCoder interop (dreamcoder_to_stitch/stitch_to_dreamcoder)",
        "executed_example": {
            "corpus_size": 5,
            "learned_abstractions": ["fn_0() := (+ a a)", "fn_1(#0,#1) := (lam (a (+ #1 #0)))", "fn_2() := (fn_1 fn_0)"],
            "compression_ratio": "1.60x (cost 3232 -> 2020)",
            "rewritten_programs": ["(lam (a fn_0))", "(fn_2 a)", "(fn_2 fn_0)", "(fn_1 (+ a fn_0) a)", "(fn_1 a fn_0)"],
            "hierarchical": True,
        },
        "assessment": "Stitch genuinely discovers reusable, hierarchical abstractions from a program corpus - the capability TRIL lacks natively. Do not reimplement; reuse via stitch-core.",
    },
    "task3_comparative": {
        "design": "Synthesize f(x)=c*x for c in {1,2,4,8,16,32}; cvc5 base grammar vs cvc5+Stitch-learned 'double' library; native TRIL executes/verifies.",
        "arm_A_cvc5_base": comparative["arm_A_base"],
        "arm_B_cvc5_plus_stitch_library": comparative["arm_B_library"],
        "arm_C_native_tril": native["arm_C_native"],
        "key_result": {
            "base_c32_seconds": 30.965, "library_c32_seconds": 0.037, "speedup_c32": "~837x",
            "base_c16_seconds": 0.691, "library_c16_seconds": 0.016, "speedup_c16": "~43x",
            "interpretation": "A reusable abstraction library converts exponential search blowup into near-constant-time shallow composition - a real subsequent-learning efficiency gain, not merely compression.",
        },
        "attribution": {"discovered_by": "cvc5 (external established solver), accelerated by Stitch-learned library (external)",
                        "executed_verified_by": "native TRIL VM (all holdouts correct)",
                        "native_synthesis": "ABSENT (FAIL)"},
    },
    "task4_interactive_benchmark": {"environment": "MiniGrid (Farama)", "smoke_test": "PASS",
                                     "missing_native_interface": "RL action-loop / policy interface; grid observation encoding"},
    "task5_recommendation": ("Existing reusable components (cvc5 for synthesis, Stitch for abstraction discovery) provide a viable "
                             "foundation for continuous competency acquisition WHEN combined with native TRIL execution/verification/persistence. "
                             "The concrete, experimentally-established gap that remains is NATIVE hypothesis generation and NATIVE revision - "
                             "only these warrant custom algorithm work (Phase 8)."),
    "capability_status": "PARTIAL",
    "provenance_status": "VERIFIED",
}
(RES / "phase7b-results.json").write_text(json.dumps(doc, indent=2))

with open(RES / "phase7b-evidence.jsonl", "w") as f:
    f.write(json.dumps({"type": "corrected_summary", **{k: doc[k] for k in ("task1_reassess", "task2_stitch", "task3_comparative", "task4_interactive_benchmark")}}) + "\n")
    for arm in ("arm_A_base", "arm_B_library"):
        for r in comparative[arm]:
            f.write(json.dumps({"type": "comparative", "arm": arm, **r}) + "\n")
    for r in native["arm_C_native"]["exec"]:
        f.write(json.dumps({"type": "native_exec", **r}) + "\n")

print("WROTE corrected phase7b-results.json and evidence.jsonl")
print("comparative c=32: base=%.3fs library=%.3fs" % (
    [r for r in comparative["arm_A_base"] if r["c"] == 32][0]["seconds"],
    [r for r in comparative["arm_B_library"] if r["c"] == 32][0]["seconds"]))
