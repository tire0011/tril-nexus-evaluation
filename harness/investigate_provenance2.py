"""Task 1 (part 2) — test whether the recorded summary hashes correspond to a
RE-SERIALIZATION of the same logical JSON content (formatting artifact) rather
than different content or LFS pointer text."""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'


def H(b):
    return hashlib.sha256(b).hexdigest()


def variants(obj):
    """Different json.dumps serializations of the same logical object."""
    return {
        'indent2_ensure_ascii_False': json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False),
        'indent2_default': json.dumps(obj, indent=2),
        'compact_default': json.dumps(obj),
        'compact_separators': json.dumps(obj, separators=(',', ':')),
        'sortkeys_indent2': json.dumps(obj, sort_keys=True, indent=2),
        'indent2_utf8_BOM': json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False),
    }


def main():
    for d in ['NEXUS-015H-CURRICULUM-DISCOVERY', 'NEXUS-015IR2-PERSISTENT-INVESTIGATION']:
        base = REPO / 'runs' / d
        sr = json.loads((base / 'summary.json').read_text(encoding='utf-8-sig'))
        print('================', d, '================')
        for fn, k in [('formal_memory.json', 'memory_sha256'),
                      ('notation_map.json', 'notation_sha256')]:
            p = base / fn
            raw = p.read_bytes()
            recorded = sr.get(k)
            print(f'  --- {fn} ---  recorded={recorded[:20]}...')
            print(f'    actual file bytes hash      : {H(raw)[:20]}...')
            # try parsing with utf-8-sig (as the gate does) and re-serialize
            for enc in ('utf-8-sig', 'utf-8'):
                try:
                    obj = json.loads(raw.decode(enc))
                except Exception as e:
                    print(f'    parse {enc} failed: {e}')
                    continue
                for name, s in variants(obj).items():
                    for suffix, label in (('', ''), ('\n', '+trailingNL')):
                        b = (s + suffix).encode('utf-8')
                        h = H(b)
                        if h == recorded:
                            print(f'    *** MATCH! recorded == {name}{label} ({enc}) ***')
            print('    (no match printed above => recorded hash is NOT a re-serialization of this content)')


if __name__ == '__main__':
    main()
