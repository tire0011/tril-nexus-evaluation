"""
Deterministic rule-based baseline parser for the TRIL-Nexus synthetic
possession/containment domain (NEXUS-113/115 Semantic Contract v2).

Purpose
-------
Provide a simple, transparent, explicitly-programmed baseline against which to
compare the *learned* neural parser on genuinely unseen inputs. The baseline
encodes the same linguistic knowledge a human would write down: the 20 surface
templates (token patterns) and a verb->relation lexicon. It fills argument slots
POSITIONALLY, so it needs no retraining to handle new entity words, and it
ABSTAINS (returns None) when no template matches or when the predicate is an
out-of-vocabulary verb whose relation cannot be confirmed.

This is deliberately independent of the TRIL-Nexus model code. It mirrors the
frame-construction convention of corpus113._make_row:
  owner    = '@none' if intent == '@ask_owner' else <owner slot>
  quantity = '@none' if intent == '@ask_count' else <qty slot>
  constraints = {'@type':..,'@color':..} only when structure == '@which_entity'
"""

import re

TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)?")

# Verb -> relation lexicon (study + eval surface forms from corpus115).
_POSS = {'has', 'owns', 'possesses', 'keeps', 'have', 'own', 'possess', 'keep'}
_CONT = {'contains', 'holds', 'stores', 'houses', 'contain', 'hold', 'store', 'house'}


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


def verb_relation(verb):
    """Return '@possession'/'@containment' for a known verb, else None (OOV)."""
    if not verb:
        return None
    v = verb.lower()
    if v in _POSS:
        return '@possession'
    if v in _CONT:
        return '@containment'
    return None


# Token-pattern templates. Literal tokens are matched exactly; slot tokens are
# captured. Order matters only for disambiguation handled below.
# (name, relation, intent, structure, polarity, pattern_tokens, colored)
# pattern token kinds: 'L:x' literal, 'S:owner'/'S:item'/'S:verb'/'S:type'/'S:color' slot, 'S:qty' digits.
TEMPLATES = [
    ('t0',  '@possession', '@statement', '@subject_verb_object', '@positive',
     ['S:owner', 'S:verb', 'S:qty', 'S:item'], False),
    ('t1',  '@possession', '@statement', '@subject_verb_object', '@negative',
     ['S:owner', 'L:does', 'L:not', 'S:verb', 'S:qty', 'S:item'], False),
    ('t2',  '@possession', '@statement', '@there_with', '@positive',
     ['L:there', 'L:are', 'S:qty', 'S:item', 'L:with', 'S:owner'], False),
    ('t3',  '@possession', '@statement', '@there_with', '@negative',
     ['L:there', 'L:are', 'L:not', 'S:qty', 'S:item', 'L:with', 'S:owner'], False),
    ('t4',  '@possession', '@ask_count', '@how_many_do', '@positive',
     ['L:how', 'L:many', 'S:item', 'L:does', 'S:owner', 'S:verb'], False),
    ('t5',  '@possession', '@ask_count', '@how_many_do', '@negative',
     ['L:how', 'L:many', 'S:item', 'L:does', 'S:owner', 'L:not', 'S:verb'], False),
    ('t6',  '@possession', '@ask_owner', '@who_has', '@positive',
     ['L:who', 'S:verb', 'S:qty', 'S:item'], False),
    ('t7',  '@possession', '@ask_owner', '@who_has', '@negative',
     ['L:who', 'L:does', 'L:not', 'S:verb', 'S:qty', 'S:item'], False),
    ('t8',  '@containment', '@statement', '@subject_verb_object', '@positive',
     ['L:the', 'S:owner', 'S:verb', 'S:qty', 'S:item'], False),
    ('t9',  '@containment', '@statement', '@subject_verb_object', '@negative',
     ['L:the', 'S:owner', 'L:does', 'L:not', 'S:verb', 'S:qty', 'S:item'], False),
    ('t10', '@containment', '@statement', '@there_in', '@positive',
     ['L:there', 'L:are', 'S:qty', 'S:item', 'L:in', 'L:the', 'S:owner'], False),
    ('t11', '@containment', '@statement', '@there_in', '@negative',
     ['L:there', 'L:are', 'L:not', 'S:qty', 'S:item', 'L:in', 'L:the', 'S:owner'], False),
    ('t12', '@containment', '@ask_count', '@how_many_do', '@positive',
     ['L:how', 'L:many', 'S:item', 'L:does', 'L:the', 'S:owner', 'S:verb'], False),
    ('t13', '@containment', '@ask_count', '@how_many_do', '@negative',
     ['L:how', 'L:many', 'S:item', 'L:does', 'L:the', 'S:owner', 'L:not', 'S:verb'], False),
    ('t14', '@containment', '@ask_owner', '@which_entity', '@positive',
     ['L:which', 'S:type', 'S:verb', 'S:qty', 'S:item'], False),
    ('t15', '@containment', '@ask_owner', '@which_entity', '@negative',
     ['L:which', 'S:type', 'L:does', 'L:not', 'S:verb', 'S:qty', 'S:item'], False),
    ('t16', '@containment', '@ask_owner', '@which_entity', '@positive',
     ['L:which', 'S:color', 'S:type', 'S:verb', 'S:qty', 'S:item'], True),
    ('t17', '@containment', '@ask_owner', '@which_entity', '@negative',
     ['L:which', 'S:color', 'S:type', 'L:does', 'L:not', 'S:verb', 'S:qty', 'S:item'], True),
    ('t18', '@possession', '@ask_owner', '@which_entity', '@positive',
     ['L:which', 'S:type', 'S:verb', 'S:qty', 'S:item'], False),
    ('t19', '@possession', '@ask_owner', '@which_entity', '@negative',
     ['L:which', 'S:type', 'L:does', 'L:not', 'S:verb', 'S:qty', 'S:item'], False),
]

