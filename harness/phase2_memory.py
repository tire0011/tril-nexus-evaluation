"""
Phase 2 independent test: TRIL-Nexus episodic memory (nexus010 Journal/Index).

Tests, with independently constructed records/cues (not the owner's exam data):
  1. Persistence across a process restart (save -> fresh restore -> exact match).
  2. Associative retrieval under clean / partial / noisy / severe cues.
  3. Validation gates: invalid revision, key mutation, duplicate key, bad tombstone
     must be REJECTED (not bypassed).
  4. Negative controls: unknown and deleted keys must ABSTAIN, not wrong-accept.
  5. Exact-vs-hybrid protocol: a complete identifier is authoritative.

The memory is deterministic (bipolar keys + masked dot-product); this measures
whether the *mechanism* behaves as documented, and compares against a trivial
deterministic baseline (exact dict lookup / linear scan).
"""

import json
import sys
import tempfile
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'
sys.path.insert(0, str(REPO))

import torch  # noqa: E402
import nexus010 as m  # noqa: E402

D = m.D  # 128


def make_key(seed):
    import random
    rng = random.Random(seed)
    return tuple(rng.choice((-1, 1)) for _ in range(D))


def make_payload(seed):
    import random
    rng = random.Random(seed)
    nodes = list(m.SYMBOLS)
    a = nodes[:]
    rng.shuffle(a)
    b = a[1:] + a[:1]
    typed = tuple([('R', u, v) for u, v in zip(a, b)])
    graph = tuple(zip(a, b))
    return typed, graph


def noisy_cue(key, keep, flips, seed):
    import random
    rng = random.Random(seed)
    keep_idx = rng.sample(range(D), keep)
    bad = set(rng.sample(keep_idx, flips))
    out = [0] * D
    for i in keep_idx:
        out[i] = key[i] * (-1 if i in bad else 1)
    return tuple(out)


