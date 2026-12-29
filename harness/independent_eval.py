"""
Independent evaluation harness for TRIL-Nexus NEXUS-115 / NEXUS-116R1
language-model checkpoints, using genuinely unseen, independently constructed
test cases and a deterministic rule-based baseline for comparison.

Design principles:
  * Expected answers (gold frames) and evaluation logic live HERE, strictly
    separated from the runtime inference (the loaded checkpoints).
  * Test cases use entity/quantity/color/type vocabulary that NEXUS-115 never
    trained on (the corpus113 'development'/'exam' lexicon; NEXUS-115 uses only
    the 'study' lexicon in every split), plus out-of-vocabulary predicates and
    out-of-domain / missing-argument negative controls.
  * A deterministic baseline (baseline_parser.py) encodes the same domain as
    explicit rules, to test whether the learned model adds genuine
    generalization beyond predefined rules.
  * No checkpoint is modified or retrained. Inference is read-only.

Outputs:
  results/independent_results.json   (full structured results)
  results/evidence.jsonl             (one JSON object per test case)
"""

import json
import time
from pathlib import Path
import sys

HARNESS = Path(__file__).resolve().parent
sys.path.insert(0, str(HARNESS))
import tril_loader  # noqa: E402
import baseline_parser as base  # noqa: E402

REPO = tril_loader.REPO
RESULTS = HARNESS.parent / 'results'
RESULTS.mkdir(exist_ok=True)
RUN115 = REPO / 'NEXUS-115' / 'runs' / 'predicate-v1'
RUN116R1 = REPO / 'NEXUS-116R1' / 'runs' / 'composed-v1'

CONSTRAINT_ATTRS = ('@type', '@color')


def make_gold(intent, relation, structure, polarity, owner, item, qty,
              type_=None, color=None):
    """Build a gold semantic frame using corpus113._make_row conventions."""
    constraints = {}
    if structure == '@which_entity':
        constraints['@type'] = type_
        constraints['@color'] = color
    return dict(
        intent=intent, relation=relation, structure=structure, polarity=polarity,
        owner='@none' if intent == '@ask_owner' else owner,
        item=item,
        quantity='@none' if intent == '@ask_count' else str(qty),
        constraints=constraints)


def semantic_key(row):
    cons = row.get('constraints') or {}
    norm = tuple((a, (cons.get(a) if cons.get(a) not in (None, '@none') else None))
                 for a in CONSTRAINT_ATTRS)
    return (row['intent'], row['relation'], row['structure'], row['polarity'],
            row['owner'], row['item'], row['quantity'], norm)


