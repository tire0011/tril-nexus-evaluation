"""
Minimal faithful stub of TRIL-Nexus `language093` for the independent eval harness.

Why this exists
---------------
The real `NEXUS-093/language093.py` does
    from learner091r2 import CAP, CONTROL, Learner, parse as inventory, tokens
which transitively imports the entire frozen native cognitive core
(learner091r2 -> bridge081 -> cognition -> ... -> nexus005r5), and that chain
performs module-level loads of hash-pinned artifact files. Those artifacts are
not required to run the *language model* checkpoints, and pulling them in would
couple this independent harness to the owner's integrity-gated runtime.

The model code (model110/model111/model111r1/model113) imports ONLY the pure
function `masked` from `language093`. This stub re-implements `masked` and its
helper `lane` EXACTLY as in the real module for the `'@rev'` (realization)
direction, which is the only direction used by `realize_semantic`,
`beam_realize` and `reverse_loss`. The parse path (`parse_factors`) never calls
`masked` at all.

Faithfulness note
-----------------
Real `lane` (NEXUS-093/language093.py):
    def lane(model, direction):
        if direction == '@fwd':
            return [i for i, w in enumerate(model.vocab)
                    if w not in CONTROL | EXTRA | {'@end'}]
        return [i for i, w in enumerate(model.vocab)
                if w.startswith('@') and w != '@end']
The `'@rev'` branch does not reference CONTROL or EXTRA, so it is reproduced
here verbatim. The `'@fwd'` branch requires the learner091r2 `CONTROL` set and
is NOT needed by any code path exercised in this evaluation (parsing and
`'@rev'` realization); it raises NotImplementedError rather than silently
returning a wrong mask. No TRIL-Nexus source file is modified; this stub only
shadows the module via sys.path ordering inside the harness.
"""

import torch

# Verbatim from NEXUS-093/language093.py (kept for reference / '@fwd' completeness).
FIELDS = {'@contact': 1, '@ask': 2, '@action': 2, '@assert': 3, '@correct': 3,
          '@read': 3, '@claim': 2, '@missing': 2, '@clarify': 2}
SOCIAL = {'@open', '@ack', '@close'}
PEOPLE = {'@self', '@user'}
TOPICS = {'@identity', '@skills', '@limits', '@turn'}
STATUS = {'@shown', '@partial', '@failed', '@unsupported', '@unknown'}
EXTRA = set(FIELDS) | SOCIAL | PEOPLE | TOPICS | STATUS


def lane(model, direction):
    if direction == '@fwd':
        raise NotImplementedError(
            "language093 stub: '@fwd' lane requires learner091r2.CONTROL and is "
            "not exercised by this evaluation (parse + '@rev' realization only).")
    # '@rev' branch, verbatim from the real module.
    return [i for i, w in enumerate(model.vocab)
            if w.startswith('@') and w != '@end']


def masked(model, scores, source, direction):
    # Verbatim from the real module.
    scores = scores.clone()
    scores[..., lane(model, direction)] = -torch.inf
    legal = torch.tensor(
        [i > 0 and not w.startswith('@') for i, w in enumerate(source)],
        device=model.device)
    scores[..., len(model.vocab):].masked_fill_(~legal, -torch.inf)
    return scores
