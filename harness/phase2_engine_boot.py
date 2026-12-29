"""
Phase 2: attempt to boot the integrity-gated native cognitive core
(NEXUS-078/native.py Engine). This exercises every hash/status gate in the
boot chain. We do NOT bypass any gate; failures are reported honestly.

Boot chain gates exercised:
  nexus021.Runtime : 4 core checkpoints (sha vs nexus009_reference.json),
                     005R6 soft_corrupt (sha vs nexus005r7_reference.json),
                     015H formal_memory/notation_map (sha vs summary.json) + status
  restore_formal_memory : 015IR2/015IR3 summary status+gates, memory sha, strict extension
  academy.Context  : 071R4R13 selected.pt (sha vs ACADEMY_SHA)
  Engine.__init__  : 012R6 premise_verifier.pt (sha vs hardcoded pin)
"""

import importlib.util
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'
# Transparent minimal spacy shim (undeclared dependency) — see harness/shims/spacy.py.
# Added FIRST so `import spacy` resolves to the shim; it raises if NLP is invoked.
SHIMS = Path(__file__).resolve().parent / 'shims'
sys.path.insert(0, str(SHIMS))
sys.path.insert(0, str(REPO))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    result = {'boot_attempted': True, 'gates': {}, 'engine_booted': False}
    native_path = REPO / 'NEXUS-078' / 'native.py'
    t0 = time.time()
    try:
        native = load_module('tril_native078', native_path)
        result['gates']['module_import'] = 'OK'
    except Exception as e:
        result['gates']['module_import'] = f'FAIL: {type(e).__name__}: {str(e)[:300]}'
        result['traceback'] = traceback.format_exc()[-1500:]
        _emit(result)
        return

    for device in ('cpu',):
        try:
            t1 = time.time()
            engine = native.Engine(device)
            result['engine_booted'] = True
            result['device'] = device
            result['boot_seconds'] = round(time.time() - t1, 2)
            result['gates']['Engine.__init__'] = 'OK (all hash/status gates passed)'
            # Report what booted
            result['core_device'] = getattr(engine.core, 'device_str', None)
            result['has_rt'] = hasattr(engine, 'rt')
            result['has_academy'] = hasattr(engine, 'academy')
            result['has_verifier'] = hasattr(engine, 'verifier')
            try:
                result['rt_models'] = list(engine.rt.models.keys())
            except Exception:
                pass
            try:
                result['formal_memory_ops'] = sorted(engine.rt.mem.keys()) if hasattr(engine.rt, 'mem') else None
            except Exception:
                pass
            # stash engine for potential interactive use
            result['_engine'] = engine
            break
        except Exception as e:
            result['gates'][f'Engine({device})'] = f'FAIL: {type(e).__name__}: {str(e)[:400]}'
            result.setdefault('tracebacks', {})[device] = traceback.format_exc()[-2000:]

    result['total_seconds'] = round(time.time() - t0, 2)
    _emit(result)


def _emit(result):
    # strip non-serializable
    result.pop('_engine', None)
    out = Path(__file__).resolve().parent.parent / 'results' / 'phase2_engine_boot.json'
    out.write_text(__import__('json').dumps(result, indent=2, default=str))
    print(__import__('json').dumps(result, indent=2, default=str))
    print('\nwrote', out)


if __name__ == '__main__':
    main()
