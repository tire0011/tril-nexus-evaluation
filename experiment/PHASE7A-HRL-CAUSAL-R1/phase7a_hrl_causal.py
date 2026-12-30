"""Phase 7A Task 3 - Causal contribution of the learned HRL Frontier vs classical algorithms.

Central question: does the native learned FrozenFrontierEngine provide a measurable
advantage over classical BFS / deterministic heuristics / random control?

Design principles (answer-free, fair):
- Graph fixtures are generated independently (seeded RNG); ground-truth shortest-path
  distances come from an INDEPENDENT BFS oracle, never encoded into graph topology.
- All mechanisms receive the SAME edge list (equivalent information).
- Mechanisms: A=Frontier(learned), B=BFS(classical oracle), C=trivial deterministic
  heuristic (direct-edge/common-neighbor lookup, NOT full BFS), D=random control.
- No expected winner is encoded into graph construction; no evaluator answer is exposed
  through input construction.

Read-only w.r.t. upstream; frozen checkpoints; no training; no external LLM; CPU.

Usage:
  python -B phase7a_hrl_causal.py --repo <clone-with-checkpoints> --out <outdir> [--graphs-per-cell N] [--seed S]
"""
import argparse, json, sys, time, random, statistics, hashlib
from pathlib import Path
from collections import deque

SYMS = tuple("ABCDEFGHIJKLMNOP")  # Frontier capacity: 16 nodes
UNREACH = 16
ABSTAIN = -1


# ---------------- independent classical oracles ----------------
def bfs_distances(n, nodes, edges, sources=None):
    """Independent BFS shortest-path oracle. Returns dict[(s,g)] = int or None."""
    adj = {u: [] for u in nodes}
    for a, b in edges:
        adj[a].append(b)
    out = {}
    srcs = sources if sources is not None else nodes
    for s in srcs:
        dist = {s: 0}
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    dq.append(v)
        for g in nodes:
            out[(s, g)] = dist.get(g, None)
    return out


def heuristic_distances(n, nodes, edges):
    """Trivial deterministic heuristic (NOT full BFS): direct edge=1, else common
    neighbor=2, else unreachable. A deliberately weak classical reference."""
    adj = {u: set() for u in nodes}
    for a, b in edges:
        adj[a].add(b)
    out = {}
    for s in nodes:
        for g in nodes:
            if s == g:
                out[(s, g)] = 0
            elif g in adj[s]:
                out[(s, g)] = 1
            elif any(g in adj[m] for m in adj[s]):
                out[(s, g)] = 2
            else:
                out[(s, g)] = None
    return out


# ---------------- answer-free graph generators ----------------
def gen_random(rng, n, p):
    nodes = list(SYMS[:n])
    edges = [(a, b) for a in nodes for b in nodes if a != b and rng.random() < p]
    return nodes, tuple(sorted(set(edges)))


def gen_chain(rng, n):
    nodes = list(SYMS[:n])
    return nodes, tuple((nodes[i], nodes[i + 1]) for i in range(n - 1))


def gen_cycle(rng, n):
    nodes = list(SYMS[:n])
    e = [(nodes[i], nodes[(i + 1) % n]) for i in range(n)]
    return nodes, tuple(e)


def gen_tree(rng, n):
    nodes = list(SYMS[:n])
    e = []
    for i in range(1, n):
        parent = nodes[rng.randrange(0, i)]
        e.append((parent, nodes[i]))
    return nodes, tuple(e)


def gen_disconnected(rng, n):
    """Two components: first half chain, second half chain; no cross edges."""
    nodes = list(SYMS[:n])
    half = n // 2
    e = [(nodes[i], nodes[i + 1]) for i in range(half - 1)]
    e += [(nodes[i], nodes[i + 1]) for i in range(half, n - 1)]
    return nodes, tuple(e)


def gen_star(rng, n):
    nodes = list(SYMS[:n])
    center = nodes[0]
    return nodes, tuple((center, v) for v in nodes[1:]) + tuple((v, center) for v in nodes[1:])


GENERATORS = {
    "random_sparse": lambda r, n: gen_random(r, n, 0.15),
    "random_medium": lambda r, n: gen_random(r, n, 0.30),
    "random_dense": lambda r, n: gen_random(r, n, 0.55),
    "chain": gen_chain,
    "cycle": gen_cycle,
    "tree": gen_tree,
    "disconnected": gen_disconnected,
    "star": gen_star,
}


def permute_nodes(rng, nodes, edges):
    """Relabel nodes via a random permutation of the SAME symbol set (label permutation)."""
    perm = list(nodes)
    rng.shuffle(perm)
    mapping = dict(zip(nodes, perm))
    new_edges = tuple(sorted(set((mapping[a], mapping[b]) for a, b in edges)))
    return list(perm), new_edges, mapping


