"""Consolidate Phase 9 raw results into results/phase9-results.json + phase9-evidence.jsonl
with the dual-axis taxonomy (capability x provenance)."""
import json, os, hashlib, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
RES = os.path.join(ROOT, 'results')
os.makedirs(RES, exist_ok=True)

def load(name):
    p = os.path.join(HERE, name)
    return json.load(open(p)) if os.path.exists(p) else None

sel = load("phase9_select_results.json")
rev = load("phase9_revision_results.json")
xdom = load("phase9_crossdomain_results.json")
tril = load("phase9_tril_contribution_results.json")
adapt = load("phase9_adaptive_results.json")

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None

EV = []
def ev(eid, cap, prov, summary, refs, attribution, limiting=""):
    EV.append({"evidence_id": eid, "phase": 9, "capability_status": cap,
               "provenance_status": prov, "summary": summary, "evidence_refs": refs,
               "capability_attribution": attribution, "limitations": limiting,
               "tested_revision": "06fea2940a991c0231ee3426b346e583097cd8bc"})

ev("P9-E1", "PASS", "VERIFIED",
   "Adaptive utility-based abstraction selection prevents performance degradation as the "
   "library grows. On mul_48, complete-library (C) synthesis time grew 0.007s->0.106s (15x) as "
   "library size grew 2->20, while adaptive top-k (D) stayed flat (0.007s->0.010s). Base grammar "
   "blows up exponentially on large tasks (mul_64 base=11.6s).",
   ["experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_select_results.json"],
   "selection=orchestration (utility from past outcomes); synthesis=cvc5(external)",
   "single task family (c*x); utility is global, not spec-conditioned")

ev("P9-E2", "PASS", "VERIFIED",
   "Random selection can catastrophically fail: random-k on mul_64 TIMED OUT (25s hard limit) "
   "because it picked only linear distractors (inc/addconst) that cannot build c*x. Adaptive "
   "selection solved mul_64 in 0.005s. Type-only filtering equaled the complete library "
   "(non-discriminating within a single Int sort), confirming type compatibility != predictive utility.",
   ["experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_select_results.json"],
   "selection=orchestration; synthesis=cvc5(external)",
   "random-k outcome is seed-dependent; one seed shown")

ev("P9-E3", "PASS", "VERIFIED",
   "Knowledge revision (orchestration-level JTMS-inspired): contradictory evidence triggered "
   "detection, retraction-with-archive (not overwrite), dependent cascade, reverification, and "
   "preservation of unrelated knowledge. Empirical-hypothesis correction and verified-procedure "
   "context-invalidation were distinguished. ALL checks passed in both scenarios.",
   ["experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_revision_results.json"],
   "revision=orchestration-level TMS (NOT native TRIL; native revision confirmed absent)",
   "minimal JTMS; not a full ATMS; small scenario set")

ev("P9-E4", "PASS", "VERIFIED",
   "Cross-domain transfer: within-sort (Int) transfer is positive (double used to solve x+2y); "
   "conditional (ite) synthesis works in LIA; cross-sort (Int->BitVec) transfer is REJECTED by "
   "sort mismatch, showing type filtering is essential across sorts. Recursive/list is NOT "
   "representable in the native Peano fragment (documented limitation).",
   ["experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_crossdomain_results.json"],
   "synthesis=cvc5(external); native representability reported separately",
   "BV used base grammar only; list/recursive not executed (representability)")

ev("P9-E5", "PASS", "VERIFIED",
   "TRIL contribution (objective): native VM, independent Python evaluator, and cvc5 all verify "
   "the same procedure correctly and both native-VM and Python persist across a fresh process "
   "restart. BUT the plain Python evaluator is ~92x FASTER than the native Peano VM (0.000038s vs "
   "0.0035s; Peano add is O(n) steps). Native synthesis/revision remain absent.",
   ["experiment/PHASE9-ADAPTIVE-LEARNING-R1/phase9_tril_contribution_results.json"],
   "execution/verification=native VM (correct but slower than Python); synthesis/revision=absent",
   "single procedure (double^5); Peano fragment only")

results = {
  "phase": 9,
  "title": "Adaptive Knowledge Selection, Transfer and Revision",
  "date_utc": datetime.datetime.utcnow().isoformat() + "Z",
  "tested_revision": "06fea2940a991c0231ee3426b346e583097cd8bc",
  "taxonomy": {"capability_status": ["PASS","PARTIAL","FAIL","BLOCKED","NOT_RUN","UNSUPPORTED"],
               "provenance_status": ["VERIFIED","UNKNOWN","MISMATCH"],
               "rule": "UNKNOWN/MISMATCH provenance is non-promotable."},
  "sections": {
    "1_research_existing_solutions": {
      "DreamCoder": "wake-sleep Bayesian program learning; PCFG prior over library (weights=production probabilities); sleep-phase compression into abstractions (arxiv 2006.08381)",
      "Stitch": "top-down library learning; compression objective=min total cost; per-abstraction UTILITY=cost before-after rewriting; subsumption/dominance/force-multiuse pruning (mlb2251/stitch)",
      "TMS": "Doyle JTMS / de Kleer ATMS; dependency-directed backtracking; pure-Python LTMS (pisanuw.github.io/ltms)",
      "type_directed": "SyGuS typed nonterminals; cvc5 grammar API (cvc5.github.io)",
      "status": "research-only (web); no new mechanism implemented without a demonstrated gap"},
    "2_4_adaptive_selection_scalability": sel,
    "3_cross_domain_transfer": xdom,
    "5_knowledge_revision": rev,
    "6_tril_contribution": tril,
    "2_4_continal_learning_aux": adapt,
  },
  "key_findings": [
    "Adaptive utility-based selection prevents degradation as the library grows (C 15x slower, D flat).",
    "Random selection can catastrophically fail (mul_64 timeout); adaptive is robust.",
    "Type compatibility != predictive utility (type-only == complete within one sort).",
    "Revision (orchestration-level) detects/retracts/archives/cascades/reverifies/preserves; empirical vs verified-procedure distinguished.",
    "Cross-sort transfer (Int->BV) is rejected by sort mismatch; within-sort transfer is positive.",
    "Native VM verifies/persists correctly but is ~92x slower than a plain Python evaluator; synthesis/revision natively absent.",
  ],
  "evidence": EV,
  "artifact_hashes": {n: sha(os.path.join(HERE, n)) for n in
                      ["phase9_select_results.json","phase9_revision_results.json",
                       "phase9_crossdomain_results.json","phase9_tril_contribution_results.json",
                       "phase9_adaptive_results.json"]},
}
with open(os.path.join(RES, "phase9-results.json"), "w") as f:
    json.dump(results, f, indent=2, default=str)
with open(os.path.join(RES, "phase9-evidence.jsonl"), "w") as f:
    for e in EV:
        f.write(json.dumps(e, default=str) + "\n")
print("WROTE", os.path.join(RES, "phase9-results.json"))
print("WROTE", os.path.join(RES, "phase9-evidence.jsonl"), "(%d records)" % len(EV))
