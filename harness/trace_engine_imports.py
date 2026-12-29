"""Task 3 — trace the complete transitive import graph of the Engine (NEXUS-078),
starting from NEXUS-078/native.py, and flag every third-party (non-stdlib, non-local)
dependency and the exact module/file where each enters.

Read-only static analysis; does not import or execute any upstream module.
"""
import ast
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else \
    Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus-fresh-9f7b6c4'
ENTRY = REPO / 'NEXUS-078' / 'native.py'

# stdlib module names (Python 3.11) — treat as non-third-party
STDLIB = set(sys.stdlib_module_names)

# known third-party top-level packages to flag
THIRD_PARTY_HINTS = {
    'torch', 'numpy', 'spacy', 'transformers', 'tokenizers', 'huggingface_hub',
    'safetensors', 'regex', 'requests', 'tqdm', 'filelock', 'packaging', 'typing_extensions',
    'sympy', 'networkx', 'jinja2', 'markupsafe', 'fsspec', 'pyyaml', 'yaml',
}


def local_module_file(name, from_file):
    """Resolve a local module name to a file path, or None if not local."""
    parts = name.split('.')
    # candidate 1: repo-root top-level module  e.g. nexus010 -> <repo>/nexus010.py
    cand = REPO / (parts[0] + '.py')
    if cand.is_file() and len(parts) == 1:
        return cand
    # candidate 2: package  e.g. nexus.checkpoint -> <repo>/nexus/checkpoint.py or nexus/checkpoint/__init__.py
    pkg = REPO.joinpath(*parts)
    if pkg.with_suffix('.py').is_file():
        return pkg.with_suffix('.py')
    if (pkg / '__init__.py').is_file():
        return pkg / '__init__.py'
    # candidate 3: relative to the importing file's directory (same dir module)
    sib = from_file.parent / (parts[0] + '.py')
    if sib.is_file() and len(parts) == 1:
        return sib
    # candidate 4: NEXUS-078 dir modules
    nib = REPO / 'NEXUS-078' / (parts[0] + '.py')
    if nib.is_file() and len(parts) == 1:
        return nib
    return None


def parse_imports(path):
    """Return list of (module_name, is_from) imported by the file."""
    try:
        tree = ast.parse(path.read_text(encoding='utf-8', errors='replace'))
    except Exception as e:
        return [], f'parse-error: {e}'
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                out.append((a.name, False))
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                # relative import; resolve against package
                base = path.parent
                mod = node.module or ''
                out.append((('rel:' + ('.' * node.level) + mod), True))
            else:
                out.append((node.module or '', True))
    return out, None


def top_level(name):
    if name.startswith('rel:'):
        return name
    return name.split('.')[0]


def main():
    graph = {}          # file -> list of imported module names
    third_party = {}    # top-level pkg -> set of files that import it
    local_files = {}    # module top name -> file
    errors = {}
    visited = set()
    stack = [ENTRY]
    while stack:
        f = stack.pop()
        if f in visited:
            continue
        visited.add(f)
        imports, err = parse_imports(f)
        if err:
            errors[str(f)] = err
        graph[str(f.relative_to(REPO))] = [m for m, _ in imports]
        for name, _ in imports:
            tl = top_level(name)
            if name.startswith('rel:'):
                continue
            lf = local_module_file(name, f)
            if lf is not None:
                local_files[tl] = str(lf.relative_to(REPO))
                if lf not in visited:
                    stack.append(lf)
            else:
                # not local -> third-party or stdlib
                if tl in STDLIB:
                    continue
                third_party.setdefault(tl, set()).add(str(f.relative_to(REPO)))

    # classify third-party
    tp_report = {}
    for pkg, files in sorted(third_party.items()):
        tp_report[pkg] = {
            'flagged_hint': pkg in THIRD_PARTY_HINTS,
            'imported_by': sorted(files),
        }

    out = {
        'repo': str(REPO),
        'entry': str(ENTRY.relative_to(REPO)),
        'local_modules_reached': len([f for f in visited]),
        'local_files': local_files,
        'third_party': tp_report,
        'errors': errors,
        'graph_edges': {k: v for k, v in graph.items()},
    }
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
