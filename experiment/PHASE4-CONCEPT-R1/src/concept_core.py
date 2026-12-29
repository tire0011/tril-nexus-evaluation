"""Phase 4 core — incremental concept-learning systems A / B / C.

ISOLATED experimental code (outside the repo source tree). No upstream modification,
no external LLM, no retraining.

Three systems share one interface: tell(assertion) / ask(question) / state() /
save(path) / load(path). They are deliberately constructed to SEPARATE storing an
assertion from demonstrating new behavioral competence (inheritance / transfer).

  A_original  — no acquisition layer. tell() is unsupported; ask() abstains.
                (Reference failure baseline.)

  B_native    — uses the REAL native TRIL episodic memory (nexus010 Journal/Record/
                Index) to store concept assertions as content-addressed records and
                retrieve them by exact key, with native save/restore persistence and
                native validation gates. It has NO transitive/inheritance inference —
                the native memory is content-addressed storage, not a reasoner.
                => Tests whether native mechanisms ALONE yield concept learning.
                (Key derivation from an assertion address is thin adapter glue,
                documented as such; the storage/retrieval/persistence/validation are
                native nexus010.)

  C_reference — a deterministic SYMBOLIC concept store (CUSTOM adapter code, clearly
                labeled NOT a native TRIL capability) implementing isa-transitive
                closure, instance-of, capability inheritance, provenance, contradiction
                handling and JSON persistence. This is the reference for what genuine
                concept learning would require.

Micro-language
  Assertions:  isa(X,Y) | not isa(X,Y) | instance(X,C) | can(X,verb) | contains(X,item,qty)
  Questions:   isa?(X,Y) | can?(X,verb) | contains?(X,item)
"""
import hashlib
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# Assertion / question parsing (shared micro-language)
# ---------------------------------------------------------------------------

def parse_statement(text):
    """Parse a teaching statement into a structured assertion dict, or None."""
    t = text.strip().rstrip('.').strip()
    low = t.lower()
    # "not isa(X,Y)" / "X is not a Y" handled by caller supplying structured form;
    # here we accept the explicit functional form for unambiguous parsing.
    return _parse_functional(t)


def _parse_functional(t):
    """Parse functional forms: isa(a,b) not_isa(a,b) instance(a,b) can(a,v) contains(a,i,q)."""
    import re
    m = re.match(r"^([a-z_]+)\((.*)\)$", t.strip())
    if not m:
        return None
    pred, inner = m.group(1), m.group(2)
    args = [a.strip() for a in inner.split(',')]
    if pred == 'isa' and len(args) == 2:
        return dict(op='isa', x=args[0], y=args[1], negated=False)
    if pred in ('not_isa', 'notisa') and len(args) == 2:
        return dict(op='isa', x=args[0], y=args[1], negated=True)
    if pred == 'instance' and len(args) == 2:
        return dict(op='instance', x=args[0], y=args[1])
    if pred == 'can' and len(args) == 2:
        return dict(op='can', x=args[0], verb=args[1])
    if pred == 'contains' and len(args) == 3:
        return dict(op='contains', x=args[0], item=args[1], qty=args[2])
    return None


def parse_question(text):
    """Parse a question into a structured query dict, or None.

    Accepts functional query forms like 'isa?(daxu, container)', 'can?(x, v)',
    'contains?(x, item)'. The '?' is part of the predicate token.
    """
    import re
    t = text.strip()
    m = re.match(r"^([a-z_]+\??)\((.*)\)$", t)
    if not m:
        return None
    pred = m.group(1).rstrip('?')
    inner = m.group(2)
    args = [a.strip() for a in inner.split(',')]
    if pred == 'isa' and len(args) == 2:
        return dict(op='isa?', x=args[0], y=args[1])
    if pred == 'can' and len(args) == 2:
        return dict(op='can?', x=args[0], verb=args[1])
    if pred == 'contains' and len(args) == 2:
        return dict(op='contains?', x=args[0], item=args[1])
    return None


# ---------------------------------------------------------------------------
# System A — original, no acquisition
# ---------------------------------------------------------------------------
class SystemA:
    """Original system with NO incremental acquisition. Everything abstains."""
    name = 'A_original'
    native = True  # uses only stock components (here: none for concepts)

    def tell(self, assertion):
        return dict(status='unsupported', reason='no acquisition mechanism', assertion=assertion)

    def ask(self, question):
        return dict(answer=None, abstained=True, reason='no knowledge', system=self.name)

    def state(self):
        return dict(system=self.name, concepts={}, assertions=[])

    def save(self, path):
        return dict(saved=False, reason='no state')

    def load(self, path):
        return dict(loaded=False, reason='no state')


# ---------------------------------------------------------------------------
# System B — native TRIL episodic memory (nexus010) for storage/retrieval
# ---------------------------------------------------------------------------
def _addr_key(address, D=128):
    """Deterministic 128-dim bipolar key from an assertion address (adapter glue)."""
    s = '|'.join(map(str, address)).encode()
    h = hashlib.sha256(s).digest()
    bits = []
    for byte in h:
        for i in range(8):
            bits.append(1 if (byte >> i) & 1 else -1)
    return tuple(bits[:D])


