"""Phase 5 — minimal inductive-synthesis adapter + native-VM integration.

ISOLATED experimental code (outside the upstream source tree). No upstream
modification, no external LLM, no retraining.

CENTRAL DISTINCTION (from mechanism investigation):
  * Native TRIL formal VM (nexus015g) IMPORTS and EXECUTES pre-written procedure
    definitions (Library/import_def/study) with provenance + abstention. It does
    NOT induce rules from input/output examples (no induce/synthesize/hypothesize
    anywhere in the native code).
  * This adapter adds ONLY hypothesis generation + search orchestration
    (enumerate-and-test program synthesis). Execution, branch verification and
    abstention are performed by the NATIVE VM/Selector; persistence uses the
    NATIVE mem format (with provenance fields). A pure-Python reference inducer
    (no TRIL) is provided for controlled comparison.

Hypothesis space: a fixed, principled set of DISTINCT unary int->int procedures,
each expressed both as a native-VM AST and a pure-Python equivalent.
"""
import sys
from pathlib import Path


def _repo():
    for p in Path(__file__).resolve().parents:
        if (p / 'repo' / 'tril-nexus' / 'nexus015g.py').is_file():
            return p / 'repo' / 'tril-nexus'
    raise FileNotFoundError('upstream repo/tril-nexus not found')


REPO = _repo()
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
import nexus015g as G  # noqa: E402  (native formal VM)


# ---------------------------------------------------------------------------
# Hypothesis space — DISTINCT unary int->int procedures.
# Each template: key, ast() -> native VM AST, py(n) -> pure-Python equivalent.
# ---------------------------------------------------------------------------
def _nest_s(ast, c):
    for _ in range(c):
        ast = ('call', 'S', [ast])
    return ast


def _rec_mul(c, name):
    # c*n via match: O=>O | S k => S^c (name k)
    return ('match', [('var', 'a')], [
        ([('num', 0)], ('num', 0)),
        ([('succ', ('bind', 'k'))], _nest_s(('call', name, [('var', 'k')]), c)),
    ])


HYPOTHESES = [
    # key, params, ast-builder, python equivalent
    ('const0', ['a'], lambda: ('num', 0), lambda n: 0),
    ('const1', ['a'], lambda: ('num', 1), lambda n: 1),
    ('const2', ['a'], lambda: ('num', 2), lambda n: 2),
    ('const3', ['a'], lambda: ('num', 3), lambda n: 3),
    ('id', ['a'], lambda: ('var', 'a'), lambda n: n),
    ('succ', ['a'], lambda: ('call', 'S', [('var', 'a')]), lambda n: n + 1),
    ('add2', ['a'], lambda: _nest_s(('var', 'a'), 2), lambda n: n + 2),
    ('add3', ['a'], lambda: _nest_s(('var', 'a'), 3), lambda n: n + 3),
    ('double', ['a'], lambda: _rec_mul(2, 'double'), lambda n: 2 * n),
    ('mul3', ['a'], lambda: _rec_mul(3, 'mul3'), lambda n: 3 * n),
]
HYP_BY_KEY = {h[0]: h for h in HYPOTHESES}


# ---------------------------------------------------------------------------
# Engines: execute a candidate procedure on an input.
# ---------------------------------------------------------------------------
class NativeEngine:
    """Execute a candidate via the NATIVE formal VM (execution + abstention native)."""

    def __init__(self, selector=None):
        self.selector = selector if selector is not None else G.Selector()
        self.calls = 0

    def run_candidate(self, key, params, ast, x):
        """Inject candidate into a fresh native mem and run it on input x."""
        mem = {key: {'params': params, 'ast': ast, 'dependencies': [],
                     'source_sha256': 'adapter', 'definition_sha256': 'adapter'}}
        self.calls += 1
        try:
            val, steps = G.VM(mem, self.selector, 100000, 10).run(('call', key, [('num', x)]))
            return val, None
        except G.Blocked as e:
            return None, str(e)   # native abstention (budget/branch/unresolved)


class PythonEngine:
    """Pure-Python reference engine (NO TRIL) — controlled comparison baseline."""

    def __init__(self):
        self.calls = 0

    def run_candidate(self, key, params, ast, x):
        self.calls += 1
        return HYP_BY_KEY[key][3](x), None


