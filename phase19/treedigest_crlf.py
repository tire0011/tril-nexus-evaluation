import subprocess, hashlib, os
os.chdir('<eval-workspace>/phase19/upstream-r2')
SHA = '9b74b619d528dd175b4a8c35fbeb61341778d650'

def blob(p):
    r = subprocess.run(['git', 'cat-file', 'blob', f'{SHA}:{p}'], capture_output=True)
    return r.stdout

files = [f for f in subprocess.run(['git', 'ls-tree', '-r', '--name-only', SHA, '--', 'NEXUS-170-DESIGN-B-R1R1'],
          capture_output=True, text=True).stdout.splitlines() if '/runs/' not in f]
want = '1daf5235afb2c76f02890db4a0afd66dfbfbdedeee834758197dde7363193e01'

def crlf(b):
    return b.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')

for label, conv in [('crlf', crlf), ('lf-keep', lambda b: b)]:
    for rel in (0, 1):
        h = hashlib.sha256()
        for f in sorted(files):
            p = f.split('NEXUS-170-DESIGN-B-R1R1/', 1)[1] if rel else f
            h.update((p + '\n' + hashlib.sha256(conv(blob(f))).hexdigest() + '\n').encode())
        if h.hexdigest() == want:
            print('MATCH', label, 'rel=', rel)
            raise SystemExit
print('no match (crlf and lf variants)')
