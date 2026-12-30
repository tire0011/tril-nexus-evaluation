"""Phase 6 - Scalability probe of the native nexus015g competency store (mem).

Distinguishes ACTUAL acquired competencies (imported procedure ASTs) from raw
storage. Grows an isolated native VM memory with independently-generated
procedures and measures:
  - persistent storage growth (bytes per procedure)
  - retrieval latency (dict lookup + VM execution of a stored procedure)
  - acquisition latency (import_def of one more procedure)
  - retention (earliest procedure still executes correctly at each scale)
  - reload time (JSON deserialize + re-verify)

All procedures are independently generated for this evaluation. Read-only w.r.t.
upstream. No external LLM.

Usage:
  python -B phase6_scalability_probe.py --repo <repo> --out <outdir> [--sizes 10 100 1000 10000]
"""
import argparse, json, sys, time, hashlib, statistics
from pathlib import Path

# Independent procedure template: chain_N n := match n with | O => O | S k => S (chain_{N-1} k)
# We generate a family of distinct recursive procedures of increasing depth so that
# each is a genuine, separately-stored competency with real AST content.

def make_proc_source(idx):
    # Each procedure: peel<idx> n acc := match n with | O => acc | S k => S (peel<idx> k acc)
    # distinct name + distinct body constant to make ASTs unique
    name = "peel%04d" % idx
    c = idx % 3  # small variation in body structure
    if c == 0:
        body = " match n with | O => acc | S k => S (peel%04d k acc) end." % idx
    elif c == 1:
        body = " match n with | O => acc | S k => peel%04d k (S acc) end." % idx
    else:
        body = " match n with | O => S acc | S k => peel%04d k acc end." % idx
    return "Fixpoint %s n acc :=%s" % (name, body)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def percentile(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def run(repo, out, sizes):
    sys.path.insert(0, str(repo))
    import nexus015g as G

    results = {"phase": "PHASE6-SCALABILITY", "repo": str(repo),
               "commit": None, "sizes": [], "note": (
                   "Actual acquired competencies (imported recursive procedure ASTs) in an "
                   "isolated native VM memory. NOT synthetic definitions and NOT raw episodic "
                   "memories. Measures exact-key/dict retrieval + VM execution scalability.")}
    try:
        import subprocess as sp
        results["commit"] = sp.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    except Exception as e:
        results["commit"] = "unavailable: %s" % e

    # Build one combined source document containing all procedures so import_def can
    # resolve them from a single trusted fixture (mirrors how Library indexes a source).
    max_n = max(sizes)
    all_source = "\n".join(make_proc_source(i) for i in range(max_n))

    for n in sizes:
        lib = G.Library(None, all_source)
        mem = {}
        sel = G.Selector()
        lib.open("phase6-scalability")

        # --- acquisition latency: import n procedures, time each ---
        acq_times = []
        t_start = time.perf_counter()
        for i in range(n):
            name = "peel%04d" % i
            t0 = time.perf_counter()
            lib.import_def(name, mem)
            acq_times.append(time.perf_counter() - t0)
        total_acq = time.perf_counter() - t_start

        # --- storage growth ---
        serializable = {k: {"params": v["params"], "ast": v["ast"],
                            "dependencies": v.get("dependencies", [])}
                        for k, v in mem.items()}
        blob = json.dumps(serializable)
        mem_bytes = len(blob.encode("utf-8"))

        # --- retrieval + execution latency: run earliest, middle, latest procedure ---
        vm = G.VM(mem, sel, 1000000, 20)
        retr_times = []
        exec_ok = {}
        probe_names = [("peel%04d" % 0), ("peel%04d" % (n // 2)), ("peel%04d" % (n - 1))]
        for name in probe_names:
            if name not in mem:
                continue
            for _ in range(20):
                t0 = time.perf_counter()
                v, steps = vm.run(("call", name, [("num", 3), ("num", 0)]))
                retr_times.append(time.perf_counter() - t0)
            exec_ok[name] = v

        # retention: earliest procedure (peel0000) still correct?
        # peel0000 body (c=0): peel n acc = n + acc (S-count). peel0000 3 0 = 3.
        retention_ok = exec_ok.get("peel0000") == 3

        # --- reload time ---
        t0 = time.perf_counter()
        reloaded = json.loads(blob)
        reload_s = time.perf_counter() - t0
        # re-verify after reload
        vm2 = G.VM(reloaded, G.Selector(), 1000000, 20)
        v2, _ = vm2.run(("call", "peel0000", [("num", 3), ("num", 0)]))
        reload_ok = (v2 == 3)

        entry = {
            "n_procedures": n,
            "mem_bytes": mem_bytes,
            "bytes_per_procedure": round(mem_bytes / max(n, 1), 1),
            "acquisition": {
                "total_s": round(total_acq, 4),
                "per_proc_p50_ms": round(percentile(acq_times, 0.50) * 1000, 4),
                "per_proc_p95_ms": round(percentile(acq_times, 0.95) * 1000, 4),
                "per_proc_p99_ms": round(percentile(acq_times, 0.99) * 1000, 4),
                "per_proc_mean_ms": round(statistics.mean(acq_times) * 1000, 4),
            },
            "retrieval_exec": {
                "p50_ms": round(percentile(retr_times, 0.50) * 1000, 4),
                "p95_ms": round(percentile(retr_times, 0.95) * 1000, 4),
                "p99_ms": round(percentile(retr_times, 0.99) * 1000, 4),
                "samples": len(retr_times),
            },
            "reload_s": round(reload_s, 4),
            "retention_earliest_ok": retention_ok,
            "reload_reverify_ok": reload_ok,
            "probe_outputs": exec_ok,
        }
        results["sizes"].append(entry)
        print("N=%-6d bytes=%-8d acq_p50=%.4fms retr_p50=%.4fms reload=%.4fs retain=%s reload_ok=%s" % (
            n, mem_bytes, entry["acquisition"]["per_proc_p50_ms"],
            entry["retrieval_exec"]["p50_ms"], reload_s, retention_ok, reload_ok))

    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sizes", type=int, nargs="+", default=[10, 100, 1000, 10000])
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    res = run(a.repo, a.out, a.sizes)
    res["seconds"] = round(time.perf_counter() - t0, 3)
    outp = a.out / "phase6-scalability-probe-results.json"
    outp.write_text(json.dumps(res, indent=2))
    print("WROTE", outp)


if __name__ == "__main__":
    main()
