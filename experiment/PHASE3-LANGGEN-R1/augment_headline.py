"""Augment phase3-results.json with headline aggregate metrics computed from evidence."""
import json
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
ev = [json.loads(l) for l in open(WS / 'phase3-evidence.jsonl')]
parse = [e for e in ev if e.get('type') != 'realization']
VARIANTS = ['A_original', 'A116R1_composed', 'B_dynamic', 'B_oracle_diag',
            'C_constrained', 'D_combined', 'baseline_deterministic']
UNSEEN = {'B_unseen_names', 'C_unseen_items', 'D_unseen_constraints',
          'G_multi_constraint', 'H_negation', 'K_cogs_compositional'}

inscope = [e for e in parse if e['in_scope'] and e['gold'] is not None]
negctrl = [e for e in parse if e['gold'] is None]
unseen = [e for e in parse if e['category'] in UNSEEN and e['in_scope'] and e['gold'] is not None]
seen = [e for e in parse if e['category'] == 'A_seen']


def frac(sub, pred):
    if not sub:
        return None
    return round(sum(1 for e in sub if pred(e)) / len(sub), 4)


headline = {}
for v in VARIANTS:
    headline[v] = dict(
        in_scope_exact=frac([e for e in inscope if e['variant'] == v], lambda e: e['exact']),
        in_scope_n=len([e for e in inscope if e['variant'] == v]),
        unseen_exact=frac([e for e in unseen if e['variant'] == v], lambda e: e['exact']),
        unseen_n=len([e for e in unseen if e['variant'] == v]),
        retention_seen=frac([e for e in seen if e['variant'] == v], lambda e: e['exact']),
        negctrl_abstain=frac([e for e in negctrl if e['variant'] == v], lambda e: e['abstained']),
        negctrl_false_accept=frac([e for e in negctrl if e['variant'] == v], lambda e: e['false_accept']),
        negctrl_n=len([e for e in negctrl if e['variant'] == v]),
    )

rp = WS / 'phase3-results.json'
d = json.load(open(rp))
d['headline'] = headline
d['headline_notes'] = (
    'in_scope_exact: exact semantic-frame match over in-scope cases with a defined gold. '
    'unseen_exact: same over the unseen-generalization subset (unseen names/items/constraints/'
    'multi-constraint/negation/COGS-compositional). retention_seen: A_seen control. '
    'negctrl_abstain / negctrl_false_accept: over gold=None negative-control + ambiguous cases. '
    'The single in-scope miss shared by B_dynamic, B_oracle_diag and baseline is '
    '"the bag has 2 stones." — a surface-cue-conflict case (article "the"+owner "bag" signal '
    'containment; verb "has" signals possession) whose gold is debatable; all systems independently '
    'chose containment.')
json.dump(d, open(rp, 'w'), indent=2, default=str)
print(json.dumps(headline, indent=2))
print('\nAugmented', rp)
