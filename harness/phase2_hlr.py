"""
Phase 2 independent test: drive the LEARNED HLR core + Frontier + verifier +
repair/route loop (nexus009) on INDEPENDENTLY constructed graph-reasoning tasks
with known answers (computed two ways: my own reference simulators, cross-checked
against the repo's teacher functions).

Tests:
  - Compositional reasoning: multi-step typed-trace + route-distance prediction.
  - Generalization: my own graphs (disjoint + overlap families), not owner curriculum.
  - Verification & recovery: fault injection (single/double) then repair.
  - Negative controls: unreachable goal (UNREACH), abstention behavior.
  - propose/verify probing of the learned core + verifier.

Integrity gates (checkpoint sha256) are enforced by load_models; not bypassed.
"""

import json
import time
from collections import deque
from pathlib import Path
from types import SimpleNamespace
import sys

REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'
sys.path.insert(0, str(REPO))

import torch  # noqa: E402
import nexus009 as n9  # noqa: E402
import nexus005r7 as r7  # noqa: E402
from nexus.learning import setup  # noqa: E402


def my_trace(typed, start, ops):
    cur, out = start, []
    for rel, direction in ops:
        nxt = [b if direction == 'forward' else a for t, a, b in typed
               if t == rel and (a if direction == 'forward' else b) == cur]
        assert len(nxt) == 1, 'ambiguous'
        cur = nxt[0]
        out.append(cur)
    return tuple(out)


def my_dist(edges, start, goal, unreach=16):
    adj = {}
    for x, y in edges:
        adj.setdefault(x, []).append(y)
    dist = {start: 0}
    q = deque([start])
    while q:
        x = q.popleft()
        for y in adj.get(x, []):
            if y not in dist:
                dist[y] = dist[x] + 1
                q.append(y)
    return dist.get(goal, unreach)


