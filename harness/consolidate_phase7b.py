"""Consolidate Phase 7B (Tasks 2/3/4) into results/."""
import json, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiment" / "PHASE7B-SYGUS-R1"
RES = ROOT / "results"
RES.mkdir(exist_ok=True)
NOW = datetime.datetime.utcnow().isoformat() + "Z"

sygus = json.loads((EXP / "phase7b-sygus-results.json").read_text())

# Task 2 benchmark compatibility assessment (from research + firsthand repo inspection)
benchmarks = [
    {"name": "SyGuS-Org/benchmarks", "url": "https://github.com/SyGuS-Org/benchmarks",
     "license": "No LICENSE file in repo; web sources suggest MIT-association (UNCERTAIN - flag)",
     "interface": "SMT-LIB-variant .sl constraint files (SyGuS input format v2.0)",
     "platform": "Windows/WSL2/Docker: format is plain text; solvers vary",
     "classification": "Compatible through mechanical representation conversion (constraint->PBE); most integer/BV tasks exceed native VM fragment",
     "cloned": True},
    {"name": "cvc5", "url": "https://github.com/cvc5/cvc5",
     "license": "BSD-3-Clause", "interface": "SMT/SyGuS solver; C++/Python API",
     "platform": "Windows via MSYS2/MinGW; pip package is Python-binding only (no standalone binary)",
     "classification": "Currently impractical to drive for SyGuS here (no binary; non-standard 1.5.0 API); canonical reference solver",
     "cloned": False, "pip_installed": "1.5.0"},
    {"name": "DreamCoder (ellisk42/ec)", "url": "https://github.com/ellisk42/ec",
     "license": "MIT (Google LLC)", "interface": "Python package + OCaml/Rust solver/compressor + PyTorch recognition model",
     "platform": "Linux-oriented; Windows impractical (OCaml/Rust build, 2019 Python pins incompatible with 3.11)",
     "classification": "Currently impractical on Windows CPU; ideal reference for abstraction discovery (wake-sleep + library compression)",
     "cloned": True},
    {"name": "Symbolic Alchemy (dm_alchemy)", "url": "https://github.com/google-deepmind/dm_alchemy",
     "license": "Apache-2.0", "interface": "Docker-based meta-RL environment; Python 3.6+, x86-64 SSE4.2",
     "platform": "Requires Docker; Windows via Docker/WSL2",
     "classification": "Currently impractical (Docker + meta-RL training; interactive symbol-binding env)",
     "cloned": False},
    {"name": "XLand-MiniGrid (dunnolab)", "url": "https://github.com/dunnolab/xland-minigrid",
     "license": "Apache-2.0", "interface": "JAX-accelerated meta-RL; pip install xminigrid",
     "platform": "Windows/WSL2 via pip (JAX CPU ok)",
     "classification": "Requires missing cognitive functionality (meta-RL training; no symbolic interface to native VM)",
     "cloned": False},
    {"name": "MiniGrid/BabyAI (Farama)", "url": "https://github.com/Farama-Foundation/Minigrid",
     "license": "Apache-2.0", "interface": "Gymnasium API; pip install minigrid; lightweight",
     "platform": "Windows/WSL2 via pip",
     "classification": "Requires missing cognitive functionality (RL action loop; no symbolic procedure interface)",
     "cloned": False},
    {"name": "ARC-AGI-2 (arcprize)", "url": "https://github.com/arcprize/ARC-AGI-2",
     "license": "Apache-2.0 (task data); MIT (solvers dataset)", "interface": "JSON grid transformation tasks",
     "platform": "Windows/WSL2/Docker: plain JSON",
     "classification": "Compatible through mechanical representation conversion (grids->?); requires missing cognitive functionality (visual abstraction not in native VM)",
     "cloned": False},
    {"name": "ScienceWorld (allenai)", "url": "https://github.com/allenai/ScienceWorld",
     "license": "Apache-2.0", "interface": "Text game; pip install scienceworld; Python 3.8+ AND Java 1.8+ (Scala backend via py4j)",
     "platform": "Windows via pip + Java runtime",
     "classification": "Requires missing cognitive functionality (text-game action loop + Java/Scala backend; no symbolic interface)",
     "cloned": False},
]

