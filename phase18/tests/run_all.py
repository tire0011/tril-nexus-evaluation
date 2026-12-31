#!/usr/bin/env python3
"""PHASE18-R1R1-EVALUATOR-CONFORMANCE test runner.

Reuses the Phase 16 test framework (tests/framework.py imported via sys.path)
and the Phase 16 evalproto utilities; adds R1R1-candidate schema conformance,
subprocess protocol/lifecycle/custody tests against the PUBLIC NON-COGNITIVE
stub, and scorer tests on public simulated traces. Writes machine-readable
results + evidence + SHA-256 manifest; exits non-zero on any FAIL.

Scope: evaluator-side only. R1R1 candidate is PENDING JOINT APPROVAL
(provisional lifecycle policies labeled unapproved). No native TRIL code,
models, sealed exams or owner-only experiments are touched; no cognition or
answer generation is implemented. Native integration tests are NOT_RUN.

Run:  python tests/run_all.py     (from phase18/)
"""

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
# reuse the Phase 16 runner framework unchanged
sys.path.insert(0, os.path.normpath(os.path.join(
    ROOT, "..", "phase16", "PHASE16-EVALUATOR-PROTOCOL-R1", "tests")))

import framework  # noqa: E402  (Phase 16 runner, reused)
import test_schema_conformance  # noqa: E402,F401
import test_protocol_r1r1  # noqa: E402,F401
import test_lifecycle_r1r1  # noqa: E402,F401
import test_scorer  # noqa: E402,F401

OUT = os.path.join(ROOT, "results")


def main():
    print("PHASE18-R1R1-EVALUATOR-CONFORMANCE - evaluator-side R1R1 candidate conformance tests")
    print("Scope: pinned upstream 5334647c schemas/fixtures (read-only) + PUBLIC NON-COGNITIVE")
    print("stub subprocess. Joint approval PENDING; provisional lifecycle policies UNAPPROVED.")
    print("No native implementation/inference/training; native tests NOT_RUN.\n")
    out = framework.run_all(OUT)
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
