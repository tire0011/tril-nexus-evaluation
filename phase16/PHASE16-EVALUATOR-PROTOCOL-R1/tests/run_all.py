#!/usr/bin/env python3
"""PHASE16-EVALUATOR-PROTOCOL-R1 test runner.

Runs all protocol/custody/lifecycle/scheduler/accounting tests against REAL
fixture-learner subprocesses (test-only endpoints), writes machine-readable
results + evidence + SHA-256 manifest, exits non-zero on any FAIL.

Run:  python tests/run_all.py     (from the experiment root)
"""

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import framework  # noqa: E402
import test_protocol  # noqa: E402,F401
import test_custody_lifecycle  # noqa: E402,F401
import test_scheduler  # noqa: E402,F401

OUT = os.path.join(ROOT, "results")


def main():
    print("PHASE16-EVALUATOR-PROTOCOL-R1 - evaluator protocol integration tests")
    print("Scope: TEST-ONLY fixture learner subprocess; protocol mechanics only;")
    print("no native implementation/inference/training; native tests NOT_RUN.\n")
    out = framework.run_all(OUT)
    # SHA-256 manifest of produced result files
    manifest_path = os.path.join(OUT, "SHA256SUMS.txt")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        for f in sorted(os.listdir(OUT)):
            if f == "SHA256SUMS.txt":
                continue
            p = os.path.join(OUT, f)
            if os.path.isfile(p):
                h = hashlib.sha256()
                with open(p, "rb") as rf:
                    for chunk in iter(lambda: rf.read(65536), b""):
                        h.update(chunk)
                fh.write("%s  %s\n" % (h.hexdigest(), f))
    c = out["counts"]
    print("\nTOTAL: %d pass, %d fail, %d not_run of %d" % (
        c["pass"], c["fail"], c["not_run"], c["total"]))
    print("results: %s" % os.path.join("results", "results.json"))
    return 1 if c["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