# Templates whose token pattern is shared with another template of a different
# relation; these require the verb to disambiguate (t14<->t18, t15<->t19).
_SHARED_PATTERN_GROUPS = (('t14', 't18'), ('t15', 't19'))


def _match_pattern(tokens, pattern):
    """Return dict of slot->value if tokens match pattern, else None."""
    if len(tokens) != len(pattern):
        return None
    slots = {}
    for tok, pat in zip(tokens, pattern):
        if pat.startswith('L:'):
            if tok != pat[2:]:
                return None
        elif pat == 'S:qty':
            if not tok.isdigit():
                return None
            slots['quantity'] = tok
        elif pat.startswith('S:'):
            slots[pat[2:]] = tok
        else:
            return None
    return slots


def parse(text):
    """
    Deterministic baseline parse. Returns a semantic-frame dict, or None when
    the baseline abstains (no template match, or relation cannot be confirmed
    for an out-of-vocabulary predicate).
    """
    tokens = tokenize(text)
    if not tokens:
        return None
    matches = []
    for name, relation, intent, structure, polarity, pattern, colored in TEMPLATES:
        slots = _match_pattern(tokens, pattern)
        if slots is not None:
            matches.append(dict(name=name, relation=relation, intent=intent,
                                structure=structure, polarity=polarity,
                                colored=colored, slots=slots))
    if not matches:
        return None  # abstain: no template matches (out-of-domain / malformed)

    # Disambiguate shared-pattern templates using the verb's relation.
    resolved = []
    for m in matches:
        verb = m['slots'].get('verb')
        vrel = verb_relation(verb)
        if m['name'] in ('t14', 't15', 't18', 't19'):
            # relation must come from the verb; abstain if verb is OOV.
            if vrel is None:
                continue
            if vrel != m['relation']:
                continue
        else:
            # Unique-pattern template. If a verb slot exists and is OOV, we
            # cannot confirm the relation -> abstain (honest rule system).
            if verb is not None and vrel is None:
                continue
            # If verb known but contradicts the template relation, skip.
            if verb is not None and vrel is not None and vrel != m['relation']:
                continue
        resolved.append(m)

    if len(resolved) != 1:
        # Tie-break: prefer the most specific pattern (most literal tokens
        # matched). E.g. 'who possesses 6 stones?' matches both t0 (treating
        # 'who' as an owner slot) and t6 (literal interrogative 'who'); a
        # reasonable rule system prefers the literal/interrogative reading.
        # If still tied, abstain (genuine ambiguity).
        if resolved:
            def specificity(m):
                pat = next(t[5] for t in TEMPLATES if t[0] == m['name'])
                return sum(1 for p in pat if p.startswith('L:'))
            best = max(specificity(m) for m in resolved)
            top = [m for m in resolved if specificity(m) == best]
            if len(top) == 1:
                resolved = top
            else:
                return None
        else:
            return None  # abstain: ambiguous or unresolvable
    m = resolved[0]
    slots = m['slots']
    intent = m['intent']
    structure = m['structure']
    owner = '@none' if intent == '@ask_owner' else slots.get('owner', '@none')
    quantity = '@none' if intent == '@ask_count' else slots.get('quantity', '@none')
    constraints = {}
    if structure == '@which_entity':
        constraints['@type'] = slots.get('type')
        constraints['@color'] = slots.get('color') if m['colored'] else None
    return dict(
        text=text, intent=intent, relation=m['relation'], structure=structure,
        polarity=m['polarity'], owner=owner, item=slots.get('item', '@none'),
        quantity=quantity, constraints=constraints,
        _baseline_template=m['name'])


def semantic_key(row):
    """Same exact-match key as model113.semantic_key."""
    cons = row.get('constraints') or {}
    norm = {a: (cons.get(a) if cons.get(a) not in (None, '@none') else None)
            for a in ('@type', '@color')}
    return (row['intent'], row['relation'], row['structure'], row['polarity'],
            row['owner'], row['item'], row['quantity'],
            (('@type', norm['@type']), ('@color', norm['@color'])))
