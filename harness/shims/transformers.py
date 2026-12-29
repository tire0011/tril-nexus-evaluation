"""
Minimal, transparent `transformers` (HuggingFace) shim for the native-core boot.

WHY: the full NEXUS-078 Engine boot transitively does
`from transformers import AutoModel, AutoTokenizer` via
nexus028r14_model.py (line 11), pulled through the web-research import chain.
`transformers` is NOT in requirements.txt. nexus028r14_model references a
DeBERTa external model (DEBERTA_ID) via AutoModel/AutoTokenizer.from_pretrained,
but only LAZILY (inside functions/methods, not at module import).

WHAT THIS SHIM DOES: provides AutoModel/AutoTokenizer names so the import
succeeds, but their `from_pretrained()` RAISES. Therefore, if the Engine boot or
acquire() path ever tries to load an external model, the shim raises and we
DETECT it — empirically testing the project's "no external LLM at runtime"
invariant rather than assuming it. If boot/acquire completes without raising,
that is evidence no external model is loaded in that path.

This does NOT weaken any integrity/validation gate (all hash/status checks still
run). It only stands in for an undeclared external-LLM library import and makes
any actual external-model load fail loudly instead of silently downloading one.
"""

__version__ = '0.0.0-trilshim'


class _BlockedExternalModel:
    def __init__(self, kind, name):
        self.kind = kind
        self.name = name

    @classmethod
    def from_pretrained(cls, name, *args, **kwargs):
        raise RuntimeError(
            f'[transformers-shim] BLOCKED external model load: {cls.__name__}.from_pretrained({name!r}). '
            'The native-core boot/acquire path should not load external LLMs; '
            'if it does, that violates the project no-external-LLM invariant.')

    def __call__(self, *args, **kwargs):
        raise RuntimeError(f'[transformers-shim] {self.kind} invoked — external model in use.')


class AutoModel(_BlockedExternalModel):
    pass


class AutoTokenizer(_BlockedExternalModel):
    pass


def __getattr__(name):
    # Generic: ANY `from transformers import X` gets a fail-loudly-on-use class,
    # so the import succeeds but any real model load/usage raises. This lets the
    # boot proceed while empirically detecting any external-LLM use in the path.
    if name.startswith('__'):
        raise AttributeError(name)
    return type(name, (_BlockedExternalModel,), {})
