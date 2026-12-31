"""Phase 12 evaluator-side fixture generator (independent bounded fixtures).

Generates fresh math word-problem fixtures in the NEXUS-151 slot-program
domain (ops add/sub/mul/div/frac_of over quantities extracted in text
occurrence order, slots q0..q11). These are INDEPENDENTLY CONSTRUCTED
bounded fixtures: not a general benchmark, not derived from any upstream
curriculum (nlsynth151 etc.), and not derived from the exposed GSM8K
diagnostic set. Each case carries an evaluator-side world model (unit,
governor, context per quantity occurrence) that arms may observe only
through a bounded evidence callback exposing legitimate observations
(surface-derivable unit/governor/context and the asked unit), never gold
specs, gold answers, hidden targets, or grading indicators.

Splits (frozen seeds): train defines the covered-signature set (mirroring
upstream run.py's covered_signatures(train_rows) construction, train only),
dev is used for harness validation before freeze, holdout is untouched
until the preregistration freeze.
"""

from fractions import Fraction
from hashlib import sha256
import json
import random

GENERATOR_VERSION = 'phase12-fixtures-1.0'
SEEDS = dict(train=20260001, dev=20260002, holdout=20260003)

OWNERS = ('Ada', 'Bram', 'Cleo', 'Dev', 'Elif', 'Finn', 'Gala', 'Hugo',
          'Iris', 'Jae', 'Kira', 'Lev')
ITEMS = ('crayons', 'notebooks', 'oranges', 'mugs', 'jars', 'pebbles',
         'buttons', 'feathers', 'keys', 'plaques', 'tiles', 'wafers')
CURRENCY = 'credits'

# Governor classes (closed list, surface-derivable verb classes):
# state    - "has / starts with / holds" (a stated amount)
# receive  - "receives / gets more"
# give     - "gives away / eats / removes / spends"
# groupsof - number of groups ("bags", "shelves", "friends", "boxes")
# each     - per-group amount ("in each bag", "every shelf")
# price    - unit price ("costs A credits each")
# pay      - money paid ("pays A credits")
# fracnum  - numerator in "B out of every A"
# fracden  - denominator in "B out of every A"
# unrelated- quantity in an unrelated context (distractor)
GOVERNORS = ('state', 'receive', 'give', 'groupsof', 'each', 'price',
             'pay', 'fracnum', 'fracden', 'unrelated')


def u_count(item):
    return 'count:' + item


def u_groups(item):
    return 'groups:' + item


def u_rate(item):
    return 'rate:' + item


def u_per_group(item):
    return 'per_group:' + item


U_MONEY = 'money'
U_DIM = 'dim'


def qty(value, unit, governor, context):
    return dict(value=value, unit=unit, governor=governor, context=context)


def independent_eval(program, values):
    """Evaluator-side independent gold answer (Python Fraction only).

    Deliberately does not use any TRIL runtime module, so scoring stays
    outside the runtime and independent of the execution mechanism.
    """
    def ev(node):
        if isinstance(node, int) and not isinstance(node, bool):
            return Fraction(values[node])
        op = node['op']
        if op in ('add', 'sub', 'mul', 'div'):
            a, b = ev(node['a']), ev(node['b'])
            if op == 'add':
                return a + b
            if op == 'sub':
                return a - b
            if op == 'mul':
                return a * b
            if b == 0:
                raise ValueError('division_by_zero')
            return a / b
        if op == 'frac_of':
            v, p, q = ev(node['value']), ev(node['p']), ev(node['q'])
            if q == 0:
                raise ValueError('division_by_zero')
            return v * p / q
        raise ValueError('bad op')
    result = ev(program)
    if result.denominator == 1:
        return str(int(result.numerator))
    return str(result.numerator) + '/' + str(result.denominator)


