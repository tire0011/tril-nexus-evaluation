"""Task 2 — validate the upstream provenance correction from a FRESH clone.

Reads the WORKING-TREE bytes of each affected artifact (i.e. after `git lfs pull`
smudge) in a given clone and checks whether they reproduce the historical recorded
SHA-256 hashes (summary.json / *.seal.json). This directly tests the maintainer's
claim in Issue #8 that "a fresh clone followed by git lfs pull reproduces all
recorded SHA-256 hashes".

Usage:
    python harness/verify_provenance_freshclone.py --repo <path-to-fresh-clone> [--out PATH]

Read-only: no gate is bypassed and no file is modified.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def H(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


ARTIFACTS = [
    ('runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json',
     'runs/NEXUS-015H-CURRICULUM-DISCOVERY/summary.json', 'memory_sha256'),
    ('runs/NEXUS-015H-CURRICULUM-DISCOVERY/notation_map.json',
     'runs/NEXUS-015H-CURRICULUM-DISCOVERY/summary.json', 'notation_sha256'),
    ('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/formal_memory.json',
     'runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/summary.json', 'memory_sha256'),
    ('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/notation_map.json',
     'runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/summary.json', 'notation_sha256'),
    ('NEXUS-086R1/runs/1797858871160117600/operations.jsonl',
     'NEXUS-086R1/runs/1797858871160117600/operations.seal.json', 'sha256'),
    ('NEXUS-088/runs/1797871399427487700/transformations.jsonl',
     'NEXUS-088/runs/1797871399427487700/transformations.seal.json', 'sha256'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--out', default=None)
    args = ap.parse_args()
    repo = Path(args.repo).resolve()

    head = subprocess.run(['git', 'log', '--oneline', '-1'], capture_output=True,
                          text=True, cwd=str(repo)).stdout.strip()
    autocrlf = subprocess.run(['git', 'config', 'core.autocrlf'], capture_output=True,
                              text=True, cwd=str(repo)).stdout.strip() or '(unset)'

    report = {'repo': str(repo), 'head': head, 'core_autocrlf': autocrlf, 'artifacts': []}
    allpass = True
    print(f'fresh clone : {repo}')
    print(f'HEAD        : {head}')
    print(f'core.autocrlf: {autocrlf}')
    print()
    for art, src, key in ARTIFACTS:
        srcp = repo / src
        artp = repo / art
        recorded = None
        if srcp.exists():
            recorded = json.loads(srcp.read_bytes().decode('utf-8-sig')).get(key)
        if not artp.exists():
            status = 'BLOCKED'
            wt_hash = None
            stats = None
            allpass = False
        else:
            wt = artp.read_bytes()
            wt_hash = H(wt)
            stats = {'CR': wt.count(b'\r'), 'LF': wt.count(b'\n'), 'CRLF': wt.count(b'\r\n'),
                     'size': len(wt)}
            status = 'PASS' if (recorded and wt_hash == recorded) else 'FAIL'
            if status != 'PASS':
                allpass = False
        report['artifacts'].append({
            'artifact': art, 'recorded_sha256': recorded,
            'workingtree_sha256': wt_hash, 'byte_stats': stats, 'status': status,
        })
        crlf_s = stats['CRLF'] if stats else '-'
        print(f'[{status:7s}] {art}')
        print(f'           recorded : {recorded}')
        print(f'           worktree : {wt_hash}  (CRLF lines={crlf_s})')

    report['all_reproduce_recorded'] = allpass
    print()
    print('ALL SIX REPRODUCE RECORDED HASHES FROM THIS CLONE:', allpass)

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print('wrote', out)


if __name__ == '__main__':
    main()