# ---------------------------------------------------------------------------
# Induction (enumerate-and-test). engine.run_candidate does execution.
# ---------------------------------------------------------------------------
def induce(examples, engine, space=None):
    """Return the list of hypothesis keys consistent with ALL examples.

    examples: list of (x, y). Returns (consistent_keys, per_candidate_detail).
    """
    space = space or HYPOTHESES
    consistent = []
    detail = {}
    for key, params, ast_fn, py in space:
        ast = ast_fn()
        ok = True
        reason = None
        for x, y in examples:
            got, err = engine.run_candidate(key, params, ast, x)
            if err is not None:
                ok = False
                reason = f'native abstain on x={x}: {err}'
                break
            if got != y:
                ok = False
                reason = f'x={x}: got {got} != {y}'
                break
        detail[key] = {'consistent': ok, 'reason': reason}
        if ok:
            consistent.append(key)
    return consistent, detail


def disagree_query(consistent, domain=range(0, 6)):
    """Active learning: pick an input where the consistent candidates DISAGREE.

    Returns (x, {key: predicted_y}) or None if they agree everywhere in domain.
    """
    if len(consistent) < 2:
        return None
    for x in domain:
        preds = {k: HYP_BY_KEY[k][3](x) for k in consistent}
        if len(set(preds.values())) > 1:
            return x, preds
    return None


def verify_holdout(key, holdout, engine):
    """Verify an acquired candidate on unseen holdout examples. Returns (ok, detail)."""
    params, ast_fn = HYP_BY_KEY[key][1], HYP_BY_KEY[key][2]
    ast = ast_fn()
    bad = []
    for x, y in holdout:
        got, err = engine.run_candidate(key, params, ast, x)
        if err is not None or got != y:
            bad.append({'x': x, 'expected': y, 'got': got, 'err': err})
    return (len(bad) == 0), bad


# ---------------------------------------------------------------------------
# Native persistence: acquired procedure stored in native mem format w/ provenance.
# ---------------------------------------------------------------------------
def acquire_into_mem(mem, key, examples):
    """Persist an acquired procedure into the native mem dict (native format)."""
    import hashlib
    params, ast_fn = HYP_BY_KEY[key][1], HYP_BY_KEY[key][2]
    ast = ast_fn()
    mem[key] = {
        'params': params,
        'ast': ast,
        'dependencies': [],
        'source_sha256': 'adapter-induction',
        'definition_sha256': hashlib.sha256(repr(ast).encode()).hexdigest(),
        'induced_from_examples': list(examples),
    }
    return mem[key]


def mem_run(mem, key, x):
    """Run an acquired procedure from a persistent mem via the native VM."""
    try:
        val, steps = G.VM(mem, G.Selector(), 100000, 10).run(('call', key, [('num', x)]))
        return val, None
    except G.Blocked as e:
        return None, str(e)


# ---------------------------------------------------------------------------
# Scenario C — competency composition (depth-2 compositions of acquired primitives).
# A composed candidate calls an acquired inner procedure then an acquired outer one;
# execution is entirely by the native VM. Discovery = enumerate-and-test over pairs.
# ---------------------------------------------------------------------------
def composition_candidates(primitive_keys):
    cands = []
    for outer in primitive_keys:
        for inner in primitive_keys:
            key = f'{outer}__o__{inner}'
            ast = ('call', outer, [('call', inner, [('var', 'a')])])
            py = (lambda n, o=outer, i=inner: HYP_BY_KEY[o][3](HYP_BY_KEY[i][3](n)))
            cands.append((key, outer, inner, ast, py))
    return cands


def induce_composition(examples, primitive_keys, base_mem):
    """Induce a depth-2 composition of acquired primitives via the native VM.

    base_mem must already contain the primitive procedures (acquired earlier).
    Returns (consistent_keys, detail)."""
    consistent, detail = [], {}
    for key, outer, inner, ast, py in composition_candidates(primitive_keys):
        m = dict(base_mem)
        m[key] = {'params': ['a'], 'ast': ast, 'dependencies': [outer, inner],
                  'source_sha256': 'adapter-composition', 'definition_sha256': 'x'}
        ok, reason = True, None
        for x, y in examples:
            got, err = mem_run(m, key, x)
            if err is not None or got != y:
                ok = False
                reason = f'x={x}: got {got} err={err} expected {y}'
                break
        detail[key] = {'consistent': ok, 'reason': reason}
        if ok:
            consistent.append(key)
    return consistent, detail
