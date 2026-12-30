"""Build results/phase10-results.json and results/phase10-evidence.jsonl from the verified
Phase 10 experiment outputs, matching the established Phase 9 structure and dual-axis
taxonomy. Computes SHA-256 artifact hashes. Run from repo root with venv-engine python.
"""
import json, os, hashlib, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root
EXP = os.path.join(ROOT, 'experiment', 'PHASE10-ACTIVE-LEARNING-R1')
RES = os.path.join(ROOT, 'results')
REV = "06fea2940a991c0231ee3426b346e583097cd8bc"  # upstream TRIL-Nexus rev evaluated in Phases 6-9

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()

aalpy = json.load(open(os.path.join(EXP, 'phase10_aalpy_results.json')))
env = json.load(open(os.path.join(EXP, 'phase10_env_probe.json')))

p1 = aalpy['sections']['part1_angluin_dfa']
p2 = aalpy['sections']['part2_comparative']
p3 = aalpy['sections']['part3_persistence_adaptation_transfer']

# aggregate active vs passive interaction efficiency
active_q = [c['C_active_Lstar']['membership_queries'] for c in p2]
active_acc = [c['C_active_Lstar']['accuracy_unseen'] for c in p2]
passive_matched_acc = [c['B_passive_matched']['accuracy_unseen'] for c in p2]
passive_large_acc = [c['B_passive_large']['accuracy_unseen'] for c in p2]
passive_large_steps = [c['B_passive_large']['dataset_steps'] for c in p2]
active_steps = [c['C_active_Lstar']['membership_steps'] for c in p2]

results = {
    "phase": 10,
    "title": "Autonomous Experimental Learning (AALpy active automata learning)",
    "date_utc": datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    "tested_revision": REV,
    "taxonomy": {
        "capability_status": ["PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT_RUN", "UNSUPPORTED"],
        "provenance_status": ["VERIFIED", "UNKNOWN", "MISMATCH"],
        "rule": "UNKNOWN/MISMATCH provenance is non-promotable."
    },
    "tool": "AALpy 2.1.0 (established active automata-learning library); no custom benchmark or algorithm",
    "sections": {
        "1_active_learning_reproduction": {
            "benchmark": "AALpy get_Angluin_dfa (4-state DFA, alphabet [a,b])",
            "active_Lstar": p1['active_Lstar'],
            "passive_RPNI": p1['passive_RPNI'],
            "capability_status": "PASS", "provenance_status": "VERIFIED",
            "capability_attribution": "learning=AALpy L*/RPNI (external established library); native TRIL contributes nothing"
        },
        "2_environment_assessment": {
            "selected_environment": env['selected_environment'],
            "blocked": env['blocked'],
            "checks": env['checks'],
            "capability_status": "BLOCKED", "provenance_status": "VERIFIED",
            "capability_attribution": "environment availability (external packages)"
        },
        "3_4_comparative_evaluation": {
            "description": "random vs passive vs active on random 4-state Mealy machines, matched budgets",
            "per_seed": p2,
            "aggregate": {
                "active_membership_queries": active_q,
                "active_accuracy_unseen": active_acc,
                "active_membership_steps": active_steps,
                "passive_matched_accuracy": passive_matched_acc,
                "passive_large_accuracy": passive_large_acc,
                "passive_large_dataset_steps": passive_large_steps,
                "active_always_correct": all(a == 1.0 for a in active_acc),
                "interaction_efficiency_note": "active L* reaches acc 1.0 with 43-48 membership queries; passive RPNI needs ~272-376 traces (~958-1264 steps, ~6-8x more interactions) for the same accuracy"
            },
            "capability_status": "PASS", "provenance_status": "VERIFIED",
            "capability_attribution": "learning=AALpy L*/RPNI (external); evaluation harness=orchestration"
        },
        "5_persistence_adaptation_transfer": {
            "persistence": p3['persistence'],
            "adaptation": p3['adaptation'],
            "transfer": p3['transfer'],
            "capability_status": "PARTIAL", "provenance_status": "VERIFIED",
            "capability_attribution": "persistence/relearning=AALpy; transfer=none observed (0.00)",
            "note": "persistence PASS, adaptation PASS (re-learn), transfer FAIL (0.00) -> overall PARTIAL; memorization != meta-learning"
        },
        "6_architecture_assessment": {
            "integration_with_cvc5_stitch": "not justified: representation mismatch (finite-state transition systems vs typed procedure terms); no demonstrated gap; simpler separate solutions perform well",
            "tril_incremental_contribution": "none for active model learning; native VM nexus015g has no membership/equivalence query loop, observation table, or active-learning mechanism (absent capability)",
            "config_E_active_plus_synthesis_library": "NOT_RUN",
            "config_F_with_vs_without_TRIL": "UNSUPPORTED",
            "capability_status": "UNSUPPORTED", "provenance_status": "VERIFIED",
            "capability_attribution": "assessment based on code inspection of nexus015g + AALpy/cvc5/Stitch interfaces"
        }
    },
    "key_findings": [
        "Active L* reached a fully correct predictive model (held-out acc 1.00 on all 4 seeds) with only 43-48 membership queries; passive RPNI at matched budget reached only 0.69-0.99 and needed ~6-8x more interactions for 1.00.",
        "Learned models persist across real process restarts (470-byte .dot reloaded in fresh subprocess).",
        "Rule changes are detected via misprediction (acc 1.00->0.565) and corrected by re-learning (46 queries -> 1.00); not incrementally patched.",
        "No cross-environment transfer (acc 0.00): memorizing one environment is not meta-learning.",
        "ALL learning results are produced entirely by AALpy (external established library); native TRIL-Nexus contributes no active-learning capability (UNSUPPORTED)."
    ],
    "evidence": ["results/phase10-evidence.jsonl"],
    "artifact_hashes": {}
}