def main():
    d = torch.device('cpu')
    setup(120927, d)
    a = SimpleNamespace(small=False, audit_only=False, checkpoints=(REPO / 'runs').resolve())
    t0 = time.time()
    models, hashes, c = n9.load_models(a, d)
    load_s = time.time() - t0
    core, head, controller, verifier = (models[k] for k in ('core', 'head', 'controller', 'verifier'))

    SYMBOLS, IDX, N = n9.SYMBOLS, n9.IDX, n9.N
    VTH = n9.REF['verifier_threshold']
    THRESH = n9.REF['thresholds']
    UNREACH, ABSTAIN = r7.UNREACH, n9.r006.ABSTAIN

    # ---- independent graphs (two disconnected directed 8-cycles over 16 symbols) ----
    P1, P2 = list('ABCDEFGH'), list('IJKLMNOP')
    GRAPH = tuple(list(zip(P1, P1[1:])) + [(P1[-1], P1[0])] +
                  list(zip(P2, P2[1:])) + [(P2[-1], P2[0])])
    TYPED1 = (('R', 'A', 'E'), ('R', 'B', 'F'), ('R', 'C', 'G'), ('R', 'D', 'H'),
              ('S', 'A', 'F'), ('S', 'B', 'G'), ('S', 'C', 'H'), ('S', 'D', 'E'))
    OPS1 = (('R', 'forward'), ('S', 'inverse'), ('R', 'forward'))
    ND = list('ABCDEFGH')
    TYPED3 = tuple([('R', x, y) for x, y in zip(ND, ND[1:] + ND[:1])] +
                   [('S', x, y) for x, y in zip(ND, ND[2:] + ND[:2])])
    OPS3 = (('R', 'forward'), ('R', 'forward'), ('S', 'inverse'))

    jobs = [
        n9.Input('my_disjoint_reach', TYPED1, GRAPH, 'A', OPS1, 'C', 'disjoint', 8, 'base'),
        n9.Input('my_disjoint_unreach', TYPED1, GRAPH, 'A', OPS1, 'M', 'disjoint', 8, 'base'),
        n9.Input('my_overlap_reach', TYPED3, GRAPH, 'A', OPS3, 'H', 'overlap', 8, 'base'),
        # extra independent generalization jobs
        n9.Input('my_disjoint_rev', TYPED1, GRAPH, 'H', (('R', 'inverse'), ('S', 'forward')), 'F', 'disjoint', 8, 'base'),
        n9.Input('my_overlap_long', TYPED3, GRAPH, 'A', (('R', 'forward'),) * 5, 'F', 'overlap', 8, 'base'),
    ]

    # expected answers: my simulators AND repo teachers must agree
    expected = {}
    for q in jobs:
        tr_mine = my_trace(q.typed, q.start, q.operations)
        d_mine = my_dist(q.graph, tr_mine[-1], q.goal, UNREACH)
        tr_repo = n9.teacher_trace(q.typed, q.start, q.operations)
        d_repo = r7.teacher(q.graph, tr_repo[-1])[IDX[q.goal]]
        assert tr_mine == tr_repo and d_mine == d_repo, f'ground-truth mismatch {q.group}'
        expected[q.group] = dict(trace=tr_repo, trace_idx=[IDX[x] for x in tr_repo], distance=d_repo)

    results = {'load_seconds': round(load_s, 2), 'config': {'width': c.width, 'heads': c.heads, 'layers': c.layers},
               'checkpoint_hashes': {k: v[:16] for k, v in hashes.items()},
               'expected': {k: {'trace': v['trace'], 'distance': v['distance']} for k, v in expected.items()},
               'runs': []}

    bs = 16
    for mode in ('clean', 'single', 'double'):
        traces, injected = n9.initial(core, jobs, mode, 123, d, bs)
        for pol_name in ('accept_fixed', 'repair4_learned', 'repair4_limited'):
            pol, rb, route_mode, gb = n9.POLICIES[pol_name]
            thr = tuple(THRESH.get(route_mode, (0.5, 0.5)))
            rr = n9.repair(core, verifier, jobs, traces, pol, rb, VTH, d, bs)
            pred, steps, reasons, calls = n9.route(core, head, controller, jobs, rr, route_mode, gb, thr, d, bs)
            for i, q in enumerate(jobs):
                exp = expected[q.group]
                path_ok = rr[i]['trace'] == exp['trace_idx']
                dist_ok = pred[i] == exp['distance']
                results['runs'].append(dict(
                    mode=mode, policy=pol_name, group=q.group,
                    injected_steps=len(injected[i]),
                    initial_trace=[SYMBOLS[j] for j in traces[i]],
                    repaired_trace=[SYMBOLS[j] for j in rr[i]['trace']],
                    expected_trace=list(exp['trace']),
                    first_reject=rr[i]['first_reject'], repair_steps=rr[i]['repair_steps'],
                    pred_distance=int(pred[i]), expected_distance=exp['distance'],
                    route_steps=int(steps[i]), reason=int(reasons[i]),
                    path_ok=bool(path_ok), dist_ok=bool(dist_ok), joint=bool(path_ok and dist_ok)))

    # ---- propose/verify probing on job 0 ----
    job0 = [(jobs[0], 0, jobs[0].start)]
    ranking = n9.propose(core, job0, d, bs)[0]
    scores = n9.verify(verifier, job0, [ranking[:4]], d, bs)[0]
    results['propose_verify'] = dict(
        top5_proposals=[SYMBOLS[j] for j in ranking[:5]],
        correct_first_step=expected[jobs[0].group]['trace'][0],
        verifier_logits={SYMBOLS[j]: round(float(s), 3) for j, s in zip(ranking[:4], scores)})

    # ---- aggregate ----
    def agg(mode, pol):
        rows = [r for r in results['runs'] if r['mode'] == mode and r['policy'] == pol]
        return dict(n=len(rows),
                    path_ok=sum(r['path_ok'] for r in rows),
                    dist_ok=sum(r['dist_ok'] for r in rows),
                    joint=sum(r['joint'] for r in rows))
    results['aggregate'] = {f'{m}/{p}': agg(m, p)
                            for m in ('clean', 'single', 'double')
                            for p in ('accept_fixed', 'repair4_learned', 'repair4_limited')}

    print(json.dumps(results, indent=2, default=str))
    out = Path(__file__).resolve().parent.parent / 'results' / 'phase2_hlr.json'
    out.write_text(json.dumps(results, indent=2, default=str))
    print('\nwrote', out)


if __name__ == '__main__':
    main()
