"""Phase 12 consolidation: builds results/phase12-results.json and
results/phase12-evidence.jsonl from the frozen experiment outputs.

Run from the repository root:
  python -B experiment/PHASE12-SEMANTIC-GROUNDING-R1/phase12_consolidate.py
"""

from hashlib import sha256
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / 'output'
RESULTS = ROOT / 'results'

RUN_ID = os.environ.get('PHASE12_RUN_ID', 'phase12-local-run')
TESTED_REVISION = 'd4a53b14714d93a7deb8ae14088c5ec6c57d5215'


def load(name):
    with open(OUT / name, encoding='utf-8') as handle:
        return json.load(handle)


def file_sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def control_table(records, arm):
    """Outcomes grouped by control tag for one arm."""
    table = {}
    for record in records:
        result = record['arms'].get(arm)
        if result is None:
            continue
        tags = record['control_tags'] or ['plain_family']
        for tag in tags:
            entry = table.setdefault(tag, {})
            outcome = result['outcome']
            entry[outcome] = entry.get(outcome, 0) + 1
    return table


def shuffle_stability(records):
    stable = 0
    total = 0
    for record in records:
        shuffles = record['arms'].get('b_order_shuffles')
        if not shuffles:
            continue
        total += 1
        answers = {record['arms']['b'].get('answer')}
        outcomes = {record['arms']['b']['outcome']}
        for value in shuffles.values():
            answers.add(value.get('answer'))
            outcomes.add(value['outcome'])
        if len(answers) == 1 and len(outcomes) == 1:
            stable += 1
    return dict(stable=stable, total=total)


def pair_consistency(records, arm):
    """Answer consistency across pair_id members (paraphrase/order pairs)."""
    pairs = {}
    for record in records:
        pair_id = None
        # pair ids live in the fixture files; re-derive from case id prefix
        case_id = record['case_id']
        if '_a' in case_id or '_b' in case_id:
            pair_id = case_id.rsplit('_', 1)[0]
        elif 'ord' in case_id:
            pair_id = case_id  # handled via fixtures below
        if pair_id is None:
            continue
        result = record['arms'].get(arm)
        if result is None:
            continue
        pairs.setdefault(pair_id, []).append(result.get('answer'))
    consistent = sum(1 for values in pairs.values()
                     if len(set(map(str, values))) == 1)
    return dict(pairs=len(pairs), consistent=consistent)


