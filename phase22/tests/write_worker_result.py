#!/usr/bin/env python3
"""Write the sanitized phase22 worker-result export to $env:MAILBOX_JOB_RESULT_PATH
exactly, with jobId = $env:MAILBOX_JOB_ID (string), summary <= 180 chars (stricter
actual limit found in the worker harness validator), bounded fields, and no
local machine/sensitive info. Then validate the exact written file against both
the phase20 worker-result validator and the harness mailbox validator (read-only,
worker not modified)."""
import json
import os
import subprocess
import sys

path = os.environ["MAILBOX_JOB_RESULT_PATH"]
job_id = os.environ["MAILBOX_JOB_ID"]

summary = ("Phase22: M1 review PASS (re-run 18/0/2, adversarial 8/0/3/1, gap A3); "
           "pilot 5 seeds: cold 0/20, staged/shuffled 20/20; reload 10/10; Tier5 NOT_RUN.")
assert len(summary) <= 180, len(summary)

doc = {
    "schemaVersion": 1,
    "status": "completed_with_findings",
    "summary": summary,
    "findings": [
        {"id": "A3-budget-enforcement",
         "expected": "all declared per-event budget keys produce resource_exhausted when exceeded",
         "actual": "max_hrl_calls/max_wall_seconds/max_steps/max_candidate_evaluations never checked; responses still claim ENFORCED",
         "reproduction": "observe with before/after inventories and max_hrl_calls=0 returned completed with hrl_calls_delta=2",
         "evidence": "phase22 adversarial test A3, results/phase22-adversarial-results.json",
         "recommendedAction": "enforce remaining budget keys or narrow budget_enforcement_status in a future M1 revision"},
        {"id": "review-gate-pass",
         "expected": "Tier-4 lifecycle claims independently reproducible",
         "actual": "re-run 18 pass/0 fail/2 not_run; tril-state-v1 independently recomputed from raw bytes matches; cold reload fail-closed and persistent",
         "reproduction": "phase22 Run-Phase22.ps1 sections A-C",
         "evidence": "phase22/results/phase22-results.json, phase22-adversarial-results.json",
         "recommendedAction": "publish Tier-4 evidence package for joint review; Tier-5 only under separate authorization"},
        {"id": "native-pilot",
         "expected": "cold vs observation-trained arms on held-out structured queries, 5 seeds",
         "actual": "cold 0/20 H1 correct (all abstain); staged 20/20; shuffled 20/20; abstain-met 10/10; classical control identical; cold-process reload 10/10 state match",
         "reproduction": "phase22/tests/run_native_learning.py",
         "evidence": "phase22/results/phase22-learning-results.json, phase22-evidence.jsonl",
         "recommendedAction": "no HRL-superiority or general-learning claim; report as Tier-4 lifecycle evidence on public dev fixtures"}
    ],
    "verification": {"testsPassed": 26, "testsFailed": 0, "testsSkipped": 3},
    "artifacts": [
        {"name": "PHASE22-M1-REVIEW-AND-NATIVE-LEARNING.md", "description": "phase22 review + experiment report"},
        {"name": "phase22-results.json", "description": "combined machine-readable summary"},
        {"name": "phase22-evidence.jsonl", "description": "per-item experiment outcomes"},
        {"name": "phase22-protocol.json", "description": "frozen protocol with fixture/gold hashes"}
    ],
    "decisionRequired": "joint review of Tier-4 evidence package; Tier-5 exam needs separate authorization",
    "jobId": job_id,
}
assert isinstance(doc["jobId"], str) and doc["jobId"] == job_id
with open(path, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, indent=1)
print("wrote", path, "summary_len", len(summary), "jobId", doc["jobId"])

# validate the exact written file against both validators (read-only)
r1 = subprocess.run([sys.executable, r'<eval-workspace>\phase20\tests\validate_worker_result.py', path],
                    capture_output=True, text=True)
print("phase20 validator:", r1.stdout.strip(), "exit", r1.returncode)
r2 = subprocess.run([sys.executable, r'<eval-workspace>\experiment\INDEPENDENT-NATIVE-HRL-CAUSAL-R3\harness\validate_mailbox.py'],
                    capture_output=True, text=True)
print("harness validator:\n", r2.stdout.strip(), "exit", r2.returncode)
sys.exit(0 if r1.returncode == 0 else 1)
