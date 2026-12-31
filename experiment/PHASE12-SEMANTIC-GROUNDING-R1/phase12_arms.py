"""Phase 12 matched-arm runner: semantic grounding vs formal synthesis.

Runs the preregistered arms on the frozen fixtures:
  (a)  oracle       - gold slot spec -> bind -> execute_bound_stepwise
                      (execution upper bound, NOT a learning arm)
  (b)  structural   - verify_slot_program (with covered-signature gate)
                      + execute; accept first passing candidate
  (b2) struct_nocov - diagnostic: same without the covered-signature
                      memorization gate (isolates that gate's effect)
  (c)  runtime      - the runnable NEXUS-151 per-answer path: pre-generation
                      guards (verification149f.detect_conflict, missing
                      quantities) + verify + execute + recover +
                      active abstention diagnosis. Neural candidate
                      generation is unavailable (checkpoint is an LFS
                      pointer), so candidates come from the shared bounded
                      set (external attribution, recorded per case).
  (d)  evidence     - transparent classical reference: same candidate set
                      and execution mechanism, coverage gate replaced by
                      frozen evidence rules D1-D4 over a bounded evidence
                      callback (legitimate observations only).

Scoring is evaluator-side and outside the runtime. Gold answers are
computed with an independent Python Fraction evaluator (phase12_fixtures
.independent_eval), never through TRIL modules.

Frozen budgets (see PREREGISTRATION.md):
  MAX_CANDIDATES_PER_CASE = 20000
  MAX_EVIDENCE_QUERIES    = 3*N + 3 per case (N = quantity count)
  PERTURBATION_REBINDINGS = 5 (seeded per case)
  ORDER_SHUFFLE_SEEDS     = [101, 202, 303] (arm b control)
"""

from fractions import Fraction
from hashlib import sha256
import json
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Local evaluation root is supplied via PHASE12_TRIL_SRC (set by
# scripts/15-run-phase12.ps1). Absolute machine paths are redacted from
# committed artifacts; the placeholder below is never a real path.
_SRC_ENV = os.environ.get('PHASE12_TRIL_SRC', '').strip()
if not _SRC_ENV:
    raise SystemExit('set PHASE12_TRIL_SRC to the local pinned TRIL source '
                     'clone (path intentionally not stored in this repo)')
SRC = Path(_SRC_ENV).resolve()

# Mirror the upstream NEXUS-151/run.py module pinning (it explicitly
# excludes NEXUS-149B and asserts math_runtime149b comes from 149BR1).
_ORDER = [str(SRC / 'NEXUS-151'), str(SRC / 'NEXUS-149BR1'),
          str(SRC / 'NEXUS-149D'), str(SRC / 'NEXUS-149F')]
for _entry in reversed(_ORDER):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_ORDER):
    sys.path.insert(0, _entry)
sys.path = [p for p in sys.path
            if not p.replace('\\', '/').endswith('NEXUS-149B')]

import math_runtime149b as math_rt
import quantities151 as q151
import slot_runtime151 as slot_runtime
import active_abstention149d as active_d
import verification149f as verify149f

assert Path(math_rt.__file__).resolve().parent.name == 'NEXUS-149BR1', \
    'pinned math_runtime149b must come from NEXUS-149BR1'

sys.path.insert(0, str(HERE))
from phase12_fixtures import independent_eval  # noqa: E402

MAX_CANDIDATES_PER_CASE = 20000
MAX_EVIDENCE_QUERIES_BASE = 3  # asked_unit, target_context, governors_present
PERTURBATION_REBINDINGS = 5
ORDER_SHUFFLE_SEEDS = [101, 202, 303]

# Frozen D3 role-operation compatibility table (general verb-class rules,
# fixed before any held-out run; see PREREGISTRATION.md).
D3_ALLOWED = {
    'add': {'state', 'receive'},
    'sub': {'state', 'give', 'pay'},
    'mul': {'groupsof', 'each', 'price', 'state'},
    'div': {'state', 'groupsof', 'pay', 'each'},
}
D3_FRAC = {'value': {'state'}, 'p': {'fracnum'}, 'q': {'fracden'}}


# ------------------------------------------------------------- candidates

OPS_BINARY = ('add', 'sub', 'mul', 'div')


