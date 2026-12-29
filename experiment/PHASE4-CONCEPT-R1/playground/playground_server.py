"""Phase 4 interactive cognitive playground — local backend (Python stdlib only).

COMPONENT-LEVEL playground. This is NOT the fully reproduced integrated TRIL Engine
(that remains BLOCKD: 015H/015IR2 provenance + undeclared spacy/transformers deps).
It wires the INDIVIDUALLY-VERIFIED original components through their documented
interfaces, and clearly separates NATIVE TRIL functionality from ADAPTER code.

Native TRIL components used (read-only, SHA-256-verified checkpoints):
  * Language parser  — NEXUS-115 checkpoint + Phase 3 dynamic entity binding
                       (binds OOV entity words into semantic frames). NATIVE.
  * Episodic memory  — nexus010 Journal/Record (content-addressed storage,
                       persistence, validation gates). NATIVE.
  * Formal VM        — nexus015g (symbolic procedure execution/acquisition). NATIVE.

Adapter (CUSTOM, clearly labeled, NOT native TRIL):
  * Concept store    — deterministic symbolic isa/instance/inheritance store
                       (Phase 4 System C reference). ADAPTER.
  * NL->assertion    — the native parser does NOT understand "X is a Y" concept
                       statements; concept teaching uses STRUCTURED input mode.

No external LLM is used anywhere. No upstream modification. No retraining.

Run:  python playground_server.py [--port 8765] [--session-dir DIR]
Then open http://127.0.0.1:8765/
"""
import argparse
import json
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'src'
sys.path.insert(0, str(SRC))
WS = HERE.parents[2]
sys.path.insert(0, str(WS / 'harness'))

import concept_core as cc  # noqa: E402

