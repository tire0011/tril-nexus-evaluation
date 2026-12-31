"""Phase 13B independent functional evaluator for the NEXUS-151B candidate.

MIT License — original evaluation material only. The evaluated AGPL-3.0-only
candidate (NEXUS-151B/semantic_certification151b.py) and its parent modules
(NEXUS-151/quantities151.py, NEXUS-151/slot_runtime151.py,
NEXUS-149BR1/math_runtime149b.py) are imported IN PLACE from the fork
workspace, read-only. No candidate code is copied into this repository.

Headline results come from the ACTUAL candidate functions and ACTUAL parent
structural functions — no mocks, no reconstructions. Contract-schema probes
are labeled schema_only and use synthetic claims (interface tests, not
native evidence generation).

Isolation guarantees:
- sys.dont_write_bytecode + `-B` + PYTHONDONTWRITEBYTECODE=1: no __pycache__
  writes into the fork workspace.
- Each case runs in a worker SUBPROCESS with a hard timeout; a crash or hang
  in one case cannot kill the batch and is recorded distinctly.
- The fork workspace is never written to; outputs go only under --out.

Modes:
  main:   phase13f_harness.py --fixtures F --manifest M --out O
  worker: phase13f_harness.py --worker --case ID --fixtures F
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

HARNESS_VERSION = 'phase13f.harness.v1'
WORKER_TIMEOUT_S = 60


# ---------------------------------------------------------------------------
# Fork import setup (read-only, mirrors NEXUS-151B/run.py resolution order)
# ---------------------------------------------------------------------------

def setup_fork_imports():
    fork = os.environ.get('PHASE13F_FORK_ROOT')
    if not fork:
        raise RuntimeError('PHASE13F_FORK_ROOT env var not set')
    entries = [os.path.join(fork, rel)
               for rel in ('NEXUS-149BR1', 'NEXUS-151', 'NEXUS-151B')]
    for entry in entries:
        if entry in sys.path:
            sys.path.remove(entry)
    for entry in entries:  # insert at 0 in reverse priority order
        sys.path.insert(0, entry)
    import quantities151 as q151
    import slot_runtime151 as slot_runtime
    import semantic_certification151b as cand
    return q151, slot_runtime, cand


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module_provenance(mod):
    path = Path(mod.__file__).resolve()
    return {
        'module': mod.__name__,
        'path': str(path),
        'sha256': sha256_file(path),
    }


# ---------------------------------------------------------------------------
# Case execution (worker side)
# ---------------------------------------------------------------------------

def build_context(case, q151):
    quantities = q151.extract_quantities(case['question'])
    covered = set()
    for tokens in case.get('covered_structures', []):
        covered.add(q151.slot_program_signature(
            q151.parse_slot_program(tokens)))
    return quantities, covered


def summarize_invariant(inv):
    return {
        'classification': inv['classification'],
        'evaluations': inv['evaluations'],
        'budget_exhausted': inv['budget_exhausted'],
        'total_candidates': inv['total_candidates'],
        'distinct_passing_count': inv['distinct_passing_count'],
        'distinct_passing': [
            {
                'first_rank': item['first_rank'],
                'tokens': item['tokens'],
                'answer': item['answer'],
                'signature_name': item['signature_name'],
            }
            for item in inv['distinct_passing']
        ],
        'order_invariant_flag': inv['order_invariant'],
        'attempts': [
            {
                'rank': a['rank'],
                'stage': a['stage'],
                'ok': a['ok'],
                'issues': a['issues'],
                'rolled_back': a['rolled_back'],
                'tokens': a['tokens'],
            }
            for a in inv['attempts']
        ],
    }


def summarize_first(first):
    accepted = first.get('accepted') or {}
    return {
        'ok': first.get('ok'),
        'answer': accepted.get('answer'),
        'recovered': first.get('recovered'),
        'attempts_count': len(first.get('attempts') or []),
    }


def gt_check(case, invariant_summary):
    gt = case.get('ground_truth') or {}
    gt_answer = gt.get('answer')
    if invariant_summary['classification'] != 'unique' or gt_answer is None:
        return None
    answer = invariant_summary['distinct_passing'][0]['answer'] \
        if invariant_summary['distinct_passing'] else None
    return str(answer) == str(gt_answer)


def run_standard(case, ctx):
    q151, slot_runtime, cand = ctx
    quantities, covered = build_context(case, q151)
    candidates = case['candidates']
    max_eval = case.get('max_evaluations', 20000)
    out = {
        'quantities': [str(q) for q in quantities],
        'n_candidates': len(candidates),
    }
    inv = cand.evaluate_all_candidates(
        quantities, candidates, covered, max_eval)
    out['invariant'] = summarize_invariant(inv)
    first = slot_runtime.recover_and_execute(quantities, candidates, covered)
    out['first_passing'] = summarize_first(first)
    out['compare'] = cand.compare_with_first_passing(
        quantities, candidates, covered, max_eval)
    out['ground_truth'] = case.get('ground_truth')
    out['answer_matches_ground_truth'] = gt_check(case, out['invariant'])
    out['expect'] = case.get('expect')
    return out


def run_permutation(case, ctx):
    import random
    q151, slot_runtime, cand = ctx
    quantities, covered = build_context(case, q151)
    base = case['candidates']
    max_eval = case.get('max_evaluations', 20000)
    rows = []
    for seed in case.get('seeds', [101, 202, 303]):
        rng = random.Random(seed)
        shuffled = list(base)
        rng.shuffle(shuffled)
        inv = cand.evaluate_all_candidates(
            quantities, shuffled, covered, max_eval)
        first = slot_runtime.recover_and_execute(
            quantities, shuffled, covered)
        inv_summary = summarize_invariant(inv)
        rows.append({
            'seed': seed,
            'invariant_classification': inv_summary['classification'],
            'invariant_distinct_count': inv_summary['distinct_passing_count'],
            'invariant_distinct_answers': sorted(
                str(item['answer']) for item in inv_summary['distinct_passing']),
            'invariant_first_ranks': [
                item['first_rank'] for item in inv_summary['distinct_passing']],
            'invariant_order_invariant_flag': inv_summary['order_invariant_flag'],
            'baseline_first_answer': (first.get('accepted') or {}).get('answer'),
            'baseline_ok': first.get('ok'),
        })
    invariant_signatures = {
        (r['invariant_classification'],
         tuple(r['invariant_distinct_answers']))
        for r in rows
    }
    baseline_answers = {str(r['baseline_first_answer']) for r in rows}
    return {
        'quantities': [str(q) for q in quantities],
        'rows': rows,
        'invariant_stable': len(invariant_signatures) == 1,
        'baseline_stable': len(baseline_answers) == 1,
        'baseline_distinct_answers': sorted(baseline_answers),
        'ground_truth': case.get('ground_truth'),
        'expect': case.get('expect'),
    }


def run_budget(case, ctx):
    import random
    q151, slot_runtime, cand = ctx
    quantities, covered = build_context(case, q151)
    candidates = case['candidates']
    table = []
    for budget in case['budgets']:
        inv = cand.evaluate_all_candidates(
            quantities, candidates, covered, budget)
        summary = summarize_invariant(inv)
        table.append({
            'budget': budget,
            'classification': summary['classification'],
            'evaluations': summary['evaluations'],
            'budget_exhausted': summary['budget_exhausted'],
            'distinct_passing_count': summary['distinct_passing_count'],
            'order_invariant_flag': summary['order_invariant_flag'],
        })
    content_rows = []
    seeds = case.get('seeds') or []
    if seeds:
        positive = [b for b in case['budgets'] if b > 0]
        check_budget = case.get('content_check_budget') or (
            min(positive) if positive else min(case['budgets']))
        for seed in seeds:
            rng = random.Random(seed)
            shuffled = list(candidates)
            rng.shuffle(shuffled)
            inv = cand.evaluate_all_candidates(
                quantities, shuffled, covered, check_budget)
            summary = summarize_invariant(inv)
            content_rows.append({
                'seed': seed,
                'budget': check_budget,
                'classification': summary['classification'],
                'evaluated_tokens_in_order': [
                    a['tokens'] for a in summary['attempts']],
                'distinct_first_ranks': [
                    item['first_rank']
                    for item in summary['distinct_passing']],
            })
    return {
        'quantities': [str(q) for q in quantities],
        'n_candidates': len(candidates),
        'budget_table': table,
        'exhaustion_content_permutation_check': content_rows,
        'ground_truth': case.get('ground_truth'),
        'expect': case.get('expect'),
    }


def run_malformed(case, ctx):
    q151, slot_runtime, cand = ctx
    quantities, covered = build_context(case, q151)
    out = {'quantities': [str(q) for q in quantities]}

    def attempt(candidates):
        try:
            inv = cand.evaluate_all_candidates(
                quantities, candidates, covered, 20000)
            return {
                'raised': False,
                'classification': inv['classification'],
                'attempt_stages': [a['stage'] for a in inv['attempts']],
                'distinct_passing_count': inv['distinct_passing_count'],
            }
        except Exception as exc:  # noqa: BLE001 - probing error behavior
            return {
                'raised': True,
                'exception_type': type(exc).__name__,
                'message': str(exc),
            }

    out['single_malformed_missing_tokens'] = attempt(case['candidates_a'])
    out['mixed_valid_then_malformed'] = attempt(case['candidates_b'])
    out['wellformed_bad_tokens_contrast'] = attempt(case['candidates_c'])
    out['expect'] = case.get('expect')
    return out


def run_compare_orders(case, ctx):
    q151, slot_runtime, cand = ctx
    quantities, covered = build_context(case, q151)
    out = {'quantities': [str(q) for q in quantities]}
    for label in ('order_a', 'order_b'):
        candidates = case[label]
        comp = cand.compare_with_first_passing(
            quantities, candidates, covered, 20000)
        first = slot_runtime.recover_and_execute(
            quantities, candidates, covered)
        out[label] = {
            'compare': comp,
            'first_passing_answer': (first.get('accepted') or {}).get('answer'),
        }
    exhausted = cand.compare_with_first_passing(
        quantities, case['order_a'], covered,
        case['budget_exhausted_max_evaluations'])
    out['budget_exhausted_variant'] = exhausted
    out['ground_truth'] = case.get('ground_truth')
    out['expect'] = case.get('expect')
    return out


def run_contract(case, ctx):
    _, _, cand = ctx
    result = cand.check_certification_contract(case['claims'])
    return {
        'schema_only': True,
        'claims': case['claims'],
        'result': result,
        'expect': case.get('expect'),
    }


def run_selfcheck(case, ctx):
    q151, slot_runtime, cand = ctx
    return {
        'quantities151': q151.selfcheck(),
        'slot_runtime151': slot_runtime.selfcheck(),
        'semantic_certification151b': cand.selfcheck(),
        'expect': case.get('expect'),
    }


PROBE_DISPATCH = {
    'standard': run_standard,
    'permutation': run_permutation,
    'budget': run_budget,
    'malformed': run_malformed,
    'compare_orders': run_compare_orders,
    'contract': run_contract,
    'selfcheck': run_selfcheck,
}


def worker_main(args):
    fixtures = json.loads(Path(args.fixtures).read_text(encoding='utf-8'))
    case = next(c for c in fixtures['cases'] if c['case_id'] == args.case)
    ctx = setup_fork_imports()
    q151, slot_runtime, cand = ctx
    provenance = [
        module_provenance(q151),
        module_provenance(slot_runtime),
        module_provenance(cand),
        module_provenance(sys.modules['math_runtime149b']),
    ]
    started = time.perf_counter()
    handler = PROBE_DISPATCH[case['probe']]
    result = handler(case, ctx)
    duration = time.perf_counter() - started
    payload = {
        'case_id': case['case_id'],
        'probe': case['probe'],
        'family': case.get('family'),
        'schema_only': bool(case.get('schema_only')),
        'duration_s': round(duration, 4),
        'provenance': provenance,
        'result': result,
    }
    print(json.dumps(payload, ensure_ascii=True, default=str))
    return 0


# ---------------------------------------------------------------------------
# Main side: subprocess orchestration, metrics, outputs
# ---------------------------------------------------------------------------

def verify_manifest(manifest_path, fixtures_path):
    if not manifest_path or not Path(manifest_path).exists():
        return {'manifest_present': False, 'fixtures_hash_match': None}
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    recorded = manifest.get('files', {}).get(
        Path(fixtures_path).name) or manifest.get('files', {}).get(
        str(fixtures_path))
    actual = sha256_file(fixtures_path)
    match = None
    if recorded:
        match = (recorded == actual)
    return {
        'manifest_present': True,
        'manifest_schema': manifest.get('schema'),
        'frozen_at': manifest.get('frozen_at'),
        'recorded_fixtures_sha256': recorded,
        'actual_fixtures_sha256': actual,
        'fixtures_hash_match': match,
    }


def run_worker(harness_path, fixtures_path, case_id, timeout_s):
    env = dict(os.environ)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    cmd = [sys.executable, '-B', str(harness_path), '--worker',
           '--case', case_id, '--fixtures', str(fixtures_path)]
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout_s, env=env)
    except subprocess.TimeoutExpired:
        return {
            'status': 'BLOCKED_timeout',
            'duration_s': round(time.perf_counter() - started, 3),
        }
    duration = time.perf_counter() - started
    if proc.returncode != 0:
        return {
            'status': 'ERROR_worker_exit',
            'returncode': proc.returncode,
            'stderr_tail': (proc.stderr or '')[-2000:],
            'duration_s': round(duration, 3),
        }
    lines = [line for line in (proc.stdout or '').splitlines() if line.strip()]
    if not lines:
        return {
            'status': 'ERROR_no_output',
            'stderr_tail': (proc.stderr or '')[-2000:],
            'duration_s': round(duration, 3),
        }
    try:
        payload = json.loads(lines[-1])
    except json.JSONDecodeError:
        return {
            'status': 'ERROR_bad_json',
            'stdout_tail': lines[-1][:2000],
            'duration_s': round(duration, 3),
        }
    payload['status'] = 'OK'
    payload['worker_wall_s'] = round(duration, 3)
    return payload


def aggregate(results):
    metrics = {}
    standard = [r for r in results
                if r.get('probe') == 'standard' and r.get('status') == 'OK']
    classifications = {}
    unique_with_gt = 0
    unique_correct = 0
    false_accepts = []
    abstentions = 0
    for r in standard:
        inv = r['result']['invariant']
        cls = inv['classification']
        classifications[cls] = classifications.get(cls, 0) + 1
        if cls in ('ambiguous', 'none', 'unresolved_budget_exhausted'):
            abstentions += 1
        match = r['result'].get('answer_matches_ground_truth')
        if cls == 'unique' and match is not None:
            unique_with_gt += 1
            if match:
                unique_correct += 1
            else:
                false_accepts.append(r['case_id'])
    metrics['standard_cases'] = {
        'total': len(standard),
        'classification_distribution': classifications,
        'abstain_count': abstentions,
        'coverage_unique_over_total': (
            round(classifications.get('unique', 0) / len(standard), 4)
            if standard else None),
        'unique_with_ground_truth': unique_with_gt,
        'unique_correct': unique_correct,
        'certification_precision_on_unique':
            (round(unique_correct / unique_with_gt, 4)
             if unique_with_gt else None),
        'false_accept_case_ids': false_accepts,
        'false_accept_rate_on_unique_with_gt':
            (round(len(false_accepts) / unique_with_gt, 4)
             if unique_with_gt else None),
    }
    perm = [r for r in results
            if r.get('probe') == 'permutation' and r.get('status') == 'OK']
    metrics['permutation_cases'] = [
        {
            'case_id': r['case_id'],
            'invariant_stable': r['result']['invariant_stable'],
            'baseline_stable': r['result']['baseline_stable'],
            'baseline_distinct_answers':
                r['result']['baseline_distinct_answers'],
            'n_seeds': len(r['result']['rows']),
        }
        for r in perm
    ]
    metrics['budget_cases'] = [
        {
            'case_id': r['case_id'],
            'budget_table': r['result']['budget_table'],
        }
        for r in results
        if r.get('probe') == 'budget' and r.get('status') == 'OK'
    ]
    metrics['contract_cases_schema_only'] = [
        {
            'case_id': r['case_id'],
            'certification_status': r['result']['result'].get(
                'certification_status'),
            'ok': r['result']['result'].get('ok'),
        }
        for r in results
        if r.get('probe') == 'contract' and r.get('status') == 'OK'
    ]
    metrics['malformed_cases'] = [
        {
            'case_id': r['case_id'],
            'single_malformed_missing_tokens':
                r['result']['single_malformed_missing_tokens'],
            'mixed_valid_then_malformed':
                r['result']['mixed_valid_then_malformed'],
            'wellformed_bad_tokens_contrast':
                r['result']['wellformed_bad_tokens_contrast'],
        }
        for r in results
        if r.get('probe') == 'malformed' and r.get('status') == 'OK'
    ]
    metrics['selfcheck_cases'] = [
        {
            'case_id': r['case_id'],
            'quantities151_all_ok':
                r['result']['quantities151']['all_ok'],
            'slot_runtime151_all_ok':
                r['result']['slot_runtime151']['all_ok'],
            'semantic_certification151b_all_ok':
                r['result']['semantic_certification151b']['all_ok'],
        }
        for r in results
        if r.get('probe') == 'selfcheck' and r.get('status') == 'OK'
    ]
    counts = {}
    for r in results:
        status = r.get('status', 'MISSING')
        counts[status] = counts.get(status, 0) + 1
    metrics['worker_status_counts'] = counts
    return metrics


def main_main(args):
    fixtures_path = Path(args.fixtures).resolve()
    fixtures = json.loads(fixtures_path.read_text(encoding='utf-8'))
    harness_path = Path(__file__).resolve()
    manifest_check = verify_manifest(args.manifest, fixtures_path)

    results = []
    evidence_records = []
    total_started = time.perf_counter()
    for case in fixtures['cases']:
        payload = run_worker(harness_path, fixtures_path, case['case_id'],
                             WORKER_TIMEOUT_S)
        results.append(payload)
        evidence_records.append({
            'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'case_id': case['case_id'],
            'probe': case['probe'],
            'family': case.get('family'),
            'schema_only': bool(case.get('schema_only')),
            'status': payload.get('status'),
            'worker_wall_s': payload.get('worker_wall_s'),
            'candidate_module_sha256': next(
                (p['sha256'] for p in payload.get('provenance', [])
                 if p['module'] == 'semantic_certification151b'), None),
            'result': payload.get('result'),
            'error': {k: v for k, v in payload.items()
                      if k in ('returncode', 'stderr_tail', 'stdout_tail')},
        })
    total_duration = time.perf_counter() - total_started

    metrics = aggregate(results)
    provenance = next(
        (r.get('provenance') for r in results if r.get('provenance')), [])

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    results_doc = {
        'schema': 'phase13f.results.v1',
        'harness_version': HARNESS_VERSION,
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'environment': {
            'python_executable': sys.executable,
            'python_version': sys.version,
            'platform': sys.platform,
            'fork_root_env': os.environ.get('PHASE13F_FORK_ROOT'),
            'bytecode_writes_disabled': True,
            'worker_timeout_s': WORKER_TIMEOUT_S,
            'ram_instrumented': False,
            'ram_note': 'RAM not instrumented (no new dependencies allowed); wall-clock per case recorded instead.',
        },
        'manifest_check': manifest_check,
        'fixtures_sha256': sha256_file(fixtures_path),
        'harness_sha256': sha256_file(harness_path),
        'module_provenance': provenance,
        'total_wall_s': round(total_duration, 3),
        'metrics': metrics,
        'cases': results,
    }
    (out_dir / 'phase13f_results.json').write_text(
        json.dumps(results_doc, indent=2, ensure_ascii=True, default=str),
        encoding='utf-8')
    with (out_dir / 'phase13f_evidence.jsonl').open('w', encoding='utf-8') as fh:
        for record in evidence_records:
            fh.write(json.dumps(record, ensure_ascii=True, default=str) + '\n')

    summary = {
        'stage': 'DONE',
        'harness_version': HARNESS_VERSION,
        'cases_total': len(results),
        'worker_status_counts': metrics['worker_status_counts'],
        'manifest_fixtures_hash_match': manifest_check.get(
            'fixtures_hash_match'),
        'standard_metrics': metrics['standard_cases'],
        'permutation_metrics': metrics['permutation_cases'],
        'total_wall_s': round(total_duration, 3),
        'out_dir': str(out_dir),
    }
    print(json.dumps(summary, ensure_ascii=True, default=str))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--case')
    parser.add_argument('--fixtures', required=True)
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
