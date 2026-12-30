"""Subprocess synthesis worker for Phase 9 (hard-timeout isolation).
Reads a JSON spec {kind,param,library,timeout_ms}, runs one synthesis, prints
JSON_RESULT:{...}. Invoked by phase9_select.py so a hang is killed externally."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', 'PHASE8-INTEGRATED-R1')))
import phase9_adaptive as P9

def main():
    spec = json.load(open(sys.argv[1]))
    r = P9.synth_general(spec['kind'], spec['param'], spec.get('library', []),
                         timeout_ms=spec.get('timeout_ms', 15000),
                         use_sub=spec.get('use_sub', False))
    out = {k: v for k, v in r.items() if k != 'body_ast'}
    print('JSON_RESULT:' + json.dumps(out, default=str))

main()