def add_irrelevant(rng, nodes, edges, n_total):
    """Add ISOLATED nodes only (no edges to/from them, no new edges among originals) so the
    ground-truth distances among original nodes are mathematically unchanged. Note: adding
    nodes forces a larger `size` (padding) parameter, which changes the input encoding —
    this confound is reported explicitly rather than hidden."""
    extra = [s for s in SYMS if s not in nodes][: max(0, n_total - len(nodes))]
    all_nodes = list(nodes) + extra
    return all_nodes, tuple(edges)  # edges unchanged; extra nodes are isolated


def add_redundant_shortcut(rng, nodes, edges, bfs):
    """Add ONE edge (a,b) that does NOT change any shortest-path distance (b already
    reachable from a in <=1 step is a no-op; we pick a pair whose distance is unchanged).
    Keeps nodes and size identical -> clean robustness probe with fixed ground truth."""
    nodes = list(nodes)
    e = set(edges)
    candidates = [(a, b) for a in nodes for b in nodes if a != b and (a, b) not in e]
    rng.shuffle(candidates)
    for a, b in candidates:
        e2 = set(e); e2.add((a, b))
        bfs2 = bfs_distances(len(nodes), nodes, tuple(e2))
        if all(bfs2[p] == bfs[p] for p in bfs):  # ground truth identical
            return nodes, tuple(sorted(e2)), True
    return nodes, tuple(sorted(e)), False


# ---------------- mechanism wrappers ----------------
class Frontier:
    def __init__(self, engine):
        self.eng = engine
        self.calls = 0

    def distances(self, nodes, edges, pairs, size):
        t0 = time.perf_counter()
        d = self.eng.distances(tuple(sorted(set(edges))), list(pairs), size,
                               case_id="phase7a")
        dt = time.perf_counter() - t0
        self.calls += self.eng.calls
        return d, dt


