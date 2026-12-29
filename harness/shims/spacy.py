"""
Minimal, transparent spaCy shim for the TRIL-Nexus native-core boot test.

WHY: the full NEXUS-078 Engine boot transitively imports `spacy` via
nexus075r3_core -> nexus075r2_core -> nexus069_general_causal -> ... ->
nexus047_brave_search -> nexus045_safe_search -> nexus031_research ->
nexus028r13_model (line 8: `import spacy`). spaCy is NOT declared in the repo's
requirements.txt (which lists only torch + numpy). This is an undeclared,
heavy dependency pulled in through an unrelated web-research import chain.

WHAT THIS SHIM DOES: satisfies the module-level `import spacy` so the boot can
proceed, and provides a lazy `load()` whose returned object RAISES if actually
used for NLP. spaCy is only used by `spacy_align()` for '@forward' prose
sources (nexus028r13_model.py:49+), via the lazy get_nlp(). The native-core
boot and Engine.acquire() operate on structured cards/graphs, not '@forward'
prose, so NLP should never be invoked. If it IS invoked, the shim raises and we
detect it rather than silently masking a real dependency.

This does NOT weaken any integrity/validation gate: all checkpoint hash checks
and status gates in the boot chain still execute unchanged. It only substitutes
for an unrelated NLP library import. Documented here and in the report.
"""

__version__ = '0.0.0-trilshim'


class _ShimNLP:
    def __init__(self, name):
        self.name = name

    def __call__(self, text):
        raise RuntimeError(
            f'[spacy-shim] NLP pipeline invoked for {self.name!r}. The native-core '
            'boot/acquire path should not require spaCy; if it does, a real '
            'spacy + en_core_web_sm install is needed. Text: ' + repr(text)[:80])


def load(name, disable=None, **kwargs):
    # Lazy: returns a dummy; only raises if the dummy is actually called.
    return _ShimNLP(name)


def __getattr__(name):
    # Generic: any other spacy attribute returns a fail-loudly-on-use dummy.
    if name.startswith('__'):
        raise AttributeError(name)
    return _ShimNLP(name)
