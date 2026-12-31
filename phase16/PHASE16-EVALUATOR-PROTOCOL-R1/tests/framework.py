"""Minimal test framework: registers tests, runs them with timing, records
PASS/FAIL/NOT_RUN into machine-readable results. Standard library only."""

import json
import os
import time
import traceback

TESTS = []


class NotRun(Exception):
    """Marks a test NOT_RUN (e.g. native integration awaiting owner approval)."""


def test(name, group="general"):
    def deco(fn):
        TESTS.append({"name": name, "group": group, "fn": fn})
        return fn
    return deco


def run_all(out_dir):
    results = []
    for t in TESTS:
        entry = {"group": t["group"], "name": t["name"], "status": None,
                 "detail": "", "seconds": 0.0}
        start = time.perf_counter()
        try:
            t["fn"]()
            entry["status"] = "PASS"
        except NotRun as nr:
            entry["status"] = "NOT_RUN"
            entry["detail"] = str(nr)
        except Exception as exc:
            entry["status"] = "FAIL"
            entry["detail"] = "%s: %s" % (type(exc).__name__, exc)
            entry["traceback"] = traceback.format_exc(limit=6)
        entry["seconds"] = round(time.perf_counter() - start, 4)
        results.append(entry)
        print("%-8s %-9s %-52s %.3fs %s" % (
            entry["group"], entry["status"], entry["name"], entry["seconds"],
            entry["detail"][:120]))
    os.makedirs(out_dir, exist_ok=True)
    counts = {"PASS": 0, "FAIL": 0, "NOT_RUN": 0}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    out = {
        "experiment": "PHASE16-EVALUATOR-PROTOCOL-R1",
        "scope": "Evaluator-side protocol infrastructure + functional integration tests "
                 "with a TEST-ONLY fixture learner subprocess. Protocol mechanics only; "
                 "no native learner implementation, no inference, no training, no claims "
                 "of native learning. Native integration tests are NOT_RUN pending owner "
                 "approval/adapter.",
        "counts": {"pass": counts["PASS"], "fail": counts["FAIL"],
                   "not_run": counts["NOT_RUN"], "total": len(results)},
        "results": results,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    with open(os.path.join(out_dir, "evidence.jsonl"), "w", encoding="utf-8") as fh:
        for r in results:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    return out
