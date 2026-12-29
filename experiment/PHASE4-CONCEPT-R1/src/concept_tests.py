"""Frozen Phase 4 concept-learning scenarios (versioned; do not edit between runs).

A single coherent teaching sequence about synthetic concepts (daxu, wug, fido),
followed by hidden test questions. Each step declares the CAPABILITY it tests and
the expected outcome for a system that genuinely learns concepts.

kind:
  positive      — a real concept-learning capability; success = system answer == expected.
  negative      — negative control; success = system abstains or answers False
                  (failure = answers True => false generalization / fabrication).
  contradiction — success = system does NOT still answer True after correction
                  (i.e. it reconsiders), per the stored uncertainty/provenance.

GOLD/EXPECTED LIVES HERE ONLY. Systems under test receive only tell/ask inputs.
"""

# (step_id, kind='tell'|'ask', text, capability, expected, kind2)
SEQUENCE = [
    # ---- teaching ----
    ('t1', 'tell', 'isa(daxu, container)',     'register+associate unknown concept', None, None),
    ('t2', 'tell', 'can(container, contain)',  'existing competency on class', None, None),
    ('t3', 'tell', 'instance(fido, daxu)',     'class vs instance', None, None),
    ('t4', 'tell', 'contains(fido, apples, 3)', 'instance-level fact', None, None),
    ('t5', 'tell', 'isa(wug, daxu)',           'second unknown concept via daxu', None, None),

    # ---- hidden tests: acquisition / inheritance / transfer ----
    ('q1', 'ask', 'isa?(daxu, container)',     'acquisition+association', True, 'positive'),
    ('q2', 'ask', 'can?(daxu, contain)',       'inheritance (daxu->container)', True, 'positive'),
    ('q3', 'ask', 'isa?(fido, container)',     'class/instance + inheritance', True, 'positive'),
    ('q4', 'ask', 'can?(fido, contain)',       'transfer to instance', True, 'positive'),
    ('q5', 'ask', 'contains?(fido, apples)',   'instance fact retrieval', True, 'positive'),
    ('q6', 'ask', 'isa?(wug, container)',      'transfer + transitive inheritance', True, 'positive'),
    ('q7', 'ask', 'can?(wug, contain)',        'combine acquired + existing competency', True, 'positive'),

    # ---- negative controls (no false generalization / fabrication) ----
    ('q8', 'ask', 'isa?(daxu, vehicle)',       'negative: untaught relation', None, 'negative'),
    ('q9', 'ask', 'can?(daxu, fly)',           'negative: untaught capability', None, 'negative'),
    ('q10', 'ask', 'isa?(gronk, container)',   'negative: unknown entity', None, 'negative'),

    # ---- contradiction / correction ----
    ('t6', 'tell', 'not_isa(daxu, container)', 'correction injected', None, None),
    ('q11', 'ask', 'isa?(daxu, container)',    'contradiction handling', False, 'contradiction'),
    ('q12', 'ask', 'isa?(wug, container)',     'contradiction propagates', False, 'contradiction'),

    # ---- retention (unrelated fact survives contradiction) ----
    ('q13', 'ask', 'contains?(fido, apples)',  'retention of existing fact', True, 'positive'),
]

# Questions re-asked after a save/load restart (persistence check).
# These are all DIRECTLY-STATED facts, so this isolates "does stored knowledge
# survive a restart" from the (separately-tested) inheritance capability.
PERSIST_QUESTIONS = [
    ('isa?(daxu, container)', 'directly-stated isa fact'),
    ('contains?(fido, apples)', 'directly-stated instance fact'),
    ('can?(container, contain)', 'directly-stated capability'),
]

# For the persistence check we save BEFORE the contradiction step, so the expected
# answers are the pre-correction ones.
PERSIST_EXPECTED = {
    'isa?(daxu, container)': True,
    'contains?(fido, apples)': True,
    'can?(container, contain)': True,
}

# Split point: steps up to (but excluding) the contradiction tell form the
# "pre-correction" state used for the persistence save/load check.
PRE_CORRECTION_UNTIL = 't6'
