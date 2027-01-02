#!/usr/bin/env python3
"""Write the phase23 structured worker result to MAILBOX_JOB_RESULT_PATH
(atomically, UTF-8) using ONLY the status enum of the actual installed worker
validator (mailbox_client/job_result.py: success/partial/blocked/failed/
cancelled/unknown, lowercase), then validate the exact written file with
validate_result(doc, job_id=MAILBOX_JOB_ID) from that same read-only module."""
import json
import os
import sys

sys.path.insert(0, r"D:\repos\agent-lab-mailbox")
from mailbox_client.job_result import validate_result  # noqa: E402  (read-only use)

path = os.environ["MAILBOX_JOB_RESULT_PATH"]
job_id = os.environ["MAILBOX_JOB_ID"]

summary = ("Phase23: A3 reproduced on R1 (5/5), fixed in NEXUS-172-M1-R2 "
           "(18/18 pass); Tier4 18/0/2; hard learning H2/H3/H4: 15/15, 0 false accepts.")
assert len(summary) <= 180, len(summary)

doc = {
    "schemaVersion": 1,
    "jobId": job_id,
    "status": "success",
    "summary": summary,
    "verification": {"testsPassed": 44, "testsFailed": 0, "testsSkipped": 3},
    "artifacts": [
        {"name": "PHASE23-RESOURCE-ENFORCEMENT-AND-HARD-LEARNING.md",
         "description": "phase23 report: A3 fix in NEXUS-172-M1-R2 + hard learning results"},
        {"name": "phase23-results.json", "description": "combined machine-readable summary"},
        {"name": "phase23-enforcement-r2.json", "description": "R2 budget matrix 18 pass"},
        {"name": "phase23-enforcement-r1.json", "description": "R1 before-fix defects 10 fail"},
        {"name": "phase23-hard-learning-results.json", "description": "H2/H3/H4 5-seed outcomes"},
        {"name": "phase23-protocol.json", "description": "frozen protocol, seeds, custody"},
    ],
}

tmp = path + ".tmp"
with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
    json.dump(doc, fh, indent=1, ensure_ascii=True)
    fh.write("\n")
os.replace(tmp, path)

with open(path, encoding="utf-8") as fh:
    written = json.load(fh)
norm = validate_result(written, job_id=job_id)
print("wrote", path, "summary_len", len(summary))
print("validate_result OK: status=%s jobId=%s artifacts=%d"
      % (norm["status"], norm["jobId"], len(norm["artifacts"])))
