import sys, time
from pathlib import Path
REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
t0 = time.perf_counter()
try:
    import nexus039_frontier_core as F
    print("import ok (%.1fs)" % (time.perf_counter() - t0))
    t0 = time.perf_counter()
    eng = F.FrozenFrontierEngine(device="cpu", checkpoints=REPO / "runs")
    print("engine loaded (%.1fs), threshold=%s unreach=%s abstain=%s" % (
        time.perf_counter() - t0, eng.threshold, eng.unreach, eng.abstain))
    # tiny graph: A->B->C, ask distance A->C (expect 2), A->A (0), C->A (unreach=16)
    edges = (("A", "B"), ("B", "C"))
    pairs = [("A", "C"), ("A", "A"), ("C", "A"), ("A", "B")]
    t0 = time.perf_counter()
    d = eng.distances(edges, pairs, size=6, case_id="phase7a-smoke")
    print("distances:", d, "(%.2fs), controller calls=%d" % (time.perf_counter() - t0, eng.calls))
    print("EXPECT A->C=2, A->A=0, C->A=16(unreach), A->B=1")
except Exception as e:
    import traceback; traceback.print_exc()
    print("FAILED:", e)
