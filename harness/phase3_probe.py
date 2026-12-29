"""Phase 3 root-cause probe (read-only inference).

Tests the hypothesis that unseen-entity parse failures are caused SOLELY by the
parse-time masking criterion (fixed 31-word lexicon -> canonical @ent), by
comparing the ORIGINAL encoding against an ORACLE-masked encoding (gold argument
positions normalized to @ent) on the SAME frozen checkpoint. No weights modified.
"""
import sys, json
from pathlib import Path
HARNESS = Path(__file__).resolve().parent
sys.path.insert(0, str(HARNESS))
import tril_loader
import torch

tril_loader.setup_sys_path()
from nexus028r8_model import encode_ngrams, token_shape

RUN115 = tril_loader.REPO / 'NEXUS-115' / 'runs' / 'predicate-v1'


def encode_with_mask(model, raw_tokens, mask_set):
    """Mirror encode_parse115 but mask the given positions to canonical @ent."""
    enc, ids, shapes = [], [], []
    for i, w in enumerate(raw_tokens):
        if i in mask_set:
            enc.append('@ent'); ids.append(1); shapes.append(1)
        else:
            enc.append(w); ids.append(model.ids.get(w, 1)); shapes.append(token_shape(w))
    idt = torch.tensor([ids], device=model.device)
    sht = torch.tensor([shapes], device=model.device)
    grams, off = encode_ngrams([enc], len(enc), model.device)
    ctx = torch.zeros((1, model.net.academy_dim), device=model.device)
    mem, pad = model.net.encode(idt, sht, grams, off, ctx)
    return raw_tokens, mem, pad


def parse_with_encode(model, text, encode_fn):
    """Replicate Factor113.parse_factors but with a pluggable encode function."""
    from model113 import tokenize, FACTORS113, CONSTRAINT_ATTRIBUTES, constraint_values
    from model110 import ROLES
    model.eval()
    with torch.no_grad():
        raw = tokenize(text) or ['@none']
        words, memory, pad = encode_fn(model, raw)
        mask = ~pad[0]
        legal = torch.tensor([not w.startswith('@') and any(c.isalnum() for c in w) for w in words],
                             dtype=torch.bool, device=model.device)
        ptr = (model.role_queries @ memory[0].T) * (model.net.dim ** -0.5)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, model.none_logits[:, None]], dim=1)
        reps, _ = model.factor_representation(memory, pad)
        out = dict(text=text)
        for index, (key, labels) in enumerate(FACTORS113):
            out[key] = labels[int(model.heads[index](reps[index]).argmax())]
        for ri, role in enumerate(ROLES):
            pos = int(ptr[ri].argmax())
            out[role] = '@none' if pos == len(words) else words[pos]
        creps, _, cptr = model.constraint_representation(memory, pad)
        presence = [h(creps[i]) for i, h in enumerate(model.constraint_presence_heads)]
        cons = {}
        for index, attr in enumerate(CONSTRAINT_ATTRIBUTES):
            present = int(presence[index].argmax()) == 1
            if present:
                pos = int(cptr[index].argmax())
                cons[attr] = words[pos] if pos < len(words) else None
            else:
                cons[attr] = None
        out['constraints'] = cons
        return out, words


def main():
    tril_loader.setup_sys_path()
    from model113 import tokenize, semantic_key
    model, record, info = tril_loader.load_checkpoint(RUN115 / 'parse-step-0512.pt')
    print('entity_words (%d):' % len(model.entity_words), sorted(model.entity_words))
    print('vocab_size:', len(model.vocab))

    # Original encode (as in encode_parse115)
    def orig_encode(m, raw):
        enc, ids, shapes = [], [], []
        for w in raw:
            if w in m.entity_words:
                enc.append('@ent'); ids.append(1); shapes.append(1)
            else:
                enc.append(w); ids.append(m.ids.get(w, 1)); shapes.append(token_shape(w))
        idt = torch.tensor([ids], device=m.device); sht = torch.tensor([shapes], device=m.device)
        grams, off = encode_ngrams([enc], len(enc), m.device)
        ctx = torch.zeros((1, m.net.academy_dim), device=m.device)
        mem, pad = m.net.encode(idt, sht, grams, off, ctx)
        return raw, mem, pad

    tests = [
        # (text, gold_arg_tokens)  gold_arg_tokens = the argument words to oracle-mask
        ('alice has 3 apples.', {'alice', '3', 'apples'}),          # seen sanity
        ('grace has 9 oranges.', {'grace', '9', 'oranges'}),        # unseen everything
        ('the drawer contains 11 tokens.', {'drawer', '11', 'tokens'}),
        ('there are not 15 marbles in the barrel.', {'15', 'marbles', 'barrel'}),
        ('how many oranges does irene have?', {'oranges', 'irene'}),
        ('which green drawer contains 10 keys?', {'green', 'drawer', '10', 'keys'}),
    ]
    print('\n=== ROOT-CAUSE PROBE: original vs oracle-masked encoding ===')
    for text, gold_args in tests:
        raw = tokenize(text)
        mask_set = {i for i, w in enumerate(raw) if w in gold_args}
        pred_orig, words = parse_with_encode(model, text, orig_encode)
        pred_orac, _ = parse_with_encode(model, text, lambda m, r: encode_with_mask(m, r, mask_set))
        def brief(p):
            return {k: p[k] for k in ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity')} | {'constraints': p['constraints']}
        print('\nTEXT:', text)
        print('  tokens:', raw)
        print('  ORIG :', json.dumps(brief(pred_orig)))
        print('  ORACLE-MASKED:', json.dumps(brief(pred_orac)))


if __name__ == '__main__':
    main()