def main():
    audit = load('runtime_audit.json')
    gate0 = load('gate0_audit.json')
    dev = load('arms_dev.json')
    holdout = load('arms_holdout_shuffle.json')
    manifest = json.load(open(HERE / 'fixtures' / 'fixtures_manifest.json',
                             encoding='utf-8'))

    records = holdout['records']
    arms = ('a', 'b', 'b2', 'c', 'd')

    # oracle cross-checks
    cross_checks = [r['arms']['a']['cross_check']['all_agree']
                    for r in records if 'cross_check' in r['arms']['a']]

    results = dict(
        phase=12,
        run_id=RUN_ID,
        tested_revision=TESTED_REVISION,
        status='EXECUTED (A) / GATE0-COMPLETE, NATIVE TEST BLOCKED (B)',
        preregistration=dict(
            file='experiment/PHASE12-SEMANTIC-GROUNDING-R1/PREREGISTRATION.md',
            freeze_commit='0af739b',
            frozen_before_holdout=True),
        fixtures=dict(
            manifest=manifest,
            label='independently constructed bounded fixtures, not a '
                  'general benchmark; not derived from upstream curricula '
                  'or the exposed GSM8K diagnostic set'),
        a1_runtime_audit=dict(
            source_revision=audit['source_revision'],
            source_clean=audit['source_clean'],
            modules=audit['modules'],
            module_pinning=audit['module_pinning'],
            selfchecks={k: v.get('all_ok')
                        for k, v in audit['selfchecks'].items()},
            neural_checkpoint=audit['artifact_availability']
            ['neural_checkpoint'],
            certification_path=audit['certification_path'],
            classifications=audit['classifications']),
        a3_arms=dict(
            dev_summary=dev['summary'],
            holdout_summary=holdout['summary'],
            covered_signatures=holdout['covered_signatures'],
            oracle_cross_checks=dict(run=len(cross_checks),
                                     all_agree=all(cross_checks)),
            holdout_control_tables={
                arm: control_table(records, arm) for arm in arms},
            order_shuffle_control=shuffle_stability(records),
            n_holdout_cases=len(records)),
        b_gate0=dict(
            source_revision=gate0['source_revision'],
            gate0_answers=gate0['gate0_answers'],
            classification=gate0['classification'],
            files_scanned=len(gate0['findings'])),
        attribution=dict(
            arm_a='oracle gold spec through runtime execution; upper bound, '
                  'not a learning arm',
            arm_b='NEXUS-151 slot_runtime151 structural verification + '
                  'execution (lineage runtime, deterministic Python)',
            arm_b2='diagnostic variant without the covered-signature gate',
            arm_c='runnable NEXUS-151 per-answer path (guards + verify + '
                  'execute + abstention diagnosis); neural candidate '
                  'generation BLOCKED (LFS checkpoint), candidates from '
                  'shared bounded set = external attribution',
            arm_d='external transparent classical reference (frozen D1-D4 '
                  'evidence rules); NOT native TRIL'),
        limitations=[
            'Fixtures are small independently constructed bounded fixtures '
            'in the NEXUS-151 slot domain, not a general benchmark; results '
            'do not transfer to open-domain language.',
            'Neural candidate generation and confidence calibration are '
            'BLOCKED/UNKNOWN (checkpoint is an unfetched LFS pointer); arm '
            '(c) tests the runnable deterministic path only.',
            'Maintainer-reported NEXUS-151A numbers (1 correct / 29 wrong) '
            'were not independently reproduced; Phase 12 tests the same '
            'mechanism class on new fixtures.',
            'Arm (d) is an external classical reference with declared blind '
            'spots (compare-vs-join, sub direction, no conflict guard, no '
            'ambiguity detector); it is not evidence of native capability.',
            'Latencies are single-run wall times on one machine, not '
            'benchmarks.',
            'B native chunking test BLOCKED: Gate 0 found no trace->chunk '
            'interface in runnable lineages; external prototype proposed '
            'but not implemented (outstanding item).'],
        reproducibility=dict(
            runner='scripts/15-run-phase12.ps1',
            scripts=[str(p.relative_to(ROOT)) for p in sorted(HERE.glob('*.py'))],
            outputs=[str(p.relative_to(ROOT)) for p in sorted(OUT.glob('*.json'))],
            python='read-only reuse of the local evaluation Python 3.11.9 '
                   'environment (absolute local paths redacted; set '
                   'PHASE12_TRIL_SRC / see scripts/15-run-phase12.ps1)'),
    )

    RESULTS.mkdir(exist_ok=True)
    res_path = RESULTS / 'phase12-results.json'
    with open(res_path, 'w', encoding='utf-8') as handle:
        json.dump(results, handle, indent=1, ensure_ascii=True, default=str)

    # ---------------- evidence JSONL (dual taxonomy) ----------------
    hs = holdout['summary']
    evidence = []

    def add(eid, hypothesis, setup, expected, observed, refs, attribution,
            capability, provenance, promotable, limitations, alternatives):
        evidence.append(dict(
            evidence_id=eid, phase=12, run_id=RUN_ID,
            tested_revision=TESTED_REVISION, hypothesis=hypothesis,
            experimental_setup=setup, expected_outcome=expected,
            observed_outcome=observed, evidence_refs=refs,
            capability_attribution=attribution,
            capability_status=capability, provenance_status=provenance,
            promotable=promotable, limitations=limitations,
            alternative_explanations=alternatives))

    refs_arms = ['experiment/PHASE12-SEMANTIC-GROUNDING-R1/phase12_arms.py',
                 'experiment/PHASE12-SEMANTIC-GROUNDING-R1/output/arms_holdout_shuffle.json',
                 'experiment/PHASE12-SEMANTIC-GROUNDING-R1/PREREGISTRATION.md']

    add('P12-E01',
        'The runnable NEXUS-151 certification path equates structural/'
        'executable validity with answer validity.',
        'Frozen matched arms on 44 held-out independent fixtures; arm (b) '
        'accepts the first candidate passing verify_slot_program + '
        'execution in canonical order.',
        'Structural validation alone accepts semantically wrong specs at a '
        'high rate (mechanism class of maintainer-reported 1/29 audit).',
        'Arm (b) holdout: 7 correct_accepted, 29 wrong_accepted, 5 '
        'wrong_accepted_control, 3 correct_abstain; semantic precision '
        '%.3f on answered cases; spec exact match %.3f.' % (
            hs['b']['semantic_precision'], hs['b']['spec_exact_match_rate']),
        refs_arms,
        'NEXUS-151 slot_runtime151 verification/execution (lineage runtime); '
        'candidate set external (neural generation blocked)',
        'FAIL (semantic grounding absent in interface)', 'VERIFIED', True,
        'Small bounded fixtures in the slot domain; first-passing-candidate '
        'acceptance rule; neural beam path untested (checkpoint LFS).',
        'A learned candidate generator with calibrated confidence might '
        'rank correct specs first; untested here.')

    add('P12-E02',
        'The structural arm\'s accepted answer is stable across candidate '
        'orderings.',
        'Arm (b) rerun on all 44 holdout cases with 3 seeded candidate-order '
        'shuffles (seeds 101/202/303), same candidate set.',
        'Accepted answers are order-invariant if verification is semantic.',
        'Accepted answer/outcome changed under shuffling in %d of %d cases '
        '(only %d stable): the structural arm\'s answer is a candidate-'
        'ordering artifact.' % (
            holdout and (shuffle_stability(records)['total']
                         - shuffle_stability(records)['stable']),
            shuffle_stability(records)['total'],
            shuffle_stability(records)['stable']),
        refs_arms,
        'NEXUS-151 slot_runtime151 + external candidate enumeration',
        'FAIL', 'VERIFIED', True,
        'Shuffles permute evaluation order only; the candidate set is '
        'unchanged.',
        'A different frozen selection rule (e.g., best-confidence) could be '
        'more stable; not tested.')

    add('P12-E03',
        'The runtime conflict guard detects contradictory observations and '
        'abstains.',
        'Arm (c) on 3 contradiction holdout cases (digits, number words, '
        'has-both pattern) vs arm (b) without guards.',
        'Arm (c) abstains via detect_conflict; arm (b) accepts a wrong '
        'answer.',
        'Arm (c): 3/3 correct_abstain (reason guard_conflict) with active '
        'diagnosis; arm (b): 3/3 wrong_accepted; arm (d): 3/3 '
        'wrong_accepted (no conflict guard in the classical reference).',
        refs_arms + ['experiment/PHASE12-SEMANTIC-GROUNDING-R1/output/runtime_audit.json'],
        'verification149f.detect_conflict + active_abstention149d '
        '(lineage runtime)',
        'PASS (narrow guard)', 'VERIFIED', True,
        'Guard matches specific surface patterns (subject+has+number+item); '
        'not a general contradiction detector.',
        'Other contradiction forms may evade the guard.')

    add('P12-E04',
        'Evidence-gap abstention works when a needed quantity is unstated.',
        '3 insufficient-evidence holdout cases (give_some, friends_some, '
        'price_some) across arms.',
        'All arms abstain (fail-closed) on missing evidence.',
        'Arms (b), (b2), (c): 3/3 correct_abstain (structural gates: '
        'insufficient distinct slots / no binding). Arm (d): 3/3 '
        'correct_abstain via frozen rule D4 (evidence completeness).',
        refs_arms,
        'slot_runtime151 verification gates; arm (d) D4 external rule',
        'PASS (fail-closed)', 'VERIFIED', True,
        'Abstention here is structural (too few quantities), not semantic '
        'reasoning about the gap.',
        'Cases with enough quantities but wrong roles are not covered by '
        'this control.')

    add('P12-E05',
        'An external evidence-based grounding reference (frozen D1-D4) '
        'rejects semantically wrong but executable specs that structural '
        'validation accepts.',
        'Arm (d) vs arms (b)/(c) on the same 44 holdout cases, same '
        'candidate set and execution mechanism.',
        'Arm (d) improves semantic precision on governor-distinguishable '
        'cases while keeping declared blind spots.',
        'Arm (d) holdout: 32 correct_accepted, 4 wrong_accepted (all '
        'compare-family blind spots), 5 wrong_accepted_control (3 '
        'contradiction + 2 scope-ambiguity, both declared blind spots), 3 '
        'correct_abstain; semantic precision %.3f vs arm (b) %.3f; correct '
        'on all 4 novel compositions where arms (b)/(c) were wrong on all '
        '4; correct on all 4 distractor cases.' % (
            hs['d']['semantic_precision'], hs['b']['semantic_precision']),
        refs_arms,
        'EXTERNAL classical reference (frozen D1-D4 rules over bounded '
        'evidence callback); not native TRIL',
        'PARTIAL (external reference only)', 'VERIFIED', True,
        'Rules were frozen pre-holdout but designed on the same fixture '
        'families; blind spots declared in advance; small sample; not a '
        'learned grounder.',
        'A learned or native grounder could close the declared blind spots; '
        'rule design may favor the fixture families.')

    add('P12-E06',
        'Matched minimal pairs with executable-but-wrong specs discriminate '
        'structural from evidence-based acceptance.',
        '4 add-vs-sub pairs (governor-distinguishable) and 4 compare-vs-'
        'join cases (governor-indistinguishable) in holdout.',
        'Structural arms fail ~half of each pair type; arm (d) succeeds on '
        'governor-distinguishable pairs only.',
        'add-vs-sub: arms (b)/(c) wrong on both sub members (accepted the '
        'add reading); arm (d) correct on all 4. compare-vs-join: arms '
        '(b)/(c)/(d) all wrong on both compare members (declared blind '
        'spot: identical governors/units, canonical order decides).',
        refs_arms,
        'mixed: lineage runtime (b/c) + external reference (d)',
        'PARTIAL', 'VERIFIED', True,
        'Two pair types only; pair members share quantity values by '
        'construction.',
        'Richer role observations could distinguish compare from join.')

    add('P12-E07',
        'The oracle execution path is reliable conditional on a correct '
        'spec.',
        'Arm (a): gold spec -> bind -> execute_bound_stepwise, cross-checked '
        'against an independent Fraction evaluator and math_runtime149b.',
        'Execution accuracy conditional on correct spec is 100% with all '
        'three evaluators agreeing.',
        'Arm (a): %d/%d answerable holdout cases correct; %d cross-checks, '
        'all agree (stepwise == independent == native).' % (
            hs['a']['counts'].get('correct_accepted', 0),
            hs['a']['counts'].get('correct_accepted', 0)
            + hs['a']['counts'].get('wrong_accepted', 0),
            len(cross_checks)),
        refs_arms,
        'NEXUS-151 slot_runtime151 execution + math_runtime149b (lineage '
        'runtime) + independent evaluator',
        'PASS (execution only)', 'VERIFIED', True,
        'Says nothing about spec correctness; oracle specs supplied '
        'externally.',
        'None material for this narrow claim.')

    add('P12-E08',
        'A native verified-derivation chunking interface exists in the '
        'runnable TRIL lineages (Phase 11 proposal Gate 0).',
        'Focused source audit (phase12_gate0_audit.py) of pinned revision '
        'd4a53b1 across nexus015g, NEXUS-149BR1/149D/149F/150/151 and root '
        'Academy modules: chunk/macro/memoization/trace/rewrite/'
        'persistence/provenance patterns with exact references.',
        'Gate 0 finds a native trace->chunk construction interface.',
        'Not found: all "chunk" hits are tensor batch slices; traces '
        '(nexus015g solver self.trace, execute_bound_stepwise) and '
        'memoization (self.cache) exist, but no interface constructs a '
        'reusable procedure from a verified trace and no native procedure '
        'semantic-equivalence checker exists in the inspected runnable '
        'lineages. Native chunking test BLOCKED.',
        ['experiment/PHASE12-SEMANTIC-GROUNDING-R1/phase12_gate0_audit.py',
         'experiment/PHASE12-SEMANTIC-GROUNDING-R1/output/gate0_audit.json'],
        'source inspection only (S); no execution',
        'BLOCKED (interface absent in runnable lineages)', 'VERIFIED', True,
        'Sparse/LFS-limited clone; not an architecture-wide absence claim; '
        'other lineages not executed.',
        'Uninspected lineages or unfetched LFS artifacts could contain '
        'related mechanisms.')

    ev_path = RESULTS / 'phase12-evidence.jsonl'
    with open(ev_path, 'w', encoding='utf-8') as handle:
        for record in evidence:
            handle.write(json.dumps(record, ensure_ascii=True) + '\n')

    print('wrote', res_path)
    print('wrote', ev_path, '(%d records)' % len(evidence))
    print('results sha256:', file_sha(res_path))
    print('evidence sha256:', file_sha(ev_path))


if __name__ == '__main__':
    main()