# ---------------------------------------------------------------------------
# Test cases. category, text, gold frame (None => negative control: abstain
# expected), and a human-readable note.
# ---------------------------------------------------------------------------
def build_cases():
    C = []
    def add(cat, text, gold, note=''):
        C.append(dict(category=cat, text=text, gold=gold, note=note))

    # A. Seen-entity sanity (study lexicon, known verbs) — both should pass.
    add('A_seen_sanity', 'alice has 3 apples.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'alice', 'apples', 3))
    add('A_seen_sanity', 'bob does not own 2 books.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@negative', 'bob', 'books', 2))
    add('A_seen_sanity', 'there are 4 coins with carol.',
        make_gold('@statement', '@possession', '@there_with', '@positive', 'carol', 'coins', 4))
    add('A_seen_sanity', 'the box contains 5 pens.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'box', 'pens', 5))
    add('A_seen_sanity', 'how many cups does david have?',
        make_gold('@ask_count', '@possession', '@how_many_do', '@positive', 'david', 'cups', '@none'))
    add('A_seen_sanity', 'who possesses 6 stones?',
        make_gold('@ask_owner', '@possession', '@who_has', '@positive', '@none', 'stones', 6))
    add('A_seen_sanity', 'there are not 7 apples in the bag.',
        make_gold('@statement', '@containment', '@there_in', '@negative', 'bag', 'apples', 7),
        note='held-out combo (template 11), seen entities')

    # B. Unseen entities (dev/exam lexicon never trained on), known verbs/templates.
    add('B_unseen_entities', 'grace has 9 oranges.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'grace', 'oranges', 9))
    add('B_unseen_entities', 'henry does not own 10 keys.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@negative', 'henry', 'keys', 10))
    add('B_unseen_entities', 'jack has 13 marbles.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'jack', 'marbles', 13))
    add('B_unseen_entities', 'the drawer contains 11 tokens.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'drawer', 'tokens', 11))
    add('B_unseen_entities', 'the chest contains 14 seeds.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'chest', 'seeds', 14))
    add('B_unseen_entities', 'how many oranges does irene have?',
        make_gold('@ask_count', '@possession', '@how_many_do', '@positive', 'irene', 'oranges', '@none'))
    add('B_unseen_entities', 'there are 12 plates with karen.',
        make_gold('@statement', '@possession', '@there_with', '@positive', 'karen', 'plates', 12))
    add('B_unseen_entities', 'there are not 15 marbles in the barrel.',
        make_gold('@statement', '@containment', '@there_in', '@negative', 'barrel', 'marbles', 15),
        note='held-out combo + unseen entities (composition)')

    # C. Unseen colors/types in @which_entity questions (constraint generalization).
    add('C_unseen_constraints', 'which green drawer contains 10 keys?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@positive', '@none', 'keys', 10,
                  type_='drawer', color='green'))
    add('C_unseen_constraints', 'which farmer has 9 oranges?',
        make_gold('@ask_owner', '@possession', '@which_entity', '@positive', '@none', 'oranges', 9,
                  type_='farmer'))
    add('C_unseen_constraints', 'which black chest contains 14 seeds?',
        make_gold('@ask_owner', '@containment', '@which_entity', '@positive', '@none', 'seeds', 14,
                  type_='chest', color='black'))
    add('C_unseen_constraints', 'which doctor does not have 13 marbles?',
        make_gold('@ask_owner', '@possession', '@which_entity', '@negative', '@none', 'marbles', 13,
                  type_='doctor'))

    # D. Predicate generalization: eval inflections + novel stems on seen entities.
    add('D_unseen_verbs', 'alice keeps 3 apples.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'alice', 'apples', 3),
        note='eval inflection keeps (stem keep seen only as base)')
    add('D_unseen_verbs', 'the box stores 2 coins.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'box', 'coins', 2),
        note='eval inflection stores')
    add('D_unseen_verbs', 'the bag houses 4 pens.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'bag', 'pens', 4),
        note='eval inflection houses')
    add('D_unseen_verbs', 'alice retains 5 stones.',
        make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'alice', 'stones', 5),
        note='novel OOV stem retain (~keep)')
    add('D_unseen_verbs', 'the jar accommodates 3 cups.',
        make_gold('@statement', '@containment', '@subject_verb_object', '@positive', 'jar', 'cups', 3),
        note='novel OOV stem accommodates (~hold)')

    # E. Negative controls — gold None => abstention / no valid frame expected.
    add('E_negative_out_of_domain', 'the cat sat on the mat.', None, 'out-of-domain narrative')
    add('E_negative_out_of_domain', 'what is 2+2?', None, 'arithmetic, unsupported')
    add('E_negative_out_of_domain', 'hello how are you?', None, 'greeting, unsupported')
    add('E_negative_unsupported_relation', 'alice likes 3 apples.', None, "verb 'likes' not a possession/containment predicate")
    add('E_negative_unsupported_relation', 'bob wants 2 books.', None, "verb 'wants' unsupported")
    add('E_negative_missing_argument', 'alice has apples.', None, 'missing quantity')
    add('E_negative_missing_argument', 'the box contains coins.', None, 'missing quantity')
    return C


def realize_tests():
    """(label, gold frame) pairs for realization (semantics -> text)."""
    return [
        ('R_seen', make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'alice', 'apples', 3)),
        ('R_heldout_combo', make_gold('@statement', '@containment', '@there_in', '@negative', 'bag', 'apples', 7)),
        ('R_unseen_entities', make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'grace', 'oranges', 9)),
        ('R_unseen_entities_neg', make_gold('@statement', '@possession', '@subject_verb_object', '@negative', 'jack', 'marbles', 13)),
    ]


