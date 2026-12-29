"""Phase 3 runner — evaluate variants A/B/C/D + deterministic baseline on frozen tests.

All inference is READ-ONLY on SHA-256-verified checkpoints (via harness/tril_loader).
No retraining, no upstream modification, no external LLM. Gold frames are used ONLY
for scoring (and for the clearly-labeled B-oracle diagnostic), never by the inference
variant functions (which receive raw text only).

Outputs (workspace root):
  phase3-results.json   structured metrics
  phase3-evidence.jsonl one JSON object per (case x variant)
"""
import sys, json, time
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'src'
sys.path.insert(0, str(SRC))
import phase3_core as core  # noqa: E402
import frozen_tests  # noqa: E402

WORKSPACE = core.WORKSPACE
sys.path.insert(0, str(WORKSPACE / 'harness'))
import tril_loader  # noqa: E402
import baseline_parser as base  # noqa: E402

import torch  # noqa: E402
from model113 import tokenize, semantic_key  # noqa: E402
from model110 import realize_semantic  # noqa: E402
from model111r1 import beam_realize  # noqa: E402

RESULTS = WORKSPACE
RUN115 = tril_loader.REPO / 'NEXUS-115' / 'runs' / 'predicate-v1'
RUN116R1 = tril_loader.REPO / 'NEXUS-116R1' / 'runs' / 'composed-v1'


def key(frame):
    return semantic_key(frame) if frame else None


def oracle_positions(text, gold):
    """DIAGNOSTIC only: token indices of gold argument values (for B-oracle probe)."""
    raw = tokenize(text)
    vals = set()
    for k in ('owner', 'item', 'quantity'):
        v = gold.get(k)
        if v and v != '@none':
            vals.add(v)
    for v in (gold.get('constraints') or {}).values():
        if v:
            vals.add(v)
    return {i for i, w in enumerate(raw) if w in vals}


def score_case(gold, pred_frame, abstained, in_scope):
    """Return dict of per-case scoring flags."""
    out = dict(exact=False, abstained=bool(abstained), invalid=False, false_accept=False,
               correct_behavior=False)
    if pred_frame is not None:
        ok, _ = core.validate_frame(pred_frame)
        out['invalid'] = (not ok)
    if gold is None:
        # Negative control / ambiguous: correct behavior = abstain (or invalid reject).
        if abstained:
            out['correct_behavior'] = True
        elif pred_frame is not None and not out['invalid']:
            out['false_accept'] = True  # produced a contract-valid frame for unsupported input
    else:
        if in_scope:
            out['exact'] = (not abstained) and (key(pred_frame) == key(gold))
            out['correct_behavior'] = out['exact']
        else:
            # Out-of-scope but gold defined: report exact separately, don't penalize abstention.
            out['exact'] = (not abstained) and (key(pred_frame) == key(gold))
            out['correct_behavior'] = out['exact'] or abstained
    return out


