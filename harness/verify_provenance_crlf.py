"""Task 2 — Independent provenance verification of the CRLF/LF hypothesis (Issue #8).

For every affected JSON/JSONL artifact listed in upstream Issue #8, this script:
  1. Reads the ACTUAL Git LFS object bytes directly from .git/lfs/objects/ (no smudge/
     clean filter, no automatic newline conversion).
  2. Computes SHA-256 over several explicit byte representations:
       - original   : bytes exactly as stored in the LFS object
       - LF         : CRLF -> LF normalized
       - CRLF       : LF -> CRLF normalized
       - LF_no_trail / CRLF_no_trail : trailing-newline variants
  3. Compares each against (a) the historical recorded SHA-256 (summary.json /
     *.seal.json) and (b) the committed LFS object ID.
  4. Checks whether the normalized representations carry identical LOGICAL content
     (parse JSON / JSONL and compare objects), independent of line endings.

All transformations are done in memory only. No validation gate is bypassed, no
historical manifest is modified, and the upstream source tree is not changed.

Usage (from repo root or anywhere):
    python harness/verify_provenance_crlf.py [--repo PATH] [--out PATH]
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

NL = b'\n'
CRLF = b'\r\n'


def H(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_blob(repo: Path, posix: str) -> bytes:
    return subprocess.run(['git', 'cat-file', '-p', f'HEAD:{posix}'],
                          capture_output=True, cwd=str(repo)).stdout


def is_pointer(b: bytes) -> bool:
    return b.startswith(b'version https://git-lfs.github.com/spec/v1')


def pointer_oid(b: bytes):
    for line in b.splitlines():
        if line.startswith(b'oid sha256:'):
            return line.split(b':', 1)[1].decode().strip()
    return None


def read_lfs_object(repo: Path, oid: str):
    """Read exact LFS object bytes from the local object store (no conversion)."""
    p = repo / '.git' / 'lfs' / 'objects' / oid[0:2] / oid[2:4] / oid
    return p.read_bytes() if p.exists() else None


def content_bytes(repo: Path, posix: str):
    """Return (bytes, source) for a repo file's ACTUAL content.

    If the HEAD blob is an LFS pointer, read the object straight from the LFS
    store (exact stored bytes). Otherwise return the HEAD blob bytes.
    """
    blob = git_blob(repo, posix)
    if is_pointer(blob):
        oid = pointer_oid(blob)
        obj = read_lfs_object(repo, oid)
        if obj is not None:
            return obj, f'lfs-object:{oid}'
        # fall back to working-tree bytes (may be smudged); flag the source
        wt = repo / posix
        if wt.exists():
            return wt.read_bytes(), f'workingtree-fallback:{oid}'
        return None, f'MISSING:{oid}'
    return blob, 'git-blob'


def variants(b: bytes):
    """Explicit byte representations of the same logical content."""
    lf = b.replace(CRLF, NL)                 # normalize any CRLF to LF
    crlf = lf.replace(NL, CRLF)             # normalize to CRLF
    return {
        'original_as_stored': b,
        'LF_normalized': lf,
        'CRLF_normalized': crlf,
        'LF_no_trailing': lf.rstrip(NL),
        'CRLF_no_trailing': crlf.rstrip(CRLF),
    }


def logical_content(b: bytes):
    """Parse JSON or JSONL into a comparable Python object (line-ending agnostic)."""
    text = b.decode('utf-8-sig')
    # try whole-file JSON first
    try:
        return ('json', json.loads(text))
    except Exception:
        pass
    # else JSONL: one JSON object per non-empty line
    objs = []
    for line in text.splitlines():
        if line.strip():
            objs.append(json.loads(line))
    return ('jsonl', objs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=None)
    ap.add_argument('--out', default=None)
    args = ap.parse_args()

    here = Path(__file__).resolve().parent
    repo = Path(args.repo).resolve() if args.repo else here.parent / 'repo' / 'tril-nexus'
    out = Path(args.out).resolve() if args.out else here.parent / 'results' / 'provenance-verification.json'

    # (artifact posix path, recorded-hash source description)
    # recorded hash is read dynamically from summary.json / *.seal.json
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

    report = {'repo': str(repo), 'artifacts': []}
    for posix, src_posix, src_key in ARTIFACTS:
        # recorded hash
        src_bytes, src_source = content_bytes(repo, src_posix)
        recorded = None
        if src_bytes is not None:
            try:
                recorded = json.loads(src_bytes.decode('utf-8-sig')).get(src_key)
            except Exception as e:
                recorded = f'<unparseable source: {e}>'
        # artifact content + LFS oid
        blob = git_blob(repo, posix)
        oid = pointer_oid(blob) if is_pointer(blob) else None
        data, data_source = content_bytes(repo, posix)

        entry = {
            'artifact': posix,
            'recorded_hash_source': f'{src_posix} ({src_source}) key={src_key}',
            'recorded_sha256': recorded,
            'lfs_oid': oid,
            'content_source': data_source,
            'size_bytes': len(data) if data is not None else None,
        }
        if data is None:
            entry['status'] = 'BLOCKED'
            entry['reason'] = 'content bytes unavailable (LFS object not pulled)'
            report['artifacts'].append(entry)
            print(f'[BLOCKED] {posix}: content unavailable')
            continue

        cr = data.count(b'\r')
        lfcount = data.count(b'\n')
        entry['byte_stats'] = {'CR': cr, 'LF': lfcount, 'CRLF': data.count(CRLF)}

        # hashes of each representation
        hashes = {name: H(v) for name, v in variants(data).items()}
        entry['hashes'] = hashes
        entry['original_equals_lfs_oid'] = (oid is not None and hashes['original_as_stored'] == oid)

        # which representation (if any) reproduces the recorded hash?
        matches = [name for name, h in hashes.items() if h == recorded]
        entry['recorded_matches'] = matches
        entry['crlf_reproduces_recorded'] = ('CRLF_normalized' in matches)

        # logical content equality across representations
        try:
            base_kind, base_obj = logical_content(data)
            logical_equal = True
            for name, v in variants(data).items():
                k2, o2 = logical_content(v)
                if k2 != base_kind or o2 != base_obj:
                    logical_equal = False
            entry['logical_content'] = base_kind
            entry['logical_equal_across_line_endings'] = logical_equal
        except Exception as e:
            entry['logical_content'] = f'<parse error: {e}>'
            entry['logical_equal_across_line_endings'] = None

        # classification
        if recorded is None:
            entry['status'] = 'BLOCKED'
            entry['reason'] = 'no recorded hash found'
        elif matches:
            entry['status'] = 'PASS_CRLF' if 'CRLF_normalized' in matches else 'PASS_OTHER'
        elif hashes['original_as_stored'] == recorded:
            entry['status'] = 'PASS_ORIGINAL'
        else:
            entry['status'] = 'FAIL'
        report['artifacts'].append(entry)

        print('=' * 70)
        print(posix)
        print(f'  recorded ({src_key})        : {recorded}')
        print(f'  LFS oid                     : {oid}')
        print(f'  byte stats CR/LF/CRLF       : {cr}/{lfcount}/{data.count(CRLF)}')
        for name, h in hashes.items():
            mark = '  <== MATCHES RECORDED' if h == recorded else ''
            oidmark = '  (== LFS oid)' if oid and h == oid else ''
            print(f'  sha256[{name:20s}]: {h}{oidmark}{mark}')
        print(f'  logical content             : {entry.get("logical_content")}'
              f'  equal_across_endings={entry.get("logical_equal_across_line_endings")}')
        print(f'  ==> STATUS: {entry["status"]}')

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('\nwrote', out)

    # summary
    print('\n==== SUMMARY ====')
    for e in report['artifacts']:
        print(f'  {e["status"]:12s}  {e["artifact"]}'
              f'  (crlf_reproduces_recorded={e.get("crlf_reproduces_recorded")})')


if __name__ == '__main__':
    main()
