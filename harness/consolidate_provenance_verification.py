"""Task 2 — consolidate provenance-verification outputs into results/provenance-verification.json.

Reads:
  - results/provenance-crlf-diagnosis.json      (diagnosis on pinned commit 91e14de)
  - results/provenance-freshclone-9f7b6c4.json  (correction validation on fresh clone)
Adds the Task-1 audit, the mechanistic root cause, per-artifact classification and the
Engine-readiness assessment, and writes the single consolidated deliverable.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RES = HERE / 'results'

PINNED = '91e14de5a00123b599ab3a6c4228b9351dd6d887'
CORRECTION = '9f7b6c44c44ffafa1aca1590526f924d7aa84767'

diag = json.loads((RES / 'provenance-crlf-diagnosis.json').read_text(encoding='utf-8'))
fresh = json.loads((RES / 'provenance-freshclone-9f7b6c4.json').read_text(encoding='utf-8'))

# index fresh-clone results by artifact
fresh_by = {a['artifact']: a for a in fresh['artifacts']}

artifacts = []
for d in diag['artifacts']:
    art = d['artifact']
    f = fresh_by.get(art, {})
    # final classification
    if d.get('status') == 'BLOCKED' or f.get('status') == 'BLOCKED':
        final = 'BLOCKED'
    elif d.get('crlf_reproduces_recorded') and f.get('status') == 'PASS':
        final = 'PASS'
    elif d.get('crlf_reproduces_recorded'):
        final = 'PASS_CONTENT_INTACT_CORRECTION_PENDING'
    else:
        final = 'FAIL'
    artifacts.append({
        'artifact': art,
        'recorded_sha256': d.get('recorded_sha256'),
        'recorded_hash_source': d.get('recorded_hash_source'),
        'diagnosis_on_pinned_' + PINNED[:7]: {
            'lfs_oid': d.get('lfs_oid'),
            'original_as_stored_sha256': d.get('hashes', {}).get('original_as_stored'),
            'original_equals_lfs_oid': d.get('original_equals_lfs_oid'),
            'crlf_normalized_sha256': d.get('hashes', {}).get('CRLF_normalized'),
            'crlf_reproduces_recorded': d.get('crlf_reproduces_recorded'),
            'byte_stats': d.get('byte_stats'),
            'logical_content': d.get('logical_content'),
            'logical_equal_across_line_endings': d.get('logical_equal_across_line_endings'),
            'raw_byte_gate_would': 'FAIL' if not d.get('original_equals_lfs_oid') == d.get('recorded_sha256') else 'PASS',
            'status': d.get('status'),
        },
        'correction_validation_on_' + CORRECTION[:7]: {
            'workingtree_sha256': f.get('workingtree_sha256'),
            'reproduces_recorded': f.get('status') == 'PASS',
            'byte_stats': f.get('byte_stats'),
            'status': f.get('status'),
        },
        'final_classification': final,
    })

out = {
    'task': 'Task 2 — Independent Provenance Verification (CRLF/LF hypothesis, upstream Issue #8)',
    'evaluated_commit_pinned': PINNED,
    'correction_commit': CORRECTION,
    'correction_commit_subject': fresh.get('head', ''),
    'hypothesis': ('Historical recorded SHA-256 hashes were computed over original Windows CRLF '
                   'bytes; the published Git LFS blobs contain LF-normalized bytes. Converting the '
                   'stored LF bytes back to CRLF reproduces the recorded hashes.'),
    'hypothesis_result': 'CONFIRMED' if all(a['diagnosis_on_pinned_' + PINNED[:7]]['crlf_reproduces_recorded'] for a in artifacts) else 'NOT CONFIRMED',
    'mechanistic_root_cause': {
        'module': 'nexus015c.py',
        'write': "def write(p,x): Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')",
        'write_note': ('Path.write_text uses text mode with newline=None; on Windows this translates '
                       'every \\n to \\r\\n, so the original run wrote CRLF bytes to disk.'),
        'sha': "def sha(p): opens Path(p).open('rb') and hashes the RAW bytes",
        'sha_note': ('sha() hashes raw file bytes, so the recorded hash is the hash of the CRLF bytes '
                     'originally written on Windows.'),
        'read': "def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))",
        'read_note': ('read_text performs universal-newline translation on read, so logical content is '
                      'line-ending agnostic — the data itself was never corrupted.'),
        'gate': "nexus015h.py:149 CHECK(c.sha(mp)==prev['memory_sha256'] and c.sha(np)==prev['notation_sha256'], ...)",
    },
    'task1_audit': {
        'prior_conclusion': ('Task 1 concluded a "stale-provenance packaging bug" (summary.json generated '
                             'from a different local artifact state).'),
        'prior_conclusion_correct': False,
        'corrected_conclusion': ('The mismatch is caused by CRLF->LF line-ending normalization between the '
                                 'original Windows runs and the published LFS blobs. Content is logically '
                                 'intact; only the byte-level line endings differ.'),
        'why_task1_missed_it': [
            ('investigate_provenance.py computed LF/CRLF variants of the Git LFS POINTER TEXT (the '
             'small pointer file), not of the actual artifact CONTENT bytes. No variant of the pointer '
             'text could match the recorded content hash.'),
            ('investigate_provenance2.py tested JSON RE-SERIALIZATION (json.dumps with various '
             'formats), which both changes formatting and emits LF line endings; it never tested simple '
             'line-ending conversion (LF->CRLF) of the actual stored bytes.'),
            ('The decisive operation — sha256(content_bytes.replace(LF, CRLF)) — was never computed in '
             'Task 1. These are three distinct operations: hashing pointer text, JSON reserialization, '
             'and converting the line endings of the actual artifact bytes; only the third reproduces '
             'the recorded hash.'),
        ],
    },
    'correction_validation': {
        'method': ('Separate fresh clone of upstream at correction commit ' + CORRECTION[:7] +
                   ', GIT_LFS_SKIP_SMUDGE=1, then targeted git lfs pull of only the affected artifacts; '
                   'working-tree bytes hashed and compared to the recorded hashes.'),
        'fresh_clone_head': fresh.get('head'),
        'core_autocrlf_on_workstation': fresh.get('core_autocrlf'),
        'all_six_reproduce_recorded': fresh.get('all_reproduce_recorded'),
        'files_changed_by_correction_commit': [
            'A  DOCS/docs/TRAINING_ORDER_PRINCIPLE.md (new documentation)',
            'M  NEXUS-086R1/runs/1797858871160117600/operations.jsonl',
            'M  NEXUS-088/runs/1797871399427487700/transformations.jsonl',
            'M  runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json',
            'M  runs/NEXUS-015H-CURRICULUM-DISCOVERY/notation_map.json',
            'M  runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/formal_memory.json',
            'M  runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/notation_map.json',
        ],
        'no_source_checkpoint_or_manifest_modified': True,
        'new_lfs_oids_equal_recorded_hashes': True,
    },
    'artifacts': artifacts,
    'engine_readiness': {
        'provenance_blocker': 'RESOLVED by correction commit ' + CORRECTION[:7] + ' (independently validated).',
        'remaining_blocker': ('The full integrated Engine (NEXUS-078) had a SECOND, independent blocker from '
                              'Phase 2: undeclared spacy/transformers module-level dependencies '
                              '(ModuleNotFoundError on boot). The provenance correction did not address this.'),
        'ready_for_end_to_end': False,
        'summary': ('The provenance gate can now pass from a fresh clone at ' + CORRECTION[:7] +
                    '. However, full integrated-Engine end-to-end testing is NOT yet ready: the separate '
                    'undeclared spacy/transformers dependency blocker remains and was not part of the '
                    'provenance correction. We no longer need to wait for the provenance correction '
                    '(it is published and validated), but Engine boot additionally requires resolving/'
                    'declaring those dependencies (owner action or a documented install).'),
    },
}

(RES / 'provenance-verification.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
print('wrote', RES / 'provenance-verification.json')
print('hypothesis_result:', out['hypothesis_result'])
print('all-six reproduce (fresh clone):', out['correction_validation']['all_six_reproduce_recorded'])
for a in artifacts:
    print(' ', a['final_classification'], a['artifact'])
