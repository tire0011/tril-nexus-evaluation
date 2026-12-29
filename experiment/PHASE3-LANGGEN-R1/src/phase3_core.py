"""Phase 3 core mechanisms — ISOLATED experimental code (outside the repo source tree).

Implements, for the language interface ONLY (no HLR/HRL backbone changes, no external
LLM, no retraining, no upstream modification):

  * Semantic Contract v2 structural validator  -> Variant C (constrained decoding /
    abstention). Rules are STRUCTURAL (factor domains, role/constraint requirements,
    relation/structure compatibility) derived from corpus113's contract definition —
    never from gold answers.
  * Dynamic entity binding                      -> Variant B. Replaces the fixed
    31-word entity lexicon masking with a DYNAMIC closed-class-exclusion criterion and
    binds arguments through the EXISTING position pointer (which copies the raw token).
    The copy/pointer mechanism already exists (ptrq/ptrk); we isolate and fix the
    masking weakness rather than reimplementing the pointer.

Inference is read-only w.r.t. checkpoints. Gold answers never enter these functions.

Root-cause basis (see harness/phase3_probe.py): normalizing argument spans to the
canonical `@ent` representation makes the SAME frozen checkpoint parse unseen
entities/quantities/constraints perfectly, proving the failure is the masking
criterion, not the pointer/factor mechanisms.
"""
import sys
from pathlib import Path


def _find_workspace() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / 'harness' / 'tril_loader.py').is_file():
            return parent
    raise FileNotFoundError('workspace root containing harness/tril_loader.py not found')


WORKSPACE = _find_workspace()
if str(WORKSPACE / 'harness') not in sys.path:
    sys.path.insert(0, str(WORKSPACE / 'harness'))
import tril_loader  # noqa: E402

tril_loader.setup_sys_path()

import torch  # noqa: E402
from nexus028r8_model import encode_ngrams, token_shape  # noqa: E402
from model113 import (tokenize, FACTORS113, CONSTRAINT_ATTRIBUTES,  # noqa: E402
                      constraint_values, semantic_key)
from model110 import ROLES  # noqa: E402
import corpus113  # noqa: E402
import corpus109r1  # noqa: E402

# ---------------------------------------------------------------------------
# Semantic Contract v2 — structural definition (derived from corpus113, not answers)
# ---------------------------------------------------------------------------
INTENTS = tuple(corpus113.INTENTS)
RELATIONS = tuple(corpus113.RELATIONS)
STRUCTURES = tuple(corpus113.STRUCTURES)
POLARITIES = tuple(corpus113.POLARITIES)

# Full set of contract-valid (relation, intent, structure, polarity) combos = every
# template in the contract (INCLUDING held-out ones — they are in-scope, just not studied).
CONTRACT_COMBOS = {(t[0], t[1], t[2], t[3]) for t in corpus113.TEMPLATES113}
# relation -> set of structures it can take (over the whole contract)
REL_STRUCT = {}
for (rel, _intent, struct, _pol, _pat, _colored) in corpus113.TEMPLATES113:
    REL_STRUCT.setdefault(rel, set()).add(struct)
# structures that require a @type constraint (and optionally @color)
REQUIRES_TYPE = {t[2] for t in corpus113.TEMPLATES113 if t[2] == '@which_entity'}


def validate_frame(frame):
    """Structural validity of a predicted frame against Semantic Contract v2.

    Returns (ok, reasons). Structural only — does NOT compare to any gold answer.
    """
    reasons = []
    if not frame:
        return False, ['empty']
    intent = frame.get('intent')
    relation = frame.get('relation')
    structure = frame.get('structure')
    polarity = frame.get('polarity')
    owner = frame.get('owner')
    item = frame.get('item')
    quantity = frame.get('quantity')
    cons = frame.get('constraints') or {}

    if intent not in INTENTS:
        reasons.append(f'bad intent {intent!r}')
    if relation not in RELATIONS:
        reasons.append(f'bad relation {relation!r}')
    if structure not in STRUCTURES:
        reasons.append(f'bad structure {structure!r}')
    if polarity not in POLARITIES:
        reasons.append(f'bad polarity {polarity!r}')
    if reasons:
        return False, reasons

    if (relation, intent, structure, polarity) not in CONTRACT_COMBOS:
        reasons.append(f'combo ({relation},{intent},{structure},{polarity}) not in contract')
    if structure not in REL_STRUCT.get(relation, set()):
        reasons.append(f'structure {structure} incompatible with relation {relation}')

    # role/intent structural requirements
    if intent == '@ask_count' and quantity not in ('@none', None):
        reasons.append('@ask_count requires quantity=@none')
    if intent == '@ask_owner' and owner not in ('@none', None):
        reasons.append('@ask_owner requires owner=@none')
    if intent == '@statement':
        for role, val in (('owner', owner), ('item', item), ('quantity', quantity)):
            if val in ('@none', None, ''):
                reasons.append(f'@statement requires {role} present')

    # constraint structural requirements
    if structure in REQUIRES_TYPE:
        if not cons.get('@type'):
            reasons.append(f'{structure} requires @type constraint')
    for attr in CONSTRAINT_ATTRIBUTES:
        v = cons.get(attr)
        if v is not None and (isinstance(v, str) and v.startswith('@')):
            reasons.append(f'constraint {attr} has control value {v!r}')

    # quantity, when present, must be numeric
    if quantity not in ('@none', None) and not str(quantity).isdigit():
        reasons.append(f'quantity {quantity!r} not numeric')

    return (len(reasons) == 0), reasons


