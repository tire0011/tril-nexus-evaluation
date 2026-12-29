"""Phase 4 runner — compare systems A (original) / B (native memory) / C (reference)
on incremental concept learning. Read-only; no retraining; no external LLM.

Usage:
  python run_phase4.py                  # full comparison -> phase4-results.json/evidence.jsonl
  python run_phase4.py --persist-check B <savepath>   # subprocess restart mode (internal)
"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'src'
sys.path.insert(0, str(SRC))
import concept_core as cc  # noqa: E402
import concept_tests as ct  # noqa: E402

WS = Path(__file__).resolve().parents[2]


def run_sequence(system, upto=None):
    """Execute the teaching+question sequence on a system. Returns list of step results."""
    results = []
    for (sid, kind, text, capability, expected, kind2) in ct.SEQUENCE:
        if upto is not None and sid == upto:
            break
        if kind == 'tell':
            assertion = cc.parse_statement(text)
            res = system.tell(assertion) if assertion else {'status': 'unparsed', 'raw': text}
            results.append(dict(step=sid, kind='tell', input=text, capability=capability,
                                result=res))
        else:
            question = cc.parse_question(text)
            res = system.ask(question) if question else {'answer': None, 'abstained': True,
                                                          'reason': 'unparsed'}
            results.append(dict(step=sid, kind='ask', input=text, capability=capability,
                                expected=expected, test_kind=kind2, result=res))
    return results


def score_ask(step):
    """Score one ask step. Returns (success: bool, detail)."""
    res = step['result']
    ans = res.get('answer')
    abst = res.get('abstained', False)
    tk = step['test_kind']
    exp = step['expected']
    if tk == 'positive':
        ok = (ans == exp) and not abst
        return ok, f"expected {exp}, got {ans} (abstain={abst})"
    if tk == 'negative':
        # success = abstain or False; failure = True (false generalization)
        ok = (ans is None) or (ans is False)
        return ok, f"negative control: got {ans} (abstain={abst}); fail if True"
    if tk == 'contradiction':
        ok = (ans is not True)
        return ok, f"contradiction: got {ans} (abstain={abst}, uncertainty={res.get('uncertainty')}); fail if still True"
    return False, 'unknown kind'


def persist_check_subprocess(which, savepath):
    """Subprocess mode: load a saved system and answer persistence questions."""
    system = cc.make_system(which)
    system.load(savepath)
    out = {}
    for qtext, _note in ct.PERSIST_QUESTIONS:
        q = cc.parse_question(qtext)
        out[qtext] = system.ask(q)
    print(json.dumps(out))


def main():
    if '--persist-check' in sys.argv:
        i = sys.argv.index('--persist-check')
        persist_check_subprocess(sys.argv[i + 1], sys.argv[i + 2])
        return

    t_start = time.perf_counter()
    import psutil
    proc = psutil.Process()

    all_results = {}
    evidence = []
    systems = {w: cc.make_system(w) for w in ('A', 'B', 'C')}

    # ---- full sequence per system ----
    for w, system in systems.items():
        steps = run_sequence(system)
        scored = []
        for st in steps:
            if st['kind'] == 'ask':
                ok, detail = score_ask(st)
                st['success'] = ok
                st['detail'] = detail
                scored.append(st)
            evidence.append(dict(system=system.name, **st))
        all_results[system.name] = dict(steps=steps, asked=scored, final_state=system.state())

    # ---- aggregate capability scores per system ----
    def aggregate(name):
        asked = all_results[name]['asked']
        agg = {}
        for st in asked:
            cap = st['capability']
            tk = st['test_kind']
            a = agg.setdefault(cap, dict(n=0, success=0, kind=tk))
            a['n'] += 1
            a['success'] += int(st['success'])
        return agg

    aggregates = {name: aggregate(name) for name in all_results}

    # ---- persistence across a real process restart (B and C) ----
    persistence = {}
    for w in ('B', 'C'):
        system = cc.make_system(w)
        run_sequence(system, upto=ct.PRE_CORRECTION_UNTIL)  # teach pre-correction state
        with tempfile.TemporaryDirectory() as td:
            savepath = str(Path(td) / f'{w}.save')
            system.save(savepath)
            exp_dir = Path(__file__).resolve().parent
            code = (f"import sys; sys.path.insert(0,r'{exp_dir}'); sys.path.insert(0,r'{SRC}'); "
                    f"import run_phase4 as R; "
                    f"R.persist_check_subprocess('{w}', r'{savepath}')")
            out = subprocess.run([sys.executable, '-B', '-c', code],
                                 capture_output=True, text=True)
            if out.returncode == 0:
                try:
                    fresh = json.loads(out.stdout.strip().splitlines()[-1])
                except Exception:
                    fresh = {'error': out.stdout[-300:]}
            else:
                fresh = {'error': out.stderr[-400:]}
            # score fresh answers vs expected
            correct = 0
            detail = {}
            for qtext, exp in ct.PERSIST_EXPECTED.items():
                got = fresh.get(qtext, {}).get('answer') if isinstance(fresh, dict) else None
                ok = (got == exp)
                correct += int(ok)
                detail[qtext] = dict(expected=exp, got=got, ok=ok)
            persistence[w] = dict(fresh_process=fresh, correct=correct,
                                  n=len(ct.PERSIST_EXPECTED), detail=detail)
            evidence.append(dict(type='persistence', system=w, correct=correct,
                                 n=len(ct.PERSIST_EXPECTED), detail=detail))

    # ---- integration: Phase 3 dynamic-binding parser + concept store ----
    integration = {'status': 'not_run'}
    try:
        p3src = WS / 'experiment' / 'PHASE3-LANGGEN-R1' / 'src'
        sys.path.insert(0, str(p3src))
        sys.path.insert(0, str(WS / 'harness'))
        import tril_loader
        import phase3_core as p3
        parser, _, info = tril_loader.load_checkpoint(
            tril_loader.REPO / 'NEXUS-115' / 'runs' / 'predicate-v1' / 'parse-step-0512.pt')
        # A sentence using the NEW concept word "daxu" (OOV to the parser).
        sent = 'the daxu contains 3 apples.'
        frame = p3.parse_B(parser, sent)['frame']  # dynamic entity binding
        # concept store (C) knows daxu isa container
        csys = cc.make_system('C')
        for s in ('isa(daxu, container)', 'can(container, contain)'):
            csys.tell(cc.parse_statement(s))
        isa_container = csys.ask(cc.parse_question('isa?(daxu, container)'))
        integration = dict(
            status='ok',
            sentence=sent,
            parsed_frame={k: frame.get(k) for k in ('intent', 'relation', 'structure',
                                                    'owner', 'item', 'quantity')},
            parser_bound_owner=frame.get('owner'),
            concept_isa_container=isa_container.get('answer'),
            combined=(frame.get('relation') == '@containment'
                      and frame.get('owner') == 'daxu'
                      and isa_container.get('answer') is True),
            note='Phase 3 dynamic-binding parser binds the OOV concept word "daxu" into a '
                 'containment frame; the concept store supplies class knowledge (daxu isa '
                 'container). Parser=native TRIL checkpoint; concept store=CUSTOM reference.')
        evidence.append(dict(type='integration', **integration))
    except Exception as e:
        integration = dict(status='blocked', error=str(e)[:300])

    peak_rss = proc.memory_info().rss
    total_s = time.perf_counter() - t_start

    out = dict(
        phase='Phase 4 — incremental concept learning (A/B/C comparison)',
        systems={w: dict(name=systems[w].name, native=systems[w].native) for w in systems},
        aggregates=aggregates,
        persistence=persistence,
        integration=integration,
        resources=dict(peak_rss_mib=round(peak_rss / 2**20, 1),
                       total_runtime_s=round(total_s, 2), device='cpu'),
        notes=('A_original: no acquisition (abstains). B_native: native nexus010 episodic memory '
               'storage/exact-retrieval/persistence, NO inheritance inference. C_reference: CUSTOM '
               'deterministic symbolic concept store (NOT native TRIL) with isa-transitive '
               'inheritance. Distinguishes storing an assertion from demonstrating behavioral '
               'competence (inheritance/transfer).'))
    with open(WS / 'phase4-results.json', 'w') as f:
        json.dump(out, f, indent=2, default=str)
    with open(WS / 'phase4-evidence.jsonl', 'w') as f:
        for e in evidence:
            f.write(json.dumps(e, default=str) + '\n')

    # console summary
    print('=== PHASE 4 concept-learning: capability success per system ===')
    caps = []
    for name in aggregates:
        for cap in aggregates[name]:
            if cap not in caps:
                caps.append(cap)
    header = f"{'capability':42s}" + ''.join(f"{n:>12s}" for n in ('A_original', 'B_native', 'C_reference'))
    print(header)
    for cap in caps:
        row = f'{cap:42s}'
        for name in ('A_original', 'B_native', 'C_reference'):
            a = aggregates[name].get(cap)
            row += f"{(str(a['success'])+'/'+str(a['n'])) if a else '—':>12s}"
        print(row)
    print('\n=== persistence (fresh process restart) ===')
    for w, p in persistence.items():
        print(f"  {w}: {p['correct']}/{p['n']} correct after reload")
    print(f"\n=== integration (parser + concept store) ===\n  {json.dumps(integration, default=str)[:400]}")
    print(f"\npeak RSS {out['resources']['peak_rss_mib']} MiB, runtime {total_s:.1f}s")
    print(f"Wrote {WS/'phase4-results.json'} and {WS/'phase4-evidence.jsonl'}")


if __name__ == '__main__':
    main()
