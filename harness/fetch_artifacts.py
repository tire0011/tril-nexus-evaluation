"""
Fetch specific Git LFS artifacts from the PUBLIC TRIL-Nexus repo and verify
SHA-256 against each file's committed LFS pointer oid (== content hash).

Usage:
  python fetch_artifacts.py <manifest.json> [--repo DIR] [--owner O] [--repo-name R] [--branch B]

manifest.json: either a list of repo-relative paths, or {"files": [ ... ]}.
Only files that are LFS pointers are downloaded; real files are left untouched.
Integrity is verified, never bypassed; a mismatch fails closed (file not installed).

This downloads only the minimal subset needed for the native-core runtime; the
repo's full LFS chain is ~37 GiB and is NOT fetched wholesale.
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

DEFAULT_REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'


def is_lfs_pointer(path: Path) -> bool:
    try:
        with open(path, 'rb') as f:
            return b'git-lfs.github.com/spec' in f.read(60)
    except OSError:
        return False


def pointer_oid(path: Path):
    try:
        txt = path.read_text(encoding='utf-8', errors='ignore')[:400]
    except OSError:
        return None, None
    oid = size = None
    for line in txt.splitlines():
        if line.startswith('oid sha256:'):
            oid = line.split(':', 1)[1].strip()
        elif line.startswith('size '):
            size = int(line.split()[1])
    return oid, size


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def fetch(repo: Path, owner: str, repo_name: str, branch: str, rel: str):
    dest = repo / rel
    if not dest.exists():
        return ('MISSING', rel, 0, '')
    if not is_lfs_pointer(dest):
        return ('REAL', rel, dest.stat().st_size, '')
    oid, size = pointer_oid(dest)
    if not oid:
        return ('NO-OID', rel, 0, '')
    url = f'https://media.githubusercontent.com/media/{owner}/{repo_name}/{branch}/{rel}'
    tmp = dest.with_suffix(dest.suffix + '.real')
    try:
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, 'wb') as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
    except Exception as e:
        if tmp.exists():
            tmp.unlink()
        return ('DOWNLOAD-FAIL', rel, 0, str(e)[:120])
    actual = sha256_file(tmp)
    if actual != oid:
        tmp.unlink()
        return ('MISMATCH', rel, 0, f'expected {oid} got {actual}')
    tmp.replace(dest)
    return ('OK', rel, dest.stat().st_size, 'sha256=VERIFIED')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifest')
    ap.add_argument('--repo', default=str(DEFAULT_REPO))
    ap.add_argument('--owner', default='DragOOneD01')
    ap.add_argument('--repo-name', default='TRIL-Nexus')
    ap.add_argument('--branch', default='main')
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    data = json.load(open(args.manifest))
    files = data['files'] if isinstance(data, dict) else data

    counts = {}
    total = 0
    for rel in files:
        status, path, size, note = fetch(repo, args.owner, args.repo_name, args.branch, rel)
        counts[status] = counts.get(status, 0) + 1
        if status == 'OK':
            total += size
        print(f'{status:14s} {path}  {size} bytes  {note}')
    print('\nSummary:', counts, f'| downloaded {total/2**20:.1f} MiB')
    # fail nonzero if anything failed
    bad = {k: v for k, v in counts.items() if k in ('MISMATCH', 'DOWNLOAD-FAIL', 'MISSING', 'NO-OID')}
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