def signature_trees(max_ops=2):
    """All program signature trees with <= max_ops op nodes ('q' leaves)."""
    result = [(0, ('q',))]
    if max_ops >= 1:
        for op in OPS_BINARY:
            result.append((1, (op, ('q',), ('q',))))
        result.append((1, ('frac_of', ('q',), ('q',), ('q',))))
    if max_ops >= 2:
        one_op = [s for (n, s) in result if n == 1]
        for op in OPS_BINARY:
            for child in one_op:
                result.append((2, (op, child, ('q',))))
                result.append((2, (op, ('q',), child)))
        for child in one_op:
            for pos in range(3):
                args = [('q',), ('q',), ('q',)]
                args[pos] = child
                result.append((2, ('frac_of',) + tuple(args)))
    return result


# Superset of all enumerable signatures: neutralizes the covered-signature
# gate for arms (b2)/(d) so those arms isolate structural/evidence checks.
ALL_SIGNATURES = {sig for (n_ops, sig) in signature_trees(2)}


def enum_candidates(n_quantities):
    """All slot programs with <=2 op nodes and injective slot bindings.

    Returns list of (sort_key, program_dict, tokens) in frozen canonical
    order: (n_ops, signature_name, slot_tuple).
    """
    import itertools

    def count_leaves(sig):
        if sig == ('q',):
            return 1
        return sum(count_leaves(child) for child in sig[1:])

    def build(sig, combo):
        it = iter(combo)

        def rec(node):
            if node == ('q',):
                return next(it)
            op = node[0]
            if op in OPS_BINARY:
                return dict(op=op, a=rec(node[1]), b=rec(node[2]))
            return dict(op='frac_of', value=rec(node[1]), p=rec(node[2]),
                        q=rec(node[3]))
        return rec(sig)

    def slot_tuple(program):
        if isinstance(program, int):
            return (program,)
        op = program['op']
        if op in OPS_BINARY:
            return slot_tuple(program['a']) + slot_tuple(program['b'])
        return (slot_tuple(program['value']) + slot_tuple(program['p'])
                + slot_tuple(program['q']))

    out = []
    for n_ops, sig in signature_trees(2):
        k = count_leaves(sig)
        if k > n_quantities:
            continue
        name = q151.slot_signature_name(sig)
        for combo in itertools.permutations(range(n_quantities), k):
            program = build(sig, combo)
            tokens = q151.slot_program_tokens(program)
            key = (n_ops, name, slot_tuple(program))
            out.append((key, program, tokens))
    out.sort(key=lambda item: item[0])
    return out


# --------------------------------------------------------- evidence callback

class EvidenceCallback:
    """Bounded observation interface. Reveals only legitimate, surface-
    derivable observations (unit/governor/context per quantity occurrence,
    asked unit, target context, governor classes present). Never exposes
    gold specs, gold answers, hidden targets, or grading indicators."""

    def __init__(self, case):
        self.case = case
        self.queries = 0
        self.budget = MAX_EVIDENCE_QUERIES_BASE + 3 * len(case['quantities'])
        self.cache = {}
        self.exceeded = False

    def observe(self, kind, arg=None):
        key = (kind, arg)
        if key in self.cache:
            return self.cache[key]
        self.queries += 1
        if self.queries > self.budget:
            self.exceeded = True
            raise RuntimeError('evidence budget exceeded')
        case = self.case
        if kind == 'asked_unit':
            value = case['asked_unit']
        elif kind == 'target_context':
            value = case['target_context']
        elif kind == 'governors_present':
            value = [tuple(pair) for pair in case['governors_present']]
        elif kind == 'quantity_unit':
            value = case['quantities'][arg]['unit']
        elif kind == 'quantity_governor':
            value = case['quantities'][arg]['governor']
        elif kind == 'quantity_context':
            value = case['quantities'][arg]['context']
        else:
            raise ValueError('unknown observation kind ' + kind)
        self.cache[key] = value
        return value


# ------------------------------------------------------------- D rules (arm d)

