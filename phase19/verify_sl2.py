import json, hashlib, os
BASE = '<eval-workspace>/experiment/INDEPENDENT-NATIVE-SYSTEM-LEARNING-R1'
res = json.load(open(BASE + '/results/results.json', encoding='utf-8'))
print('experiment:', json.dumps(res['experiment'], indent=1)[:800])
print('fixture_sha256:', res.get('fixture_sha256'))
print('upstream_commit:', res.get('upstream_commit'))
print('runtime_sha256:', res.get('runtime_sha256'))
print('integrity:', json.dumps(res.get('integrity'), indent=1)[:600])
print('resource:', json.dumps(res.get('resource'), indent=1)[:400])
print('classification:', res.get('classification'))

# actual fixture hash
fx = open(BASE + '/fixtures/fixtures.json', 'rb').read()
print('fixtures.json sha256:', hashlib.sha256(fx).hexdigest())

# teaching count from evidence
ev = [json.loads(l) for l in open(BASE + '/evidence/evidence.jsonl', encoding='utf-8') if l.strip()]
kinds = {}
for e in ev:
    kinds[e.get('kind', e.get('type', '?'))] = kinds.get(e.get('kind', e.get('type', '?')), 0) + 1
print('evidence kinds:', kinds)

# mailbox result
mb = json.load(open(BASE + '/results/mailbox-result.json', encoding='utf-8'))
print('mailbox-result keys:', list(mb.keys())[:15])
print(json.dumps(mb, indent=1)[:600])

# results SHA256SUMS check
sums = open(BASE + '/results/SHA256SUMS.txt', encoding='utf-8').read()
print('SHA256SUMS:'); print(sums)
for line in sums.splitlines():
    if not line.strip():
        continue
    h, p = line.split(None, 1)
    p = p.strip().lstrip('*')
    fp = os.path.join(BASE, 'results', p)
    if os.path.exists(fp):
        actual = hashlib.sha256(open(fp, 'rb').read()).hexdigest()
        print(p, 'OK' if actual == h else 'MISMATCH')
    else:
        print(p, 'not under results/')

# journal hash
j = open(BASE + '/runs/armB_journal.json', 'rb').read()
print('armB_journal sha256:', hashlib.sha256(j).hexdigest(), len(j), 'bytes')
