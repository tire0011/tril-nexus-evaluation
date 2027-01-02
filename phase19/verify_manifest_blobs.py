import json, subprocess, hashlib, os
os.chdir('<eval-workspace>/phase19/upstream-r2')
SHA = '9b74b619d528dd175b4a8c35fbeb61341778d650'

def blob(path):
    r = subprocess.run(['git', 'cat-file', 'blob', f'{SHA}:{path}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None

def ls(path):
    r = subprocess.run(['git', 'ls-tree', '-r', '--name-only', SHA, '--', path], capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if l]

m = json.load(open('NEXUS-170-DESIGN-B-R2/SOURCE_MANIFEST.json', encoding='utf-8'))
rev = m['source_revisions']
res = []

# 1. native_operation_sources + informational audit refs (LFS oid aware)
for e in rev['native_operation_sources'] + rev['informational_audit_reference']:
    b = blob(e['path'])
    if b is None:
        res.append(('MISSING', e['path'])); continue
    if b.startswith(b'version https://git-lfs.github.com/spec/v1'):
        oid = [l for l in b.decode().splitlines() if l.startswith('oid sha256:')][0].split(':', 1)[1]
        res.append(('LFS-OK' if oid == e['sha256'] else 'LFS-MISMATCH', e['path']))
    else:
        h = hashlib.sha256(b).hexdigest()
        res.append(('OK' if h == e['sha256'] and len(b) == e['bytes'] else 'MISMATCH', e['path']))

# 2. r1r1 tree digest: SHA-256 over sorted "relpath\nfilesha256\n" for non-runs files
files = [f for f in ls('NEXUS-170-DESIGN-B-R1R1') if '/runs/' not in f]
parts = []
for f in sorted(files):
    h = hashlib.sha256(blob(f)).hexdigest()
    parts.append(f'NEXUS-170-DESIGN-B-R1R1/{f.split("NEXUS-170-DESIGN-B-R1R1/",1)[1]}\n{h}\n')
digest = hashlib.sha256(''.join(parts).encode()).hexdigest()
want = rev['r1r1_parent_package']['tree_digest_sha256']
res.append(('TREE-OK' if digest == want else f'TREE-MISMATCH got {digest}', f'{len(files)} files vs manifest {rev["r1r1_parent_package"]["non_runs_file_count"]}'))

# 3. legacy r1r1 copies byte-identical
leg = ls('NEXUS-170-DESIGN-B-R2/legacy/r1r1')
mismatch = 0
for f in leg:
    src = f.replace('NEXUS-170-DESIGN-B-R2/legacy/r1r1/', 'NEXUS-170-DESIGN-B-R1R1/')
    if blob(f) != blob(src):
        mismatch += 1; res.append(('LEGACY-DIFF', f))
res.append(('LEGACY-OK' if mismatch == 0 else f'LEGACY {mismatch} diffs', f'{len(leg)} legacy files'))

for r in res:
    print(r[0], r[1])
