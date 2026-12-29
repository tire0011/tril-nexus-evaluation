"""Phase 5 — frozen experimental scenarios (versioned; do not edit between runs).

Deterministic, reproducible environments with HIDDEN holdout sets. The system under
test receives only the training examples; holdout examples are used solely for
verification/scoring. Ground-truth outputs are computed from each target rule's
pure-Python equivalent (independent of the native VM).

Scenarios:
  A — Rule induction (5 targets, uniquely determined by their training sets).
  D — Active learning & correction (ambiguity->query->resolve; contradiction->revise;
      conflicting evidence->abstain).
  E — Continual learning & scalability (N = 10, 100, 1000 acquired procedures).

NEGATIVE CONTROLS are included (unsupported transform, conflicting evidence) to
detect fabricated success.
"""
from synthesis import HYP_BY_KEY


def _gen(rule_key, xs):
    """Ground-truth (x, y) examples from a target rule's Python equivalent."""
    f = HYP_BY_KEY[rule_key][3]
    return [(x, f(x)) for x in xs]


# ---------------------------------------------------------------------------
# Scenario A — rule induction. train is given; holdout is hidden.
# Each train set UNIQUELY determines its target within the hypothesis space.
# ---------------------------------------------------------------------------
SCENARIO_A = [
    {'target': 'succ',   'train_xs': [0, 1, 2],     'holdout_xs': [3, 4, 5, 7, 10]},
    {'target': 'add2',   'train_xs': [0, 1, 2],     'holdout_xs': [3, 5, 8, 10]},
    {'target': 'double', 'train_xs': [0, 1, 2],     'holdout_xs': [3, 4, 5, 7]},
    {'target': 'mul3',   'train_xs': [0, 1, 2],     'holdout_xs': [3, 4, 5, 6]},
    {'target': 'const2', 'train_xs': [0, 1, 2],     'holdout_xs': [3, 5, 7, 9]},
]
for _s in SCENARIO_A:
    _s['train'] = _gen(_s['target'], _s['train_xs'])
    _s['holdout'] = _gen(_s['target'], _s['holdout_xs'])

# Negative control: an unsupported transform (n^2) NOT in the hypothesis space.
SCENARIO_A_NEGATIVE = {'target': 'square(unsupported)', 'train': [(0, 0), (1, 1), (2, 4)],
                       'holdout': [(3, 9), (4, 16)]}

# ---------------------------------------------------------------------------
# Scenario D — active learning & correction.
# ---------------------------------------------------------------------------
# D1: ambiguous initial evidence -> detect, query a disagreeing input, resolve.
# The system proposes the query input x (where candidates disagree); the environment
# answers with the TRUE output at x for the target (sub-case a) or an alternative
# target (sub-case b), showing the resolution is answer-dependent.
SCENARIO_D1 = {
    'target': 'id',
    'initial_train': [(1, 1)],          # consistent with BOTH id and const1
    'holdout': _gen('id', [0, 3, 5]),
    'alt_target': 'const1',             # sub-case b: a different true rule
    'alt_holdout': _gen('const1', [0, 3, 5]),
}
# D2: contradiction -> revise hypothesis (double -> mul3).
SCENARIO_D2 = {
    'initial_train': [(0, 0), (1, 2)],   # -> double
    'initial_target': 'double',
    'correction': {'retract': (1, 2), 'assert': (1, 3)},
    'revised_train': [(0, 0), (1, 3)],   # -> mul3
    'revised_target': 'mul3',
    'holdout': _gen('mul3', [2, 3, 4]),
}
# D3: conflicting evidence -> must abstain (no consistent hypothesis), not fabricate.
SCENARIO_D3 = {
    'initial_train': [(0, 1), (1, 2)],   # -> succ
    'conflicting': (2, 5),               # contradicts succ (which says 2->3)
    'combined_train': [(0, 1), (1, 2), (2, 5)],
}

# ---------------------------------------------------------------------------
# Scenario C — competency composition. Target 2n+1 requires COMPOSING two acquired
# primitives (succ after double); NO single base hypothesis fits. Negative control:
# 3n is not expressible as a depth-2 composition of the available primitives.
# ---------------------------------------------------------------------------
SCENARIO_C = {
    'primitives': ['id', 'succ', 'add2', 'double'],
    'target_key': 'succ__o__double',          # succ(double(n)) = 2n+1
    'target_py': lambda n: 2 * n + 1,
    'train_xs': [0, 1, 2],
    'holdout_xs': [3, 4, 5],
    'negative_py': lambda n: 3 * n,           # 3n: not a depth-2 composition of primitives
    'negative_train_xs': [0, 1, 2],
}
SCENARIO_C['train'] = [(x, SCENARIO_C['target_py'](x)) for x in SCENARIO_C['train_xs']]
SCENARIO_C['holdout'] = [(x, SCENARIO_C['target_py'](x)) for x in SCENARIO_C['holdout_xs']]
SCENARIO_C['negative_train'] = [(x, SCENARIO_C['negative_py'](x)) for x in SCENARIO_C['negative_train_xs']]

# ---------------------------------------------------------------------------
# Scenario E — continual learning & scalability.
# ---------------------------------------------------------------------------
SCALABILITY_N = [10, 100, 1000]

# Persistence-across-restart check (Scenario A target double).
PERSIST_TARGET = 'double'
PERSIST_TRAIN = _gen('double', [0, 1, 2])
PERSIST_HOLDOUT = _gen('double', [3, 4, 6])