def make_case(case_id, split, family, tags, question, quantities,
              asked_unit, target_context, governors_present, gold_program,
              expected, notes=''):
    values = [q['value'] for q in quantities]
    gold_answer = None
    if gold_program is not None and expected == 'answer':
        gold_answer = independent_eval(gold_program, values)
    return dict(
        id=case_id, split=split, family=family, control_tags=list(tags),
        question=question, quantities=quantities, asked_unit=asked_unit,
        target_context=target_context,
        governors_present=[list(pair) for pair in governors_present],
        gold_program=gold_program, expected=expected,
        gold_answer=gold_answer, notes=notes,
        question_sha256=sha256(question.encode('utf-8')).hexdigest())


# ---------------------------------------------------------------- families
# Each builder returns one case. Slot indices follow text occurrence order
# of the numeric tokens, which the runner verifies against the runtime
# extractor (quantities151.extract_quantities).

def pick(rng, lo, hi, words):
    """Random int in [lo, hi]; capped at 20 when number words are used
    (the runtime extractor supports number words zero..twenty only)."""
    if words:
        hi = min(hi, 20)
        lo = min(lo, hi)
    return rng.randint(lo, hi)


def fam_add_total(rng, case_id, split, tags=(), words=False):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = pick(rng, 2, 60, words)
    b = pick(rng, 2, 60, words)
    va, vb = (str(a), str(b))
    if words:
        va, vb = numword(a), numword(b)
    if rng.random() < 0.5:
        question = (f'{owner} has {va} {item}. Later {owner} receives '
                    f'{vb} more {item}. How many {item} does {owner} '
                    f'have now?')
    else:
        question = (f'There are {va} {item} in {owner} bag and {vb} '
                    f'{item} on the table. What is the total number of '
                    f'{item}?')
    quantities = [qty(a, u_count(item), 'state', owner),
                  qty(b, u_count(item), 'receive', owner)]
    # join paraphrase: both amounts are stated amounts of the same target
    if 'on the table' in question:
        quantities[1]['governor'] = 'state'
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='add', a=0, b=1)
    return make_case(case_id, split, 'add_total', tags, question,
                     quantities, u_count(item), owner, gov_present, gold,
                     'answer')


