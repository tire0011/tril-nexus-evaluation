import json, subprocess, hashlib, sys, os
os.chdir('<eval-workspace>/phase19/upstream-r2')
SHA = '9b74b619d528dd175b4a8c35fbeb61341778d650'
m = json.load(open('NEXUS-170-DESIGN-B-R2/SOURCE_MANIFEST.json'))

def blob(path):
    r = subprocess.run(['git', 'cat-file', 'blob', f'{SHA}:{path}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None

ok = fail = 0
refs = m['source_revisions'].get('native_operation_sources', []) + m['source_revisions'].get('informational_audit_reference', [])
for e in refs:
        b = blob(e['path'])
        if b is None:
            fail += 1; print('MISSING', e['path']); continue
        h = hashlib.sha256(b).hexdigest()
        if h == e['sha256'] and len(b) == e['bytes']:
            ok += 1
        else:
            fail += 1; print('MISMATCH', e['path'])
print('manifest refs:', ok, 'ok,', fail, 'fail')
print('top-level keys:', list(m.keys()))