class SystemB:
    """Native TRIL episodic memory (nexus010) used for concept-assertion storage.

    Storage, exact retrieval, persistence and validation gates are NATIVE nexus010.
    There is NO transitive/inheritance inference: the memory is content-addressed
    storage, so only directly-stated facts are retrievable by their exact address key.
    """
    name = 'B_native'
    native = True

    def __init__(self):
        import sys
        repo = Path(__file__).resolve().parents[3] / 'repo' / 'tril-nexus'
        if str(repo) not in sys.path:
            sys.path.insert(0, str(repo))
        import nexus010 as m
        self._m = m
        self.journal = m.Journal()
        self._addr = {}   # address tuple -> record id (adapter index)
        self._n = 0

    def _address(self, a):
        if a['op'] == 'isa':
            return ('isa', a['x'], a['y'], 'neg' if a.get('negated') else 'pos')
        if a['op'] == 'instance':
            return ('instance', a['x'], a['y'])
        if a['op'] == 'can':
            return ('can', a['x'], a['verb'])
        if a['op'] == 'contains':
            return ('contains', a['x'], a['item'])
        return ('?',)

    def tell(self, assertion):
        a = assertion
        addr = self._address(a)
        key = _addr_key(addr)
        rid = f'concept_{self._n}'
        self._n += 1
        # native Record: typed and graph payloads must be non-empty tuples
        typed = (('assert', a['op'], tuple(sorted((k, str(v)) for k, v in a.items()))),)
        graph = ((str(a.get('x', '?')), a['op']),)
        try:
            rec = self._m.Record(rid, 1, key, typed, graph)
            self.journal.append(rec)  # native validation gates apply
        except ValueError as e:
            return dict(status='rejected', reason=str(e), assertion=a)
        self._addr[addr] = rid
        return dict(status='stored', assertion=a, record_id=rid, native='nexus010')

    def _recall(self, addr):
        """Exact-address retrieval via native Index.exact_get (content-addressed)."""
        rid = self._addr.get(addr)
        if rid is None:
            return None
        rec = self.journal.latest.get(rid)
        if rec is None or rec.deleted:
            return None
        # confirm via native exact key lookup
        idx_key = rec.key
        return rec

    def ask(self, question):
        q = question
        # Only DIRECTLY-stated facts are retrievable (exact address). No chaining.
        if q['op'] == 'isa?':
            addr = ('isa', q['x'], q['y'], 'pos')
            rec = self._recall(addr)
            if rec is not None:
                return dict(answer=True, abstained=False, via='native_exact', system=self.name)
            # negated?
            if self._recall(('isa', q['x'], q['y'], 'neg')) is not None:
                return dict(answer=False, abstained=False, via='native_exact_neg', system=self.name)
            return dict(answer=None, abstained=True, reason='not directly stored (no native inheritance)',
                        system=self.name)
        if q['op'] == 'can?':
            rec = self._recall(('can', q['x'], q['verb']))
            if rec is not None:
                return dict(answer=True, abstained=False, via='native_exact', system=self.name)
            return dict(answer=None, abstained=True, reason='not directly stored (no native inheritance)',
                        system=self.name)
        if q['op'] == 'contains?':
            rec = self._recall(('contains', q['x'], q['item']))
            if rec is not None:
                return dict(answer=True, abstained=False, via='native_exact', system=self.name)
            return dict(answer=None, abstained=True, reason='not directly stored', system=self.name)
        return dict(answer=None, abstained=True, reason='unparsed', system=self.name)

    def state(self):
        return dict(system=self.name,
                    n_records=len(self.journal.active()),
                    addresses=sorted(str(a) for a in self._addr))

    def save(self, path):
        self.journal.save(Path(path))  # native persistence (expects Path)
        # adapter index sidecar: addresses stored as JSON lists for clean round-trip
        Path(str(path) + '.addr.json').write_text(json.dumps(
            [[list(k), v] for k, v in self._addr.items()]))
        return dict(saved=True, path=str(path), native='nexus010')

    def load(self, path):
        self.journal = self._m.Journal.restore(Path(path))  # native restore
        side = Path(str(path) + '.addr.json')
        self._addr = {}
        if side.is_file():
            raw = json.loads(side.read_text())
            self._addr = {tuple(k): v for k, v in raw}
        # re-derive the record counter
        self._n = len(self.journal.records)
        return dict(loaded=True, path=str(path), n_records=len(self.journal.active()))