def run(repo, out, graphs_per_cell, seed):
    sys.path.insert(0, str(repo))
    import nexus039_frontier_core as F

    results = {
        "phase": "PHASE7A-HRL-CAUSAL-R1",
        "repo": str(repo),
        "commit": None,
        "seed": seed,
        "graphs_per_cell": graphs_per_cell,
        "mechanisms": ["frontier_learned", "bfs_oracle", "heuristic_deterministic", "random_control"],
        "note": ("Answer-free fixtures: ground truth from independent BFS oracle; no expected "
                 "winner encoded into graph topology. All mechanisms receive the same edge list."),
        "cells": [],
        "permutation_tests": [],
        "irrelevance_tests": [],
        "scaling": [],
    }
    try:
        import subprocess as sp
        results["commit"] = sp.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    except Exception as e:
        results["commit"] = "unavailable: %s" % e

    t_load = time.perf_counter()
    eng = F.FrozenFrontierEngine(device="cpu", checkpoints=repo / "runs")
    results["engine_load_s"] = round(time.perf_counter() - t_load, 3)
    results["engine"] = {"threshold": list(eng.threshold), "unreach": eng.unreach, "abstain": eng.abstain}
    frontier = Frontier(eng)

    rng = random.Random(seed)
    SIZES = [6, 8, 12, 16]

    def norm_frontier(d):
        """Map Frontier output to comparable form: int distance, None=unreachable, 'ABSTAIN'."""
        if d == ABSTAIN:
            return "ABSTAIN"
        if d == UNREACH or d is None or d <= 0 and d != 0:
            return None if d == UNREACH else d
        return d

    def eval_cell(family, n, gi):
        r = random.Random(seed * 100003 + gi * 17 + n)
        nodes, edges = GENERATORS[family](r, n)
        size = next(s for s in (6, 8, 12, 16) if s >= n)
        pairs = [(a, b) for a in nodes for b in nodes]
        # ground truth (independent oracle)
        t0 = time.perf_counter()
        bfs = bfs_distances(n, nodes, edges)
        bfs_t = time.perf_counter() - t0
        heur = heuristic_distances(n, nodes, edges)
        # frontier
        fdist, f_t = frontier.distances(nodes, edges, pairs, size)
        fmap = dict(zip(pairs, fdist))
        # random control
        rrand = random.Random(seed + gi)
        rand = {p: (rrand.choice([0, 1, 2, 3, None])) for p in pairs}

        # metrics vs BFS ground truth
        def acc(mapping, kind):
            correct = total = abstain = 0
            for p in pairs:
                gt = bfs[p]
                pred = mapping[p]
                total += 1
                if kind == "frontier":
                    if pred == ABSTAIN:
                        abstain += 1
                        continue
                    pv = None if pred == UNREACH else pred
                else:
                    pv = pred
                if pv == gt:
                    correct += 1
            return {"correct": correct, "total": total, "abstain": abstain,
                    "accuracy": round(correct / max(total - abstain, 1), 4) if kind == "frontier" else round(correct / total, 4)}

        cell = {
            "family": family, "n": n, "size": size, "graph_index": gi,
            "n_edges": len(edges),
            "frontier": acc(fmap, "frontier"),
            "bfs_self": {"correct": len(pairs), "total": len(pairs), "accuracy": 1.0},
            "heuristic": acc(heur, "heuristic"),
            "random": acc(rand, "random"),
            "timing": {
                "frontier_s": round(f_t, 4),
                "bfs_s": round(bfs_t, 6),
                "frontier_per_pair_ms": round(1000 * f_t / max(len(pairs), 1), 4),
                "bfs_per_pair_ms": round(1000 * bfs_t / max(len(pairs), 1), 6),
            },
        }
        # frontier-vs-bfs agreement (excluding abstentions)
        agree = sum(1 for p in pairs if fmap[p] != ABSTAIN and (None if fmap[p] == UNREACH else fmap[p]) == bfs[p])
        nonabstain = sum(1 for p in pairs if fmap[p] != ABSTAIN)
        cell["frontier_bfs_agreement"] = round(agree / max(nonabstain, 1), 4)
        cell["frontier_abstain_rate"] = round(1 - nonabstain / len(pairs), 4)
        return cell

    # ---- main cells: families x sizes ----
    gi = 0
    for family in GENERATORS:
        for n in SIZES:
            for rep in range(graphs_per_cell):
                gi += 1
                cell = eval_cell(family, n, gi)
                cell["rep"] = rep
                results["cells"].append(cell)
                print("cell %-16s n=%-2d rep=%d  F_acc=%.3f F_BFS_agr=%.3f F_abst=%.3f  H_acc=%.3f R_acc=%.3f  F_t=%.3fs BFS_t=%.5fs" % (
                    family, n, rep, cell["frontier"]["accuracy"], cell["frontier_bfs_agreement"],
                    cell["frontier_abstain_rate"], cell["heuristic"]["accuracy"],
                    cell["random"]["accuracy"], cell["timing"]["frontier_s"], cell["timing"]["bfs_s"]))

    # ---- permutation invariance ----
    for family in ("random_medium", "chain", "tree"):
        for n in (8, 12):
            r = random.Random(seed + 777 + n)
            nodes, edges = GENERATORS[family](r, n)
            size = next(s for s in (6, 8, 12, 16) if s >= n)
            pairs = [(a, b) for a in nodes for b in nodes]
            base = dict(zip(pairs, frontier.distances(nodes, edges, pairs, size)[0]))
            bfs_base = bfs_distances(n, nodes, edges)
            # permute labels
            pnodes, pedges, mapping = permute_nodes(r, nodes, edges)
            ppairs = [(mapping[a], mapping[b]) for a, b in pairs]
            pdist = dict(zip(ppairs, frontier.distances(pnodes, pedges, ppairs, size)[0]))
            # check: distance(mapping[a],mapping[b]) in permuted == distance(a,b) in base
            invariant = all(pdist[(mapping[a], mapping[b])] == base[(a, b)] for a, b in pairs)
            results["permutation_tests"].append({
                "family": family, "n": n, "label_permutation_invariant": invariant,
                "note": "Frontier distance between relabeled nodes equals original distance"})

    # ---- irrelevance robustness (clean: ground truth held fixed) ----
    for family in ("random_medium", "chain"):
        for n in (8,):
            r = random.Random(seed + 888 + n)
            nodes, edges = GENERATORS[family](r, n)
            size0 = next(s for s in (6, 8, 12, 16) if s >= n)
            pairs = [(a, b) for a in nodes for b in nodes]
            bfs0 = bfs_distances(n, nodes, edges)
            base = dict(zip(pairs, frontier.distances(nodes, edges, pairs, size0)[0]))
            # (a) isolated nodes added (ground truth among originals unchanged; size grows -> confound noted)
            anodes, aedges = add_irrelevant(r, nodes, edges, min(16, n + 4))
            asize = next(s for s in (6, 8, 12, 16) if s >= len(anodes))
            adist = dict(zip(pairs, frontier.distances(anodes, aedges, pairs, asize)[0]))
            stable_iso = all(adist[p] == base[p] for p in pairs)
            results["irrelevance_tests"].append({
                "family": family, "n": n, "kind": "isolated_nodes_added",
                "added_nodes": len(anodes) - len(nodes), "size_before": size0, "size_after": asize,
                "ground_truth_unchanged": True,
                "distances_stable": stable_iso,
                "confound": "size/padding parameter increased; encoding changes independently of distraction"})
            # (b) redundant shortcut edge added (same nodes, same size, ground truth identical)
            rnodes, redges, ok = add_redundant_shortcut(r, nodes, edges, bfs0)
            if ok:
                rdist = dict(zip(pairs, frontier.distances(rnodes, redges, pairs, size0)[0]))
                stable_red = all(rdist[p] == base[p] for p in pairs)
                results["irrelevance_tests"].append({
                    "family": family, "n": n, "kind": "redundant_edge_added",
                    "size_before": size0, "size_after": size0,
                    "ground_truth_unchanged": True,
                    "distances_stable": stable_red,
                    "confound": "none (nodes and size identical; BFS ground truth verified identical)"})

    # ---- beyond-capacity limitation (>16 nodes: Frontier cannot encode; BFS can) ----
    for n in (20, 24):
        r = random.Random(seed + 999 + n)
        big_nodes = [f"N{i}" for i in range(n)]
        big_edges = tuple((big_nodes[i], big_nodes[i + 1]) for i in range(n - 1))  # chain
        bfs_big = bfs_distances(n, big_nodes, big_edges)
        # BFS handles it:
        bfs_ok = bfs_big[(big_nodes[0], big_nodes[-1])] == n - 1
        # Frontier is limited to 16 symbols; it cannot represent >16 distinct nodes.
        results.setdefault("capacity_limit_tests", []).append({
            "n": n, "bfs_handles": bfs_ok,
            "frontier_max_nodes": 16,
            "frontier_can_encode": n <= 16,
            "note": "Frontier symbol capacity is 16 (A..P); BFS has no such limit."})

    # ---- incomplete evidence: remove a fraction of edges; compare degradation ----
    for family in ("random_medium", "chain"):
        for n in (12,):
            for drop in (0.2, 0.4):
                r = random.Random(seed + 555 + n + int(drop * 100))
                nodes, edges = GENERATORS[family](r, n)
                size = next(s for s in (6, 8, 12, 16) if s >= n)
                pairs = [(a, b) for a in nodes for b in nodes]
                elist = list(edges)
                r.shuffle(elist)
                keep = elist[: int(len(elist) * (1 - drop))]
                sub_edges = tuple(sorted(keep))
                bfs_full = bfs_distances(n, nodes, edges)
                bfs_sub = bfs_distances(n, nodes, sub_edges)
                fsub = dict(zip(pairs, frontier.distances(nodes, sub_edges, pairs, size)[0]))
                # accuracy of Frontier on the SUBGRAPH vs BFS-on-subgraph ground truth
                correct = sum(1 for p in pairs if fsub[p] != ABSTAIN and (None if fsub[p] == UNREACH else fsub[p]) == bfs_sub[p])
                nonab = sum(1 for p in pairs if fsub[p] != ABSTAIN)
                results.setdefault("incomplete_evidence_tests", []).append({
                    "family": family, "n": n, "edge_drop_fraction": drop,
                    "frontier_accuracy_vs_bfs_on_subgraph": round(correct / max(nonab, 1), 4),
                    "frontier_abstain_rate": round(1 - nonab / len(pairs), 4),
                    "note": "Both Frontier and BFS see only the SAME incomplete edge list; ground truth is BFS on that subgraph."})

    # ---- scaling summary (timing vs size) ----
    for n in SIZES:
        cells = [c for c in results["cells"] if c["n"] == n and c["family"].startswith("random")]
        if cells:
            results["scaling"].append({
                "n": n,
                "frontier_ms_per_pair_p50": round(statistics.median(c["timing"]["frontier_per_pair_ms"] for c in cells), 4),
                "bfs_ms_per_pair_p50": round(statistics.median(c["timing"]["bfs_per_pair_ms"] for c in cells), 6),
                "frontier_accuracy_mean": round(statistics.mean(c["frontier"]["accuracy"] for c in cells), 4),
                "frontier_bfs_agreement_mean": round(statistics.mean(c["frontier_bfs_agreement"] for c in cells), 4),
                "cells": len(cells),
            })

    results["frontier_total_controller_calls"] = frontier.calls
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--graphs-per-cell", type=int, default=3)
    ap.add_argument("--seed", type=int, default=7001)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    res = run(a.repo, a.out, a.graphs_per_cell, a.seed)
    res["seconds"] = round(time.perf_counter() - t0, 2)
    outp = a.out / "phase7a-hrl-causal-results.json"
    outp.write_text(json.dumps(res, indent=2))
    print("\nWROTE", outp, "in", res["seconds"], "s")


if __name__ == "__main__":
    main()
