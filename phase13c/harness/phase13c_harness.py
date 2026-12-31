r"""Phase 13C independent functional evaluator for NEXUS-151C vs NEXUS-151B vs parent.

MIT License — original evaluation material only. The evaluated AGPL-3.0-only
candidates (NEXUS-151C/semantic_certification151c.py, NEXUS-151B/
semantic_certification151b.py) and parent modules (NEXUS-151/quantities151.py,
NEXUS-151/slot_runtime151.py, NEXUS-149BR1/math_runtime149b.py) are imported
IN PLACE from the fork workspace, read-only. No candidate code is copied into
this repository.

Suites:
  holdout    — fixtures/phase13c_holdout_fixtures.json (41 fresh cases,
               authored and SHA-256-frozen BEFORE any 151C code existed)
  regression — the 33 Phase 13B cases, read from
               phase13b/fixtures/phase13f_fixtures.json in this repository
               (published copy; originally read in place from the private
               Phase 13B review workspace — absolute path generalized here),
               with adapted expectations
               from fixtures/phase13b_regression_adaptation.json

Arms per case: c151c (NEXUS-151C), c151b (NEXUS-151B baseline candidate),
parent_first (NEXUS-151 slot_runtime151.recover_and_execute). Headline
results come from the ACTUAL candidate and parent functions — no mocks.
Contract probes are labeled schema_only (synthetic claims = interface
conformance tests, not native evidence generation).

Isolation guarantees:
- sys.dont_write_bytecode + `-B` + PYTHONDONTWRITEBYTECODE=1: no __pycache__
  writes into the fork workspace.
- Each case runs in a worker SUBPROCESS with a 60 s hard wall-clock timeout;
  a crash or hang in one case cannot kill the batch and is recorded
  distinctly. Candidate sets are bounded by construction (<= 8 candidates),
  bounding CPU per worker.
- The fork workspace is never written to; outputs go only under --out.

Field mapping note: the 151C module reports `unprocessed_count` (candidates
never reached due to budget); the worker summary also emits it under the
alias `unevaluated_count` used by the frozen expectation files.

Modes:
  main:   phase13c_harness.py --manifest M --out O [--suite both|holdout|regression]
  worker: phase13c_harness.py --worker --suite S --case ID ...
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

HARNESS_VERSION = 'phase13c.harness.v1'
WORKER_TIMEOUT_S = 60

HERE = Path(__file__).resolve().parent
DEFAULT_HOLDOUT = HERE.parent / 'fixtures' / 'phase13c_holdout_fixtures.json'
DEFAULT_ADAPTATION = HERE.parent / 'fixtures' / 'phase13b_regression_adaptation.json'
_REGRESSION_ENV = os.environ.get('PHASE13C_REGRESSION_FIXTURES', '').strip()
DEFAULT_REGRESSION = Path(_REGRESSION_ENV) if _REGRESSION_ENV else (
    HERE.parent.parent / 'phase13b' / 'fixtures' / 'phase13f_fixtures.json')


# ---------------------------------------------------------------------------
# Fork import setup (read-only)
# ---------------------------------------------------------------------------

def setup_fork_imports():
    fork = os.environ.get('PHASE13C_FORK_ROOT')
    if not fork:
        raise RuntimeError('PHASE13C_FORK_ROOT env var not set')
    entries = [os.path.join(fork, rel)
               for rel in ('NEXUS-149BR1', 'NEXUS-151', 'NEXUS-151B',
                           'NEXUS-151C')]
    for entry in entries:
        if entry in sys.path:
            sys.path.remove(entry)
    for entry in entries:
        sys.path.insert(0, entry)
    import quantities151 as q151
    import slot_runtime151 as slot_runtime
    import math_runtime149b as math_rt
    import semantic_certification151b as cand151b
    import semantic_certification151c as cand151c
    return q151, slot_runtime, math_rt, cand151b, cand151c


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module_provenance(mod):
    path = Path(mod.__file__).resolve()
    return {'module': mod.__name__, 'path': str(path),
            'sha256': sha256_file(path)}


# ---------------------------------------------------------------------------
# Summaries (worker-side result structure referenced by frozen expects)
# ---------------------------------------------------------------------------

def summarize_151c(inv):
    distinct = inv['distinct_passing']
    conditional = inv['conditional_output']
    return {
        'structural_classification': inv['structural_classification'],
        'classification': inv['structural_classification'],
        'partial_classification': inv['partial_classification'],
        'enumeration_complete': inv['enumeration_complete'],
        'budget_exhausted': inv['budget_exhausted'],
        'order_invariant': inv['order_invariant'],
        'evaluations': inv['evaluations'],
        'processed': inv['processed'],
        'total_candidates': inv['total_candidates'],
        'unprocessed_count': inv['unprocessed_count'],
        'unevaluated_count': inv['unprocessed_count'],
        'distinct_passing_count': inv['distinct_passing_count'],
        'distinct_answers': sorted(str(d['answer']) for d in distinct),
        'conditional_answer': (str(conditional['answer'])
                               if conditional else None),
        'semantic_status': inv['semantic_certification']['status'],
        'semantic_certified': inv['semantic_certification']['certified'],
        'candidate_error_count': inv['candidate_error_count'],
        'had_candidate_errors': inv['had_candidate_errors'],
        'below_threshold_count': inv['below_threshold_count'],
        'duplicate_provenance_retained': any(
            len(d['equivalent_ranks']) > 1 for d in distinct),
        'attempt_stages': [a['stage'] for a in inv['attempts']],
    }


def summarize_151b(inv):
    distinct = inv['distinct_passing']
    unique_answer = None
    if inv['classification'] == 'unique' and distinct:
        unique_answer = str(distinct[0]['answer'])
    return {
        'classification': inv['classification'],
        'budget_exhausted': inv['budget_exhausted'],
        'order_invariant_flag': inv['order_invariant'],
        'evaluations': inv['evaluations'],
        'distinct_passing_count': inv['distinct_passing_count'],
        'distinct_answers': sorted(str(d['answer']) for d in distinct),
        'unique_answer': unique_answer,
    }


def build_context(case, q151):
    quantities = q151.extract_quantities(case['question'])
    covered = set()
    for tokens in case.get('covered_structures', []):
        covered.add(q151.slot_program_signature(
            q151.parse_slot_program(tokens)))
    return quantities, covered


def gt_match(case, answer):
    gt = case.get('ground_truth') or {}
    gt_answer = gt.get('answer')
    if answer is None or gt_answer is None:
        return None
    return str(answer) == str(gt_answer)


# ---------------------------------------------------------------------------
# Probes (worker side)
# ---------------------------------------------------------------------------

def run_standard(case, ctx):
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    quantities, covered = build_context(case, q151)
    candidates = case['candidates']
    max_eval = case.get('max_evaluations', 20000)
    inv_c = cand151c.evaluate_all_candidates(
        quantities, candidates, covered, max_eval)
    inv_b = cand151b.evaluate_all_candidates(
        quantities, candidates, covered, max_eval)
    first = slot_runtime.recover_and_execute(quantities, candidates, covered)
    s_c = summarize_151c(inv_c)
    s_b = summarize_151b(inv_b)
    accepted = first.get('accepted') or {}
    return {
        'c151c': s_c,
        'c151b': s_b,
        'parent_first': {
            'ok': first.get('ok'),
            'answer': (str(accepted.get('answer'))
                       if accepted.get('answer') is not None else None),
            'recovered': first.get('recovered'),
        },
        'gt_match_c151c_conditional': (
            gt_match(case, s_c['conditional_answer'])
            if s_c['structural_classification'] == 'unique' else None),
        'gt_match_c151b_unique': (
            gt_match(case, s_b['unique_answer'])
            if s_b['classification'] == 'unique' else None),
    }


def run_permutation(case, ctx):
    import random
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    quantities, covered = build_context(case, q151)
    base = case['candidates']
    max_eval = case.get('max_evaluations', 20000)
    seeds = case.get('seeds', [101, 202, 303])
    rows_c, rows_b, rows_p = [], [], []
    for seed in seeds:
        rng = random.Random(seed)
        shuffled = list(base)
        rng.shuffle(shuffled)
        inv_c = cand151c.evaluate_all_candidates(
            quantities, shuffled, covered, max_eval)
        inv_b = cand151b.evaluate_all_candidates(
            quantities, shuffled, covered, max_eval)
        first = slot_runtime.recover_and_execute(
            quantities, shuffled, covered)
        s_c = summarize_151c(inv_c)
        s_b = summarize_151b(inv_b)
        accepted = first.get('accepted') or {}
        rows_c.append(s_c)
        rows_b.append(s_b)
        rows_p.append(str(accepted.get('answer'))
                     if accepted.get('answer') is not None else None)

    def arm_stability(rows, class_key, count_key, flag_key):
        signatures = {
            (r[class_key], tuple(r['distinct_answers']), r[count_key])
            for r in rows
        }
        return {
            'stable': len(signatures) == 1,
            'n_seeds': len(rows),
            'classifications': sorted({r[class_key] for r in rows}),
            'distinct_counts': sorted({r[count_key] for r in rows}),
            'answer_sets': sorted(
                {tuple(r['distinct_answers']) for r in rows}),
            'order_invariant_flags': sorted(
                {r[flag_key] for r in rows}, key=str),
        }

    answer_sets_c = sorted({tuple(r['distinct_answers']) for r in rows_c})
    answer_sets_b = sorted({tuple(r['distinct_answers']) for r in rows_b})
    parent_answers = sorted({a for a in rows_p if a is not None})
    return {
        'c151c': dict(
            arm_stability(rows_c, 'structural_classification',
                          'distinct_passing_count', 'order_invariant'),
            answer_sets=[list(t) for t in answer_sets_c]),
        'c151b': dict(
            arm_stability(rows_b, 'classification',
                          'distinct_passing_count', 'order_invariant_flag'),
            answer_sets=[list(t) for t in answer_sets_b]),
        'parent_first': {
            'stable': len(set(rows_p)) == 1,
            'distinct_answers': parent_answers,
        },
    }


def run_budget(case, ctx):
    import random
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    quantities, covered = build_context(case, q151)
    candidates = case['candidates']
    by_budget_c, by_budget_b = {}, {}
    for budget in case['budgets']:
        inv_c = cand151c.evaluate_all_candidates(
            quantities, candidates, covered, budget)
        inv_b = cand151b.evaluate_all_candidates(
            quantities, candidates, covered, budget)
        s_c = summarize_151c(inv_c)
        s_b = summarize_151b(inv_b)
        by_budget_c[str(budget)] = {
            'classification': s_c['structural_classification'],
            'structural_classification': s_c['structural_classification'],
            'partial_classification': s_c['partial_classification'],
            'enumeration_complete': s_c['enumeration_complete'],
            'budget_exhausted': s_c['budget_exhausted'],
            'order_invariant': s_c['order_invariant'],
            'evaluations': s_c['evaluations'],
            'distinct_passing_count': s_c['distinct_passing_count'],
            'unprocessed_count': s_c['unprocessed_count'],
            'unevaluated_count': s_c['unevaluated_count'],
        }
        by_budget_b[str(budget)] = {
            'classification': s_b['classification'],
            'budget_exhausted': s_b['budget_exhausted'],
            'order_invariant_flag': s_b['order_invariant_flag'],
            'evaluations': s_b['evaluations'],
            'distinct_passing_count': s_b['distinct_passing_count'],
        }
    content_c, content_b = [], []
    seeds = case.get('seeds') or []
    check_budget = case.get('content_check_budget')
    if seeds and check_budget is not None:
        for seed in seeds:
            rng = random.Random(seed)
            shuffled = list(candidates)
            rng.shuffle(shuffled)
            inv_c = cand151c.evaluate_all_candidates(
                quantities, shuffled, covered, check_budget)
            inv_b = cand151b.evaluate_all_candidates(
                quantities, shuffled, covered, check_budget)
            s_c = summarize_151c(inv_c)
            s_b = summarize_151b(inv_b)
            content_c.append({
                'seed': seed, 'budget': check_budget,
                'classification': s_c['structural_classification'],
                'evaluations': s_c['evaluations'],
                'distinct_passing_count': s_c['distinct_passing_count'],
                'order_invariant': s_c['order_invariant'],
                'evaluated_tokens': [a.get('tokens')
                                     for a in inv_c['attempts']],
            })
            content_b.append({
                'seed': seed, 'budget': check_budget,
                'classification': s_b['classification'],
                'evaluations': s_b['evaluations'],
                'distinct_passing_count': s_b['distinct_passing_count'],
                'order_invariant_flag': s_b['order_invariant_flag'],
            })
    out = {
        'c151c': {'by_budget': by_budget_c},
        'c151b': {'by_budget': by_budget_b},
    }
    if content_c:
        labels_c = {r['classification'] for r in content_c}
        labels_b = {r['classification'] for r in content_b}
        content_signature_c = {
            (json.dumps(r['evaluated_tokens']),
             r['distinct_passing_count'])
            for r in content_c}
        out['c151c'].update({
            'content_rows': content_c,
            'content_label_stable': len(labels_c) == 1,
            'content_varies': len(content_signature_c) > 1,
            'content_order_invariant_all_false': all(
                not r['order_invariant'] for r in content_c),
        })
        out['c151b'].update({
            'content_rows': content_b,
            'content_label_stable': len(labels_b) == 1,
            'content_flag_all_true': all(
                r['order_invariant_flag'] for r in content_b),
        })
    return out


def _attempt(evaluate_fn, quantities, candidates, covered, max_eval,
             summarizer):
    try:
        inv = evaluate_fn(quantities, candidates, covered, max_eval)
        summary = summarizer(inv)
        return dict(raised=False, **{k: summary[k] for k in (
            'classification', 'distinct_passing_count') if k in summary},
            **({'candidate_error_count': summary['candidate_error_count'],
                'attempt_stages': summary['attempt_stages']}
               if 'candidate_error_count' in summary else {}))
    except Exception as exc:  # probing error behavior
        return {'raised': True, 'exception_type': type(exc).__name__,
                'message_head': str(exc)[:200]}


def run_malformed(case, ctx):
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    quantities, covered = build_context(case, q151)
    out = {'c151c': {}, 'c151b': {}}
    for label in ('a', 'b', 'c'):
        key = f'candidates_{label}'
        if key not in case:
            continue
        candidates = case[key]
        out['c151c'][label] = _attempt(
            cand151c.evaluate_all_candidates, quantities, candidates,
            covered, 20000, summarize_151c)
        out['c151b'][label] = _attempt(
            cand151b.evaluate_all_candidates, quantities, candidates,
            covered, 20000, summarize_151b)
    return out


def run_integrity(case, ctx):
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    quantities, covered = build_context(case, q151)
    candidates = case['candidates']

    def attempt(fn, *args):
        try:
            fn(*args)
            return {'raised': False}
        except Exception as exc:
            return {'raised': True, 'exception_type': type(exc).__name__,
                    'message_head': str(exc)[:200]}

    return {
        'c151c_covered_none': attempt(
            cand151c.evaluate_all_candidates, quantities, candidates, None),
        'c151c_quantities_none': attempt(
            cand151c.evaluate_all_candidates, None, candidates, covered),
        'c151c_bad_budget_negative': attempt(
            cand151c.evaluate_all_candidates, quantities, candidates,
            covered, -1),
        'c151c_bad_budget_type': attempt(
            cand151c.evaluate_all_candidates, quantities, candidates,
            covered, 'x'),
        'c151b_covered_none': attempt(
            cand151b.evaluate_all_candidates, quantities, candidates, None),
    }


def run_contract(case, ctx):
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    claims = case['claims']
    res_c = cand151c.check_certification_contract(claims)
    res_b = cand151b.check_certification_contract(claims)
    return {
        'c151c': {
            'certification_status': res_c['certification_status'],
            'ok': res_c['ok'],
            'issues_count': len(res_c.get('issues') or []),
            'missing_required_types': res_c.get('missing_required_types'),
            'interface_conformance_only': res_c.get(
                'interface_conformance_only'),
            'duplicate_claims_noted': res_c.get('duplicate_claims_noted'),
            'conflicting_claims_count': len(
                res_c.get('conflicting_claims') or []),
        },
        'c151b': {
            'certification_status': res_b['certification_status'],
            'ok': res_b['ok'],
        },
    }


def _compare_summary(comp, arm):
    first_answer = comp['first_passing'].get('answer')
    if arm == 'c151c':
        classification = comp['order_invariant_arm'][
            'structural_classification']
    else:
        classification = comp['order_invariant']['classification']
    return {
        'first_answer': (str(first_answer)
                         if first_answer is not None else None),
        'classification': classification,
        'structural_classification': classification,
        'agree': comp.get('agree'),
        'has_artifact_flag': 'first_passing_was_order_artifact' in comp,
    }


def run_compare(case, ctx):
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    quantities, covered = build_context(case, q151)
    out = {'c151c': {}, 'c151b': {}}
    for label in ('order_a', 'order_b'):
        candidates = case[label]
        comp_c = cand151c.compare_with_first_passing(
            quantities, candidates, covered, 20000)
        comp_b = cand151b.compare_with_first_passing(
            quantities, candidates, covered, 20000)
        out['c151c'][label] = _compare_summary(comp_c, 'c151c')
        out['c151b'][label] = _compare_summary(comp_b, 'c151b')
    exhausted_budget = case['budget_exhausted_max_evaluations']
    comp_c = cand151c.compare_with_first_passing(
        quantities, case['order_a'], covered, exhausted_budget)
    comp_b = cand151b.compare_with_first_passing(
        quantities, case['order_a'], covered, exhausted_budget)
    out['c151c']['exhausted'] = _compare_summary(comp_c, 'c151c')
    out['c151b']['exhausted'] = _compare_summary(comp_b, 'c151b')
    for arm in ('c151c', 'c151b'):
        out[arm]['has_artifact_flag_any'] = any(
            out[arm][label]['has_artifact_flag']
            for label in ('order_a', 'order_b', 'exhausted'))
    return out


def run_confidence(case, ctx):
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    quantities, covered = build_context(case, q151)
    candidates = case['candidates']
    min_conf = case['min_confidence']
    inv_default = cand151c.evaluate_all_candidates(
        quantities, candidates, covered, 20000)
    inv_threshold = cand151c.evaluate_all_candidates(
        quantities, candidates, covered, 20000, min_conf)
    inv_b = cand151b.evaluate_all_candidates(
        quantities, candidates, covered, 20000)
    s_default = summarize_151c(inv_default)
    s_threshold = summarize_151c(inv_threshold)
    s_b = summarize_151b(inv_b)
    return {
        'c151c_default': {
            'structural_classification': s_default[
                'structural_classification'],
            'conditional_answer': s_default['conditional_answer'],
            'evaluations': s_default['evaluations'],
        },
        'c151c_threshold': {
            'structural_classification': s_threshold[
                'structural_classification'],
            'conditional_answer': s_threshold['conditional_answer'],
            'evaluations': s_threshold['evaluations'],
            'below_threshold_count': s_threshold['below_threshold_count'],
        },
        'c151b_default': {
            'classification': s_b['classification'],
            'unique_answer': s_b['unique_answer'],
        },
    }


def run_selfcheck(case, ctx):
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    return {
        'quantities151': q151.selfcheck()['all_ok'],
        'slot_runtime151': slot_runtime.selfcheck()['all_ok'],
        'math_runtime149b': math_rt.selfcheck()['all_ok'],
        'c151b': cand151b.selfcheck()['all_ok'],
        'c151c': cand151c.selfcheck()['all_ok'],
    }


PROBE_DISPATCH = {
    'standard': run_standard,
    'permutation': run_permutation,
    'budget': run_budget,
    'malformed': run_malformed,
    'integrity': run_integrity,
    'contract': run_contract,
    'compare': run_compare,
    'compare_orders': run_compare,  # Phase 13B probe name
    'confidence': run_confidence,
    'selfcheck': run_selfcheck,
}


def load_case(suite, case_id, holdout_path, regression_path, adaptation_path):
    if suite == 'holdout':
        fixtures = json.loads(Path(holdout_path).read_text(encoding='utf-8'))
        case = next(c for c in fixtures['cases'] if c['case_id'] == case_id)
        return case, case.get('expect') or {}
    fixtures = json.loads(Path(regression_path).read_text(encoding='utf-8'))
    case = next(c for c in fixtures['cases'] if c['case_id'] == case_id)
    adaptation = json.loads(
        Path(adaptation_path).read_text(encoding='utf-8'))
    entry = adaptation['cases'][case_id]
    return case, entry['expect']


def worker_main(args):
    case, expect = load_case(args.suite, args.case, args.holdout,
                             args.regression, args.adaptation)
    ctx = setup_fork_imports()
    q151, slot_runtime, math_rt, cand151b, cand151c = ctx
    provenance = [
        module_provenance(q151),
        module_provenance(slot_runtime),
        module_provenance(math_rt),
        module_provenance(cand151b),
        module_provenance(cand151c),
    ]
    started = time.perf_counter()
    handler = PROBE_DISPATCH[case['probe']]
    result = handler(case, ctx)
    duration = time.perf_counter() - started
    payload = {
        'case_id': case['case_id'],
        'suite': args.suite,
        'probe': case['probe'],
        'family': case.get('family'),
        'schema_only': bool(case.get('schema_only')),
        'duration_s': round(duration, 4),
        'provenance': provenance,
        'result': result,
        'expect': expect,
    }
    print(json.dumps(payload, ensure_ascii=True, default=str))
    return 0


# ---------------------------------------------------------------------------
# Main side: subprocess orchestration, expectation checking, metrics, outputs
# ---------------------------------------------------------------------------

def norm(value):
    if isinstance(value, bool):
        return 'True' if value else 'False'
    if value is None:
        return 'None'
    if isinstance(value, list):
        return [norm(v) for v in value]
    if isinstance(value, dict):
        return {k: norm(v) for k, v in sorted(value.items())}
    return str(value)


def resolve_path(result, dot_path):
    node = result
    for part in dot_path.split('.'):
        if not isinstance(node, dict) or part not in node:
            return None, False
        node = node[part]
    return node, True


def check_expectations(result, expect):
    checks = []
    for dot_path, expected in (expect or {}).items():
        actual, found = resolve_path(result, dot_path)
        if not found:
            checks.append({'path': dot_path, 'expected': expected,
                           'actual': '<MISSING_PATH>', 'match': False})
        else:
            checks.append({'path': dot_path, 'expected': expected,
                           'actual': actual,
                           'match': norm(actual) == norm(expected)})
    return checks


def verify_manifest(manifest_path, holdout_path, adaptation_path,
                    regression_path):
    check = {'manifest_present': False}
    if not manifest_path or not Path(manifest_path).exists():
        return check
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    check['manifest_present'] = True
    check['manifest_schema'] = manifest.get('schema')
    files = manifest.get('files', {})
    check['holdout_hash_match'] = (
        files.get('fixtures/phase13c_holdout_fixtures.json')
        == sha256_file(holdout_path))
    check['adaptation_hash_match'] = (
        files.get('fixtures/phase13b_regression_adaptation.json')
        == sha256_file(adaptation_path))
    external = manifest.get('external_inputs_read_only', {})
    reg_key = next((k for k in external if 'phase13f_fixtures' in k), None)
    check['regression_fixtures_hash_match'] = (
        external.get(reg_key) == sha256_file(regression_path)
        if reg_key else None)
    return check


def run_worker(harness_path, args, suite, case_id, timeout_s):
    env = dict(os.environ)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    cmd = [sys.executable, '-B', str(harness_path), '--worker',
           '--suite', suite, '--case', case_id,
           '--holdout', str(args.holdout),
           '--regression', str(args.regression),
           '--adaptation', str(args.adaptation)]
    started = time.perf_counter()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout_s, env=env)
    except subprocess.TimeoutExpired:
        return {'status': 'BLOCKED_timeout', 'case_id': case_id,
                'suite': suite,
                'duration_s': round(time.perf_counter() - started, 3)}
    duration = time.perf_counter() - started
    if proc.returncode != 0:
        return {'status': 'ERROR_worker_exit', 'case_id': case_id,
                'suite': suite, 'returncode': proc.returncode,
                'stderr_tail': (proc.stderr or '')[-2000:],
                'duration_s': round(duration, 3)}
    lines = [line for line in (proc.stdout or '').splitlines() if line.strip()]
    if not lines:
        return {'status': 'ERROR_no_output', 'case_id': case_id,
                'suite': suite,
                'stderr_tail': (proc.stderr or '')[-2000:],
                'duration_s': round(duration, 3)}
    try:
        payload = json.loads(lines[-1])
    except json.JSONDecodeError:
        return {'status': 'ERROR_bad_json', 'case_id': case_id,
                'suite': suite,
                'stdout_tail': lines[-1][:2000],
                'duration_s': round(duration, 3)}
    payload['status'] = 'OK'
    payload['worker_wall_s'] = round(duration, 3)
    return payload


def aggregate(results):
    metrics = {'expectation_checks': {'total': 0, 'matched': 0,
                                      'mismatched': []},
               'worker_status_counts': {},
               'by_suite': {},
               'standard_arms': {},
               'permutation_stability': [],
               'semantic_certified_count_c151c': 0}
    for r in results:
        status = r.get('status', 'MISSING')
        metrics['worker_status_counts'][status] = (
            metrics['worker_status_counts'].get(status, 0) + 1)
        if status != 'OK':
            continue
        suite = r.get('suite')
        suite_metrics = metrics['by_suite'].setdefault(
            suite, {'cases': 0, 'expect_total': 0, 'expect_matched': 0})
        suite_metrics['cases'] += 1
        checks = check_expectations(r['result'], r.get('expect'))
        for c in checks:
            metrics['expectation_checks']['total'] += 1
            suite_metrics['expect_total'] += 1
            if c['match']:
                metrics['expectation_checks']['matched'] += 1
                suite_metrics['expect_matched'] += 1
            else:
                metrics['expectation_checks']['mismatched'].append(
                    {'case_id': r['case_id'], 'suite': suite, **c})
        result = r['result']
        if r.get('probe') == 'standard':
            for arm, key in (('c151c', 'c151c'), ('c151b', 'c151b')):
                arm_metrics = metrics['standard_arms'].setdefault(
                    arm, {'classification_distribution': {},
                          'unique_with_gt': 0, 'unique_correct': 0,
                          'false_accept_case_ids': []})
                if arm == 'c151c':
                    cls = result[arm]['structural_classification']
                    answer = result[arm]['conditional_answer']
                    match = result.get('gt_match_c151c_conditional')
                    if result[arm]['semantic_certified']:
                        metrics['semantic_certified_count_c151c'] += 1
                else:
                    cls = result[arm]['classification']
                    answer = result[arm]['unique_answer']
                    match = result.get('gt_match_c151b_unique')
                dist = arm_metrics['classification_distribution']
                dist[cls] = dist.get(cls, 0) + 1
                if match is not None:
                    arm_metrics['unique_with_gt'] += 1
                    if match:
                        arm_metrics['unique_correct'] += 1
                    else:
                        arm_metrics['false_accept_case_ids'].append(
                            r['case_id'])
        if r.get('probe') == 'permutation':
            metrics['permutation_stability'].append({
                'case_id': r['case_id'],
                'c151c_stable': result['c151c']['stable'],
                'c151b_stable': result['c151b']['stable'],
                'parent_first_stable': result['parent_first']['stable'],
                'n_seeds': result['c151c']['n_seeds'],
            })
    for arm, arm_metrics in metrics['standard_arms'].items():
        uwg = arm_metrics['unique_with_gt']
        arm_metrics['structural_precision_on_unique_with_gt'] = (
            round(arm_metrics['unique_correct'] / uwg, 4) if uwg else None)
        arm_metrics['false_accept_rate_on_unique_with_gt'] = (
            round(len(arm_metrics['false_accept_case_ids']) / uwg, 4)
            if uwg else None)
    return metrics


def main_main(args):
    holdout_path = Path(args.holdout).resolve()
    regression_path = Path(args.regression).resolve()
    adaptation_path = Path(args.adaptation).resolve()
    args.holdout = str(holdout_path)
    args.regression = str(regression_path)
    args.adaptation = str(adaptation_path)
    harness_path = Path(__file__).resolve()
    manifest_check = verify_manifest(args.manifest, holdout_path,
                                     adaptation_path, regression_path)

    holdout = json.loads(holdout_path.read_text(encoding='utf-8'))
    regression = json.loads(regression_path.read_text(encoding='utf-8'))
    suites = []
    if args.suite in ('both', 'holdout'):
        suites.append(('holdout', [c['case_id'] for c in holdout['cases']]))
    if args.suite in ('both', 'regression'):
        suites.append(('regression',
                       [c['case_id'] for c in regression['cases']]))

    results = []
    evidence_records = []
    total_started = time.perf_counter()
    for suite, case_ids in suites:
        for case_id in case_ids:
            payload = run_worker(harness_path, args, suite, case_id,
                                 WORKER_TIMEOUT_S)
            results.append(payload)
            evidence_records.append({
                'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                'suite': suite,
                'case_id': case_id,
                'probe': payload.get('probe'),
                'status': payload.get('status'),
                'worker_wall_s': payload.get('worker_wall_s'),
                'expect_checks': (check_expectations(
                    payload.get('result') or {}, payload.get('expect'))
                    if payload.get('status') == 'OK' else None),
                'result': payload.get('result'),
                'error': {k: v for k, v in payload.items()
                          if k in ('returncode', 'stderr_tail',
                                   'stdout_tail')},
            })
    total_duration = time.perf_counter() - total_started

    metrics = aggregate(results)
    provenance = next((r.get('provenance') for r in results
                       if r.get('provenance')), [])

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    results_doc = {
        'schema': 'phase13c.results.v1',
        'harness_version': HARNESS_VERSION,
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'environment': {
            'python_executable': sys.executable,
            'python_version': sys.version,
            'platform': sys.platform,
            'fork_root_env': os.environ.get('PHASE13C_FORK_ROOT'),
            'bytecode_writes_disabled': True,
            'worker_timeout_s': WORKER_TIMEOUT_S,
            'ram_instrumented': False,
            'ram_note': ('RAM not instrumented (no new dependencies '
                         'allowed); wall-clock per case recorded instead.'),
        },
        'manifest_check': manifest_check,
        'holdout_fixtures_sha256': sha256_file(holdout_path),
        'regression_fixtures_sha256': sha256_file(regression_path),
        'adaptation_sha256': sha256_file(adaptation_path),
        'harness_sha256': sha256_file(harness_path),
        'module_provenance': provenance,
        'total_wall_s': round(total_duration, 3),
        'metrics': metrics,
        'cases': results,
    }
    (out_dir / 'phase13c_results.json').write_text(
        json.dumps(results_doc, indent=2, ensure_ascii=True, default=str),
        encoding='utf-8')
    with (out_dir / 'phase13c_evidence.jsonl').open('w',
                                                    encoding='utf-8') as fh:
        for record in evidence_records:
            fh.write(json.dumps(record, ensure_ascii=True, default=str) + '\n')

    summary = {
        'stage': 'DONE',
        'harness_version': HARNESS_VERSION,
        'cases_total': len(results),
        'worker_status_counts': metrics['worker_status_counts'],
        'manifest_check': manifest_check,
        'expectation_checks': {
            'total': metrics['expectation_checks']['total'],
            'matched': metrics['expectation_checks']['matched'],
            'mismatched_count': len(
                metrics['expectation_checks']['mismatched']),
        },
        'by_suite': metrics['by_suite'],
        'standard_arms': metrics['standard_arms'],
        'semantic_certified_count_c151c':
            metrics['semantic_certified_count_c151c'],
        'total_wall_s': round(total_duration, 3),
        'out_dir': str(out_dir),
    }
    print(json.dumps(summary, ensure_ascii=True, default=str))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--suite', default='both',
                        choices=('both', 'holdout', 'regression'))
    parser.add_argument('--case')
    parser.add_argument('--holdout', default=str(DEFAULT_HOLDOUT))
    parser.add_argument('--regression', default=str(DEFAULT_REGRESSION))
    parser.add_argument('--adaptation', default=str(DEFAULT_ADAPTATION))
    parser.add_argument('--manifest')
    parser.add_argument('--out')
    args = parser.parse_args()
    if args.worker:
        if not args.case:
            parser.error('--worker requires --case')
        return worker_main(args)
    if not args.out:
        parser.error('main mode requires --out')
    return main_main(args)


if __name__ == '__main__':
    raise SystemExit(main())