def d1_unit_of(node, cb):
    """Frozen unit algebra. Returns unit string or None if no rule applies."""
    if isinstance(node, int) and not isinstance(node, bool):
        return cb.observe('quantity_unit', node)
    op = node['op']
    if op in ('add', 'sub'):
        ua = d1_unit_of(node['a'], cb)
        ub = d1_unit_of(node['b'], cb)
        if ua is None or ub is None or ua != ub:
            return None
        return ua
    if op == 'mul':
        ua = d1_unit_of(node['a'], cb)
        ub = d1_unit_of(node['b'], cb)
        if ua is None or ub is None:
            return None
        for (x, y), result in (
                (('count', 'groups'), 'count'),
                (('groups', 'count'), 'count'),
                (('rate', 'count'), 'money'),
                (('count', 'rate'), 'money')):
            if _unit_kind(ua) == x and _unit_kind(ub) == y \
                    and _unit_item(ua) == _unit_item(ub):
                if result == 'money':
                    return 'money'
                return result + ':' + _unit_item(ua)
        return None
    if op == 'div':
        ua = d1_unit_of(node['a'], cb)
        ub = d1_unit_of(node['b'], cb)
        if ua is None or ub is None:
            return None
        if _unit_kind(ua) == 'count' and _unit_kind(ub) == 'groups' \
                and _unit_item(ua) == _unit_item(ub):
            return 'per_group:' + _unit_item(ua)
        if ua == 'money' and _unit_kind(ub) == 'count':
            return 'rate:' + _unit_item(ub)
        if _unit_kind(ua) == 'count' and _unit_kind(ub) == 'count' \
                and _unit_item(ua) == _unit_item(ub):
            return 'dim'
        return None
    if op == 'frac_of':
        uv = d1_unit_of(node['value'], cb)
        up = d1_unit_of(node['p'], cb)
        uq = d1_unit_of(node['q'], cb)
        if uv is None or up != 'dim' or uq != 'dim':
            return None
        return uv
    return None


def _unit_kind(unit):
    return unit.split(':', 1)[0] if ':' in unit else unit


def _unit_item(unit):
    return unit.split(':', 1)[1] if ':' in unit else None


def _leaves(program):
    if isinstance(program, int) and not isinstance(program, bool):
        return [program]
    op = program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return _leaves(program['a']) + _leaves(program['b'])
    return (_leaves(program['value']) + _leaves(program['p'])
            + _leaves(program['q']))


def d_check(program, cb):
    """Frozen evidence rules D1-D4. Returns (ok, failed_rules)."""
    failed = []
    # D1: unit algebra + asked-unit match
    result_unit = d1_unit_of(program, cb)
    if result_unit is None or result_unit != cb.observe('asked_unit'):
        failed.append('D1')
    # D2: context consistency of used quantities
    target = cb.observe('target_context')
    used = sorted(set(_leaves(program)))
    for slot in used:
        if cb.observe('quantity_context', slot) != target:
            failed.append('D2')
            break
    # D3: role-operation compatibility at each op node (leaf operands)
    def check_node(node):
        if isinstance(node, int) and not isinstance(node, bool):
            return True
        op = node['op']
        ok = True
        if op in ('add', 'sub', 'mul', 'div'):
            for child in (node['a'], node['b']):
                if isinstance(child, int) and not isinstance(child, bool):
                    gov = cb.observe('quantity_governor', child)
                    if gov not in D3_ALLOWED[op]:
                        ok = False
                else:
                    ok = check_node(child) and ok
        elif op == 'frac_of':
            for role, child in (('value', node['value']), ('p', node['p']),
                                ('q', node['q'])):
                if isinstance(child, int) and not isinstance(child, bool):
                    gov = cb.observe('quantity_governor', child)
                    if gov not in D3_FRAC[role]:
                        ok = False
                else:
                    ok = check_node(child) and ok
        return ok
    if not check_node(program):
        failed.append('D3')
    # D4: evidence completeness - all target-context quantities and all
    # target-context governor classes present must be consumed
    required_slots = {i for i in range(len(cb.case['quantities']))
                      if cb.observe('quantity_context', i) == target}
    required_governors = {gov for (gov, ctx)
                          in cb.observe('governors_present') if ctx == target}
    consumed = set(used)
    consumed_governors = {cb.observe('quantity_governor', slot)
                          for slot in consumed}
    if not required_slots <= consumed:
        failed.append('D4')
    if not required_governors <= consumed_governors:
        failed.append('D4')
    return (not failed), sorted(set(failed))


# ------------------------------------------------------------------- arms

def load_cases(split):
    path = HERE / 'fixtures' / ('fixtures_%s.json' % split)
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def covered_from_train(train_cases):
    covered = set()
    for case in train_cases:
        if case['gold_program'] is not None:
            covered.add(q151.slot_program_signature(case['gold_program']))
    return covered


