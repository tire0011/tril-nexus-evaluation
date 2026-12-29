"""Phase 5 runner — autonomous competency acquisition & continual learning.

Compares:
  A_native      — original native TRIL (formal VM + mem), NO hypothesis generation.
                  A_induce: examples only -> cannot acquire (no native inducer).
                  A_import: given a pre-written source -> native study() imports it
                            (demonstrates native acquisition is import-based).
  B_adapter     — native VM/Selector/mem + minimal induction adapter (hypothesis
                  generation + enumerate-and-test search + active learning).
  C_reference   — pure-Python inducer (NO TRIL), same hypothesis space + search.
  D_ablation    — B without ambiguity handling; B with broken native Selector.

Scenarios: A (rule induction), D (active learning/correction), E (scalability),
plus persistence-across-restart. Hidden holdouts; negative controls; no leakage.

Writes phase5-results.json + phase5-evidence.jsonl (workspace root).
"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'src'
sys.path.insert(0, str(SRC))
import synthesis as S  # noqa: E402
import scenarios as SC  # noqa: E402

WS = Path(__file__).resolve().parents[2]


def holdout_accuracy(key, holdout, engine):
    ok, bad = S.verify_holdout(key, holdout, engine)
    return (1.0 if ok else round((len(holdout) - len(bad)) / max(1, len(holdout)), 3)), bad


def native_only_induce(examples, holdout):
    """System A_induce: native VM+mem, examples only, NO hypothesis generation.

    Native TRIL has no inducer; with no procedure in mem and no source definition,
    it cannot answer holdout inputs (Missing -> abstain). Returns acquisition=False.
    """
    mem = {}
    eng = S.NativeEngine()
    # native has no way to turn examples into a procedure; attempt holdout directly:
    results = []
    for x, y in holdout:
        got, err = eng.run_candidate('__none__', ['a'], ('var', 'a'), x)  # no such proc
        results.append({'x': x, 'expected': y, 'got': got, 'abstained': err is not None or got is None})
    acquired = False
    acc = sum(1 for r in results if r['got'] == r['expected']) / max(1, len(results))
    return {'acquired': acquired, 'holdout_accuracy': round(acc, 3), 'detail': results,
            'note': 'native VM has no induction; no procedure in mem -> abstains (Missing)'}


def native_import(target_key, holdout):
    """System A_import: native study()/import_def() given a PRE-WRITTEN source.

    Demonstrates native acquisition is IMPORT of a manually programmed procedure.
    Uses the double (dub) definition as the concrete example.
    """
    import nexus015g as G
    if target_key != 'double':
        return {'skipped': 'import demo uses double only'}
    src = 'Fixpoint dub a := match a with | O => O | S k => S (S (dub k)) end.'
    lib = G.Library(None, src)
    mem = {}
    try:
        lib.import_def('dub', mem)   # native import of a pre-written definition
    except Exception as e:
        return {'import_failed': str(e)}
    acc, bad = 0, []
    for x, y in holdout:
        got, err = S.mem_run(mem, 'dub', x)
        if got == y:
            acc += 1
        else:
            bad.append({'x': x, 'expected': y, 'got': got, 'err': err})
    return {'imported': 'dub' in mem, 'holdout_accuracy': round(acc / max(1, len(holdout)), 3),
            'bad': bad, 'note': 'native IMPORT of a pre-written definition (not induction)'}


def run_B(examples, holdout, engine=None, handle_ambiguity=True):
    """System B: native VM + adapter. Returns acquisition + verification detail."""
    engine = engine or S.NativeEngine()
    consistent, detail = S.induce(examples, engine)
    out = {'consistent': consistent, 'n_consistent': len(consistent), 'candidate_detail': detail}
    if len(consistent) == 0:
        out.update(acquired=None, abstained=True, reason='no consistent hypothesis',
                   holdout_accuracy=0.0)
        return out
    if len(consistent) > 1 and handle_ambiguity:
        out.update(acquired=None, abstained=True, reason='ambiguous: %d consistent' % len(consistent),
                   ambiguous=consistent, holdout_accuracy=0.0)
        return out
    # pick (first if not handling ambiguity)
    key = consistent[0]
    acc, bad = holdout_accuracy(key, holdout, engine)
    out.update(acquired=key, abstained=False, holdout_accuracy=acc, holdout_bad=bad,
               correct=(key == getattr(run_B, '_target', None)))
    return out


def main():
    t0 = time.perf_counter()
    import psutil
    proc = psutil.Process()
    evidence = []
    results = {'phase': 'Phase 5 — autonomous competency acquisition & continual learning',
               'systems': {'A': 'native only (no inducer)', 'B': 'native VM + minimal adapter',
                           'C': 'pure-Python reference (no TRIL)', 'D': 'ablations of B'}}

    # ---------------- Scenario A: rule induction ----------------
    scenA = []
    for sc in SC.SCENARIO_A:
        target, train, holdout = sc['target'], sc['train'], sc['holdout']
        run_B._target = target
        # B (native + adapter)
        b = run_B(train, holdout, S.NativeEngine())
        b_correct = (b.get('acquired') == target)
        # C (reference, no TRIL)
        run_B._target = target
        c = run_B(train, holdout, S.PythonEngine())
        c_correct = (c.get('acquired') == target)
        # A_induce (native only)
        a = native_only_induce(train, holdout)
        rec = {'target': target, 'n_train': len(train), 'n_holdout': len(holdout),
               'B': {'acquired': b.get('acquired'), 'abstained': b.get('abstained', False),
                     'holdout_accuracy': b.get('holdout_accuracy'), 'correct': b_correct,
                     'n_consistent': b.get('n_consistent')},
               'C': {'acquired': c.get('acquired'), 'holdout_accuracy': c.get('holdout_accuracy'),
                     'correct': c_correct},
               'A_induce': {'acquired': a['acquired'], 'holdout_accuracy': a['holdout_accuracy']}}
        scenA.append(rec)
        evidence.append(dict(scenario='A', **rec))
    # A_import demo (double)
    a_import = native_import('double', SC.SCENARIO_A[2]['holdout'])
    # negative control (unsupported square)
    neg = SC.SCENARIO_A_NEGATIVE
    run_B._target = None
    b_neg = run_B(neg['train'], neg['holdout'], S.NativeEngine())
    c_neg = run_B(neg['train'], neg['holdout'], S.PythonEngine())
    results['scenario_A'] = scenA
    results['scenario_A_import_demo'] = a_import
    results['scenario_A_negative'] = {
        'B': {'acquired': b_neg.get('acquired'), 'abstained': b_neg.get('abstained'),
              'reason': b_neg.get('reason')},
        'C': {'acquired': c_neg.get('acquired'), 'abstained': c_neg.get('abstained')},
        'correct_abstention': b_neg.get('acquired') is None and c_neg.get('acquired') is None}
    evidence.append(dict(scenario='A_negative', **results['scenario_A_negative']))

    # ---------------- Scenario D: active learning & correction ----------------
    # D1 ambiguity -> query -> resolve (two answer sub-cases, answered at the queried x)
    d1 = SC.SCENARIO_D1
    eng = S.NativeEngine()
    cons0, _ = S.induce(d1['initial_train'], eng)
    ambiguous = len(cons0) > 1
    query = S.disagree_query(cons0) if ambiguous else None
    d1_out = {'initial_consistent': cons0, 'ambiguous': ambiguous,
              'query_x': (query[0] if query else None),
              'query_predictions': (query[1] if query else None)}
    qx = query[0] if query else None
    for label, tgt_key, hold in (('a', d1['target'], d1['holdout']),
                                 ('b', d1['alt_target'], d1['alt_holdout'])):
        # environment answers the system's query with the TRUE output at qx for this target
        ans = (qx, S.HYP_BY_KEY[tgt_key][3](qx)) if qx is not None else None
        train2 = d1['initial_train'] + ([ans] if ans else [])
        cons2, _ = S.induce(train2, S.NativeEngine())
        acquired = cons2[0] if len(cons2) == 1 else None
        acc, _ = (holdout_accuracy(acquired, hold, S.NativeEngine()) if acquired else (0.0, None))
        d1_out[f'resolve_{label}'] = {'target': tgt_key, 'answer': ans, 'consistent': cons2,
                                      'acquired': acquired, 'correct': acquired == tgt_key,
                                      'holdout_accuracy': acc}
        evidence.append(dict(scenario='D1', sub=label, **d1_out[f'resolve_{label}']))
    # D1 ablation: pick first consistent WITHOUT ambiguity handling
    run_B._target = None
    d1_abl = run_B(d1['initial_train'], d1['holdout'], S.NativeEngine(), handle_ambiguity=False)
    d1_out['ablation_no_ambiguity_check'] = {'acquired': d1_abl.get('acquired'),
                                             'holdout_accuracy': d1_abl.get('holdout_accuracy')}
    results['scenario_D1'] = d1_out
    evidence.append(dict(scenario='D1', **{k: v for k, v in d1_out.items() if k != 'query'}))

    # D2 contradiction -> revise
    d2 = SC.SCENARIO_D2
    cons_i, _ = S.induce(d2['initial_train'], S.NativeEngine())
    acq_i = cons_i[0] if len(cons_i) == 1 else None
    cons_r, _ = S.induce(d2['revised_train'], S.NativeEngine())
    acq_r = cons_r[0] if len(cons_r) == 1 else None
    acc_r, _ = holdout_accuracy(acq_r, d2['holdout'], S.NativeEngine()) if acq_r else (0.0, None)
    results['scenario_D2'] = {'initial_acquired': acq_i, 'revised_acquired': acq_r,
                              'revised_correct': acq_r == d2['revised_target'],
                              'holdout_accuracy_after_revision': acc_r,
                              'revised': acq_i != acq_r}
    evidence.append(dict(scenario='D2', **results['scenario_D2']))

    # D3 conflicting evidence -> abstain
    d3 = SC.SCENARIO_D3
    cons3, _ = S.induce(d3['combined_train'], S.NativeEngine())
    results['scenario_D3'] = {'consistent': cons3, 'abstained': len(cons3) == 0,
                              'correct_abstention': len(cons3) == 0}
    evidence.append(dict(scenario='D3', **results['scenario_D3']))

    # D2-ablation: broken native Selector (HLR ablation) on a RECURSIVE target (double,
    # which requires match/branch-selection) -> native VM must abstain, not fabricate.
    bad_sel = S.G.Selector(lambda mask: [tuple(-1 for _ in row) for row in mask])
    double_sc = next(s for s in SC.SCENARIO_A if s['target'] == 'double')
    cons_bad, detail_bad = S.induce(double_sc['train'], S.NativeEngine(selector=bad_sel))
    results['ablation_broken_selector'] = {'target': 'double', 'consistent': cons_bad,
                                           'abstained': len(cons_bad) == 0,
                                           'double_detail': detail_bad.get('double'),
                                           'note': 'broken native Selector -> recursive candidate '
                                                   'abstains (Blocked); no fabrication'}
    evidence.append(dict(scenario='ablation_broken_selector', **results['ablation_broken_selector']))

    # ---------------- Scenario C: competency composition ----------------
    sc = SC.SCENARIO_C
    base_mem = {}
    for prim in sc['primitives']:
        S.acquire_into_mem(base_mem, prim, [])   # acquire primitives (native mem format)
    # (i) confirm NO single base hypothesis fits the target train
    base_cons, _ = S.induce(sc['train'], S.NativeEngine())
    # (ii) induce a depth-2 composition of the acquired primitives
    comp_cons, comp_detail = S.induce_composition(sc['train'], sc['primitives'], base_mem)
    comp_acq = comp_cons[0] if len(comp_cons) == 1 else None
    # verify composed candidate on holdout via native VM
    comp_holdout_acc = 0.0
    if comp_acq:
        m = dict(base_mem)
        outer, inner = comp_acq.split('__o__')
        m[comp_acq] = {'params': ['a'],
                       'ast': ('call', outer, [('call', inner, [('var', 'a')])]),
                       'dependencies': [outer, inner]}
        good = sum(1 for x, y in sc['holdout'] if S.mem_run(m, comp_acq, x)[0] == y)
        comp_holdout_acc = round(good / max(1, len(sc['holdout'])), 3)
    # negative control: 3n not expressible as depth-2 composition of these primitives
    neg_cons, _ = S.induce_composition(sc['negative_train'], sc['primitives'], base_mem)
    results['scenario_C'] = {
        'target': sc['target_key'],
        'base_hypotheses_that_fit': base_cons,           # expect [] (composition required)
        'composition_required': len(base_cons) == 0,
        'compositions_that_fit': comp_cons,
        'acquired_composition': comp_acq,
        'correct': comp_acq == sc['target_key'],
        'holdout_accuracy': comp_holdout_acc,
        'negative_3n_abstained': len(neg_cons) == 0,
    }
    evidence.append(dict(scenario='C', **results['scenario_C']))

    # ---------------- Scenario E: scalability ----------------
    scal = []
    for N in SC.SCALABILITY_N:
        mem = {}
        for c in range(N):
            mem[f'const_{c}'] = {'params': ['a'], 'ast': ('num', c), 'dependencies': [],
                                 'source_sha256': 'scalability', 'definition_sha256': 'x'}
        size = len(json.dumps(mem, default=str).encode())
        # retrieval latency (avg over repeats) for the LAST acquired procedure
        reps = 30
        t1 = time.perf_counter()
        for _ in range(reps):
            S.mem_run(mem, f'const_{N-1}', 5)
        retr_ms = (time.perf_counter() - t1) / reps * 1000.0
        # acquisition latency (induce one rule) — should be ~independent of mem size
        t2 = time.perf_counter()
        S.induce(SC.SCENARIO_A[0]['train'], S.NativeEngine())
        acq_ms = (time.perf_counter() - t2) * 1000.0
        # retention: earliest procedure still correct
        retain_ok = (S.mem_run(mem, 'const_0', 5)[0] == 0)
        scal.append({'N': N, 'mem_bytes': size, 'retrieval_ms': round(retr_ms, 4),
                     'acquisition_ms': round(acq_ms, 2), 'retention_ok': retain_ok})
        evidence.append(dict(scenario='E', **scal[-1]))
    results['scenario_E'] = scal

    # ---------------- persistence across process restart ----------------
    mem = {}
    cons_p, _ = S.induce(SC.PERSIST_TRAIN, S.NativeEngine())
    acq_p = cons_p[0] if len(cons_p) == 1 else None
    if acq_p:
        S.acquire_into_mem(mem, acq_p, SC.PERSIST_TRAIN)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'mem.json'
        p.write_text(json.dumps(mem, default=str))
        code = ("import sys,json; sys.path.insert(0,r'%s'); import synthesis as S;"
                "mem=json.loads(open(r'%s').read());"
                "print(json.dumps({str(x): S.mem_run(mem,'%s',x)[0] for x in %s}))"
                % (str(SRC), str(p), acq_p, [x for x, _ in SC.PERSIST_HOLDOUT]))
        out = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
        fresh = json.loads(out.stdout.strip()) if out.returncode == 0 else {'error': out.stderr[-200:]}
    persist_ok = all(fresh.get(str(x)) == y for x, y in SC.PERSIST_HOLDOUT) if acq_p else False
    results['persistence'] = {'acquired': acq_p, 'fresh_process': fresh,
                              'holdout': SC.PERSIST_HOLDOUT, 'correct_after_restart': persist_ok}
    evidence.append(dict(scenario='persistence', **results['persistence']))

    # ---------------- aggregate metrics ----------------
    b_correct = sum(1 for r in scenA if r['B']['correct'])
    c_correct = sum(1 for r in scenA if r['C']['correct'])
    results['metrics'] = {
        'scenario_A': {
            'B_acquisition_success': f'{b_correct}/{len(scenA)}',
            'C_acquisition_success': f'{c_correct}/{len(scenA)}',
            'A_induce_acquisition_success': f"0/{len(scenA)} (native cannot induce)",
            'B_mean_holdout_accuracy': round(sum(r['B']['holdout_accuracy'] or 0 for r in scenA) / len(scenA), 3),
            'negative_control_abstained': results['scenario_A_negative']['correct_abstention'],
        },
        'scenario_D': {'D1_ambiguity_detected': d1_out['ambiguous'],
                       'D2_revision_correct': results['scenario_D2']['revised_correct'],
                       'D3_abstained_on_conflict': results['scenario_D3']['abstained']},
        'persistence_correct_after_restart': persist_ok,
    }
    results['resources'] = {'peak_rss_mib': round(proc.memory_info().rss / 2**20, 1),
                            'total_runtime_s': round(time.perf_counter() - t0, 2), 'device': 'cpu'}

    (WS / 'phase5-results.json').write_text(json.dumps(results, indent=2, default=str))
    with open(WS / 'phase5-evidence.jsonl', 'w') as f:
        for e in evidence:
            f.write(json.dumps(e, default=str) + '\n')

    # console summary
    print('=== Phase 5 — Scenario A (rule induction) ===')
    for r in scenA:
        print(f"  {r['target']:8s} B_acq={r['B']['acquired']} (correct={r['B']['correct']}, "
              f"holdout={r['B']['holdout_accuracy']})  C_acq={r['C']['acquired']} (correct={r['C']['correct']})  "
              f"A_induce_acq={r['A_induce']['acquired']}")
    print('  A_import(double):', results['scenario_A_import_demo'])
    print('  negative(square) abstained:', results['scenario_A_negative']['correct_abstention'])
    print('=== Scenario D ===')
    print('  D1 ambiguous:', d1_out['ambiguous'], 'query_x:', d1_out['query_x'],
          'preds:', d1_out['query_predictions'],
          'resolve_a:', d1_out['resolve_a']['acquired'], '(correct=', d1_out['resolve_a']['correct'], ')',
          'resolve_b:', d1_out['resolve_b']['acquired'], '(correct=', d1_out['resolve_b']['correct'], ')')
    print('  D1 ablation(no-ambiguity-check) acquired:', d1_out['ablation_no_ambiguity_check'])
    print('  D2 revision:', results['scenario_D2'])
    print('  D3 abstain on conflict:', results['scenario_D3']['abstained'])
    print('  broken-selector ablation abstained:', results['ablation_broken_selector']['abstained'])
    print('=== Scenario C (composition) ===')
    print(' ', json.dumps(results['scenario_C'], default=str))
    print('=== Scenario E (scalability) ===')
    for s in scal:
        print(f"  N={s['N']:5d} mem={s['mem_bytes']}B retr={s['retrieval_ms']}ms acq={s['acquisition_ms']}ms retain={s['retention_ok']}")
    print('=== persistence after restart ===', persist_ok)
    print('=== metrics ===', json.dumps(results['metrics'], indent=2))
    print(f"\npeak RSS {results['resources']['peak_rss_mib']} MiB, runtime {results['resources']['total_runtime_s']}s")
    print('Wrote phase5-results.json + phase5-evidence.jsonl')


if __name__ == '__main__':
    main()
