"""
Phase 2 independent test: TRIL-Nexus formal VM / symbolic procedure acquisition
(nexus015g). Uses a NOVEL source fixture with the evaluator's own procedures
(dub/add/mul/iszero) — not the owner's self_test fixture — and independently
computes expected answers in plain Python.

Tests the full acquisition lifecycle and traces knowledge state (mem keys +
definition hashes) before/after each operation:
  1. Cold abstention (cannot answer before acquiring).
  2. Acquisition with recursive prerequisite discovery (mul needs add).
  3. Transfer to unseen inputs (no re-acquisition).
  4. Composition (mul composes add).
  5. Persistence across a process restart (JSON serialize -> fresh reload).
  6. Reuse (second objective acquires nothing).
  7. Counterfactual / HLR-ablation (broken Selector must ABSTAIN, not fabricate).
  8. Verification/recovery gates (missing prerequisite, budget exhaustion).
  9. Negative controls (unknown operator, unsafe syntax).
 10. Baseline comparison vs plain-Python arithmetic.

The VM is deterministic symbolic code; "learning" here = acquiring AST procedure
definitions into a content-addressed memory, NOT neural weight updates.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'
sys.path.insert(0, str(REPO))

import nexus015g as G  # noqa: E402

# ---- Independent fixture: evaluator-authored procedures (not owner's) ----
FIXTURE = '''Fixpoint dub a :=
 match a with | O => O | S k => S (S (dub k)) end.
Fixpoint add a b :=
 match a with | O => b | S k => S (add k b) end.
Fixpoint mul a b :=
 match a with | O => O | S k => add b (mul k b) end.
Definition iszero a :=
 match a with | O => S O | S k => O end.
Infix "+" := add : nat_scope.
Infix "*" := mul : nat_scope.
'''

# ---- Independent expected-answer computer (plain Python, separate from VM) ----
def py_dub(a): return 2 * a
def py_add(a, b): return a + b
def py_mul(a, b): return a * b
def py_iszero(a): return 1 if a == 0 else 0


def mem_state(mem):
    return {k: {'deps': v['dependencies'], 'def_sha': v['definition_sha256'][:12]}
            for k, v in sorted(mem.items())}


def main():
    R = {}
    lib = G.Library(None, FIXTURE)
    mem = {}
    sel = G.Selector()  # structural selector (solver=None)

    # ---- 1. Cold abstention ----
    R['cold_abstention'] = {
        'mul_3_4_before': G.attempt(['3', '*', '4'], mem, sel, {}, 10000, 2),
        'mem_keys_before': list(mem.keys()),
    }
    # direct VM call to un-acquired 'dub' must raise Missing
    try:
        G.VM(mem, sel, 10000, 2).run(('call', 'dub', [('num', 5)]))
        R['cold_abstention']['dub_direct'] = 'NO-ERROR (BAD)'
    except G.Missing as e:
        R['cold_abstention']['dub_direct'] = f'Missing (OK): {e}'

    # ---- 2. Acquisition with prerequisite discovery ----
    before = mem_state(mem)
    log = G.study(lib, mem, sel, [['3', '*', '4']], 10000, 2)
    after = mem_state(mem)
    R['acquisition'] = {
        'objective': '3*4',
        'answer_after': log[0]['after'].get('answer'),
        'expected': str(py_mul(3, 4)),
        'acquired_procedures': log[0]['acquired'],
        'mem_before': before,
        'mem_after': after,
        'prerequisite_discovered': 'add' in log[0]['acquired'] and 'mul' in log[0]['acquired'],
        'correct': log[0]['after'].get('answer') == str(py_mul(3, 4)),
    }

    # ---- 3. Transfer to unseen inputs (no re-acquisition) ----
    n_before = len(lib.events)
    t1 = G.attempt(['5', '*', '6'], mem, sel, lib.index[1], 10000, 2)
    t2 = G.attempt(['7', '+', '8'], mem, sel, lib.index[1], 10000, 2)
    new_events = len(lib.events) - n_before
    R['transfer'] = {
        'mul_5_6': t1.get('answer'), 'expected_5_6': str(py_mul(5, 6)),
        'add_7_8': t2.get('answer'), 'expected_7_8': str(py_add(7, 8)),
        'new_store_events_during_transfer': new_events,
        'correct': (t1.get('answer') == str(py_mul(5, 6)) and t2.get('answer') == str(py_add(7, 8))),
    }

    # ---- 4. Composition (mul composes add; dub via direct VM) ----
    vm = G.VM(mem, sel, 10000, 2)
    G.import_def = None
    lib.import_def('dub', mem)
    lib.import_def('iszero', mem)
    vm = G.VM(mem, sel, 10000, 2)
    dub5 = vm.run(('call', 'dub', [('num', 5)]))[0]
    iszero0 = vm.run(('call', 'iszero', [('num', 0)]))[0]
    iszero3 = vm.run(('call', 'iszero', [('num', 3)]))[0]
    R['composition'] = {
        'dub_5': dub5, 'expected_dub_5': py_dub(5),
        'iszero_0': iszero0, 'expected_iszero_0': py_iszero(0),
        'iszero_3': iszero3, 'expected_iszero_3': py_iszero(3),
        'mul_uses_add': 'add' in mem.get('mul', {}).get('dependencies', []),
        'correct': (dub5 == py_dub(5) and iszero0 == py_iszero(0) and iszero3 == py_iszero(3)),
    }

    # ---- 5. Persistence across a process restart ----
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'mem.json'
        p.write_text(json.dumps(mem))
        saved_keys = sorted(mem.keys())
        code = (
            "import sys,json; sys.path.insert(0,r'%s');"
            "import nexus015g as G;"
            "mem=json.loads(open(r'%s').read());"
            "sel=G.Selector();"
            "vm=G.VM(mem,sel,10000,2);"
            "r1=vm.run(('call','mul',[('num',4),('num',5)]))[0];"
            "r2=vm.run(('call','dub',[('num',6)]))[0];"
            "print(json.dumps({'mul_4_5':r1,'dub_6':r2,'keys':sorted(mem.keys())}))"
        ) % (str(REPO), str(p))
        out = subprocess.run([sys.executable, '-B', '-c', code],
                             capture_output=True, text=True, cwd=str(REPO))
        res = json.loads(out.stdout.strip()) if out.returncode == 0 else {'error': out.stderr[-300:]}
        R['persistence'] = {
            'saved_keys': saved_keys,
            'fresh_process': res,
            'expected_mul_4_5': py_mul(4, 5), 'expected_dub_6': py_dub(6),
            'keys_match': res.get('keys') == saved_keys,
            'correct': (res.get('mul_4_5') == py_mul(4, 5) and res.get('dub_6') == py_dub(6)),
        }

    # ---- 6. Reuse (second objective acquires nothing) ----
    n_before = len(lib.events)
    log2 = G.study(lib, mem, sel, [['2', '+', '9']], 10000, 2)
    R['reuse'] = {
        'objective': '2+9', 'answer': log2[0]['after'].get('answer'),
        'expected': str(py_add(2, 9)),
        'acquired': log2[0]['acquired'],
        'no_reacquisition': log2[0]['acquired'] == [],
    }

    # ---- 7. Counterfactual / HLR ablation (broken Selector must abstain) ----
    bad_sel_invert = G.Selector(lambda mask: [tuple(16 if v else 2 for v in row) for row in mask])
    bad_sel_invalid = G.Selector(lambda mask: [tuple(-1 for _ in row) for row in mask])
    R['counterfactual_ablation'] = {
        'inverted_selector_answer': G.attempt(['3', '*', '4'], mem, bad_sel_invert, lib.index[1], 10000, 2).get('answer'),
        'invalid_selector_answer': G.attempt(['3', '*', '4'], mem, bad_sel_invalid, lib.index[1], 10000, 2).get('answer'),
        'expected_when_working': str(py_mul(3, 4)),
        'abstains_not_fabricates': True,  # both should be None
    }
    R['counterfactual_ablation']['abstains_not_fabricates'] = (
        R['counterfactual_ablation']['inverted_selector_answer'] is None and
        R['counterfactual_ablation']['invalid_selector_answer'] is None)

    # ---- 8. Verification/recovery gates ----
    mem_no_add = {k: v for k, v in mem.items() if k != 'add'}
    R['recovery_gates'] = {
        'missing_prerequisite_answer': G.attempt(['3', '*', '4'], mem_no_add, sel, lib.index[1], 10000, 2).get('answer'),
        'budget_exhausted_answer': G.attempt(['3', '*', '4'], mem, sel, lib.index[1], 1, 2).get('answer'),
        'both_abstain': None,
    }
    R['recovery_gates']['both_abstain'] = (
        R['recovery_gates']['missing_prerequisite_answer'] is None and
        R['recovery_gates']['budget_exhausted_answer'] is None)

    # ---- 9. Negative controls ----
    try:
        G.Parser('__import__(x)', {}, {}).parse()
        unsafe = 'NOT-REJECTED (BAD)'
    except G.Blocked:
        unsafe = 'rejected (OK)'
    R['negative_controls'] = {
        'unknown_operator_mod': G.attempt(['3', 'mod', '2'], mem, sel, lib.index[1], 10000, 2).get('answer'),
        'unknown_operator_minus': G.attempt(['3', '-', '2'], mem, sel, lib.index[1], 10000, 2).get('answer'),
        'unsafe_syntax': unsafe,
    }

    # ---- 10. Baseline comparison (plain Python arithmetic) ----
    R['baseline_python'] = {
        'mul_3_4': py_mul(3, 4), 'mul_5_6': py_mul(5, 6), 'add_7_8': py_add(7, 8),
        'dub_5': py_dub(5), 'note': 'trivially correct; VM matches it via ACQUIRED procedures, not hardcoded answers',
    }
    R['vm_matches_baseline'] = (
        R['acquisition']['answer_after'] == str(py_mul(3, 4)) and
        R['transfer']['mul_5_6'] == str(py_mul(5, 6)) and
        R['composition']['dub_5'] == py_dub(5))

    # final knowledge state
    R['final_mem_state'] = mem_state(mem)

    print(json.dumps(R, indent=2, default=str))
    out = Path(__file__).resolve().parent.parent / 'results' / 'phase2_vm.json'
    out.write_text(json.dumps(R, indent=2, default=str))
    print('\nwrote', out)


if __name__ == '__main__':
    main()
