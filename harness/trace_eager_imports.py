"""Task 3 — trace only EAGER (module-level) imports of the Engine, to determine which
third-party packages are mandatory merely to IMPORT/boot the Engine (vs lazy imports
that only execute when a function is called).

Module-level = Import/ImportFrom nodes that are direct children of the Module, or inside
top-level if/try/except blocks (not inside any FunctionDef/AsyncFunctionDef/ClassDef).
"""
import ast
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else \
    Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus-fresh-9f7b6c4'
ENTRY = REPO / 'NEXUS-078' / 'native.py'
STDLIB = set(sys.stdlib_module_names)


def local_module_file(name, from_file):
    parts = name.split('.')
    cand = REPO / (parts[0] + '.py')
    if cand.is_file() and len(parts) == 1:
        return cand
    pkg = REPO.joinpath(*parts)
    if pkg.with_suffix('.py').is_file():
        return pkg.with_suffix('.py')
    if (pkg / '__init__.py').is_file():
        return pkg / '__init__.py'
    sib = from_file.parent / (parts[0] + '.py')
    if sib.is_file() and len(parts) == 1:
        return sib
    nib = REPO / 'NEXUS-078' / (parts[0] + '.py')
    if nib.is_file() and len(parts) == 1:
        return nib
    return None


def eager_imports(path):
    """Imports executed at module import time (top-level statements only)."""
    tree = ast.parse(path.read_text(encoding='utf-8', errors='replace'))
    out = []

    def visit_topLevel(stmts):
        for node in stmts:
            if isinstance(node, ast.Import):
                for a in node.names:
                    out.append(a.name)
            elif isinstance(node, ast.ImportFrom):
                if not (node.level and node.level > 0):
                    out.append(node.module or '')
            elif isinstance(node, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
                # top-level control flow still executes at import time; recurse into bodies
                for attr in ('body', 'orelse', 'finalbody'):
                    if hasattr(node, attr):
                        visit_topLevel(getattr(node, attr))
                if isinstance(node, ast.Try):
                    for h in node.handlers:
                        visit_topLevel(h.body)
            # FunctionDef/ClassDef bodies are NOT executed at import -> skip
    visit_topLevel(tree.body)
    return out


def main():
    third_party = {}
    visited = set()
    stack = [ENTRY]
    eager_edges = {}
    while stack:
        f = stack.pop()
        if f in visited:
            continue
        visited.add(f)
        try:
            imps = eager_imports(f)
        except Exception as e:
            imps = []
        eager_edges[str(f.relative_to(REPO))] = imps
        for name in imps:
            if not name or name.startswith('rel:'):
                continue
            tl = name.split('.')[0]
            lf = local_module_file(name, f)
            if lf is not None:
                if lf not in visited:
                    stack.append(lf)
            else:
                if tl in STDLIB:
                    continue
                third_party.setdefault(tl, set()).add(str(f.relative_to(REPO)))

    print('EAGER (module-level) third-party imports reachable at Engine boot:')
    for pkg, files in sorted(third_party.items()):
        print(f'  {pkg:20s} <- {sorted(files)}')
    print()
    print('total local modules reached via EAGER imports:', len(visited))
    out = {
        'entry': str(ENTRY.relative_to(REPO)),
        'eager_third_party': {k: sorted(v) for k, v in third_party.items()},
        'eager_local_count': len(visited),
        'eager_edges': eager_edges,
    }
    (Path(__file__).resolve().parent.parent / 'results' / 'task3-eager-imports.json').write_text(
        json.dumps(out, indent=2), encoding='utf-8')
    print('wrote results/task3-eager-imports.json')


if __name__ == '__main__':
    main()