# artifact hashes
artifacts = [
    'experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_aalpy.py',
    'experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_env_probe.py',
    'experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_aalpy_results.json',
    'experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_env_probe.json',
    'experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_learned_mealy.dot',
    'PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md',
    'PHASE10-ENVIRONMENT-MODEL-LEARNING.md',
]
for a in artifacts:
    p = os.path.join(ROOT, a)
    if os.path.isfile(p):
        results['artifact_hashes'][a] = sha256(p)

os.makedirs(RES, exist_ok=True)
with open(os.path.join(RES, 'phase10-results.json'), 'w') as f:
    json.dump(results, f, indent=2)

# ---- evidence JSONL ----
E = []
def ev(eid, cap, prov, summary, refs, attrib, lim):
    E.append({"evidence_id": eid, "phase": 10, "capability_status": cap,
              "provenance_status": prov, "summary": summary, "evidence_refs": refs,
              "capability_attribution": attrib, "limitations": lim, "tested_revision": REV})

R1 = ['experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_aalpy_results.json']
ev("P10-E1", "PASS", "VERIFIED",
   "Reproduced AALpy Angluin DFA benchmark: active L* learned the correct 4-state DFA with 17 membership queries + 354 equivalence steps, 3 rounds, held-out acc 1.0; passive RPNI learned the correct 4-state DFA from 400 traces, acc 1.0.",
   R1, "learning=AALpy L*/RPNI (external established library)",
   "equivalence oracle is random-walk conformance testing, not a perfect oracle")
ev("P10-E2", "PASS", "VERIFIED",
   "Active L* is ~6-8x more interaction-efficient than passive/random: on random 4-state Mealy machines (seeds 11/22/33/44) active L* reached held-out acc 1.00 on every seed with 43-48 membership queries (139-190 steps); passive RPNI at matched budget reached only 0.69-0.99 and needed ~272-376 traces (~958-1264 steps) for 1.00; random exploration covered 0.75-1.00 of transitions.",
   R1, "learning=AALpy L*/RPNI (external); harness=orchestration",
   "small 4-state machines; random benchmarks may lack real-world structure; single-run timing")
ev("P10-E3", "PASS", "VERIFIED",
   "Learned Mealy model persists across a real process restart: 470-byte .dot model reloaded in a fresh subprocess with 4 states + alphabet [a,b,c] intact (reload_ok=true).",
   R1 + ['experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_learned_mealy.dot'],
   "persistence=AALpy save/load",
   "single model; dot format")
ev("P10-E4", "PASS", "VERIFIED",
   "Rule change (flipped one transition output) is detected via misprediction: old model acc dropped 1.00->0.565; re-learning restored acc 1.00 in 46 membership queries / 2 rounds. Correction is by re-learning, not incremental patching.",
   R1, "detection+relearning=AALpy L*",
   "one mutation type (output flip); re-learning from scratch")
ev("P10-E5", "FAIL", "VERIFIED",
   "No cross-environment transfer: a model learned for one random Mealy machine scored 0.00 held-out accuracy on a different random Mealy machine. Memorizing one environment is not general meta-learning.",
   R1, "transfer=none observed",
   "independent random machines share no structure; transfer might appear with shared sub-structure (untested)")
ev("P10-E6", "UNSUPPORTED", "VERIFIED",
   "Native TRIL-Nexus has no active automata-learning capability: the native VM (nexus015g) provides no membership/equivalence query loop, observation table, or active-learning mechanism. All Phase 10 learning is AALpy's (external); TRIL incremental contribution to autonomous model learning is absent.",
   ['repo/tril-nexus-phase6/nexus015g.py'], "capability absent in native TRIL (code inspection)",
   "absence in nexus015g established; integrated-architecture absence asserted from Phase 6 responsibility map")
ev("P10-E7", "BLOCKED", "VERIFIED",
   "Symbolic Alchemy (dm_alchemy) and XLand-MiniGrid (xland-minigrid) are not on PyPI (No matching distribution); source builds need DeepMind dm-env/dm-tree stack and JAX respectively. MiniGrid 3.4.0 runs (Gymnasium smoke test passed) but is a partially-observable visual RL env unsuited to discrete active automata learning without a disallowed task-specific adapter. Selected environment: AALpy established benchmark SULs.",
   ['experiment/PHASE10-ACTIVE-LEARNING-R1/phase10_env_probe.json'],
   "environment availability (external packages)",
   "blockers recorded, not reconstructed; MiniGrid fit judged, not exhaustively tested")
ev("P10-E8", "NOT_RUN", "UNKNOWN",
   "Config E (active learning combined with cvc5/Stitch/competency library) and Config F (with vs without TRIL) were not run: representation mismatch (finite-state models vs typed procedure terms) and no demonstrated gap make forced integration unjustified per the 'do not force components' constraint.",
   ['PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md'],
   "assessment (orchestration)",
   "non-promotable (UNKNOWN provenance); a concrete gap must be demonstrated first")

with open(os.path.join(RES, 'phase10-evidence.jsonl'), 'w') as f:
    for e in E:
        f.write(json.dumps(e) + "\n")

print("WROTE", os.path.join(RES, 'phase10-results.json'))
print("WROTE", os.path.join(RES, 'phase10-evidence.jsonl'), f"({len(E)} evidence lines)")
print("artifact hashes:", len(results['artifact_hashes']))