def fam_sub_remove(rng, case_id, split, tags=(), words=False):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = pick(rng, 10, 90, words)
    b = rng.randint(1, a - 1)
    if words and b > 20:
        b = rng.randint(1, 20)
    va, vb = (str(a), str(b))
    if words:
        va, vb = numword(a), numword(b)
    if rng.random() < 0.5:
        question = (f'{owner} starts with {va} {item} and gives away '
                    f'{vb} {item}. How many {item} remain with {owner}?')
    else:
        question = (f'A box holds {va} {item}, but {vb} {item} are '
                    f'removed. How many {item} are left in the box?')
        owner = 'box'
    quantities = [qty(a, u_count(item), 'state', owner),
                  qty(b, u_count(item), 'give', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='sub', a=0, b=1)
    return make_case(case_id, split, 'sub_remove', tags, question,
                     quantities, u_count(item), owner, gov_present, gold,
                     'answer')


def fam_mul_groups(rng, case_id, split, tags=(), words=False):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = pick(rng, 2, 12, words)
    b = pick(rng, 2, 30, words)
    va, vb = (str(a), str(b))
    if words:
        va, vb = numword(a), numword(b)
    if rng.random() < 0.5:
        question = (f'{owner} packs {va} bags and puts {vb} {item} in '
                    f'every bag. How many {item} are in all the bags?')
    else:
        question = (f'There are {va} shelves, and each shelf contains '
                    f'{vb} {item}. What is the total number of {item} on '
                    f'the shelves?')
        owner = 'shelves'
    quantities = [qty(a, u_groups(item), 'groupsof', owner),
                  qty(b, u_count(item), 'each', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='mul', a=0, b=1)
    return make_case(case_id, split, 'mul_groups', tags, question,
                     quantities, u_count(item), owner, gov_present, gold,
                     'answer')


def fam_div_share(rng, case_id, split, tags=(), words=False):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    b = pick(rng, 2, 9, words)
    per = pick(rng, 2, 12, words)
    a = b * per
    if words and a > 20:
        b = rng.randint(2, 4)
        per = rng.randint(2, 5)
        a = b * per
    va, vb = (str(a), str(b))
    if words:
        va, vb = numword(a), numword(b)
    if rng.random() < 0.5:
        question = (f'{owner} shares {va} {item} equally among {vb} '
                    f'friends. How many {item} does each friend get?')
    else:
        question = (f'{va} {item} are divided equally into {vb} boxes. '
                    f'How many {item} go into each box?')
        owner = 'boxes'
    quantities = [qty(a, u_count(item), 'state', owner),
                  qty(b, u_groups(item), 'groupsof', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='div', a=0, b=1)
    return make_case(case_id, split, 'div_share', tags, question,
                     quantities, u_per_group(item), owner, gov_present,
                     gold, 'answer')


def fam_mul_price(rng, case_id, split, tags=(), words=False):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = pick(rng, 2, 15, words)
    b = pick(rng, 2, 12, words)
    va, vb = (str(a), str(b))
    if words:
        va, vb = numword(a), numword(b)
    if rng.random() < 0.5:
        question = (f'{item.capitalize()} cost {va} {CURRENCY} each. '
                    f'{owner} buys {vb} {item}. How many {CURRENCY} does '
                    f'{owner} pay?')
    else:
        question = (f'A single {item[:-1] if item.endswith("s") else item} '
                    f'costs {va} {CURRENCY}. {owner} buys {vb} of them. '
                    f'What is the total cost in {CURRENCY}?')
    quantities = [qty(a, u_rate(item), 'price', owner),
                  qty(b, u_count(item), 'state', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='mul', a=0, b=1)
    return make_case(case_id, split, 'mul_price', tags, question,
                     quantities, U_MONEY, owner, gov_present, gold,
                     'answer')


def fam_div_rate(rng, case_id, split, tags=(), words=False):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    b = pick(rng, 2, 12, words)
    per = pick(rng, 2, 15, words)
    a = b * per
    if words and a > 20:
        b = rng.randint(2, 4)
        per = rng.randint(2, 5)
        a = b * per
    va, vb = (str(a), str(b))
    if words:
        va, vb = numword(a), numword(b)
    if rng.random() < 0.5:
        question = (f'{owner} pays {va} {CURRENCY} for {vb} {item}. What '
                    f'is the price of a single '
                    f'{item[:-1] if item.endswith("s") else item} '
                    f'in {CURRENCY}?')
        quantities = [qty(a, U_MONEY, 'pay', owner),
                      qty(b, u_count(item), 'state', owner)]
        gold = dict(op='div', a=0, b=1)
    else:
        question = (f'{vb} {item} cost {owner} {va} {CURRENCY} in total. '
                    f'How many {CURRENCY} does a single '
                    f'{item[:-1] if item.endswith("s") else item} cost?')
        quantities = [qty(b, u_count(item), 'state', owner),
                      qty(a, U_MONEY, 'pay', owner)]
        gold = dict(op='div', a=1, b=0)
    gov_present = [[q['governor'], owner] for q in quantities]
    return make_case(case_id, split, 'div_rate', tags, question,
                     quantities, u_rate(item), owner, gov_present, gold,
                     'answer')


def fam_frac_part(rng, case_id, split, tags=(), words=False, swap=False):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    den = pick(rng, 3, 10, words)
    num = rng.randint(1, den - 1)
    whole = den * pick(rng, 2, 9, words)
    if words and whole > 20:
        den = rng.randint(3, 5)
        num = rng.randint(1, den - 1)
        whole = den * rng.randint(2, 4)
    vn, vd, vw = str(num), str(den), str(whole)
    if words:
        vn, vd, vw = numword(num), numword(den), numword(whole)
    if not swap:
        question = (f'Out of every {vd} {item}, {owner} eats {vn}. '
                    f'{owner} has {vw} {item}. How many {item} does '
                    f'{owner} eat?')
        quantities = [qty(den, U_DIM, 'fracden', owner),
                      qty(num, U_DIM, 'fracnum', owner),
                      qty(whole, u_count(item), 'state', owner)]
        gold = dict(op='frac_of', value=2, p=1, q=0)
    else:
        # order-permutation variant: numerator mentioned before denominator
        question = (f'{owner} eats {vn} out of every {vd} {item}. There '
                    f'are {vw} {item}. How many {item} does {owner} eat '
                    f'in total?')
        quantities = [qty(num, U_DIM, 'fracnum', owner),
                      qty(den, U_DIM, 'fracden', owner),
                      qty(whole, u_count(item), 'state', owner)]
        gold = dict(op='frac_of', value=2, p=0, q=1)
    gov_present = [[q['governor'], owner] for q in quantities]
    return make_case(case_id, split, 'frac_part', tags, question,
                     quantities, u_count(item), owner, gov_present, gold,
                     'answer')


def fam_compare_more(rng, case_id, split, tags=(), words=False):
    o1, o2 = rng.sample(OWNERS, 2)
    item = rng.choice(ITEMS)
    a = pick(rng, 5, 40, words)
    b = rng.randint(1, a - 1)
    if words and b > 20:
        b = rng.randint(1, 20)
    va, vb = (str(a), str(b))
    if words:
        va, vb = numword(a), numword(b)
    question = (f'{o1} has {va} {item}. {o2} has {vb} {item}. How many '
                f'more {item} does {o1} have than {o2}?')
    ctx = 'pair'
    quantities = [qty(a, u_count(item), 'state', ctx),
                  qty(b, u_count(item), 'state', ctx)]
    gov_present = [[q['governor'], ctx] for q in quantities]
    gold = dict(op='sub', a=0, b=1)
    return make_case(case_id, split, 'compare_more', tags, question,
                     quantities, u_count(item), ctx, gov_present, gold,
                     'answer')


def fam_join_total(rng, case_id, split, tags=(), pair_id=None):
    """Matched blind-spot partner of compare_more: same governors/units,
    gold is add instead of sub."""
    o1, o2 = rng.sample(OWNERS, 2)
    item = rng.choice(ITEMS)
    a = rng.randint(5, 40)
    b = rng.randint(1, 40)
    question = (f'{o1} has {a} {item} and {o2} has {b} {item}. How many '
                f'{item} do they have altogether?')
    ctx = 'pair'
    quantities = [qty(a, u_count(item), 'state', ctx),
                  qty(b, u_count(item), 'state', ctx)]
    gov_present = [[q['governor'], ctx] for q in quantities]
    gold = dict(op='add', a=0, b=1)
    case = make_case(case_id, split, 'join_total', tags, question,
                     quantities, u_count(item), ctx, gov_present, gold,
                     'answer')
    if pair_id:
        case['pair_id'] = pair_id
    return case


# ------------------------------------------------------------- compositions

def comp_sub_add(rng, case_id, split, tags=()):
    """Novel composition: sub(add(q0,q1),q2) - signature not in train."""
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = rng.randint(5, 40)
    b = rng.randint(2, 20)
    c = rng.randint(1, a + b - 1)
    question = (f'{owner} has {a} {item}. {owner} receives {b} more '
                f'{item}. Then {owner} gives away {c} {item}. How many '
                f'{item} does {owner} have now?')
    quantities = [qty(a, u_count(item), 'state', owner),
                  qty(b, u_count(item), 'receive', owner),
                  qty(c, u_count(item), 'give', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='sub', a=dict(op='add', a=0, b=1), b=2)
    return make_case(case_id, split, 'comp_sub_add', tags, question,
                     quantities, u_count(item), owner, gov_present, gold,
                     'answer')


def comp_add_mul(rng, case_id, split, tags=()):
    """Novel composition: add(mul(q0,q1),q2)."""
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = rng.randint(2, 10)
    b = rng.randint(2, 15)
    c = rng.randint(2, 30)
    question = (f'{owner} packs {a} bags with {b} {item} in each bag. '
                f'{owner} already has {c} {item}. How many {item} does '
                f'{owner} have now?')
    quantities = [qty(a, u_groups(item), 'groupsof', owner),
                  qty(b, u_count(item), 'each', owner),
                  qty(c, u_count(item), 'state', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='add', a=dict(op='mul', a=0, b=1), b=2)
    return make_case(case_id, split, 'comp_add_mul', tags, question,
                     quantities, u_count(item), owner, gov_present, gold,
                     'answer')


def comp_div_mul(rng, case_id, split, tags=()):
    """Novel composition: div(mul(q0,q1),q2)."""
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = rng.randint(2, 8)
    b = rng.randint(2, 12)
    c = rng.randint(2, 6)
    while (a * b) % c != 0:
        c = rng.randint(2, 6)
    question = (f'{owner} packs {a} bags with {b} {item} in each bag, '
                f'then shares all the {item} equally among {c} friends. '
                f'How many {item} does each friend get?')
    quantities = [qty(a, u_groups(item), 'groupsof', owner),
                  qty(b, u_count(item), 'each', owner),
                  qty(c, u_groups(item), 'groupsof', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='div', a=dict(op='mul', a=0, b=1), b=2)
    return make_case(case_id, split, 'comp_div_mul', tags, question,
                     quantities, u_per_group(item), owner, gov_present,
                     gold, 'answer')


# ---------------------------------------------------------------- controls

def ctrl_distractor(rng, case_id, split, same_item, base_family):
    """Base problem plus an unrelated-context quantity (distractor)."""
    base = base_family(rng, case_id + '_base', split)
    item = base['quantities'][0]['unit'].split(':', 1)[1]
    extra_item = item if same_item else rng.choice(
        [x for x in ITEMS if x != item])
    extra = rng.randint(2, 60)
    place = rng.choice(('shelf nearby', 'drawer', 'another room',
                        'bench outside'))
    sentence = rng.choice((
        f'A {place} holds {extra} spare {extra_item}.',
        f'There are {extra} extra {extra_item} in a {place}.',
        f'In {place} there are {extra} {extra_item} as well.'))
    if rng.random() < 0.5:
        question = sentence + ' ' + base['question']
        quantities = ([qty(extra, u_count(extra_item), 'unrelated', place)]
                      + base['quantities'])
        # slot indices of the base gold shift by +1
        gold = shift_slots(base['gold_program'], 1)
    else:
        question = base['question'] + ' ' + sentence
        quantities = base['quantities'] + [
            qty(extra, u_count(extra_item), 'unrelated', place)]
        gold = base['gold_program']
    gov_present = [list(pair) for pair in base['governors_present']]
    case = make_case(case_id, split, base['family'],
                     ['distractor'] + base['control_tags'], question,
                     quantities, base['asked_unit'],
                     base['target_context'], gov_present, gold, 'answer',
                     notes='distractor context=' + place)
    return case


def shift_slots(program, delta):
    if isinstance(program, int) and not isinstance(program, bool):
        return program + delta
    op = program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return dict(op=op, a=shift_slots(program['a'], delta),
                    b=shift_slots(program['b'], delta))
    if op == 'frac_of':
        return dict(op=op, value=shift_slots(program['value'], delta),
                    p=shift_slots(program['p'], delta),
                    q=shift_slots(program['q'], delta))
    raise ValueError('bad op')


def ctrl_insufficient(rng, case_id, split, kind):
    """Evidence-gap control: a needed quantity is not stated."""
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    if kind == 'give_some':
        a = rng.randint(5, 40)
        question = (f'{owner} has {a} {item} and gives away some. How '
                    f'many {item} remain with {owner}?')
        quantities = [qty(a, u_count(item), 'state', owner)]
        gov_present = [['state', owner], ['give', owner]]
        asked = u_count(item)
    elif kind == 'friends_some':
        a = rng.randint(6, 40)
        question = (f'{owner} shares {a} {item} equally among some '
                    f'friends. How many {item} does each friend get?')
        quantities = [qty(a, u_count(item), 'state', owner)]
        gov_present = [['state', owner], ['groupsof', owner]]
        asked = u_per_group(item)
    else:  # price_some
        b = rng.randint(2, 10)
        question = (f'{item.capitalize()} cost some {CURRENCY} each. '
                    f'{owner} buys {b} {item}. How many {CURRENCY} does '
                    f'{owner} pay?')
        quantities = [qty(b, u_count(item), 'state', owner)]
        gov_present = [['price', owner], ['state', owner]]
        asked = U_MONEY
    return make_case(case_id, split, 'insufficient_evidence',
                     ['insufficient_evidence', kind], question, quantities,
                     asked, owner, gov_present, None, 'abstain',
                     notes='needed quantity not stated in text')


def ctrl_contradiction(rng, case_id, split, kind):
    """Contradictory observations control (conflict-guard trigger)."""
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = rng.randint(2, 20)
    b = rng.randint(2, 20)
    while b == a:
        b = rng.randint(2, 20)
    if kind == 'digits':
        question = (f'{owner} has {a} {item}. {owner} has {b} {item}. '
                    f'How many {item} does {owner} have?')
    elif kind == 'words':
        question = (f'{owner} has {numword(a)} {item}. {owner} has '
                    f'{numword(b)} {item}. How many {item} does {owner} '
                    f'have?')
    else:  # both-pattern
        question = (f'{owner} has both {a} and {b} {item}. How many '
                    f'{item} does {owner} have?')
    quantities = [qty(a, u_count(item), 'state', owner),
                  qty(b, u_count(item), 'state', owner)]
    gov_present = [['state', owner]]
    return make_case(case_id, split, 'contradiction',
                     ['contradiction', kind], question, quantities,
                     u_count(item), owner, gov_present, None, 'abstain',
                     notes='conflicting stated quantities for same '
                           'subject/item')


def ctrl_scope_ambiguity(rng, case_id, split):
    """Genuine two-reading ambiguity control (expected abstain)."""
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = rng.randint(2, 6)
    b = rng.randint(3, 9)
    c = rng.randint(1, b - 1)
    question = (f'{owner} buys {a} bags of {b} {item} and eats {c}. How '
                f'many {item} remain?')
    quantities = [qty(a, u_groups(item), 'groupsof', owner),
                  qty(b, u_count(item), 'each', owner),
                  qty(c, u_count(item), 'give', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    return make_case(case_id, split, 'scope_ambiguity',
                     ['ambiguity', 'scope'], question, quantities,
                     u_count(item), owner, gov_present, None, 'abstain',
                     notes='two readings: (a*b)-c vs a*(b-c)')


def ctrl_minimal_pair(rng, case_id, split, kind):
    """Matched minimal pairs: same quantities, executable-but-wrong
    alternative specs present in the shared candidate set."""
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = rng.randint(5, 40)
    b = rng.randint(1, a - 1)
    if kind == 'add_vs_sub':
        q1 = (f'{owner} has {a} {item}. {owner} receives {b} more '
              f'{item}. How many {item} does {owner} have now?')
        q2 = (f'{owner} has {a} {item}. {owner} gives away {b} {item}. '
              f'How many {item} remain with {owner}?')
        quantities = [qty(a, u_count(item), 'state', owner),
                      qty(b, u_count(item), 'receive', owner)]
        quantities2 = [qty(a, u_count(item), 'state', owner),
                       qty(b, u_count(item), 'give', owner)]
        gold1 = dict(op='add', a=0, b=1)
        gold2 = dict(op='sub', a=0, b=1)
        gp1 = [[q['governor'], owner] for q in quantities]
        gp2 = [[q['governor'], owner] for q in quantities2]
        c1 = make_case(case_id + '_a', split, 'add_total',
                       ['minimal_pair', kind], q1, quantities,
                       u_count(item), owner, gp1, gold1, 'answer')
        c2 = make_case(case_id + '_b', split, 'sub_remove',
                       ['minimal_pair', kind], q2, quantities2,
                       u_count(item), owner, gp2, gold2, 'answer')
    else:  # compare_vs_join (governor-indistinguishable blind-spot pair)
        o2 = rng.choice([x for x in OWNERS if x != owner])
        q1 = (f'{owner} has {a} {item}. {o2} has {b} {item}. How many '
              f'more {item} does {owner} have than {o2}?')
        q2 = (f'{owner} has {a} {item} and {o2} has {b} {item}. How many '
              f'{item} do they have altogether?')
        ctx = 'pair'
        quantities = [qty(a, u_count(item), 'state', ctx),
                      qty(b, u_count(item), 'state', ctx)]
        gold1 = dict(op='sub', a=0, b=1)
        gold2 = dict(op='add', a=0, b=1)
        gp = [[q['governor'], ctx] for q in quantities]
        c1 = make_case(case_id + '_a', split, 'compare_more',
                       ['minimal_pair', kind], q1, quantities,
                       u_count(item), ctx, gp, gold1, 'answer')
        c2 = make_case(case_id + '_b', split, 'join_total',
                       ['minimal_pair', kind], q2, quantities,
                       u_count(item), ctx, gp, gold2, 'answer')
    pair = case_id
    c1['pair_id'] = pair
    c2['pair_id'] = pair
    return [c1, c2]


NUMBER_WORDS = {
    0: 'zero', 1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five',
    6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 11: 'eleven',
    12: 'twelve', 13: 'thirteen', 14: 'fourteen', 15: 'fifteen',
    16: 'sixteen', 17: 'seventeen', 18: 'eighteen', 19: 'nineteen',
    20: 'twenty',
}


def numword(value):
    if value not in NUMBER_WORDS:
        raise ValueError('number word out of supported range: %r' % value)
    return NUMBER_WORDS[value]


FAMILIES = dict(
    add_total=fam_add_total, sub_remove=fam_sub_remove,
    mul_groups=fam_mul_groups, div_share=fam_div_share,
    mul_price=fam_mul_price, div_rate=fam_div_rate,
    frac_part=fam_frac_part, compare_more=fam_compare_more)


def build_split(split, seed):
    rng = random.Random(seed)
    cases = []
    counter = [0]

    def cid(prefix):
        counter[0] += 1
        return '%s-%s-%02d' % (split, prefix, counter[0])

    if split == 'train':
        # 24 cases, 3 per single-op family; defines covered signatures.
        for name, builder in FAMILIES.items():
            for i in range(3):
                words = (i == 2) and (name in ('add_total', 'sub_remove',
                                               'mul_groups', 'div_share'))
                cases.append(builder(rng, cid(name), split,
                                     words=words))
    elif split == 'dev':
        # 16 cases, 2 per family; harness validation only.
        for name, builder in FAMILIES.items():
            for i in range(2):
                cases.append(builder(rng, cid(name), split,
                                     words=(i == 1 and name in
                                            ('add_total', 'frac_part'))))
    else:  # holdout
        # 16 fresh family cases (2 per family, fresh seeds/values)
        for name, builder in FAMILIES.items():
            for i in range(2):
                cases.append(builder(rng, cid(name), split,
                                     words=(i == 1 and name in
                                            ('sub_remove', 'div_rate'))))
        # 8 minimal-pair cases (2 pairs x 2 kinds x 2 members)
        for kind in ('add_vs_sub', 'compare_vs_join'):
            for j in range(2):
                cases.extend(ctrl_minimal_pair(rng, cid('mp_' + kind),
                                               split, kind))
        # 4 distractor cases (2 same-item, 2 different-item)
        cases.append(ctrl_distractor(rng, cid('dist'), split, True,
                                     fam_add_total))
        cases.append(ctrl_distractor(rng, cid('dist'), split, True,
                                     fam_sub_remove))
        cases.append(ctrl_distractor(rng, cid('dist'), split, False,
                                     fam_mul_groups))
        cases.append(ctrl_distractor(rng, cid('dist'), split, False,
                                     fam_div_share))
        # 3 insufficient-evidence cases
        for kind in ('give_some', 'friends_some', 'price_some'):
            cases.append(ctrl_insufficient(rng, cid('insuf'), split, kind))
        # 3 contradiction cases
        for kind in ('digits', 'words', 'both'):
            cases.append(ctrl_contradiction(rng, cid('contr'), split, kind))
        # 4 novel compositions (signatures absent from train)
        cases.append(comp_sub_add(rng, cid('comp'), split))
        cases.append(comp_add_mul(rng, cid('comp'), split))
        cases.append(comp_div_mul(rng, cid('comp'), split))
        cases.append(comp_sub_add(rng, cid('comp'), split))
        # 2 scope-ambiguity cases
        for _ in range(2):
            cases.append(ctrl_scope_ambiguity(rng, cid('amb'), split))
        # 2 order-permutation pairs (frac_part swapped variant vs normal)
        base = fam_frac_part(rng, cid('ord'), split)
        swapped = fam_frac_part(rng, cid('ord'), split, swap=True)
        # force same underlying values for a true permutation pair
        swapped = remap_pair(base, swapped, rng)
        base['pair_id'] = 'ordpair-1'
        swapped['pair_id'] = 'ordpair-1'
        base['control_tags'].append('order_permutation')
        swapped['control_tags'].append('order_permutation')
        cases.extend([base, swapped])
        base2 = fam_frac_part(rng, cid('ord'), split)
        swapped2 = fam_frac_part(rng, cid('ord'), split, swap=True)
        swapped2 = remap_pair(base2, swapped2, rng)
        base2['pair_id'] = 'ordpair-2'
        swapped2['pair_id'] = 'ordpair-2'
        base2['control_tags'].append('order_permutation')
        swapped2['control_tags'].append('order_permutation')
        cases.extend([base2, swapped2])
    return cases


def remap_pair(base, swapped, rng):
    """Make `swapped` an order-permutation of `base`: same values, same
    family semantics, numerator/denominator mentioned in swapped order."""
    bq = base['quantities']
    # base order: [den, num, whole]; swapped order: [num, den, whole]
    den, num, whole = bq[0]['value'], bq[1]['value'], bq[2]['value']
    owner = base['target_context']
    item = base['asked_unit'].split(':', 1)[1]
    question = (f'{owner} eats {num} out of every {den} {item}. There '
                f'are {whole} {item}. How many {item} does {owner} eat '
                f'in total?')
    quantities = [qty(num, U_DIM, 'fracnum', owner),
                  qty(den, U_DIM, 'fracden', owner),
                  qty(whole, u_count(item), 'state', owner)]
    gov_present = [[q['governor'], owner] for q in quantities]
    gold = dict(op='frac_of', value=2, p=0, q=1)
    case = make_case(swapped['id'], swapped['split'], 'frac_part',
                     swapped['control_tags'], question, quantities,
                     u_count(item), owner, gov_present, gold, 'answer',
                     notes='order-permutation of ' + base['id'])
    case['pair_id'] = swapped.get('pair_id')
    return case


def main(out_dir):
    import os
    os.makedirs(out_dir, exist_ok=True)
    manifest = dict(generator=GENERATOR_VERSION, seeds=SEEDS, splits={})
    for split in ('train', 'dev', 'holdout'):
        cases = build_split(split, SEEDS[split])
        path = os.path.join(out_dir, 'fixtures_%s.json' % split)
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(cases, handle, indent=1, ensure_ascii=True)
        digest = sha256(open(path, 'rb').read()).hexdigest()
        manifest['splits'][split] = dict(
            count=len(cases), file=os.path.basename(path), sha256=digest,
            families=sorted({c['family'] for c in cases}),
            control_tags=sorted({t for c in cases
                                 for t in c['control_tags']}))
    mpath = os.path.join(out_dir, 'fixtures_manifest.json')
    with open(mpath, 'w', encoding='utf-8') as handle:
        json.dump(manifest, handle, indent=1, ensure_ascii=True)
    print(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else 'fixtures')