doc = {
    "phase": "PHASE7B-ESTABLISHED-BENCHMARKS",
    "generated_utc": NOW,
    "task2_benchmark_assessment": benchmarks,
    "task3_sygus_results": sygus,
    "task4_dreamcoder": {
        "role_assessment": {
            "reference_baseline": "Yes - canonical wake-sleep library-learning reference",
            "hypothesis_generation_component": "Yes - enumerative wake-phase program generation",
            "abstraction_discovery_component": "Yes - sleep-phase compression/anti-unification discovers reusable abstractions (the capability TRIL lacks)",
            "potential_extension_to_native_tril": "Conceptually high value; practically blocked by build infrastructure",
        },
        "reproduction_status": "BLOCKED",
        "blockers": [
            "dill missing (requirements.txt pins dill==0.2.9, 2019)",
            "requirements.txt pins ~2019 versions (numpy 1.16.4, matplotlib 3.1.0, Pillow 6.0.0, frozendict 1.2, pathos 0.2.3) incompatible with Python 3.11 / numpy 2.2.6",
            "default solver/compressor = OCaml (requires OCaml toolchain build); alternatives pypy/rust need separate toolchains",
            "recognition model requires PyTorch",
            "submodules pregex/pinn/pyccg not initialized (needed for non-list domains)",
        ],
        "classification": "Currently impractical on Windows CPU Python 3.11 without substantial build infrastructure (OCaml/opam + legacy Python, or Linux/WSL2)",
        "license": "MIT (Google LLC) - verified from repo LICENSE",
    },
    "key_findings": [
        "Task 3 (executed): native VM executes+verifies supplied reference solutions correctly (constant, commutative x+y, recursive absdiff |x-y| all PASS on visible+holdout) - native execution/verification is real and non-trivial.",
        "Task 3 (executed): native VM CANNOT synthesize from examples (A-synth FAIL on all representable tasks) - confirms Phase 6 absence of native induction.",
        "Task 3 (executed): upstream synth120 enumerator DISCOVERS solutions via external Python enumeration + native VM execution (constant.sl PASS); it is UNARY-only so cannot represent binary/conditional tasks (commutative, diff UNSUPPORTED).",
        "Task 3: attribution preserved - external discovery is never counted as native; native VM contributes execution/verification only.",
        "Task 3: representability boundary mapped - LIA arithmetic representable via PBE conversion; bitvector (hd-03) and sign-conditional/negative (qm_neg_1) tasks require functionality absent from the Peano native VM.",
        "Task 2: of 8 established benchmarks, none is 'directly compatible' with the native VM's symbolic-procedure interface; SyGuS is closest (mechanical conversion); RL/text/grid benchmarks require missing cognitive functionality; DreamCoder is the best abstraction-discovery reference but impractical to build here.",
        "Task 4: DreamCoder reproduction BLOCKED by legacy Python pins + OCaml/Rust toolchain + PyTorch; documented precisely rather than reconstructed.",
    ],
    "capability_status": "PARTIAL",
    "provenance_status": "VERIFIED",
}
(RES / "phase7b-results.json").write_text(json.dumps(doc, indent=2))

with open(RES / "phase7b-evidence.jsonl", "w") as f:
    f.write(json.dumps({"type": "task2_benchmark", "benchmarks": benchmarks}) + "\n")
    for t in sygus.get("tasks", []):
        f.write(json.dumps({"type": "task3_sygus_task", **t}) + "\n")
    f.write(json.dumps({"type": "task3_cvc5", **sygus.get("arm_C_cvc5", {})}) + "\n")
    f.write(json.dumps({"type": "task4_dreamcoder", **doc["task4_dreamcoder"]}) + "\n")
    for fid, h in sygus.get("sygus_file_hashes", {}).items():
        f.write(json.dumps({"type": "sygus_file_hash", "task": fid, "sha256": h}) + "\n")

print("WROTE", RES / "phase7b-results.json")
print("WROTE", RES / "phase7b-evidence.jsonl")
print("benchmarks:", len(benchmarks), "sygus tasks:", len(sygus.get("tasks", [])))
