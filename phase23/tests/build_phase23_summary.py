#!/usr/bin/env python3
"""Build phase23 protocol freeze record + combined machine-readable summary."""
import hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results")
PROTO = os.path.join(ROOT, "protocol")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(65536), b""):
            h.update(c)
    return h.hexdigest()


tests = sorted(t for t in os.listdir(os.path.join(ROOT, "tests"))
               if t.endswith(".py"))
proto = {
    "phase": "PHASE23",
    "frozen_before_runtime": True,
    "seeds_hard_learning": [20270201, 20270202, 20270203, 20270204, 20270205],
    "seeds_enforcement": [20270301],
    "adapter_under_test": "NEXUS-172-M1-R2 (phase21/upstream-r2r2r1/NEXUS-172-M1-R2)",
    "adapter_before_fix": "NEXUS-172-M1-R1 @ 35df5e8a (preserved, used for A3 reproduction)",
    "contract": "NEXUS-170-DESIGN-B-R2R2-R1 @ 8b16ca157218c6e1a5d3c593f5cf97f295e971a1",
    "native_base": "5334647cba1ce42146328754347ecf628b49901b",
    "gold_custody": "evaluator-only gold rules live in phase23/tests/run_hard_learning.py "
                    "(this evaluator process); never sent in any learner-visible request; "
                    "no sealed upstream exam/key read",
    "test_file_sha256": {t: sha(os.path.join(ROOT, "tests", t)) for t in tests},
}
with open(os.path.join(PROTO, "phase23-protocol.json"), "w", encoding="utf-8") as fh:
    json.dump(proto, fh, indent=1)

def load(name):
    with open(os.path.join(OUT, name), encoding="utf-8") as fh:
        return json.load(fh)

repro = load("phase23-repro-a3-before.json")
enf_r1 = load("phase23-enforcement-r1.json")
enf_r2 = load("phase23-enforcement-r2.json")
hard = load("phase23-hard-learning-results.json")

summary = {
    "phase": "PHASE23-RESOURCE-ENFORCEMENT-AND-HARD-LEARNING",
    "date_utc": "2027-01-02",
    "authorization": "https://github.com/DragOOneD01/TRIL-Nexus/discussions/6#discussioncomment-20992427",
    "contract": "8b16ca157218c6e1a5d3c593f5cf97f295e971a1",
    "native_base": "5334647cba1ce42146328754347ecf628b49901b",
    "p1_a3_reproduction_r1": {"reproduced_gaps": repro["reproduced"], "of": len(repro["findings"])},
    "p1_enforcement_r1_before": enf_r1["counts"],
    "p1_enforcement_r2_after": enf_r2["counts"],
    "p1_adapter": "NEXUS-172-M1-R2 (new versioned dir; R1 @ 35df5e8a preserved untouched)",
    "reruns": {
        "phase21_compat": {"pass": 13, "fail": 0, "unavailable": 1},
        "phase21_tier4_after_commit": {"pass": 18, "fail": 0, "not_run": 2,
                                       "log": "phase23-rerun-tier4.log"},
        "phase22_adversarial": {"pass": 8, "fail": 0, "gap": 3, "unavailable": 1},
        "phase22_learning_rerun": "intermittent WinError 5 on save (environmental); "
                                   "original phase22 results preserved + backed up",
    },
    "p2_hard_learning": {
        "seeds": hard["seeds"],
        "edu": hard["edu"], "cold": hard["cold"], "cold_reload": hard["cold_reload"],
        "h3_ambiguous": hard["h3_ambiguous_obs"],
        "h3_conflict": hard["h3_conflict_obs"],
        "h4_after_conflict": hard["h4_after_conflict"],
        "h4_after_feedback": hard["h4_after_feedback"],
        "h4_restore": hard["h4_restore_obs"],
        "reload_status": hard["reload_status"],
    },
    "claims": "Tier-4 lifecycle + bounded native acquisition on public dev fixtures only; "
              "no HRL-superiority, no general-learning, no Tier-5, no capability promotion",
}
with open(os.path.join(OUT, "phase23-results.json"), "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=1)
print("wrote phase23-results.json and protocol/phase23-protocol.json")