# ---------------------------------------------------------------------------
# Dynamic entity binding (Variant B)
# ---------------------------------------------------------------------------
def build_closed_class():
    """Closed grammatical class = function words (template literals) + verb lexicon.

    Derived from the domain grammar (corpus113 templates + corpus109r1 verb table),
    NOT from any entity list and NOT from gold answers. Open-class tokens (names,
    nouns, numbers, colors, types) are NOT in this class and are bound dynamically.
    """
    func = set()
    for (_rel, _intent, _struct, _pol, pattern, _colored) in corpus113.TEMPLATES113:
        p = pattern
        for ph in ('{owner}', '{item}', '{qty}', '{verb}', '{type}', '{color}'):
            p = p.replace(ph, ' ')
        func.update(tokenize(p))
    verbs = set()
    for _key, vs in corpus109r1.VERBS.items():
        verbs.update(vs)
    return func, verbs


FUNC_WORDS, VERBS = build_closed_class()


def dynamic_mask_positions(raw_tokens, extra_verbs=None):
    """Positions to normalize to @ent = every token NOT in the closed class.

    extra_verbs: optional additional verb forms to treat as closed (e.g. inflections).
    """
    verbs = VERBS | (extra_verbs or set())
    return {i for i, w in enumerate(raw_tokens) if w not in FUNC_WORDS and w not in verbs}


def encode_with_mask(model, raw_tokens, mask_set):
    """Mirror encode_parse115 but normalize the given positions to canonical @ent.

    Returns (raw_tokens, memory, pad). raw_tokens preserved so the pointer copies the
    ORIGINAL surface token (dynamic binding: identity comes from the input span).
    """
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


def encode_original(model, raw_tokens):
    """The stock encode_parse115 encoding (fixed entity lexicon) — Variant A reference."""
    enc, ids, shapes = [], [], []
    for w in raw_tokens:
        if w in model.entity_words:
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
    """Replicate Factor113.parse_factors with a pluggable encoder (read-only)."""
    model.eval()
    with torch.no_grad():
        raw = tokenize(text) or ['@none']
        words, memory, pad = encode_fn(model, raw)
        legal = torch.tensor(
            [not w.startswith('@') and any(c.isalnum() for c in w) for w in words],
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
        return out


# ---------------------------------------------------------------------------
# Variant parse entry points. Each returns a result dict; gold is never passed in.
# ---------------------------------------------------------------------------
def parse_A(model, text):
    """Variant A — original baseline (stock parse_factors, fixed lexicon masking)."""
    pred = model.parse_factors(text)
    return {'frame': pred, 'abstained': False, 'variant': 'A'}


def parse_B(model, text, oracle_positions=None):
    """Variant B — dynamic entity binding via closed-class-exclusion masking.

    oracle_positions: optional set of token indices to mask (DIAGNOSTIC only, used to
    prove the root cause). When None, the dynamic closed-class criterion is used (no
    gold information).
    """
    raw = tokenize(text) or ['@none']
    mask_set = (set(oracle_positions) if oracle_positions is not None
                else dynamic_mask_positions(raw))
    frame = parse_with_encode(model, text, lambda m, r: encode_with_mask(m, r, mask_set))
    return {'frame': frame, 'abstained': False, 'variant': 'B',
            'masked': sorted(mask_set), 'n_tokens': len(raw)}


def parse_C(model, text):
    """Variant C — original parse + Semantic Contract v2 validator with abstention."""
    pred = model.parse_factors(text)
    ok, reasons = validate_frame(pred)
    if not ok:
        # Abstain on the language commitment; the raw utterance is PRESERVED and remains
        # available to any downstream/native evidence access (per the project's
        # permanent cognitive-access gate, the validator must not veto HLR evidence).
        return {'frame': None, 'abstained': True, 'variant': 'C',
                'raw_text_preserved': text, 'invalid_reasons': reasons,
                'rejected_frame': pred}
    return {'frame': pred, 'abstained': False, 'variant': 'C'}


def parse_D(model, text):
    """Variant D — dynamic entity binding (B) + contract validator abstention (C)."""
    raw = tokenize(text) or ['@none']
    mask_set = dynamic_mask_positions(raw)
    frame = parse_with_encode(model, text, lambda m, r: encode_with_mask(m, r, mask_set))
    ok, reasons = validate_frame(frame)
    if not ok:
        return {'frame': None, 'abstained': True, 'variant': 'D',
                'raw_text_preserved': text, 'invalid_reasons': reasons,
                'rejected_frame': frame, 'masked': sorted(mask_set)}
    return {'frame': frame, 'abstained': False, 'variant': 'D', 'masked': sorted(mask_set)}


def frame_key(frame):
    """Semantic key for scoring (uses model113.semantic_key conventions)."""
    if not frame:
        return None
    return semantic_key(frame)
