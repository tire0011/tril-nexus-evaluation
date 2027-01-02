#!/usr/bin/env python3
"""Validate a phase20 worker-result export against the current worker result
schema (mailbox schemaVersion 1, as used by the approved mailbox worker; see
phase19 review section 4 and experiment/.../harness/validate_mailbox.py).

The prior structured job-result export failed with type_error at `jobId`:
the schema requires `jobId` to be a STRING when present (the failed export
carried a non-string). This validator checks root keys, types, finding fields,
verification counters and artifact entries strictly, and is run locally on the
sanitized phase20 result. It does not modify any worker source or config.
"""
import json
import os
import sys

ROOT_ALLOWED = ["schemaVersion", "status", "summary", "findings", "verification",
                "artifacts", "decisionRequired", "jobId"]
FINDING_ALLOWED = ["id", "expected", "actual", "reproduction", "evidence",
                   "hypotheses", "rootCause", "causeConfidence", "attemptedFixes",
                   "recommendedAction"]


def validate(path):
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    errors = []
    if not isinstance(d, dict):
        return ["root not object"]
    extra = [k for k in d if k not in ROOT_ALLOWED]
    if extra:
        errors.append("extra root keys: %s" % extra)
    if not isinstance(d.get("schemaVersion"), int) or d.get("schemaVersion") != 1:
        errors.append("schemaVersion must be int 1")
    if not isinstance(d.get("status"), str):
        errors.append("status must be string")
    if not isinstance(d.get("summary"), str):
        errors.append("summary must be string")
    if "jobId" in d and not isinstance(d["jobId"], str):
        errors.append("type_error at jobId: must be string when present")
    if "decisionRequired" in d and not isinstance(d["decisionRequired"], (str, bool)) and d["decisionRequired"] is not None:
        errors.append("decisionRequired must be string/bool/null")
    f = d.get("findings")
    if not isinstance(f, list):
        errors.append("findings must be list")
    else:
        for i, x in enumerate(f):
            if not isinstance(x, dict) or any(k not in FINDING_ALLOWED for k in x):
                errors.append("finding[%d] has disallowed/missing fields" % i)
            if isinstance(x, dict) and not isinstance(x.get("id"), str):
                errors.append("finding[%d].id must be string" % i)
    v = d.get("verification")
    if not (isinstance(v, dict) and sorted(v) == ["testsFailed", "testsPassed", "testsSkipped"]
            and all(isinstance(x, int) and not isinstance(x, bool) for x in v.values())):
        errors.append("verification must be {testsPassed,testsFailed,testsSkipped} ints")
    a = d.get("artifacts")
    if not isinstance(a, list):
        errors.append("artifacts must be list")
    else:
        for x in a:
            if not (isinstance(x, dict) and sorted(x) == ["description", "name"]
                    and "/" not in x["name"] and "\\" not in x["name"]):
                errors.append("artifact entry malformed: %r" % x)
    return errors


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "results", "worker-result.json")
    errs = validate(path)
    print("worker-result", os.path.basename(path), "errors:", errs if errs else "NONE")
    sys.exit(1 if errs else 0)