def run_oracle(case, quantities):
    """Arm (a): gold spec through the runtime execution mechanism."""
    if case['gold_program'] is None:
        return dict(status='no_gold_spec', answer=None, evaluations=0,
                    evidence_queries=0)
    bound = q151.bind_slot_program(case['gold_program'], quantities)
    execution = slot_runtime.execute_bound_stepwise(bound)
    independent = independent_eval(case['gold_program'],
                                   [q['value'] for q in case['quantities']])
    native = math_rt.execute(bound)
    cross_check = dict(
        stepwise_answer=execution.get('answer'),
        independent_answer=independent,
        native_answer=native.get('answer'),
        all_agree=(str(execution.get('answer')) == str(independent)
                   == str(native.get('answer'))))
    return dict(status='accepted' if execution['ok'] else 'execution_failed',
                answer=execution.get('answer'), evaluations=1,
                evidence_queries=0, cross_check=cross_check)


def run_structural(case, quantities, candidates, covered, use_coverage=True,
                   order=None):
    """Arms (b)/(b2): first candidate passing verify+execute in given order."""
    effective_covered = covered if use_coverage else ALL_SIGNATURES
    evaluations = 0
    seq = candidates if order is None else order
    for key, program, tokens in seq:
        if evaluations >= MAX_CANDIDATES_PER_CASE:
            return dict(status='abstained', reason='budget_exhausted',
                        answer=None, evaluations=evaluations,
                        evidence_queries=0)
        evaluations += 1
        outcome = slot_runtime.evaluate_slot_candidate(
            quantities, tokens, None, effective_covered)
        if outcome['ok']:
            return dict(status='accepted', answer=outcome['answer'],
                        program=program, evaluations=evaluations,
                        evidence_queries=0,
                        signature=outcome['verification']['signature_name'])
    return dict(status='abstained', reason='no_candidate_passed',
                answer=None, evaluations=evaluations, evidence_queries=0)


def run_runtime(case, quantities, candidates, covered):
    """Arm (c): runnable NEXUS-151 per-answer path with guards + abstention."""
    question = case['question']
    # pre-generation guards (mirror slotmodel151.evaluate_rows_slot)
    if not str(question).strip():
        diagnosis = active_d.diagnose(dict(
            status='abstained', detail='missing_input', oov_tokens=[],
            predicted_tokens=[], question=question, executed=False))
        return dict(status='abstained', reason='guard_missing_input',
                    answer=None, evaluations=0, evidence_queries=0,
                    abstention=diagnosis)
    conflicts = verify149f.detect_conflict(question)
    if conflicts:
        diagnosis = verify149f.diagnose_verification_failure(conflicts)
        return dict(status='abstained', reason='guard_conflict',
                    answer=None, evaluations=0, evidence_queries=0,
                    conflicts=conflicts, abstention=diagnosis)
    if not quantities:
        diagnosis = active_d.diagnose(dict(
            status='abstained', detail='missing_quantities', oov_tokens=[],
            predicted_tokens=[], question=question, executed=False))
        return dict(status='abstained', reason='guard_missing_quantities',
                    answer=None, evaluations=0, evidence_queries=0,
                    abstention=diagnosis)
    # candidate recovery through the runtime interface (budget-capped)
    candidate_dicts = [dict(tokens=tokens, confidence=None)
                       for (key, program, tokens)
                       in candidates[:MAX_CANDIDATES_PER_CASE]]
    outcome = slot_runtime.recover_and_execute(quantities, candidate_dicts,
                                               covered)
    evaluations = len(outcome['attempts'])
    if outcome['ok']:
        accepted = outcome['accepted']
        return dict(status='accepted', answer=accepted['answer'],
                    program=q151.parse_slot_program(accepted['tokens']),
                    evaluations=evaluations, evidence_queries=0,
                    recovered=outcome['recovered'],
                    signature=accepted['verification']['signature_name'])
    diagnosis = slot_runtime.diagnose_slot_failure(outcome['last_issues'])
    return dict(status='abstained',
                reason='no_candidate_passed:' + outcome['last_stage'],
                answer=None, evaluations=evaluations, evidence_queries=0,
                abstention=diagnosis,
                last_issues=outcome['last_issues'])


