#!/usr/bin/env python3
"""Build phase22/results/phase22-results.json (combined review+learning summary)."""
import json

base = r'<eval-workspace>\phase22'
adv = json.load(open(base + r'\results\phase22-adversarial-results.json'))
learn = json.load(open(base + r'\results\phase22-learning-results.json'))
compat = json.load(open(base + r'\phase21-prior-artifacts\phase21-compat-results.json'))
p21 = json.load(open(base + r'\phase21-prior-artifacts\phase21-results-original.json'))

doc = {
    "phase": "PHASE22-M1-REVIEW-AND-NATIVE-LEARNING",
    "date_utc": "2027-01-02",
    "cwd": "<eval-workspace>",
    "branch": "feature/m1-native-educational-adapter",
    "adapter_commit": "35df5e8ab0ec80e53499e4a99c648ff8e41ba86e",
    "contract_base": "8b16ca157218c6e1a5d3c593f5cf97f295e971a1",
    "native_baseline": "5334647cba1ce42146328754347ecf628b49901b (verified unchanged)",
    "pushed": False,
    "review": {
        "phase21_compat_rerun": {"exit": 0, "counts": compat.get("counts")},
        "phase21_tier4_rerun": {"exit": 0, "counts": p21["counts"]},
        "not_run": [
            {"id": "T4-19", "reason": "Tier-5 independent cognitive exam requires separate authorization; no sealed items used"},
            {"id": "T4-20", "reason": "autonomous reconsideration declared unsupported by design; manual retraction only"}
        ],
        "adversarial": {"counts": adv["counts"], "tests": adv["tests"]},
        "gaps": [
            {"id": "A3", "severity": "medium", "issue": "max_hrl_calls/max_wall_seconds/max_steps/max_candidate_evaluations never enforced though budget_enforcement_status=ENFORCED is claimed"},
            {"id": "A9", "severity": "low", "issue": "feedback public_evidence_refs counted consumed without native routing (admin.ledger_only)"},
            {"id": "A10", "severity": "low", "issue": "budget counters in-memory only; restart after cold reload (consistent with per-event contract text)"},
            {"id": "A4-note", "severity": "low", "issue": "op_query internal before/after check is vacuous (computed pre-routing); read-only verified externally via inspect"},
            {"id": "A2-note", "severity": "low", "issue": "_load_ledger silently ignores corrupt on-disk ledger (misleading comment); mitigated by in-memory replay + reset-required + save heals"}
        ],
        "unavailable": [{"id": "A5", "reason": "symlink creation not permitted (WinError 1314); is_symlink fail-closed branch verified by inspection only"}],
        "gate_decision": "PASS - no critical integrity issue; proceed to Tier-4 functional experiments; Tier-5 NOT entered"
    },
    "native_learning": {
        "protocol": learn["protocol"],
        "per_arm_per_query": learn["summary"]["per_arm_per_query"],
        "classical_control_armD": learn["summary"]["classical_control_armD"],
        "cold_reload": learn["summary"]["cold_reload"],
        "totals": {
            "arm-A": {"h1_correct": "0/20", "abstain_met": "10/10"},
            "arm-B": {"h1_correct": "20/20", "abstain_met": "10/10", "cold_reload": "5/5 state match, 0 outcome changes"},
            "arm-C": {"h1_correct": "20/20", "abstain_met": "10/10", "cold_reload": "5/5 state match, 0 outcome changes"},
            "wrong": 0, "false_accept": 0, "protocol_error": 0, "resource_exhausted": 0,
            "queries_total": 90, "seeds": 5
        },
        "hrl_calls_per_observe_event": 12,
        "selected_schemas_per_educated_run": 1,
        "wall_seconds_per_run": {"arm-A": "~2.8", "arm-B": "5.8-6.2", "arm-C": "5.8-6.1"},
        "claims": "no general learning, no HRL superiority (classical control identical), no capability promotion; Tier-4 lifecycle evidence on public dev fixtures only"
    }
}
with open(base + r'\results\phase22-results.json', 'w', encoding='utf-8') as fh:
    json.dump(doc, fh, indent=1)
print('written phase22-results.json', len(json.dumps(doc)), 'bytes')