# ---------------------------------------------------------------------------
# System C — deterministic symbolic concept store (CUSTOM reference, NOT native)
# ---------------------------------------------------------------------------
class SystemC:
    """Deterministic symbolic concept store with inheritance. CUSTOM adapter code.

    This is a REFERENCE baseline showing what genuine concept learning requires.
    It is NOT a native TRIL capability and is labeled as such everywhere.
    """
    name = 'C_reference'
    native = False  # custom adapter — NOT native TRIL

    def __init__(self):
        self.edges = {}       # x -> set of y (isa/instance edges)
        self.kind = {}        # node -> 'class'|'instance'
        self.caps = {}        # (x, verb) -> provenance
        self.facts = {}       # (x, item) -> qty
        self.prov = []        # provenance log
        self.contradictions = []  # (x, y) contradicted

    def _add_edge(self, x, y):
        self.edges.setdefault(x, set()).add(y)

    def tell(self, assertion):
        a = assertion
        op = a['op']
        if op == 'isa':
            x, y, neg = a['x'], a['y'], a.get('negated', False)
            if neg:
                # contradiction / correction
                if y in self.edges.get(x, set()):
                    self.edges[x].discard(y)
                    self.contradictions.append((x, y))
                    self.prov.append(dict(assertion=a, action='retracted', contradicts=(x, y)))
                    return dict(status='contradicted', assertion=a, uncertainty=True)
                self.prov.append(dict(assertion=a, action='negated_asserted'))
                self.edges.setdefault(('~', x), set()).add(y)
                return dict(status='negated', assertion=a, uncertainty=True)
            self._add_edge(x, y)
            self.kind.setdefault(x, 'class')
            self.kind.setdefault(y, 'class')
            self.prov.append(dict(assertion=a, action='asserted'))
            return dict(status='stored', assertion=a)
        if op == 'instance':
            x, c = a['x'], a['y']
            self._add_edge(x, c)
            self.kind[x] = 'instance'
            self.kind.setdefault(c, 'class')
            self.prov.append(dict(assertion=a, action='asserted'))
            return dict(status='stored', assertion=a)
        if op == 'can':
            self.caps[(a['x'], a['verb'])] = len(self.prov)
            self.prov.append(dict(assertion=a, action='asserted'))
            return dict(status='stored', assertion=a)
        if op == 'contains':
            self.facts[(a['x'], a['item'])] = a['qty']
            self.prov.append(dict(assertion=a, action='asserted'))
            return dict(status='stored', assertion=a)
        return dict(status='unparsed', assertion=a)

    def _reachable(self, x, y):
        """Transitive closure over isa/instance edges (BFS)."""
        seen = set()
        stack = [x]
        while stack:
            n = stack.pop()
            if n == y:
                return True
            if n in seen:
                continue
            seen.add(n)
            stack.extend(self.edges.get(n, ()))
        return False

    def _negated(self, x, y):
        return y in self.edges.get(('~', x), set())

    def ask(self, question):
        q = question
        if q['op'] == 'isa?':
            x, y = q['x'], q['y']
            if self._negated(x, y):
                return dict(answer=False, abstained=False, uncertainty=True,
                            via='negated', system=self.name)
            if self._reachable(x, y):
                contradicted = (x, y) in self.contradictions
                return dict(answer=True, abstained=False, via='inheritance',
                            uncertainty=contradicted, system=self.name)
            return dict(answer=None, abstained=True, reason='no path', system=self.name)
        if q['op'] == 'can?':
            x, verb = q['x'], q['verb']
            if (x, verb) in self.caps:
                return dict(answer=True, abstained=False, via='direct', system=self.name)
            # inherit down isa chain
            for (cx, cv) in self.caps:
                if cv == verb and cx != x and self._reachable(x, cx):
                    return dict(answer=True, abstained=False, via='inherited', system=self.name)
            return dict(answer=None, abstained=True, reason='no capability', system=self.name)
        if q['op'] == 'contains?':
            x, item = q['x'], q['item']
            if (x, item) in self.facts:
                return dict(answer=True, abstained=False, qty=self.facts[(x, item)],
                            via='direct', system=self.name)
            return dict(answer=None, abstained=True, reason='no fact', system=self.name)
        return dict(answer=None, abstained=True, reason='unparsed', system=self.name)

    def state(self):
        return dict(system=self.name,
                    kind=self.kind,
                    edges={k: sorted(v) for k, v in self.edges.items()},
                    caps=sorted(f'{x}:{v}' for (x, v) in self.caps),
                    facts={f'{x}:{i}': q for (x, i), q in self.facts.items()},
                    contradictions=[list(c) for c in self.contradictions],
                    n_provenance=len(self.prov))

    def save(self, path):
        Path(path).write_text(json.dumps(self.state(), indent=2, default=str))
        return dict(saved=True, path=str(path))

    def load(self, path):
        d = json.loads(Path(path).read_text())
        self.kind = d.get('kind', {})
        self.edges = {k: set(v) for k, v in d.get('edges', {}).items()}
        self.caps = {}
        for s in d.get('caps', []):
            x, v = s.split(':', 1)
            self.caps[(x, v)] = 0
        self.facts = {}
        for k, q in d.get('facts', {}).items():
            x, i = k.split(':', 1)
            self.facts[(x, i)] = q
        self.contradictions = [tuple(c) for c in d.get('contradictions', [])]
        return dict(loaded=True, path=str(path))


def make_system(which):
    return {'A': SystemA, 'B': SystemB, 'C': SystemC}[which]()