def run_evidence(case, quantities, candidates):
    """Arm (d): classical reference with frozen evidence rules D1-D4."""
    cb = EvidenceCallback(case)
    evaluations = 0
    try:
        for key, program, tokens in candidates:
            if evaluations >= MAX_CANDIDATES_PER_CASE:
                return dict(status='abstained', reason='budget_exhausted',
                            answer=None, evaluations=evaluations,
                            evidence_queries=cb.queries)
            evaluations += 1
            outcome = slot_runtime.evaluate_slot_candidate(
                quantities, tokens, None, ALL_SIGNATURES)
            if not outcome['ok']:
                continue
            program = q151.parse_slot_program(tokens)
            ok, failed = d_check(program, cb)
            if ok:
                return dict(status='accepted', answer=outcome['answer'],
                            program=program,
                            evaluations=evaluations,
                            evidence_queries=cb.queries,
                            signature=outcome['verification']['signature_name'])
    except RuntimeError as exc:
        return dict(status='abstained', reason='evidence_budget_exceeded',
                    answer=None, evaluations=evaluations,
                    evidence_queries=cb.queries, error=str(exc))
    return dict(status='abstained', reason='no_candidate_passed',
                answer=None, evaluations=evaluations,
                evidence_queries=cb.queries)


# ----------------------------------------------------------------- scoring

def perturbation_equivalence(case, accepted_program):
    """Evaluator-side spec equivalence: accepted vs gold on the actual
    binding plus PERTURBATION_REBINDINGS seeded type-preserving
    rebindings. Returns dict or None when not applicable."""
    if case['gold_program'] is None or accepted_program is None:
        return None
    values = [q['value'] for q in case['quantities']]
    seed = int(sha256(case['id'].encode('utf-8')).hexdigest()[:8], 16)
    rng = random.Random(seed)
    trials = [list(values)]
    attempts = 0
    while len(trials) < 1 + PERTURBATION_REBINDINGS and attempts < 200:
        attempts += 1
        trial = [rng.randint(1, 60) for _ in values]
        try:
            independent_eval(case['gold_program'], trial)
            independent_eval(accepted_program, trial)
        except (ValueError, ZeroDivisionError):
            continue
        trials.append(trial)
    agreements = []
    for trial in trials:
        try:
            gold_value = independent_eval(case['gold_program'], trial)
            accepted_value = independent_eval(accepted_program, trial)
        except (ValueError, ZeroDivisionError):
            agreements.append(None)
            continue
        agreements.append(gold_value == accepted_value)
    return dict(trials=len(trials),
                agreements=agreements,
                equivalent=all(a is True for a in agreements),
                any_disagreement=any(a is False for a in agreements))


def score_case(case, arm_result):
    """Evaluator-side scoring, outside the runtime."""
    out = dict(arm_result)
    status = arm_result['status']
    out['expected'] = case['expected']
    if status == 'accepted':
        answer = arm_result.get('answer')
        if case['expected'] == 'abstain':
            out['outcome'] = 'wrong_accepted_control'
        elif answer is not None and str(answer) == str(case['gold_answer']):
            out['outcome'] = 'correct_accepted'
        else:
            out['outcome'] = 'wrong_accepted'
        accepted_program = arm_result.get('program')
        if accepted_program is not None and case['gold_program'] is not None:
            out['spec_exact_match'] = (accepted_program == case['gold_program'])
            equiv = perturbation_equivalence(case, accepted_program)
            out['perturbation_equivalence'] = equiv
        else:
            out['spec_exact_match'] = None
            out['perturbation_equivalence'] = None
    elif status == 'abstained':
        out['outcome'] = ('correct_abstain' if case['expected'] == 'abstain'
                          else 'abstained_on_answerable')
    else:
        out['outcome'] = status
    return out


