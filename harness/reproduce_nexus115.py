"""
Independent reproduction / validation of the documented NEXUS-115 exam results.

Drives the committed checkpoints through the independent harness loader
(tril_loader.load_checkpoint) and the project's own metric functions
(model115.parse_metrics / model115.evaluate_beam), then compares against the
numbers published in NEXUS-115/runs/predicate-v1/REPORT.md and the root README.

This does NOT use the owner's run.py / setup() integrity-gated runtime. It loads
the SHA-256-verified checkpoints directly. Expected documented values:
  parse_exact 152/160, novel 8/8, seen 144/152, unseen_inflection 40/48,
  relation 152/160, constraints 160/160, arguments 160/160,
  realization greedy 152/152 seen + 0/8 novel, beam_faithful 104/152 + 1/8.
"""

import json
import sys
import time
from pathlib import Path

HARNESS = Path(__file__).resolve().parent
sys.path.insert(0, str(HARNESS))
import tril_loader  # noqa: E402

REPO = tril_loader.REPO
RUN = REPO / 'NEXUS-115' / 'runs' / 'predicate-v1'
RESULTS = Path(__file__).resolve().parent.parent / 'results'
RESULTS.mkdir(exist_ok=True)


def peak_rss_bytes():
    """Peak working-set (RSS) of this process in bytes via psutil."""
    import psutil
    mi = psutil.Process().memory_info()
    return int(getattr(mi, 'peak_wset', None) or mi.rss)


def main():
    tril_loader.setup_sys_path()
    from model115 import parse_metrics, evaluate_beam  # noqa: E402

    t0 = time.perf_counter()
    active, rec_a, info_a = tril_loader.load_checkpoint(RUN / 'reverse-step-0512.pt')
    teacher, rec_t, info_t = tril_loader.load_checkpoint(RUN / 'parse-step-0512.pt')
    load_seconds = time.perf_counter() - t0

    rows = json.load(open(RUN / 'prepared' / 'exam.json'))
    training = json.load(open(RUN / 'training.json'))
    study_combos = {tuple(x) for x in training['study_combos']}

    # Parse metrics on both checkpoints (active=reverse ckpt, teacher=parse ckpt).
    t1 = time.perf_counter()
    pa = parse_metrics(active, rows, study_combos)
    pt = parse_metrics(teacher, rows, study_combos)
    parse_seconds = time.perf_counter() - t1

    # Realization beam (active model as both realizer and reparser), width 16.
    t2 = time.perf_counter()
    beam = evaluate_beam(active, active, rows, study_combos, width=16)
    beam_seconds = time.perf_counter() - t2

    def slim(m):
        return {k: m[k] for k in ('total', 'parse_exact', 'novel_parse_exact',
                                  'novel_total', 'seen_parse_exact', 'seen_total',
                                  'intent', 'relation', 'structure', 'polarity',
                                  'constraints_exact', 'arguments')}

    realization = {name: {k: b[k] for k in ('seen', 'seen_total', 'novel', 'novel_total', 'rate')}
                   for name, b in beam['realization'].items()}
    by_class = {c: {k: b[k] for k in ('parse_exact', 'total', 'novel_parse_exact', 'novel_total')}
                for c, b in pa.get('by_predicate_class', {}).items()}

    out = {
        'checkpoint_active': info_a,
        'checkpoint_teacher': info_t,
        'load_seconds': round(load_seconds, 3),
        'parse_seconds_160rows_x2': round(parse_seconds, 3),
        'beam_seconds_160rows_width16': round(beam_seconds, 3),
        'peak_rss_bytes': peak_rss_bytes(),
        'owner_recorded_peak_process_bytes': training.get('peak_process_bytes'),
        'owner_recorded_peak_cuda_bytes': training.get('peak_cuda_bytes'),
        'parse_active': slim(pa),
        'parse_teacher': slim(pt),
        'parse_active_by_predicate_class': by_class,
        'realization': realization,
        'documented': {
            'parse_exact': '152/160', 'novel_parse_exact': '8/8',
            'seen_parse_exact': '144/152', 'unseen_inflection': '40/48',
            'relation': '152/160', 'constraints_exact': '160/160', 'arguments': '160/160',
            'greedy': 'seen 152/152, novel 0/8',
            'beam_faithful': 'seen 104/152, novel 1/8',
        },
    }
    with open(RESULTS / 'reproduce_nexus115.json', 'w') as f:
        json.dump(out, f, indent=2, default=str)
    print(json.dumps(out, indent=2, default=str))


if __name__ == '__main__':
    main()
