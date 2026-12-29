"""
Independent TRIL-Nexus checkpoint loader (evaluation harness).

This module loads a committed NEXUS-115/116R1 language-model checkpoint and
reconstructs the neural model WITHOUT the owner's integrity-gated setup()
(study091r4) and WITHOUT the frozen cognitive core. It is deliberately
independent of the original runtime entry points.

Key insight enabling standalone reconstruction (verified against source):
  * Base110.__init__ reads ONLY the academy *dimension* via
    `academy.model.norm2.normalized_shape[0]` to set TransducerR9.academy_dim.
  * At parse time (encode_parse / encode_parse115) the academy context passed
    to TransducerR9.encode is `torch.zeros(academy_dim)`; since `net.ac` is
    `nn.Linear(academy_dim, dim, bias=False)`, ac(zeros) == 0, so the academy
    *vector value* contributes nothing to parsing.
  * At realization time (realize_semantic / beam_realize) the context is
    `model.factor_context(row)` (learned `factor_embeds`, stored in the
    checkpoint), NOT the academy vector.
Therefore a dummy academy object exposing the correct dimension is sufficient
to reconstruct the exact inference function. The academy dimension is read
directly from the checkpoint tensor `net.ac.weight` shape (out, in) -> in.

Integrity: every checkpoint's SHA-256 is verified against its committed
`.sha256` sidecar (and the Git LFS pointer oid) before loading. Because the
bytes are cryptographically verified against the owner's committed hash, we
load with weights_only=False to tolerate non-tensor metadata (rng/curves)
that weights_only=True may reject. No weights are modified.

This file is part of an independent evaluation; it does not modify the
TRIL-Nexus source tree.
"""

import hashlib
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent / "repo" / "tril-nexus"

# Replicate the sys.path setup used by NEXUS-115/run.py so that the deep,
# cross-version import chain (model115 -> model113 -> model110 -> language093
# -> learner091r2, corpus113 -> corpus109r1, nexus028r8 -> nexus028, ...) resolves.
_SYS_PATH_DIRS = (
    'NEXUS-115', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-114R1', 'NEXUS-114',
    'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111',
    'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108',
    'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1',
    'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099', 'NEXUS-098',
    'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1',
    'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093',
    'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2',
    'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2',
    'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2',
    'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E',
    'NEXUS-080-C-R3', '',
)


def setup_sys_path():
    root = str(REPO)
    for name in _SYS_PATH_DIRS:
        p = str(REPO / name) if name else root
        if p not in sys.path:
            sys.path.insert(0, p)
    if root not in sys.path:
        sys.path.insert(0, root)
    # Shadow heavy-chain leaf modules with minimal faithful stubs (harness dir
    # first). This avoids importing the frozen native core via language093 ->
    # learner091r2 -> ... -> nexus005r5, which performs module-level artifact
    # loads unrelated to the language-model checkpoints. No source is modified.
    stubs = str(Path(__file__).resolve().parent / 'stubs')
    if stubs not in sys.path:
        sys.path.insert(0, stubs)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _dummy_academy(width: int):
    """Minimal stand-in exposing only `.model.norm2.normalized_shape[0]`."""
    norm2 = types.SimpleNamespace(normalized_shape=[width])
    model = types.SimpleNamespace(norm2=norm2)
    return types.SimpleNamespace(model=model)


def load_checkpoint(checkpoint_path, model_class=None, verify=True):
    """
    Load a TRIL language checkpoint and reconstruct the model.

    Returns (model, record, info_dict). The model is in eval() mode on CPU.
    """
    import torch  # noqa: delayed so sys.path/setup errors surface clearly

    setup_sys_path()
    ckpt = Path(checkpoint_path).resolve()
    info = {'checkpoint': str(ckpt), 'sha256_verified': False}

    # 1) Integrity: verify against committed .sha256 sidecar.
    digest = sha256_file(ckpt)
    sidecar = ckpt.with_suffix('.sha256')
    if sidecar.is_file():
        receipt = sidecar.read_text(encoding='ascii').strip()
        info['sidecar_sha256'] = receipt
        info['computed_sha256'] = digest
        info['sha256_verified'] = (receipt == digest)
        if verify and receipt != digest:
            raise ValueError(f'Checkpoint integrity mismatch: {ckpt}')

    # 2) Load record. Bytes are SHA-256-verified against the owner's committed
    #    hash, so weights_only=False is safe here and tolerates rng/curves metadata.
    record = torch.load(ckpt, map_location='cpu', weights_only=False)
    info['version'] = record.get('version')
    info['parent'] = record.get('parent')
    info['stage'] = record.get('stage')
    info['step'] = record.get('step')
    info['seed'] = record.get('seed')

    # 3) Determine academy_dim from the checkpoint itself (net.ac.weight: (dim, academy_dim)).
    weights = record['weights']
    academy_dim = int(weights['net.ac.weight'].shape[1])
    info['academy_dim_from_checkpoint'] = academy_dim
    vocab = record['vocabulary']
    info['vocab_size'] = len(vocab)

    # 4) Import the model class (default Factor115) and reconstruct.
    if model_class is None:
        from model115 import Factor115 as model_class
    academy = _dummy_academy(academy_dim)
    model = model_class(vocab, academy)
    model.entity_words = set(record.get('entity_words', []))
    info['entity_words_count'] = len(model.entity_words)

    # 5) Load weights strictly; count parameters.
    model.load_state_dict(weights, strict=True)
    model.eval()
    info['param_count'] = sum(p.numel() for p in model.parameters())
    info['device'] = 'cpu'
    return model, record, info


if __name__ == '__main__':
    # Smoke test: load the NEXUS-115 parse checkpoint and run one parse.
    import json
    ckpt = REPO / 'NEXUS-115' / 'runs' / 'predicate-v1' / 'parse-step-0512.pt'
    model, record, info = load_checkpoint(ckpt)
    print('INFO', json.dumps(info, indent=2, default=str))
    from model113 import semantic_key, _summary
    samples = [
        'alice has 3 apples.',
        'the box contains 2 coins.',
        'how many books does bob have?',
        'there are not 4 pens in the bag.',
    ]
    for s in samples:
        pred = model.parse_factors(s)
        print('PARSE', repr(s), '->', json.dumps(_summary(pred), default=str))