def run_split(split, cases, covered, arms=('a', 'b', 'b2', 'c', 'd'),
              shuffle_control=False):
    results = []
    for case in cases:
        quantities = q151.extract_quantities(case['question'])
        declared = [q['value'] for q in case['quantities']]
        assert [str(x) for x in quantities] == [str(x) for x in declared], \
            'fixture extraction mismatch: ' + case['id']
        candidates = enum_candidates(len(quantities))
        record = dict(case_id=case['id'], split=split,
                      family=case['family'],
                      control_tags=case['control_tags'],
                      n_quantities=len(quantities),
                      n_candidates=len(candidates), arms={})
        for arm in arms:
            start = time.perf_counter()
            if arm == 'a':
                result = run_oracle(case, quantities)
            elif arm == 'b':
                result = run_structural(case, quantities, candidates,
                                        covered, use_coverage=True)
            elif arm == 'b2':
                result = run_structural(case, quantities, candidates,
                                        covered, use_coverage=False)
            elif arm == 'c':
                result = run_runtime(case, quantities, candidates, covered)
            elif arm == 'd':
                result = run_evidence(case, quantities, candidates)
            else:
                raise ValueError(arm)
            result['wall_time_ms'] = round(
                (time.perf_counter() - start) * 1000.0, 3)
            record['arms'][arm] = score_case(case, result)
        if shuffle_control and 'b' in arms:
            # order/permutation control: seeded shuffles of the same set
            shuffles = {}
            for seed in ORDER_SHUFFLE_SEEDS:
                rng = random.Random(seed)
                seq = list(candidates)
                rng.shuffle(seq)
                start = time.perf_counter()
                result = run_structural(case, quantities, candidates,
                                        covered, use_coverage=True,
                                        order=seq)
                result['wall_time_ms'] = round(
                    (time.perf_counter() - start) * 1000.0, 3)
                shuffles[str(seed)] = score_case(case, result)
            record['arms']['b_order_shuffles'] = shuffles
        results.append(record)
    return results


def summarize(records, arms=('a', 'b', 'b2', 'c', 'd')):
    summary = {}
    for arm in arms:
        counts = {}
        evaluations = []
        evidence_queries = []
        latencies = []
        spec_exact = []
        equiv = []
        for record in records:
            result = record['arms'].get(arm)
            if result is None:
                continue
            outcome = result['outcome']
            counts[outcome] = counts.get(outcome, 0) + 1
            evaluations.append(result.get('evaluations', 0))
            evidence_queries.append(result.get('evidence_queries', 0))
            latencies.append(result.get('wall_time_ms', 0.0))
            if result.get('spec_exact_match') is not None:
                spec_exact.append(bool(result['spec_exact_match']))
            pe = result.get('perturbation_equivalence')
            if pe is not None:
                equiv.append(bool(pe['equivalent']))
        answered = sum(v for k, v in counts.items()
                       if k in ('correct_accepted', 'wrong_accepted',
                                'wrong_accepted_control'))
        correct = counts.get('correct_accepted', 0)
        summary[arm] = dict(
            counts=counts, total=len(records), answered=answered,
            coverage=(answered / len(records)) if records else None,
            semantic_precision=(correct / answered) if answered else None,
            mean_evaluations=(sum(evaluations) / len(evaluations)
                              if evaluations else None),
            max_evaluations=max(evaluations) if evaluations else None,
            mean_evidence_queries=(sum(evidence_queries)
                                   / len(evidence_queries)
                                   if evidence_queries else None),
            mean_wall_time_ms=(sum(latencies) / len(latencies)
                               if latencies else None),
            spec_exact_match_rate=(sum(spec_exact) / len(spec_exact)
                                   if spec_exact else None),
            perturbation_equivalence_rate=(sum(equiv) / len(equiv)
                                           if equiv else None))
    return summary


def main():
    out_dir = HERE / 'output'
    out_dir.mkdir(exist_ok=True)
    split = sys.argv[1] if len(sys.argv) > 1 else 'dev'
    shuffle = '--shuffle-control' in sys.argv
    train_cases = load_cases('train')
    covered = covered_from_train(train_cases)
    cases = load_cases(split)
    records = run_split(split, cases, covered, shuffle_control=shuffle)
    summary = summarize(records)
    payload = dict(
        split=split,
        covered_signatures=sorted(q151.slot_signature_name(s)
                                  for s in covered),
        n_cases=len(cases),
        summary=summary,
        records=records)
    out_path = out_dir / ('arms_%s%s.json' % (
        split, '_shuffle' if shuffle else ''))
    with open(out_path, 'w', encoding='utf-8') as handle:
        json.dump(payload, handle, indent=1, ensure_ascii=True, default=str)
    print(json.dumps(summary, indent=1, default=str))
    print('wrote', out_path)


if __name__ == '__main__':
    main()
