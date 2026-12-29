"""Task 3 — from the import-trace JSON, report which files import each third-party
package and compute the shortest import chain from the Engine entry to each."""
import json
import collections
import sys
from pathlib import Path

RES = Path(__file__).resolve().parent.parent / 'results' / 'task3-import-trace.json'
o = json.loads(RES.read_text(encoding='utf-8'))
tp = o['third_party']
graph = o['graph_edges']
top2file = o['local_files']


def norm(p):
    return p.replace('\\', '/')


entry = norm(o['entry'])

# adjacency file -> set(file)
adj = collections.defaultdict(set)
for f, names in graph.items():
    f2 = norm(f)
    for n in names:
        if n.startswith('rel:'):
            continue
        tl = n.split('.')[0]
        tgt = top2file.get(tl)
        if tgt:
            adj[f2].add(norm(tgt))

print('=== files importing each third-party package ===')
for pkg in ['spacy', 'transformers', 'miniaudio', 'numpy']:
    files = tp.get(pkg, {}).get('imported_by', [])
    print(f'--- {pkg} ({len(files)} file(s)) ---')
    for f in files:
        print('   ', norm(f))
    print()

targets = set()
for pkg in ['spacy', 'transformers', 'miniaudio']:
    for f in tp.get(pkg, {}).get('imported_by', []):
        targets.add(norm(f))


def bfs(src, dst):
    q = collections.deque([[src]])
    seen = {src}
    while q:
        path = q.popleft()
        node = path[-1]
        if node == dst:
            return path
        for nb in adj.get(node, ()):
            if nb not in seen:
                seen.add(nb)
                q.append(path + [nb])
    return None


print('=== shortest import chain from Engine entry to each third-party importer ===')
for t in sorted(targets):
    p = bfs(entry, t)
    print('TARGET:', t)
    if p:
        print('   ' + '  ->  '.join(x.split('/')[-1] for x in p))
    else:
        print('   (no local path found)')
    print()
