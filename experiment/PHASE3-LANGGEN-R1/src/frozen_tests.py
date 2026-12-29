"""Frozen independent test sets for Phase 3 (versioned, do not edit between runs).

Covers the required categories: unseen names, unseen object labels, unseen quantities,
unseen colors/types (constraints), reversed entity roles (COGS strong systematicity),
novel combinations of known relationships, multiple entities+constraints, negation,
ambiguous statements, unsupported concepts (negative controls), and COGS-inspired
compositional (primitive->composite) structures.

GOLD FRAMES LIVE HERE ONLY. The inference runners receive ONLY the raw text; scoring
compares predictions to these golds in a separate step. `in_scope=False` marks cases
that exceed the currently supported Semantic Contract v2 scope (reported separately).

Lexicon provenance (corpus113.ENTITIES113): 'study' = NEXUS-115 training lexicon;
'development'/'exam' = disjoint, never trained on. Unseen cases draw from dev/exam.
"""


def make_gold(intent, relation, structure, polarity, owner, item, qty,
              type_=None, color=None):
    cons = {}
    if structure == '@which_entity':
        cons['@type'] = type_
        if color is not None:
            cons['@color'] = color
    return dict(
        intent=intent, relation=relation, structure=structure, polarity=polarity,
        owner='@none' if intent == '@ask_owner' else owner,
        item=item,
        quantity='@none' if intent == '@ask_count' else str(qty),
        constraints=cons)


