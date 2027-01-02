"""Independent evaluator-side cross-check of TRIL-CJ-1 vectors V01-V12 against
Trail of Bits rfc8785 v0.1.4 (not the upstream serializer)."""
import json, hashlib, sys
import rfc8785

BASE = '<eval-workspace>/phase19/upstream-r2/NEXUS-170-DESIGN-B-R2'
vecs = json.load(open(BASE + '/CANONICALIZATION_VECTORS.json', encoding='utf-8'))['vectors']

def domain_digest(domain, canon_bytes):
    return hashlib.sha256(domain.encode('ascii') + b'\x00' + canon_bytes).hexdigest()

fails = []
for v in vecs:
    vid = v['id']
    if v['kind'] == 'canonicalize':
        raw = v['input_json'].encode('utf-8')
        try:
            canon = rfc8785.dumps(json.loads(raw.decode('utf-8')))
        except Exception as e:
            fails.append(f'{vid}: rfc8785 raised {e!r} but vector expects canonicalize')
            continue
        if canon.decode('utf-8') != v['expected_canonical']:
            fails.append(f'{vid}: canonical mismatch: got {canon!r} want {v["expected_canonical"]!r}')
        if hashlib.sha256(canon).hexdigest() != v['expected_raw_sha256']:
            fails.append(f'{vid}: raw sha256 mismatch')
        for dom, want in v['expected_domain_digests'].items():
            got = domain_digest(dom, canon)
            if got != want:
                fails.append(f'{vid}: domain {dom} mismatch got {got} want {want}')
    elif v['kind'] == 'reject_parse':
        frag = v['expected_error_fragment']
        try:
            rfc8785.dumps(json.loads(v['input_json']))
            fails.append(f'{vid}: rfc8785 ACCEPTED input that must be rejected ({frag})')
        except Exception as e:
            # rfc8785 raises ValueError for NaN/Inf; duplicate keys and unsafe ints may pass rfc8785
            print(f'{vid}: rfc8785 rejected with {type(e).__name__}: {e} (expected fragment {frag})')

print('--- canonicalize vectors:', 'ALL OK' if not fails else '')
for f in fails:
    print('FAIL', f)

# Adversarial extras vs rfc8785 (independent expectations, ECMAScript Number::toString)
extras = [
    ('{"a":0.1}', b'{"a":0.1}'),
    ('{"a":1e21}', b'{"a":1e+21}'),
    ('{"a":1e-7}', b'{"a":1e-7}'),
    ('{"a":123456789012345680}', b'{"a":123456789012345680}'),  # rfc8785 allows; TRIL-CJ-1 rejects >2^53-1
    ('{"\\u00e9":"x"}', '{"é":"x"}'.encode()),
    ('{"\\ud83d\\ude00":"x"}', '{"😀":"x"}'.encode()),
    ('{"b":1,"a":{"d":4,"c":3}}', b'{"a":{"c":3,"d":4},"b":1}'),
    ('{"\\uffff":1,"\\uff00":2}', '{"￿":1,"￀":2}'.encode()),  # BMP high chars order
    ('{"\\ud83d\\ude00":1,"\\ue000":2}', '{"😀":1,"":2}'.encode()),  # astral sorts by UTF-16 units: U+D83D < U+E000
]
print('--- adversarial extras (rfc8785 output):')
for src, want in extras:
    try:
        got = rfc8785.dumps(json.loads(src))
    except Exception as e:
        print(" ", src[:40], "-> rfc8785 rejects:", type(e).__name__); continue
    status = 'OK' if got == want else f'DIFF got {got!r} want {want!r}'
    print(' ', src[:40], '->', status)

# safe-integer boundary checks per TRIL-CJ-1
for n, ok in [(9007199254740991, True), (9007199254740992, False), (-9007199254740991, True), (2**53, False)]:
    print(f'safe-int {n}: {"accept" if ok else "reject"} (TRIL-CJ-1)')
