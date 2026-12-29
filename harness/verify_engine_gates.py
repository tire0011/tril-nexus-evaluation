"""Task 3 — verify the Engine's provenance gates on the corrected commit (9f7b6c4),
replicating the EXACT gate logic using raw-byte SHA-256 (no torch required):

  Gate A (015H)  — nexus021.Runtime.__init__:
      mdir = checkpoints/'NEXUS-015H-CURRICULUM-DISCOVERY'
      sha(formal_memory.json)==summary.memory_sha256 AND sha(notation_map.json)==summary.notation_sha256
      AND summary.status=='SYSTEM_CURRICULUM_DISCOVERY_PASS' AND protected_unchanged AND all(gates)
      AND '*' in notation_map AND notation_map['*'] in formal_memory

  Gate B (015IR2/015IR3) — nexus076r2.restore_formal_memory:
      015IR2.summary.status=='SYSTEM_PERSISTENT_INVESTIGATION_PASS' AND all(gates)
      015IR3.summary.status=='SYSTEM_GLOBAL_INVESTIGATION_PASS' AND all(gates)
      sha(015IR2/formal_memory.json)==015IR2.summary.memory_sha256
      sha(015IR2/notation_map.json)==015IR2.summary.notation_sha256

Read-only: only reads files and hashes bytes; replicates the comparisons without executing upstream code.
"""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else \
    Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus-fresh-9f7b6c4'
RUNS = REPO / 'runs'


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding='utf-8-sig'))


results = {'repo': str(REPO), 'gates': {}}

# ---- Gate A: 015H ----
mdir = RUNS / 'NEXUS-015H-CURRICULUM-DISCOVERY'
try:
    sr = load(mdir / 'summary.json')
    mem_sha = sha(mdir / 'formal_memory.json')
    nt_sha = sha(mdir / 'notation_map.json')
    mem = load(mdir / 'formal_memory.json')
    nt = load(mdir / 'notation_map.json')
    checks = {
        'memory_sha256_match': mem_sha == sr.get('memory_sha256'),
        'notation_sha256_match': nt_sha == sr.get('notation_sha256'),
        'status_PASS': sr.get('status') == 'SYSTEM_CURRICULUM_DISCOVERY_PASS',
        'protected_unchanged': bool(sr.get('protected_unchanged')),
        'all_gates': all(sr.get('gates', {}).values()),
        'multiplication_available': ('*' in nt and nt.get('*') in mem),
    }
    results['gates']['015H'] = {
        'status': 'PASS' if all(checks.values()) else 'FAIL',
        'checks': checks,
        'recorded_memory_sha256': sr.get('memory_sha256'),
        'actual_memory_sha256': mem_sha,
        'recorded_notation_sha256': sr.get('notation_sha256'),
        'actual_notation_sha256': nt_sha,
        'summary_status': sr.get('status'),
    }
except Exception as e:
    results['gates']['015H'] = {'status': 'BLOCKED', 'error': str(e)}

# ---- Gate B: 015IR2 + 015IR3 ----
try:
    ir2 = RUNS / 'NEXUS-015IR2-PERSISTENT-INVESTIGATION'
    ir3 = RUNS / 'NEXUS-015IR3-GLOBAL-INVESTIGATION'
    p = load(ir2 / 'summary.json')
    g = load(ir3 / 'summary.json')
    mem_sha = sha(ir2 / 'formal_memory.json')
    nt_sha = sha(ir2 / 'notation_map.json')
    checks = {
        'ir2_status_PASS': p.get('status') == 'SYSTEM_PERSISTENT_INVESTIGATION_PASS',
        'ir2_all_gates': all(p.get('gates', {}).values()),
        'ir3_status_PASS': g.get('status') == 'SYSTEM_GLOBAL_INVESTIGATION_PASS',
        'ir3_all_gates': all(g.get('gates', {}).values()),
        'ir2_memory_sha256_match': mem_sha == p.get('memory_sha256'),
        'ir2_notation_sha256_match': nt_sha == p.get('notation_sha256'),
    }
    results['gates']['015IR2_015IR3'] = {
        'status': 'PASS' if all(checks.values()) else 'FAIL',
        'checks': checks,
        'ir2_recorded_memory_sha256': p.get('memory_sha256'),
        'ir2_actual_memory_sha256': mem_sha,
        'ir2_recorded_notation_sha256': p.get('notation_sha256'),
        'ir2_actual_notation_sha256': nt_sha,
        'ir2_summary_status': p.get('status'),
        'ir3_summary_status': g.get('status'),
    }
except Exception as e:
    results['gates']['015IR2_015IR3'] = {'status': 'BLOCKED', 'error': str(e)}

out = Path(__file__).resolve().parent.parent / 'results' / 'task3-gate-verification.json'
out.write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps(results, indent=2))
print('\nwrote', out)
overall = all(g.get('status') == 'PASS' for g in results['gates'].values())
print('\nOVERALL PROVENANCE GATES:', 'PASS' if overall else 'FAIL/BLOCKED')