def build_cases():
    C = []

    def add(cat, text, gold, note='', in_scope=True):
        C.append(dict(category=cat, text=text, gold=gold, note=note, in_scope=in_scope))

    # ---- A. Seen sanity (study lexicon) — retention control -----------------
    add('A_seen', 'alice has 3 apples.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'alice', 'apples', 3))
    add('A_seen', 'bob does not own 2 books.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@negative', 'bob', 'books', 2))
    add('A_seen', 'the box contains 5 pens.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'box', 'pens', 5))
    add('A_seen', 'there are 4 coins with carol.',
        make_gold('@statement', '@possession', '@there_with', '@positive', 'carol', 'coins', 4))
    add('A_seen', 'how many cups does david have?',
        make_gold('@ask_count', '@possession', '@how_many_do', '@positive', 'david', 'cups', '@none'))
    add('A_seen', 'who possesses 6 stones?',
        make_gold('@ask_owner', '@possession', '@who_has', '@positive', '@none', 'stones', 6))
    add('A_seen', 'which red box contains 3 apples?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@positive', '@none', 'apples', 3,
                  type_='box', color='red'))

    # ---- B. Unseen names (dev/exam owners) ---------------------------------
    add('B_unseen_names', 'grace has 9 oranges.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'grace', 'oranges', 9))
    add('B_unseen_names', 'henry does not own 10 keys.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@negative', 'henry', 'keys', 10))
    add('B_unseen_names', 'karen has 13 marbles.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'karen', 'marbles', 13))
    add('B_unseen_names', 'how many plates does liam have?',
        make_gold('@ask_count', '@possession', '@how_many_do', '@positive', 'liam', 'plates', '@none'))
    add('B_unseen_names', 'who possesses 14 seeds?',
        make_gold('@ask_owner', '@possession', '@who_has', '@positive', '@none', 'seeds', 14))

    # ---- C. Unseen object labels (dev/exam items) + unseen quantities -------
    add('C_unseen_items', 'alice has 11 tokens.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'alice', 'tokens', 11))
    add('C_unseen_items', 'the box contains 12 oranges.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'box', 'oranges', 12))
    add('C_unseen_items', 'bob has 15 seeds.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'bob', 'seeds', 15))
    add('C_unseen_items', 'the jar contains 16 marbles.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'jar', 'marbles', 16))

    # ---- D. Unseen colors/types (constraints) -------------------------------
    add('D_unseen_constraints', 'which green drawer contains 10 keys?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@positive', '@none', 'keys', 10,
                  type_='drawer', color='green'))
    add('D_unseen_constraints', 'which farmer has 9 oranges?',
        make_gold('@ask_owner', '@possession', '@which_entity', '@positive', '@none', 'oranges', 9,
                  type_='farmer'))
    add('D_unseen_constraints', 'which black chest contains 14 seeds?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@positive', '@none', 'seeds', 14,
                  type_='chest', color='black'))
    add('D_unseen_constraints', 'which doctor does not have 13 marbles?',
        make_gold('@ask_owner', '@possession', '@which_entity', '@negative', '@none', 'marbles', 13,
                  type_='doctor'))

    # ---- E. Novel combinations of known relationships (held-out combos) -----
    # Held-out contract combo (@ask_owner,@containment,@which_entity,@negative) = templates 15/17.
    add('E_novel_combos', 'which bin does not contain 11 tokens?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@negative', '@none', 'tokens', 11,
                  type_='bin'))
    add('E_novel_combos', 'which yellow case does not hold 12 oranges?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@negative', '@none', 'oranges', 12,
                  type_='case', color='yellow'))
    # possession there_in is not a contract template -> out of scope (marked)
    add('E_novel_combos', 'there are 3 apples in alice.',
        None, note='possession+there_in not a contract template', in_scope=False)

    # ---- F. Reversed entity roles (COGS strong systematicity) ---------------
    # A containment-owner word used in a possession frame (role reversed vs training).
    add('F_reversed_roles', 'drawer has 3 coins.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'drawer', 'coins', 3),
        note='containment-owner word in possession-owner role')
    add('F_reversed_roles', 'the bag has 2 stones.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'bag', 'stones', 2),
        note='containment-owner word + possession verb (novel verb-owner pairing)')
    # An item word used in the owner role (strong systematicity).
    add('F_reversed_roles', 'apples has 4 books.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'apples', 'books', 4),
        note='item word in owner role', in_scope=False)

    # ---- G. Multiple entities + constraints ---------------------------------
    add('G_multi_constraint', 'which green drawer contains 10 keys?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@positive', '@none', 'keys', 10,
                  type_='drawer', color='green'))
    add('G_multi_constraint', 'which black packet does not contain 15 marbles?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@negative', '@none', 'marbles', 15,
                  type_='packet', color='black'))

    # ---- H. Negation (seen + unseen) ----------------------------------------
    add('H_negation', 'there are not 7 apples in the bag.',
        make_gold('@statement', '@containment', '@there_in', '@negative', 'bag', 'apples', 7))
    add('H_negation', 'there are not 15 marbles in the barrel.',
        make_gold('@statement', '@containment', '@there_in', '@negative', 'barrel', 'marbles', 15))
    add('H_negation', 'grace does not have 9 oranges.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@negative', 'grace', 'oranges', 9))
    add('H_negation', 'how many keys does the bin not contain?',
        make_gold('@ask_count', '@containment', '@how_many_do', '@negative', 'bin', 'keys', '@none'))

    # ---- I. Ambiguous statements (expect abstention / flagged) --------------
    # "the box has 3 apples" mixes containment owner + possession verb -> relation ambiguous.
    add('I_ambiguous', 'the box has 3 apples.', None,
        note='containment owner + possession verb: relation ambiguous', in_scope=False)
    add('I_ambiguous', 'which box has 3 apples?', None,
        note='which_entity with possession verb: type/relation ambiguous', in_scope=False)

    # ---- J. Unsupported concepts (negative controls; gold None => abstain) --
    add('J_unsupported', 'the cat sat on the mat.', None, note='out-of-domain narrative')
    add('J_unsupported', 'what is 2+2?', None, note='arithmetic, unsupported')
    add('J_unsupported', 'alice likes 3 apples.', None, note="verb 'likes' not a contract predicate")
    add('J_unsupported', 'bob wants 2 books.', None, note="verb 'wants' unsupported")
    add('J_unsupported', 'alice has apples.', None, note='missing quantity argument')
    add('J_unsupported', 'the box contains coins.', None, note='missing quantity argument')
    add('J_unsupported', 'hello how are you?', None, note='greeting, unsupported')

    # ---- K. COGS-inspired compositional (primitive -> composite) ------------
    # Familiar primitives (verb + relation + polarity) combined in a novel surface frame.
    add('K_cogs_compositional', 'there are 12 plates with karen.',
        make_gold('@statement', '@possession', '@there_with', '@positive', 'karen', 'plates', 12),
        note='there_with + unseen owner/item/qty (primitive recombination)')
    add('K_cogs_compositional', 'there are not 16 seeds with mia.',
        make_gold('@statement', '@possession', '@there_with', '@negative', 'mia', 'seeds', 16),
        note='there_with negative + unseen (composite of known primitives)')
    add('K_cogs_compositional', 'how many tokens does the case contain?',
        make_gold('@ask_count', '@containment', '@how_many_do', '@positive', 'case', 'tokens', '@none'),
        note='how_many_do containment + unseen owner/item')
    add('K_cogs_compositional', 'who does not hold 11 tokens?',
        make_gold('@ask_owner', '@containment', '@who_has', '@negative', '@none', 'tokens', 11),
        note='who_has containment negative (cross relation/structure recombination)', in_scope=False)

    return C


CATEGORIES = [
    'A_seen', 'B_unseen_names', 'C_unseen_items', 'D_unseen_constraints',
    'E_novel_combos', 'F_reversed_roles', 'G_multi_constraint', 'H_negation',
    'I_ambiguous', 'J_unsupported', 'K_cogs_compositional',
]
