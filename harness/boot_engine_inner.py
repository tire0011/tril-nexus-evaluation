"""Task 3 — inner Engine-078 driver. Runs INSIDE venv-engine (torch/spacy/transformers).

Boots Engine('cpu') (full native init + provenance gates), then reports as ONE JSON line:
  - import/boot times, integrity report
  - peak RSS (via resource.ru_maxrss — authoritative peak, bytes on Windows)
  - parameter counts per model + total
  - observe_academy() on NOVEL unseen-entity utterances (read-only test of the native
    open-vocabulary encoder; revisits the Phase 1/3 unseen-entity finding)

Read-only diagnostic: no training, no evaluator/hidden data, no sealed files, no upstream
modification. Usage: python boot_engine_inner.py <repo-root> [device]
"""
import json
import sys
import threading
import time
import traceback
from pathlib import Path

# ---- resource monitor (peak RSS + CPU via psutil, polled from a thread) ----
_MON = {'peak_rss': 0, 'peak_cpu': 0.0, 'stop': False, 'samples': 0}


def _monitor():
    import psutil
    p = psutil.Process()
    p.cpu_percent(interval=None)  # prime
    while not _MON['stop']:
        try:
            _MON['peak_rss'] = max(_MON['peak_rss'], p.memory_info().rss)
            _MON['peak_cpu'] = max(_MON['peak_cpu'], p.cpu_percent(interval=None))
            _MON['samples'] += 1
        except Exception:
            break
        time.sleep(0.005)


def peak_rss_bytes():
    return _MON['peak_rss']


def start_monitor():
    t = threading.Thread(target=_monitor, daemon=True)
    t.start()
    return t


def count_params(model):
    try:
        return sum(p.numel() for p in model.parameters())
    except Exception:
        return None


def main():
    start_monitor()
    repo = Path(sys.argv[1]).resolve()
    device = sys.argv[2] if len(sys.argv) > 2 else 'cpu'
    result = {'repo': str(repo), 'device': device}
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / 'NEXUS-078'))

    t0 = time.time()
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location('native078', repo / 'NEXUS-078' / 'native.py')
        native = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(native)
        result['import_ok'] = True
        result['import_seconds'] = round(time.time() - t0, 3)
    except Exception as e:
        result['import_ok'] = False
        result['import_error'] = f'{type(e).__name__}: {e}'
        result['import_traceback'] = traceback.format_exc()[-1500:]
        result['peak_rss_bytes'] = peak_rss_bytes()
        print(json.dumps(result))
        return

    tb = time.time()
    try:
        engine = native.Engine(device)
        result['boot_ok'] = True
        result['boot_seconds'] = round(time.time() - tb, 3)
        try:
            result['integrity'] = engine.integrity()
        except Exception as e:
            result['integrity_error'] = f'{type(e).__name__}: {e}'

        # parameter counts
        try:
            params = {}
            for k, m in engine.rt.models.items():
                params[f'rt.{k}'] = count_params(m)
            if hasattr(engine.rt, 'r6'):
                params['rt.r6'] = count_params(engine.rt.r6)
            params['academy.model'] = count_params(engine.academy.model)
            params['verifier(012R6)'] = count_params(engine.verifier)
            result['param_counts'] = params
            result['param_total'] = sum(v for v in params.values() if isinstance(v, int))
            result['runtime_models'] = sorted(engine.rt.models.keys())
            result['academy_model_class'] = type(engine.academy.model).__name__
        except Exception as e:
            result['inventory_error'] = str(e)

        # observe_academy on NOVEL unseen-entity utterances (read-only encoder test)
        novel = [
            'A daxu contains three apples.',
            'A wug contains three apples.',       # same structure, different unseen entity
            'The zorblat holds seven plums.',
            'A daxu contains three apples.',      # repeat of #1 -> hash should match #1
            'Nine flibbertigibbets surround two quorps.',
        ]
        obs = []
        for text in novel:
            try:
                r = engine.observe_academy(text)
                obs.append({'text': text, 'result': r})
            except Exception as e:
                obs.append({'text': text, 'error': f'{type(e).__name__}: {e}'})
        result['observe_academy_novel'] = obs
        # consistency: repeat of utterance #1 should give identical context_hash
        try:
            h1 = obs[0]['result'].get('context_hash')
            h4 = obs[3]['result'].get('context_hash')
            h2 = obs[1]['result'].get('context_hash')
            result['encoder_consistency'] = {
                'repeat_same_hash': (h1 is not None and h1 == h4),
                'different_entity_differs': (h1 is not None and h2 is not None and h1 != h2),
            }
        except Exception as e:
            result['encoder_consistency_error'] = str(e)

    except Exception as e:
        result['boot_ok'] = False
        result['boot_error'] = f'{type(e).__name__}: {e}'
        result['boot_traceback'] = traceback.format_exc()[-1500:]

    _MON['stop'] = True
    time.sleep(0.05)
    result['peak_rss_bytes'] = peak_rss_bytes()
    result['peak_rss_mib'] = round(result['peak_rss_bytes'] / (1024 * 1024), 1)
    result['peak_cpu_percent'] = round(_MON['peak_cpu'], 1)
    result['monitor_samples'] = _MON['samples']
    print(json.dumps(result))


if __name__ == '__main__':
    main()