# ---------------------------------------------------------------------------
# Backend
# ---------------------------------------------------------------------------
class Backend:
    def __init__(self, session_dir=None):
        self.session_dir = Path(session_dir) if session_dir else Path(tempfile.mkdtemp(prefix='tril_playground_'))
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self._parser = None          # lazy (torch checkpoint)
        self.concepts = cc.make_system('C')   # ADAPTER concept store
        self.memory = cc.make_system('B')     # NATIVE nexus010 episodic memory
        self.vm_lib = None           # lazy nexus015g
        self.vm_mem = {}
        self.trace = []              # execution/verification trace log
        self.session_name = 'default'

    # ---- native parser (lazy) ----
    def parser(self):
        if self._parser is None:
            p3src = str(WS / 'experiment' / 'PHASE3-LANGGEN-R1' / 'src')
            if p3src not in sys.path:
                sys.path.insert(0, p3src)
            import tril_loader
            tril_loader.setup_sys_path()
            import phase3_core as p3
            self._p3 = p3
            self._parser, _, self._parser_info = tril_loader.load_checkpoint(
                tril_loader.REPO / 'NEXUS-115' / 'runs' / 'predicate-v1' / 'parse-step-0512.pt')
        return self._parser

    def parse_nl(self, text):
        """Parse natural language with the NATIVE parser + Phase 3 dynamic binding."""
        try:
            parser = self.parser()
            frame = self._p3.parse_B(parser, text)['frame']
            ok, reasons = self._p3.validate_frame(frame)
            self.trace.append(dict(kind='parse', input=text,
                                   frame={k: frame.get(k) for k in
                                          ('intent', 'relation', 'structure', 'polarity',
                                           'owner', 'item', 'quantity')},
                                   constraints=frame.get('constraints'),
                                   valid=ok, reasons=reasons, component='native_parser'))
            return dict(supported=True, component='native_parser (NEXUS-115 + dynamic binding)',
                        frame={k: frame.get(k) for k in ('intent', 'relation', 'structure',
                                                         'polarity', 'owner', 'item', 'quantity')},
                        constraints=frame.get('constraints'), valid=ok, reasons=reasons)
        except Exception as e:
            return dict(supported=False, error=str(e)[:200])

    # ---- concept store (ADAPTER) + native memory ----
    def tell(self, text):
        """Teach a STRUCTURED assertion. Stores in adapter concept store AND native memory."""
        a = cc.parse_statement(text)
        if not a:
            return dict(status='unparsed',
                        reason='Use structured form, e.g. isa(daxu, container) — the native '
                               'parser does not understand concept ("X is a Y") statements.')
        with self.lock:
            r_adapter = self.concepts.tell(a)
            r_native = self.memory.tell(a)
        self.trace.append(dict(kind='tell', input=text, assertion=a,
                               adapter=r_adapter.get('status'), native=r_native.get('status'),
                               provenance=self.concepts.prov[-1] if self.concepts.prov else None))
        return dict(status='stored', assertion=a,
                    adapter_concept_store=r_adapter, native_memory=r_native,
                    note='concept store=ADAPTER (custom); episodic memory=NATIVE nexus010')

    def ask(self, text):
        """Ask a STRUCTURED question. Answers from adapter concept store; native memory shown for contrast."""
        q = cc.parse_question(text)
        if not q:
            # try natural-language parse instead
            return dict(status='use_parse', reason='Not a structured question; try the chat/parse '
                        'mode for possession/containment sentences, or use structured form isa?(x, y).')
        with self.lock:
            r_adapter = self.concepts.ask(q)
            r_native = self.memory.ask(q)
        self.trace.append(dict(kind='ask', input=text, question=q,
                               adapter_answer=r_adapter.get('answer'),
                               adapter_abstained=r_adapter.get('abstained'),
                               native_answer=r_native.get('answer'),
                               native_abstained=r_native.get('abstained')))
        return dict(question=q,
                    adapter_concept_store=r_adapter,   # ADAPTER (full inheritance)
                    native_memory=r_native,            # NATIVE (storage only, no inheritance)
                    note='adapter concept store provides inheritance; native memory only retrieves '
                         'directly-stored facts (no inference) — see Phase 4 results')

    # ---- formal VM (NATIVE) ----
    VM_FIXTURE = (
        'Fixpoint dub a := match a with | O => O | S k => S (S (dub k)) end.\n'
        'Fixpoint add a b := match a with | O => b | S k => S (add k b) end.\n'
        'Fixpoint mul a b := match a with | O => O | S k => add b (mul k b) end.\n'
        'Definition iszero a := match a with | O => S O | S k => O end.\n'
        'Infix "+" := add : nat_scope.\n'
        'Infix "*" := mul : nat_scope.\n'
    )

    def _init_vm(self):
        repo = WS / 'repo' / 'tril-nexus'
        if str(repo) not in sys.path:
            sys.path.insert(0, str(repo))
        import nexus015g as G
        self._G = G
        if self.vm_lib is None:
            # Load a small DEMO arithmetic fixture into the NATIVE formal VM so the
            # competency inspector / execution traces are meaningful. The VM mechanism
            # is native nexus015g; the procedure content is demo data (like teaching).
            self.vm_lib = G.Library(None, self.VM_FIXTURE)
        if not self.vm_mem:
            for name in ('add', 'mul', 'dub', 'iszero'):
                try:
                    self.vm_lib.import_def(name, self.vm_mem)
                except Exception:
                    pass

    def vm(self, expression):
        try:
            self._init_vm()
            G = self._G
            toks = expression.split()
            res = G.attempt(toks, self.vm_mem, G.Selector(), self.vm_lib.index[1], 10000, 2)
            self.trace.append(dict(kind='vm', input=expression, result=res,
                                   component='native_vm (nexus015g)'))
            return dict(component='native_vm (nexus015g)', expression=expression, result=res,
                        acquired=sorted(self.vm_mem.keys()),
                        note='native formal VM; abstains (None) rather than fabricating when a '
                             'procedure is missing')
        except Exception as e:
            return dict(component='native_vm (nexus015g)', expression=expression,
                        error=str(e)[:200],
                        note='VM abstains (None) when a procedure is not acquired — it does not fabricate')

    # ---- Phase 5: inductive competency acquisition (ADAPTER hypothesis generation,
    #      NATIVE VM execution/verification, NATIVE mem persistence) ----
    def induce(self, examples):
        try:
            p5src = str(WS / 'experiment' / 'PHASE5-ACQUISITION-R1' / 'src')
            if p5src not in sys.path:
                sys.path.insert(0, p5src)
            import synthesis as S
            eng = S.NativeEngine()
            cons, detail = S.induce(examples, eng)
            res = {'examples': examples, 'consistent': cons, 'n_consistent': len(cons),
                   'component': 'ADAPTER induction + NATIVE VM execution'}
            if len(cons) == 1:
                key = cons[0]
                S.acquire_into_mem(self.vm_mem, key, examples)  # native mem persistence
                res['acquired'] = key
                res['persisted_in_native_mem'] = key in self.vm_mem
                self.trace.append(dict(kind='induce', examples=examples, acquired=key,
                                       component='adapter hypothesis gen + native VM'))
            elif len(cons) > 1:
                q = S.disagree_query(cons)
                res['ambiguous'] = True
                res['query'] = q
                res['note'] = ('ambiguous: %d hypotheses fit. Provide the output at input x=%s '
                               'to disambiguate.' % (len(cons), q[0] if q else '?'))
            else:
                res['abstained'] = True
                res['note'] = 'no consistent hypothesis in the (adapter) hypothesis space'
            return res
        except Exception as e:
            return {'error': str(e)[:200]}

    # ---- state / inspectors ----
    def state(self):
        with self.lock:
            self._init_vm()
            return dict(
                session=self.session_name,
                banner=('COMPONENT-LEVEL playground — NOT the fully reproduced integrated TRIL '
                        'Engine (blocked: 015H/015IR2 provenance + undeclared deps). '
                        'Native vs adapter functionality is labeled.'),
                concepts_adapter=self.concepts.state(),
                memory_native=self.memory.state(),
                vm_procedures_native=sorted(self.vm_mem.keys()),
                provenance_adapter=self.concepts.prov,
                contradictions_adapter=[list(c) for c in self.concepts.contradictions],
                trace=self.trace[-50:],
                labeling=dict(
                    native=['language parser (NEXUS-115 + dynamic binding)',
                            'episodic memory (nexus010)', 'formal VM (nexus015g)'],
                    adapter=['concept store (isa/inheritance)', 'NL concept teaching (structured only)']))

    # ---- session management ----
    def session(self, action):
        with self.lock:
            if action == 'save':
                p = self.session_dir / f'{self.session_name}.json'
                self.concepts.save(str(p) + '.concepts')
                self.memory.save(str(p) + '.memory')
                return dict(action='save', path=str(p), session=self.session_name)
            if action == 'load':
                p = self.session_dir / f'{self.session_name}.json'
                self.concepts.load(str(p) + '.concepts')
                self.memory.load(str(p) + '.memory')
                return dict(action='load', session=self.session_name)
            if action == 'reset':
                self.concepts = cc.make_system('C')
                self.memory = cc.make_system('B')
                self.vm_mem = {}
                self.vm_lib = None
                self.trace = []
                return dict(action='reset', session=self.session_name)
            if action == 'new_test':
                self.session_name = f'test_{len(list(self.session_dir.glob("*.json")))}'
                self.concepts = cc.make_system('C')
                self.memory = cc.make_system('B')
                self.vm_mem = {}
                self.vm_lib = None
                self.trace = []
                return dict(action='new_test', session=self.session_name)
            return dict(action=action, error='unknown action')


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------
BACKEND = None


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj, default=str).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get('Content-Length', 0))
        return json.loads(self.rfile.read(n) or b'{}')

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ('/', '/index.html'):
            html = (HERE / 'index.html').read_text(encoding='utf-8').encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(html)))
            self.end_headers()
            self.wfile.write(html)
        elif path == '/api/state':
            self._json(BACKEND.state())
        else:
            self._json({'error': 'not found'}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            data = self._body()
        except Exception:
            data = {}
        if path == '/api/parse':
            self._json(BACKEND.parse_nl(data.get('text', '')))
        elif path == '/api/tell':
            self._json(BACKEND.tell(data.get('text', '')))
        elif path == '/api/ask':
            self._json(BACKEND.ask(data.get('text', '')))
        elif path == '/api/vm':
            self._json(BACKEND.vm(data.get('expression', '')))
        elif path == '/api/induce':
            # body: {"examples": [[x,y],...]}  (I/O examples of an unknown transformation)
            self._json(BACKEND.induce(data.get('examples', [])))
        elif path == '/api/session':
            self._json(BACKEND.session(data.get('action', '')))
        else:
            self._json({'error': 'not found'}, 404)

    def log_message(self, *a):
        pass  # quiet


def main():
    global BACKEND
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8137)
    ap.add_argument('--session-dir', default=None)
    args = ap.parse_args()
    BACKEND = Backend(session_dir=args.session_dir)
    srv = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'TRIL cognitive playground (component-level) at http://127.0.0.1:{args.port}/')
    print(f'session dir: {BACKEND.session_dir}')
    print('Press Ctrl+C to stop.')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
