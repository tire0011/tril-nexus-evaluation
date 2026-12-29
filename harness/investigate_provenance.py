"""Task 1 — investigate the 015H/015IR2 provenance hash mismatch.

Tests the maintainer's hypothesis that the mismatch is caused by Git LFS pointer
files instead of actual JSON content. Records, for each affected artifact:
  - recorded hash (summary.json top-level memory_sha256 / notation_sha256)
  - actual working-tree content SHA-256
  - Git LFS pointer oid (== content hash) and pointer-text SHA-256 (LF/CRLF variants)
  - whether the working-tree file is a pointer or real content
No validation gate is bypassed or modified; this is read-only analysis.
"""
import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'
NL = b'\n'
CRLF = b'\r\n'


def H(b):
    return hashlib.sha256(b).hexdigest()


def git_blob(posix):
    return subprocess.run(['git', 'cat-file', '-p', f'HEAD:{posix}'],
                          capture_output=True, cwd=str(REPO)).stdout


def is_pointer(b):
    return b.startswith(b'version https://git-lfs.github.com/spec/v1')


def pointer_oid(b):
    for line in b.splitlines():
        if line.startswith(b'oid sha256:'):
            return line.split(b':', 1)[1].decode()
    return None


def main():
    report = {}
    for d in ['NEXUS-015H-CURRICULUM-DISCOVERY', 'NEXUS-015IR2-PERSISTENT-INVESTIGATION']:
        base = REPO / 'runs' / d
        sr = json.loads((base / 'summary.json').read_text(encoding='utf-8-sig'))
        entry = {'summary_status': sr.get('status'),
                 'protected_unchanged': sr.get('protected_unchanged'),
                 'files': {}}
        print('================', d, '================')
        print('  summary.status =', sr.get('status'), '| protected_unchanged =', sr.get('protected_unchanged'))
        for fn, k in [('formal_memory.json', 'memory_sha256'),
                      ('notation_map.json', 'notation_sha256')]:
            p = base / fn
            posix = p.relative_to(REPO).as_posix()
            wt = p.read_bytes()                 # working-tree bytes
            blob = git_blob(posix)              # git HEAD blob bytes
            recorded = sr.get(k)
            actual = H(wt)
            wt_is_ptr = is_pointer(wt)
            blob_is_ptr = is_pointer(blob)
            info = {
                'recorded_summary': recorded,
                'actual_workingtree_sha256': actual,
                'workingtree_is_lfs_pointer': wt_is_ptr,
                'git_blob_is_lfs_pointer': blob_is_ptr,
            }
            print(f'  --- {fn} ---')
            print(f'    recorded (summary.{k}) : {recorded}')
            print(f'    actual workingtree     : {actual}  (is_pointer={wt_is_ptr})')
            print(f'    git HEAD blob is ptr   : {blob_is_ptr}')
            if blob_is_ptr:
                oid = pointer_oid(blob)
                info['lfs_oid'] = oid
                info['lfs_oid_equals_actual'] = (oid == actual)
                variants = {
                    'pointer_LF_as_in_git': H(blob),
                    'pointer_CRLF': H(blob.replace(NL, CRLF)),
                    'pointer_LF_no_trailing': H(blob.rstrip(NL)),
                    'pointer_CRLF_no_trailing': H(blob.replace(NL, CRLF).rstrip(CRLF)),
                }
                info['pointer_text_hashes'] = variants
                print(f'    LFS oid (content hash) : {oid}  ==actual? {oid == actual}')
                for name, hv in variants.items():
                    print(f'    sha({name:26s}) = {hv[:20]}...  ==recorded? {hv == recorded}')
                info['recorded_equals_any_pointer_variant'] = any(v == recorded for v in variants.values())
            info['recorded_equals_actual'] = (recorded == actual)
            print(f'    ==> recorded==actual? {recorded == actual}')
            entry['files'][fn] = info
        report[d] = entry

    out = REPO.parent.parent / 'results' / 'task1_provenance_investigation.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print('\nwrote', out)


if __name__ == '__main__':
    main()