def main():
    t_start = time.perf_counter()
    import psutil
    proc = psutil.Process()

    parser, _, info_parse = tril_loader.load_checkpoint(RUN115 / 'parse-step-0512.pt')
    realizer115, _, info_rev = tril_loader.load_checkpoint(RUN115 / 'reverse-step-0512.pt')
    composed, _, info_comp = tril_loader.load_checkpoint(RUN116R1 / 'composed-step-0256.pt')
    param_count = info_parse['param_count']

    cases = frozen_tests.build_cases()
    evidence = []

    # variant -> parse function (text only)
    variants = {
        'A_original': lambda t: core.parse_A(parser, t),
        'A116R1_composed': lambda t: core.parse_A(composed, t),
        'B_dynamic': lambda t: core.parse_B(parser, t),
        'B_oracle_diag': None,  # filled per-case (needs gold positions)
        'C_constrained': lambda t: core.parse_C(parser, t),
        'D_combined': lambda t: core.parse_D(parser, t),
        'baseline_deterministic': None,  # filled per-case
    }

    # per (variant, category) accumulators
    acc = {}

    def bump(variant, cat, flags, in_scope):
        a = acc.setdefault((variant, cat), dict(n=0, exact=0, abstain=0, invalid=0,
                                                false_accept=0, correct=0, in_scope_n=0))
        a['n'] += 1
        a['exact'] += int(flags['exact'])
        a['abstain'] += int(flags['abstained'])
        a['invalid'] += int(flags['invalid'])
        a['false_accept'] += int(flags['false_accept'])
        a['correct'] += int(flags['correct_behavior'])
        a['in_scope_n'] += int(in_scope)

    for case in cases:
        text = case['text']
        gold = case['gold']
        cat = case['category']
        in_scope = case['in_scope']

        for variant, fn in variants.items():
            t0 = time.perf_counter()
            if variant == 'B_oracle_diag':
                if gold is None:
                    continue  # oracle diagnostic only meaningful with gold
                res = core.parse_B(parser, text, oracle_positions=oracle_positions(text, gold))
            elif variant == 'baseline_deterministic':
                bpred = base.parse(text)
                res = {'frame': bpred, 'abstained': bpred is None, 'variant': variant}
            else:
                res = fn(text)
            lat_ms = (time.perf_counter() - t0) * 1000.0

            pred_frame = res.get('frame')
            abstained = res.get('abstained', False)
            flags = score_case(gold, pred_frame, abstained, in_scope)
            bump(variant, cat, flags, in_scope)
            evidence.append(dict(
                case=text, category=cat, variant=variant, in_scope=in_scope,
                gold=gold, predicted=pred_frame,
                latency_ms=round(lat_ms, 3), **flags,
                invalid_reasons=res.get('invalid_reasons'),
                note=case['note']))

    # ---- aggregate per variant (in-scope cases only for accuracy) ----------
    def aggregate(variant):
        rows = {cat: a for (v, cat), a in acc.items() if v == variant}
        tot = dict(n=0, exact=0, abstain=0, invalid=0, false_accept=0, correct=0, in_scope_n=0)
        for a in rows.values():
            for k in tot:
                tot[k] += a[k]
        # accuracy over in-scope cases with gold
        return dict(per_category=rows, total=tot)

    summary = {v: aggregate(v) for v in variants}

    # ---- realization roundtrip (does improved parsing improve verification?) --
    realize_frames = [
        ('R_seen', frozen_tests.make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'alice', 'apples', 3)),
        ('R_unseen', frozen_tests.make_gold('@statement', '@possession', '@subject_verb_object', '@positive', 'grace', 'oranges', 9)),
        ('R_unseen_neg', frozen_tests.make_gold('@statement', '@possession', '@subject_verb_object', '@negative', 'jack', 'marbles', 13)),
        ('R_unseen_contain', frozen_tests.make_gold('@statement', '@containment', '@there_in', '@negative', 'barrel', 'marbles', 15)),
    ]
    parsers_for_verify = {
        'A_original': lambda t: core.parse_A(parser, t)['frame'],
        'B_dynamic': lambda t: core.parse_B(parser, t)['frame'],
        'D_combined': lambda t: core.parse_D(parser, t)['frame'],
    }
    realization = {}
    for label, gold in realize_frames:
        gold_key = key(gold)
        row = dict(gold)
        entry = {'gold': gold}
        for rname, realizer in (('realizer_115', realizer115), ('realizer_116r1', composed)):
            cands = beam_realize(realizer, row, width=16)
            texts = [c['text'] for c in cands if c['text']]
            greedy = ' '.join(realize_semantic(realizer, row))
            rentry = {'n_candidates': len(texts), 'top_text': texts[0] if texts else '',
                      'greedy_text': greedy, 'verify': {}}
            for pname, pfn in parsers_for_verify.items():
                verified = False
                top1 = False
                for i, txt in enumerate(texts):
                    fr = pfn(txt)
                    if fr is not None and key(fr) == gold_key:
                        verified = True
                        if i == 0:
                            top1 = True
                        break
                # greedy check
                gfr = pfn(greedy) if greedy else None
                greedy_ok = (gfr is not None and key(gfr) == gold_key)
                rentry['verify'][pname] = dict(beam_verified=verified, top1_verified=top1,
                                               greedy_verified=greedy_ok)
            entry[rname] = rentry
        realization[label] = entry
        evidence.append(dict(type='realization', case=label, **entry))

    peak_rss = proc.memory_info().rss
    total_s = time.perf_counter() - t_start

    out = dict(
        phase='Phase 3 — language generalization (inference-time mechanisms)',
        checkpoints=dict(parse=info_parse, reverse_115=info_rev, composed_116r1=info_comp),
        param_count=param_count,
        closed_class=dict(function_words=sorted(core.FUNC_WORDS), verbs=sorted(core.VERBS)),
        n_cases=len(cases),
        summary=summary,
        realization=realization,
        resources=dict(peak_rss_bytes=peak_rss, peak_rss_mib=round(peak_rss / 2**20, 1),
                       total_runtime_s=round(total_s, 2), device='cpu'),
        notes=(
            'Variants share the SAME frozen NEXUS-115 parse checkpoint; only the inference-time '
            'mechanism differs (controlled comparison). A_original=stock parse_factors (fixed '
            'lexicon masking). B_dynamic=closed-class-exclusion masking + existing position pointer. '
            'B_oracle_diag=DIAGNOSTIC (gold positions masked) proving root cause; not a realistic '
            'variant. C_constrained=stock parse + Semantic Contract v2 validator with abstention. '
            'D_combined=B+C. baseline_deterministic=rule-based negative control. '
            'No retraining; no external LLM; no upstream modification.'))

    with open(RESULTS / 'phase3-results.json', 'w') as f:
        json.dump(out, f, indent=2, default=str)
    with open(RESULTS / 'phase3-evidence.jsonl', 'w') as f:
        for ev in evidence:
            f.write(json.dumps(ev, default=str) + '\n')

    # console summary
    print('=== PHASE 3 PARSE SUMMARY (in-scope exact / n, abstain, invalid, false_accept) ===')
    cats = frozen_tests.CATEGORIES
    header = f"{'category':24s}" + ''.join(f"{v[:14]:>16s}" for v in variants)
    print(header)
    for cat in cats:
        row = f'{cat:24s}'
        for v in variants:
            a = acc.get((v, cat))
            if not a:
                row += f"{'—':>16s}"
            else:
                row += f"{str(a['exact'])+'/'+str(a['n']):>16s}"
        print(row)
    print('\n=== TOTALS per variant ===')
    for v in variants:
        t = summary[v]['total']
        print(f"{v:24s} n={t['n']:3d} exact={t['exact']:3d} abstain={t['abstain']:3d} "
              f"invalid={t['invalid']:3d} false_accept={t['false_accept']:3d} correct={t['correct']:3d}")
    print('\n=== REALIZATION roundtrip (beam_verified by parser variant) ===')
    for label, e in realization.items():
        for rname in ('realizer_115', 'realizer_116r1'):
            ver = e[rname]['verify']
            line = ' '.join(f"{p.split('_')[0]}:{'Y' if ver[p]['beam_verified'] else 'n'}"
                            for p in ver)
            print(f"{label:18s} {rname:15s} top={e[rname]['top_text']!r:45s} {line}")
    print(f"\npeak RSS {out['resources']['peak_rss_mib']} MiB, runtime {total_s:.1f}s, params {param_count}")
    print(f"Wrote {RESULTS/'phase3-results.json'} and {RESULTS/'phase3-evidence.jsonl'}")


if __name__ == '__main__':
    main()
