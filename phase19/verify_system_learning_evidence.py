"""Evidence-only verification of INDEPENDENT-NATIVE-SYSTEM-LEARNING-R1.
Reads results/results.json, evidence/evidence.jsonl, fixtures manifest,
runs/armB_journal.json. Does NOT rerun any experiment."""
import json, hashlib, os, collections

BASE = '<eval-workspace>/experiment/INDEPENDENT-NATIVE-SYSTEM-LEARNING-R1'
res = json.load(open(BASE + '/results/results.json', encoding='utf-8'))
ev = [json.loads(l) for l in open(BASE + '/evidence/evidence.jsonl', encoding='utf-8') if l.strip()]

print('results.json top keys:', list(res.keys())[:20])
print('evidence rows:', len(ev))

def find(d, keys, path=''):
    out = []
    if isinstance(d, dict):
        for k, v in d.items():
            if any(s in k.lower() for s in keys):
                out.append((path + '/' + k, v))
            out += find(v, keys, path + '/' + k)
    elif isinstance(d, list):
        for i, v in enumerate(d[:50]):
            out += find(v, keys, path + '[%d]' % i)
    return out

# holdout counts
for k, v in find(res, ['holdout', 'h1', 'h2', 'h3', 'reload', 'match_inprocess']):
    print(k, '=', str(v)[:120])

# teaching count / seed
for k, v in find(res, ['teach', 'seed', 'budget', '22']):
    print(k, '=', str(v)[:120])
    if k.count('/') > 3:
        break