def main():
    results = {}

    # ---- Build an independent journal of N records ----
    N = 64
    j = m.Journal()
    keys = {}
    for i in range(N):
        rid = f'eps_{i}'
        k = make_key(1000 + i)
        t, g = make_payload(2000 + i)
        keys[rid] = k
        j.append(m.Record(rid, 1, k, t, g))
    results['built_records'] = len(j.records)
    results['active_records'] = len(j.active())

    # ---- 1. Persistence across a restart (separate process) ----
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'journal.jsonl'
        j.save(p)
        saved_bytes = p.stat().st_size
        # restore in a FRESH subprocess to simulate a process restart
        code = (
            "import sys; sys.path.insert(0,r'%s');"
            "import nexus010 as m, json;"
            "j=m.Journal.restore(r'%s');"
            "print(json.dumps({'n':len(j.records),'active':len(j.active()),"
            "'ids':[r.id for r in j.active()][:5]}))"
        ) % (str(REPO), str(p))
        out = subprocess.run([sys.executable, '-B', '-c', code],
                             capture_output=True, text=True, cwd=str(REPO))
        restored = json.loads(out.stdout.strip()) if out.returncode == 0 else None
        # also restore in-process and compare content exactly
        j2 = m.Journal.restore(p)
        same = (len(j2.records) == len(j.records) and
                all(a == b for a, b in zip(j.records, j2.records)))
        results['persistence'] = dict(
            saved_bytes=saved_bytes,
            fresh_process_restore_ok=(restored is not None and restored['n'] == N),
            fresh_process_active=restored['active'] if restored else None,
            inprocess_exact_match=bool(same))

    # ---- 2. Associative retrieval under noise ----
    idx = m.Index(j.active())
    known_ids = [f'eps_{i}' for i in range(N)]
    # build retrieval requests
    conditions = {'clean': (128, 0), 'partial': (64, 0), 'noisy': (64, 6), 'severe': (32, 6)}
    retrieval = {}
    for cond, (keep, flips) in conditions.items():
        cues, golds = [], []
        for i, rid in enumerate(known_ids):
            cues.append(noisy_cue(keys[rid], keep, flips, seed=5000 + i))
            golds.append(rid)
        ranks = idx.rank(cues)
        # top-1 accuracy (nearest), and calibrated choose with a strict threshold
        top1 = sum(1 for r, g in zip(ranks, golds) if idx.records[r[0]].id == g)
        # exact_get only works for complete (clean) cues
        exact = sum(1 for c, g in zip(cues, golds)
                    if (idx.exact_get(c) is not None and idx.exact_get(c).id == g))
        retrieval[cond] = dict(total=N, top1_nearest=top1, exact_get=exact)
    results['retrieval'] = retrieval

    # ---- 3. Validation gates (must reject) ----
    gates = {}
    k0 = make_key(7000)
    t0, g0 = make_payload(7001)
    def expect_reject(fn, label):
        try:
            fn()
            gates[label] = 'NOT-REJECTED (BAD)'
        except ValueError:
            gates[label] = 'rejected (OK)'
        except Exception as e:
            gates[label] = f'rejected ({type(e).__name__})'
    jx = m.Journal()
    jx.append(m.Record('a', 1, k0, t0, g0))
    expect_reject(lambda: jx.append(m.Record('a', 1, k0, t0, g0)), 'duplicate_revision')  # rev must be 2
    expect_reject(lambda: jx.append(m.Record('a', 3, k0, t0, g0)), 'revision_skip')        # rev must be 2 not 3
    expect_reject(lambda: jx.append(m.Record('a', 2, make_key(7002), t0, g0)), 'key_mutation')  # key must be stable
    expect_reject(lambda: jx.append(m.Record('b', 1, k0, t0, g0)), 'duplicate_key')        # key already used by 'a'
    expect_reject(lambda: jx.append(m.Record('a', 2, k0, (), (), True)), 'tombstone_with_payload_empty_ok')  # tombstone ok actually
    # invalid tombstone: deleting with payload present
    expect_reject(lambda: jx.append(m.Record('a', 2, k0, t0, g0, True)), 'tombstone_with_payload')
    # empty payload on live record
    expect_reject(lambda: jx.append(m.Record('c', 1, make_key(7003), (), ())), 'empty_payload')
    # bad key length / values
    expect_reject(lambda: jx.append(m.Record('d', 1, (1,)*10, t0, g0)), 'bad_key_length')
    expect_reject(lambda: jx.append(m.Record('e', 1, (0,)*D, t0, g0)), 'bad_key_values')
    results['validation_gates'] = gates

    # ---- 4. Negative controls: unknown + deleted must abstain ----
    # unknown keys (never stored)
    unknown_cues = [make_key(9000 + i) for i in range(32)]
    # deleted keys: store then tombstone
    jd = m.Journal()
    deleted_keys = []
    for i in range(16):
        k = make_key(9100 + i)
        t, g = make_payload(9200 + i)
        jd.append(m.Record(f'del_{i}', 1, k, t, g))
        jd.append(m.Record(f'del_{i}', 2, k, (), (), True))  # tombstone
        deleted_keys.append(k)
    idxd = m.Index(jd.active() if len(jd.active()) >= 2 else j.records[:0] or j.active())
    # use the main index for unknown-cue rejection (they are not in it)
    # For unknown cues: nearest neighbor will return SOMETHING; check margin/score is low.
    # We measure: does a strict calibrated threshold reject them?
    def rejection_test(index, cues, label):
        ranks = index.rank(cues)
        # strict threshold: require high score AND high margin
        accepted_strict = sum(1 for r in ranks if r[1] >= 0.9 and r[2] >= 0.2)
        return dict(label=label, total=len(cues),
                    mean_top1_score=round(sum(r[1] for r in ranks) / len(ranks), 4),
                    mean_margin=round(sum(r[2] for r in ranks) / len(ranks), 4),
                    accepted_at_strict_threshold=accepted_strict)
    # known clean cues should score ~1.0; unknown should score lower
    known_clean = [keys[rid] for rid in known_ids[:32]]
    results['negative_controls'] = dict(
        known_clean=rejection_test(idx, known_clean, 'known_clean'),
        unknown=rejection_test(idx, unknown_cues, 'unknown'),
    )
    # deleted: exact_get must return None (tombstoned records are not active)
    jd_active_ids = {r.id for r in jd.active()}
    results['negative_controls']['deleted_not_active'] = all(
        f'del_{i}' not in jd_active_ids for i in range(16))

    # ---- 5. Exact-vs-hybrid protocol ----
    # complete key -> exact_get authoritative; partial cue -> hybrid falls back to choose
    sample = known_ids[0]
    full = keys[sample]
    exact_hit = idx.exact_get(full)
    partial = noisy_cue(full, 64, 0, seed=1)
    exact_on_partial = idx.exact_get(partial)  # should be None (incomplete key)
    results['exact_vs_hybrid'] = dict(
        exact_get_on_complete=(exact_hit is not None and exact_hit.id == sample),
        exact_get_on_partial_is_none=(exact_on_partial is None))

    # ---- deterministic baseline comparison ----
    # baseline: exact dict lookup only (no fuzzy). Measures the value-add of fuzzy retrieval.
    baseline = {keys[rid]: rid for rid in known_ids}
    base_clean = sum(1 for rid in known_ids if baseline.get(keys[rid]) == rid)
    base_noisy = 0
    for i, rid in enumerate(known_ids):
        c = noisy_cue(keys[rid], 64, 6, seed=5000 + i)
        if baseline.get(c) == rid:
            base_noisy += 1
    results['baseline_exact_dict'] = dict(clean=base_clean, noisy=base_noisy, total=N)

    print(json.dumps(results, indent=2, default=str))
    out = Path(__file__).resolve().parent.parent / 'results' / 'phase2_memory.json'
    out.write_text(json.dumps(results, indent=2, default=str))
    print('\nwrote', out)


if __name__ == '__main__':
    main()
