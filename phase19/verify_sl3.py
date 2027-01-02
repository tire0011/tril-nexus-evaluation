import json, hashlib, os
BASE = '<eval-workspace>/experiment/INDEPENDENT-NATIVE-SYSTEM-LEARNING-R1'
sums = open(BASE + '/results/SHA256SUMS.txt', encoding='utf-8').read()
for line in sums.splitlines():
    if not line.strip():
        continue
    h, p = line.split(None, 1)
    fp = os.path.join(BASE, p.strip().lstrip('*'))
    actual = hashlib.sha256(open(fp, 'rb').read()).hexdigest()
    print(p.strip(), 'OK' if actual == h else 'MISMATCH got ' + actual)

# teaching item count and seed from fixtures
fx = json.load(open(BASE + '/fixtures/fixtures.json', encoding='utf-8'))
print('fixtures keys:', list(fx.keys()))
def walk(d, path=''):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from walk(v, path + '/' + k)
    elif isinstance(d, list):
        yield path, len(d)
for path, n in walk(fx):
    if any(s in path.lower() for s in ('teach', 'holdout', 'seed', 'item')):
        print(path, n)
