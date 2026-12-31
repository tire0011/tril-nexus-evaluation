"""Phase 12 B Gate 0 audit: existing derivation-trace / chunking / macro /
memoization / library-rewrite / provenance interfaces in the pinned clone.

Source-scoped (S evidence): greps the pinned read-only clone for the
interface classes named in the Phase 11 proposal Gate 0, restricted to
runnable lineages, and records exact file:line references. Does not modify
any upstream file. Writes gate0_audit.json.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Local evaluation root is supplied via PHASE12_TRIL_SRC (set by
# scripts/15-run-phase12.ps1). Absolute machine paths are redacted from
# committed artifacts.
_SRC_ENV = os.environ.get('PHASE12_TRIL_SRC', '').strip()
if not _SRC_ENV:
    raise SystemExit('set PHASE12_TRIL_SRC to the local pinned TRIL source '
                     'clone (path intentionally not stored in this repo)')
SRC = Path(_SRC_ENV).resolve()

# Runnable lineages inspected in Phase 12 A (plus the formal VM and the root
# Academy modules mapped in Phase 11).
SCOPES = [
    SRC / 'nexus015g.py',
    SRC / 'NEXUS-151',
    SRC / 'NEXUS-149BR1',
    SRC / 'NEXUS-149D',
    SRC / 'NEXUS-149F',
    SRC / 'NEXUS-150',
]
ROOT_ACADEMY = [SRC / name for name in (
    'nexus_academy_learn.py', 'nexus_academy_procedural.py',
    'nexus_academy_compose.py', 'nexus_academy_organize.py',
    'nexus_academy_rules.py', 'nexus_academy_compiler.py') if (SRC / name).exists()]

PATTERNS = {
    'chunk': re.compile(r'chunk', re.I),
    'macro_operator': re.compile(r'macro[-_ ]?op|macrooperator', re.I),
    'memoization': re.compile(r'memoiz|\bcache\b', re.I),
    'derivation_trace': re.compile(r'trace|derivation', re.I),
    'library_rewrite': re.compile(r'rewrite|retract|revise', re.I),
    'persistence': re.compile(r'persist|serializ|save|load|restore', re.I),
    'provenance': re.compile(r'provenance|integrity|sha256|hash', re.I),
}


def scan_file(path, root):
    hits = {name: [] for name in PATTERNS}
    try:
        lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return hits
    for index, line in enumerate(lines, start=1):
        for name, pattern in PATTERNS.items():
            if pattern.search(line):
                hits[name].append('%s:%d: %s' % (
                    path.relative_to(root), index, line.strip()[:110]))
    return hits


def main():
    audit = dict(
        phase='phase12-B-gate0',
        source_clone='<EVAL_ROOT>/repo/tril-nexus-phase11-src (absolute local '
                     'path redacted)',
        source_revision=subprocess.run(
            ['git', '-C', str(SRC), 'rev-parse', 'HEAD'],
            capture_output=True, text=True, timeout=60).stdout.strip(),
        scopes=[str(p.relative_to(SRC)) for p in SCOPES if p.exists()],
        root_academy=[str(p.relative_to(SRC)) for p in ROOT_ACADEMY],
        findings={})

    files = []
    for scope in SCOPES:
        if scope.is_dir():
            files.extend(sorted(scope.glob('*.py')))
        elif scope.is_file():
            files.append(scope)
    files.extend(ROOT_ACADEMY)

    for path in files:
        if not path.exists():
            continue
        rel = str(path.relative_to(SRC))
        hits = scan_file(path, SRC)
        summary = {name: len(refs) for name, refs in hits.items() if refs}
        if summary:
            audit['findings'][rel] = dict(
                counts=summary,
                references={name: refs[:12] for name, refs in hits.items()
                            if refs})

    # Focused classification questions from the Phase 11 Gate 0.
    vm = SRC / 'nexus015g.py'
    vm_text = vm.read_text(encoding='utf-8', errors='replace') if vm.exists() else ''
    audit['gate0_answers'] = {
        'native_execution_trace_interface': {
            'found': 'trace' in vm_text,
            'detail': ('nexus015g.py solver keeps self.trace and self.cache '
                       '(memoization) inside __call__; slot_runtime151 '
                       'execute_bound_stepwise returns a stepwise trace'),
            'evidence': 'S'},
        'chunk_construction_from_verified_trace': {
            'found': False,
            'detail': ('no interface constructs a reusable procedure/chunk '
                       'from a verified trace in the inspected runnable '
                       'lineages; Library.open/import_def import trusted '
                       'source definitions (import is not discovery)'),
            'evidence': 'S'},
        'semantic_equivalence_interface': {
            'found': False,
            'detail': ('no native semantic-equivalence checker for candidate '
                       'procedures found in the runnable lineages; Phase 12 '
                       'arm (a) cross-checks execution against an independent '
                       'evaluator externally'),
            'evidence': 'S'},
        'persistence_interface': {
            'found': True,
            'detail': ('nexus015g Library/serialization and NEXUS lineages '
                       'JSON run artifacts exist; restart persistence was '
                       'verified in earlier phases for specific components '
                       'only'),
            'evidence': 'S/E'},
        'integrity_provenance_gates': {
            'found': True,
            'detail': ('run.py lineage hash checks, module pinning '
                       '(149BR1 assertion), integrity() gates in Engine '
                       'lineage; all left enabled and untouched'),
            'evidence': 'S'},
        'equivalent_mechanism_previously_investigated': {
            'found': True,
            'detail': ('Phase 11 mechanism map classified procedural '
                       'learning/chunking as external_diagnostic_harness; '
                       'Academy LGG induction is external Python; no '
                       'Soar-like native chunk creation verified'),
            'evidence': 'S'},
    }
    audit['classification'] = dict(
        tril_status='missing_in_runnable_interfaces',
        klass='n/a',
        evidence='S',
        note=('Gate 0: no native trace->chunk interface exists in the '
              'runnable lineages inspected at the pinned revision. This is '
              'NOT an architecture-wide absence claim (sparse/LFS-limited '
              'clone; other lineages not executed). A native chunking test '
              'is therefore BLOCKED on interface absence + unavailable '
              'checkpoints; an external prototype would be labeled '
              'external/harness, not native discovery.'))

    out = HERE / 'output' / 'gate0_audit.json'
    out.parent.mkdir(exist_ok=True)
    with open(out, 'w', encoding='utf-8') as handle:
        json.dump(audit, handle, indent=1, ensure_ascii=True, default=str)
    print(json.dumps(audit['gate0_answers'], indent=1)[:2000])
    print('files scanned:', len(audit['findings']))
    print('wrote', out)


if __name__ == '__main__':
    main()