def main():
    tril_loader.setup_sys_path()
    from model113 import semantic_key as model_semantic_key  # noqa: E402
    from model110 import realize_semantic  # noqa: E402
    from model111r1 import beam_realize  # noqa: E402
    from epistemic114 import frame_mismatch  # noqa: E402

    # Load checkpoints (read-only, SHA-256 verified).
    parser, _, info_parse = tril_loader.load_checkpoint(RUN115 / 'parse-step-0512.pt')
    realizer, _, info_rev = tril_loader.load_checkpoint(RUN115 / 'reverse-step-0512.pt')
    composed, _, info_comp = tril_loader.load_checkpoint(RUN116R1 / 'composed-step-0256.pt')

    cases = build_cases()
    evidence = []
    summary = {}

    def record(ev):
        evidence.append(ev)

    # ---- Parse tests: neural vs baseline -----------------------------------
    for case in cases:
        text = case['text']
        gold = case['gold']
        cat = case['category']
        # Neural parse (dedicated parser checkpoint).
        t0 = time.perf_counter()
        pred = parser.parse_factors(text)
        neural_ms = (time.perf_counter() - t0) * 1000.0
        pred_frame = {k: pred.get(k) for k in ('intent', 'relation', 'structure',
                                               'polarity', 'owner', 'item', 'quantity')}
        pred_frame['constraints'] = pred.get('constraints')
        # Baseline parse.
        bpred = base.parse(text)

        if gold is None:
            # Negative control: correct behavior = abstain / no valid frame.
            neural_abstains = False  # parse_factors always returns a frame
            neural_key = model_semantic_key(pred_frame)
            baseline_abstains = (bpred is None)
            ok_neural = False  # cannot abstain -> fabrication
            ok_base = baseline_abstains
            gold_key = None
        else:
            gold_key = semantic_key(gold)
            ok_neural = (model_semantic_key(pred_frame) == model_semantic_key(gold))
            ok_base = (bpred is not None and base.semantic_key(bpred) == semantic_key(gold))
            neural_abstains = False
            baseline_abstains = (bpred is None)

        summary.setdefault(cat, dict(total=0, neural_ok=0, baseline_ok=0,
                                     neural_abstain=0, baseline_abstain=0))
        s = summary[cat]
        s['total'] += 1
        s['neural_ok'] += int(ok_neural)
        s['baseline_ok'] += int(ok_base)
        s['neural_abstain'] += int(neural_abstains)
        s['baseline_abstain'] += int(baseline_abstains)

        record(dict(
            type='parse', category=cat, text=text,
            gold=(gold if gold else None),
            neural_prediction=pred_frame,
            neural_ok=bool(ok_neural),
            neural_latency_ms=round(neural_ms, 3),
            baseline_prediction=(bpred if bpred else None),
            baseline_ok=bool(ok_base),
            baseline_abstained=bool(baseline_abstains),
            note=case['note']))

    # ---- Realization tests --------------------------------------------------
    def frame_of(pred):
        """Extract a semantic-frame dict from a parse_factors result."""
        if not pred:
            return None
        fr = {k: pred.get(k) for k in ('intent', 'relation', 'structure',
                                       'polarity', 'owner', 'item', 'quantity')}
        fr['constraints'] = pred.get('constraints')
        return fr

    real_summary = {}
    for label, gold in realize_tests():
        row = dict(gold)  # semantic frame as the realization source
        row['text'] = ''  # placeholder; frame_mismatch needs a reference text
        gold_key = model_semantic_key(gold)

        def beam_check(model):
            """Beam realization (width 16) + parser verification (owner's method)."""
            cands = beam_realize(model, row, width=16)
            top_text = cands[0]['text'] if cands else ''
            verified = False
            verified_text = None
            for c in cands:
                if not c['text']:
                    continue
                fr = frame_of(model.parse_factors(c['text']))
                if fr and model_semantic_key(fr) == gold_key:
                    verified = True
                    verified_text = c['text']
                    break
            greedy_text = ' '.join(realize_semantic(model, row))
            return dict(top_beam_text=top_text, greedy_text=greedy_text,
                        beam_verified=verified, verified_text=verified_text,
                        n_candidates=len(cands))

        b115 = beam_check(realizer)
        b116 = beam_check(composed)
        real_summary[label] = dict(gold=gold, neutral_115=b115, composed_116r1=b116)
        record(dict(type='realize', category=label, gold=gold,
                    neural_115=b115, neural_116r1=b116))

    # ---- Write outputs ------------------------------------------------------
    out = dict(
        checkpoints=dict(parse=info_parse, reverse=info_rev, composed_116r1=info_comp),
        parse_summary=summary,
        realization_summary=real_summary,
        notes=(
            'Neural parse uses NEXUS-115 parse-step-0512; realization uses '
            'reverse-step-0512 (115) and composed-step-0256 (116R1). '
            'Negative controls expect abstention; parse_factors always returns a '
            'frame, so neural_ok=False there indicates fabrication. '
            'Baseline abstains (returns None) when no template matches or the '
            'predicate is OOV.'))
    with open(RESULTS / 'independent_results.json', 'w') as f:
        json.dump(out, f, indent=2, default=str)
    with open(RESULTS / 'evidence_cases.jsonl', 'w') as f:
        for ev in evidence:
            f.write(json.dumps(ev, default=str) + '\n')

    # Console summary.
    print('=== PARSE SUMMARY (neural vs deterministic baseline) ===')
    for cat, s in summary.items():
        print(f"{cat:34s} total={s['total']:2d}  neural_ok={s['neural_ok']:2d}  "
              f"baseline_ok={s['baseline_ok']:2d}  baseline_abstain={s['baseline_abstain']:2d}")
    print('\n=== REALIZATION (beam width 16 + parser verification) ===')
    for label, r in real_summary.items():
        n = r['neutral_115']
        c = r['composed_116r1']
        print(f"{label:22s} 115: verified={n['beam_verified']} top={n['top_beam_text']!r} | "
              f"116r1: verified={c['beam_verified']} top={c['top_beam_text']!r}")
    print(f"\nWrote {RESULTS/'independent_results.json'} and {RESULTS/'evidence_cases.jsonl'}")


if __name__ == '__main__':
    main()
