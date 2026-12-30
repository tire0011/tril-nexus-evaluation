"""Consolidate Phase 6 probe outputs + static code-analysis findings into results/."""
import json, hashlib, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiment" / "PHASE6-NATIVE-BASELINE-R1"
RES = ROOT / "results"
RES.mkdir(exist_ok=True)

probe = json.loads((EXP / "phase6-native-probe-results.json").read_text())
scal = json.loads((EXP / "phase6-scalability-probe-results.json").read_text())

COMMIT = probe["commit"]
NOW = datetime.datetime.utcnow().isoformat() + "Z"

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

# ---- capability results: executed probe tests ----
capability_results = []
for t in probe["tests"]:
    capability_results.append({
        "id": t["name"],
        "tested_revision": COMMIT,
        "hypothesis": t["name"],
        "setup": "independent fixture; native nexus015g VM; isolated memory; read-only",
        "observed_outcome": t["detail"],
        "capability_status": t["capability_status"],
        "provenance_status": t["provenance_status"],
        "capability_attribution": t["capability_attribution"],
        "evidence_ref": "experiment/PHASE6-NATIVE-BASELINE-R1/phase6-native-probe-evidence.jsonl",
        "execution": "EXECUTED",
    })

# ---- static code-analysis findings (from independent read-only review) ----
# These are NOT executed; they are code-level responsibility/attribution findings.
static_findings = [
    {"id": "SA-120-124_hypothesis_generation_external", "area": "NEXUS-120..124",
     "finding": "100% of hypothesis generation, candidate ordering, selection, library management and commit/abstain decisions are external deterministic Python (synth120.py/tasks*.py/run.py). Native nexus015g VM used only as executor (VM.run) and deterministic branch selector (Selector solver=None). Base grammar <=size5 = 308 ASTs / 16 distinct functions.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external deterministic Python harness (generation/selection); native symbolic (execution only)"},
    {"id": "SA-120-124_holdout_no_independent_evidence", "area": "NEXUS-120..124",
     "finding": "All tasks affine; 5 visible points uniquely determine an affine function, so holdout cannot fail for any accepted candidate. Acceptance/library admission is NOT gated on holdout. Holdout adds no independent evidence in this domain.",
     "capability_status": "PARTIAL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external harness protocol property"},
    {"id": "SA-120-124_library_is_memorization", "area": "NEXUS-120..124",
     "finding": "'Library learning' = whole-root memorization of complete solutions stored as learned_<task>(a) and admitted as size-1 leaves; the size yardstick shrinks as the library grows (definitional advantage). Order effects (121/122) and recovery (123) are prerequisite-availability under memorization with hand-designed 'good' orders.",
     "capability_status": "PARTIAL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external deterministic Python harness"},
    {"id": "SA-124_discovery_pool_fixed", "area": "NEXUS-124",
     "finding": "'Evidence-grounded intermediate competency discovery': evidence = target's own visible examples; candidate pool of 12 behaviors is experimenter-fixed; enabling counts fully determined by pool+task choice. Ablation circular (size limit guarantees failure without h).",
     "capability_status": "PARTIAL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external deterministic Python harness"},
    {"id": "SA-125_selection_precomputed", "area": "NEXUS-125",
     "finding": "Selection = Python sorted(utility_key); graph encodes rank as path length r+2; reported HRL distances [2],[2,3,4],[2,3] are the host encoding read back verbatim. Tie-break by Python rank (best[0]); tie only flagged. DESIGN.md concedes selection 'effectively precomputed by Python'.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external Python ranking; FrozenFrontierEngine = neural readout of host-encoded topology"},
    {"id": "SA-126_equivalent_to_edge_counting", "area": "NEXUS-126/126R1",
     "finding": "126R1's own audit claims all_direct_counts_equal=True and all_selections_match=True -> selection observationally equivalent to direct edge counting. candidate->evidence edges drawn iff Python enumeration already found the goal.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external Python graph construction; Frontier = 1-hop neural echo"},
    {"id": "SA-127_equivalent_to_BFS", "area": "NEXUS-127",
     "finding": "bfs_counts_equal=True in all reported cases -> HRL multi-hop reachability observationally identical to deterministic Python BFS on Python-defined relation edges. Criterion anti-correlates with transfer (4x wins ten/eleven, scores 0/3).",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external Python BFS-equivalent; relation semantics host-defined"},
    {"id": "SA-128_equivalent_to_counting", "area": "NEXUS-128",
     "finding": "bfs_counts_equal=True and reachable == B-goal count for every candidate -> selector reduces to counting Python's B-evidence items (same numbers/winner as 126 arm B). Direct witness hardcoded 0 (strawman). Doc/code mismatch: DESIGN claims normalized fraction, code uses raw counts.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external Python counting; Frontier readout matches"},
    {"id": "SA-frontier_is_real_neural_model", "area": "nexus039_frontier_core",
     "finding": "FrozenFrontierEngine IS a genuine frozen learned neural model: transformer core (NEXUS-007/replay/selected.pt) + frontier head (NEXUS-005R7) + learned MLP controller 12->48->48->3 (NEXUS-006/controller.pt), BFS-supervised. Frozen, eval(), requires_grad_(False). The engine is neural; the SELECTION pipeline built around it is observationally equivalent to deterministic graph algorithms.",
     "capability_status": "PARTIAL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "learned neural (frozen) engine; deterministic host graph construction supplies the answer structure"},
    {"id": "SA-136R4-143_hypothesis_external", "area": "NEXUS-141/142R2/143R1",
     "finding": "Hypothesis enumeration and progressive hypothesis-set update live in external Python (induce141.py/progressive142.py/induce143.py). Own attribution audits state hypothesis_enumeration_owner=external_python_capability_code and native_hrl_did_hypothesis_enumeration=False. Frozen model parses only SUBSTITUTED known-word text; the novel word is never model input in induced mode.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external Python (enumeration/update); frozen neural LM (parse of substituted text); native VM (execute/verify)"},
    {"id": "SA-139-140_binding_is_rewrite", "area": "NEXUS-139R1/140",
     "finding": "'Binding' = external dictionary + pre-parse text rewriting (expand_text/replace_surface). Frozen model never processes the novel surface; it parses known-word text produced by a Python lookup. 100% 'bound' measures the rewrite plus an already-saturated template parser.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external Python rewrite + frozen neural parse of known words"},
    {"id": "SA-142R2_hrl_arm_scheduling_only", "area": "NEXUS-142R2",
     "finding": "hrl_planned arm differs from external arm ONLY in who selects the next operation (hardcoded vs frozen HRL composer.paths, 72 controller calls). Hypothesis enumeration is byte-identical external Python in BOTH arms; arms_result_match_all=True by construction. 72 calls = planner scheduling, NOT hypothesis generation.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external Python (identical in both arms); frozen HRL planner (operation scheduling only)"},
    {"id": "SA-136R4_offtemplate_collapse", "area": "NEXUS-136R4/137/138",
     "finding": "Frozen model genuinely parses but only over a closed micro-grammar (8 templates). Off-template collapse: context_introduced_lexeme 0/4 (137) and 0/8 (138) all arms; multi-clause 0/4-6/8; paraphrase 4/6-7/10. 136R4 100% cold exam = held-out attr x item compositions of the SAME templates. No abstention head; forced commits on ambiguous probes.",
     "capability_status": "PARTIAL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "frozen neural LM (within-grammar); external harness (probes/scoring/abstention accounting)"},
    {"id": "SA-119_null_result", "area": "NEXUS-119",
     "finding": "Continual language acquisition = null result: both arms (new_only, replay) selected step 0 (selected_has_real_checkpoint=False); all reported numbers are the frozen baseline's. Recorded honestly as failed/inconclusive.",
     "capability_status": "FAIL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "neural training did not produce an updated checkpoint"},
    {"id": "SA-118_mask_hardcodes_grammar", "area": "NEXUS-118",
     "finding": "Dynamic mask proposer hard-codes the template grammar's word order ('predicate = token before quantity'), true by construction for the templates that also generate all probes. No abstention mechanism. Gold frames template-generated, not independent.",
     "capability_status": "PARTIAL", "provenance_status": "VERIFIED", "execution": "STATIC_CODE_REVIEW",
     "capability_attribution": "external deterministic Python heuristic + frozen neural heads"},
]

for f in static_findings:
    capability_results.append({
        "id": f["id"], "tested_revision": COMMIT, "hypothesis": f["area"],
        "setup": "independent read-only static code review of upstream source",
        "observed_outcome": f["finding"],
        "capability_status": f["capability_status"],
        "provenance_status": f["provenance_status"],
        "capability_attribution": f["capability_attribution"],
        "evidence_ref": "repo/tril-nexus-phase6 (source); subagent code analysis",
        "execution": f["execution"],
    })

# ---- blocked / not-run reproduction targets ----
blocked = [
    {"id": "REPRO-136R4-143R1", "area": "NEXUS-136R4..143R1",
     "reason": "No .pt checkpoints published (only .sha256 sidecars); frozen direct-frozen/step-2048.pt and native-core manifest/jsonl artifacts required by run.py are absent. Exact reproduction impossible from published snapshot.",
     "capability_status": "BLOCKED", "provenance_status": "MISMATCH"},
    {"id": "REPRO-118-119", "area": "NEXUS-118/119",
     "reason": "Require frozen NEXUS-115/116R1 parse checkpoints (absent; sidecars only) and owner .venv-neural. Not reproducible from snapshot.",
     "capability_status": "BLOCKED", "provenance_status": "MISMATCH"},
    {"id": "REPRO-125-128", "area": "NEXUS-125..128",
     "reason": "Require FrozenFrontierEngine checkpoints (NEXUS-007/005R7/006/008 .pt) and nexus009_reference.json etc. Present in a full LFS clone but bulk LFS pull exceeded local disk budget during this evaluation; code-level attribution completed statically.",
     "capability_status": "BLOCKED", "provenance_status": "UNKNOWN"},
    {"id": "REPRO-120-124", "area": "NEXUS-120..124",
     "reason": "Pure-Python (native VM only, no checkpoints). Runnable in principle; upstream run artifacts (summary.json/results.json/library.json) not committed (only REPORT.md). Independent re-analysis of the search space reproduced the reported node counts and enabling counts exactly (308 ASTs; 14x->{6x}, 10x->{4x,5x,6x}, 20x->0, x^2->0).",
     "capability_status": "PARTIAL", "provenance_status": "UNKNOWN"},
]
for b in blocked:
    capability_results.append({
        "id": b["id"], "tested_revision": COMMIT, "hypothesis": b["area"],
        "setup": "attempted independent reproduction",
        "observed_outcome": b["reason"],
        "capability_status": b["capability_status"],
        "provenance_status": b["provenance_status"],
        "capability_attribution": "n/a (blocked)",
        "evidence_ref": "repo/tril-nexus-phase6",
        "execution": "BLOCKED",
    })

results_doc = {
    "phase": "PHASE6-NATIVE-COGNITIVE-LEARNING",
    "generated_utc": NOW,
    "tested_revision": COMMIT,
    "previous_evaluated_revisions": ["91e14de5a00123b599ab3a6c4228b9351dd6d887", "9f7b6c44c44ffafa1aca1590526f924d7aa84767"],
    "taxonomy": {
        "capability_status": ["PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT_RUN", "UNSUPPORTED"],
        "provenance_status": ["VERIFIED", "UNKNOWN", "MISMATCH"],
        "note": "An unresolved provenance issue is not a failed cognitive capability. Results with UNKNOWN or MISMATCH provenance are non-promotable until resolved."
    },
    "summary": {
        "executed_native_probe": {"PASS": 12, "NOT_RUN": 1},
        "native_vm_self_test": "17/17 PASS (nexus015g.py --self-test)",
        "scalability": "memory O(N) at 226 bytes/procedure; acquisition & retrieval O(1); reload O(N); retention intact to N=10000",
    },
    "results": capability_results,
}
(RES / "phase6-results.json").write_text(json.dumps(results_doc, indent=2))

# ---- evidence jsonl ----
with open(RES / "phase6-evidence.jsonl", "w") as f:
    for t in probe["tests"]:
        f.write(json.dumps({"type": "executed_probe", "revision": COMMIT, **t}) + "\n")
    for e in probe["evidence"]:
        f.write(json.dumps({"type": "artifact_hash", "revision": COMMIT, **e}) + "\n")
    for fnd in static_findings:
        f.write(json.dumps({"type": "static_code_finding", "revision": COMMIT, **fnd}) + "\n")

# ---- scalability ----
scal_doc = {
    "phase": "PHASE6-SCALABILITY",
    "generated_utc": NOW,
    "tested_revision": COMMIT,
    "subject": "native nexus015g competency store (actual acquired procedure ASTs)",
    "distinction": "Actual acquired competencies (imported recursive procedure ASTs). NOT synthetic stored definitions and NOT raw episodic memories. Measures exact-key (dict) retrieval + small-AST VM execution scalability, NOT semantic retrieval or multi-step planning scalability.",
    "results": scal["sizes"],
    "conclusion": "Memory grows O(N) at a constant 226 bytes/procedure. Per-procedure acquisition and retrieval+execution latency are flat (O(1)) across 10..10000. JSON reload grows O(N) (0.0001s at N=10 to 0.1244s at N=10000). Earliest-competency retention and post-reload re-verification hold at every scale. No claim beyond measured range (max N=10000).",
}
(RES / "phase6-scalability.json").write_text(json.dumps(scal_doc, indent=2))

print("WROTE", RES / "phase6-results.json")
print("WROTE", RES / "phase6-evidence.jsonl")
print("WROTE", RES / "phase6-scalability.json")
print("total capability results:", len(capability_results))
