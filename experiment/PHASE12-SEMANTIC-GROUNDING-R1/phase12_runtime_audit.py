"""Phase 12 A1 runtime interface audit (read-only, pinned revision).

Audits the actual per-answer runtime interfaces and semantic certification
in the latest TRIL lineage (pinned clone), records artifact availability
(LFS pointers), module pinning, selfchecks, and guard behavior probes.
Writes runtime_audit.json. Does not modify any upstream file.
"""

from hashlib import sha256
import json
import os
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

_ORDER = [str(SRC / 'NEXUS-151'), str(SRC / 'NEXUS-149BR1'),
          str(SRC / 'NEXUS-149D'), str(SRC / 'NEXUS-149F')]
for _entry in reversed(_ORDER):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_ORDER):
    sys.path.insert(0, _entry)
sys.path = [p for p in sys.path
            if not p.replace('\\', '/').endswith('NEXUS-149B')]

import math_runtime149b as math_rt
import quantities151 as q151
import slot_runtime151 as slot_runtime
import active_abstention149d as active_d
import verification149f as verify149f


def file_sha256(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def is_lfs_pointer(path):
    try:
        head = Path(path).read_bytes()[:200]
    except OSError:
        return None
    return head.startswith(b'version https://git-lfs.github.com/spec/v1')


def git_rev(path):
    try:
        out = subprocess.run(['git', '-C', str(path), 'rev-parse', 'HEAD'],
                             capture_output=True, text=True, timeout=60)
        return out.stdout.strip()
    except Exception as exc:
        return 'ERROR: %s' % exc


def git_clean(path):
    try:
        out = subprocess.run(['git', '-C', str(path), 'status', '--porcelain'],
                             capture_output=True, text=True, timeout=60)
        return out.stdout.strip() == ''
    except Exception as exc:
        return 'ERROR: %s' % exc


def main():
    audit = dict(
        phase='phase12-A1-runtime-audit',
        source_clone='<EVAL_ROOT>/repo/tril-nexus-phase11-src (absolute local '
                     'path redacted)',
        source_revision=git_rev(SRC),
        source_clean=git_clean(SRC),
        modules={},
        selfchecks={},
        artifact_availability={},
        guard_probes={},
        certification_path={},
        classifications={})

    # --- module inventory + hashes + pinning (paths recorded relative to
    # the pinned clone; absolute local paths are redacted)
    for name, module in (('quantities151', q151),
                         ('slot_runtime151', slot_runtime),
                         ('math_runtime149b', math_rt),
                         ('active_abstention149d', active_d),
                         ('verification149f', verify149f)):
        path = Path(module.__file__).resolve()
        audit['modules'][name] = dict(
            path=str(path.relative_to(SRC)), sha256=file_sha256(path),
            parent_dir=path.parent.name)
    audit['module_pinning'] = dict(
        math_runtime149b_parent=Path(math_rt.__file__).resolve().parent.name,
        pinned_ok=(Path(math_rt.__file__).resolve().parent.name
                   == 'NEXUS-149BR1'),
        note=('upstream NEXUS-151/run.py explicitly excludes NEXUS-149B '
              'and asserts math_runtime149b loads from NEXUS-149BR1; '
              'NEXUS-149B/math_runtime149b.py rejects bare numeric leaves '
              'while 149BR1 accepts them'))

    # --- selfchecks of the runnable modules
    audit['selfchecks']['quantities151'] = q151.selfcheck()
    audit['selfchecks']['slot_runtime151'] = slot_runtime.selfcheck()

    # --- artifact availability (LFS pointer scan)
    runs_dir = SRC / 'NEXUS-151' / 'runs' / 'slot-v1'
    artifacts = {}
    if runs_dir.is_dir():
        for path in sorted(runs_dir.rglob('*')):
            if path.is_file():
                rel = str(path.relative_to(SRC))
                artifacts[rel] = dict(
                    lfs_pointer=is_lfs_pointer(path),
                    size=path.stat().st_size)
    audit['artifact_availability']['NEXUS-151/runs/slot-v1'] = artifacts
    checkpoint = runs_dir / 'models' / 'slot151.pt'
    audit['artifact_availability']['neural_checkpoint'] = dict(
        path=str(checkpoint.relative_to(SRC)) if checkpoint.exists() else None,
        lfs_pointer=is_lfs_pointer(checkpoint) if checkpoint.exists() else None,
        available=bool(checkpoint.exists()
                       and not is_lfs_pointer(checkpoint)),
        classification=('BLOCKED/UNKNOWN: trained slot-model checkpoint is '
                        'an unfetched Git LFS pointer; neural candidate '
                        'generation cannot be executed locally'))

    # --- guard behavior probes (legitimate observations only)
    audit['guard_probes']['conflict_digits'] = verify149f.detect_conflict(
        'Ada has 5 crayons. Ada has 7 crayons. How many crayons does Ada have?')
    audit['guard_probes']['conflict_words'] = verify149f.detect_conflict(
        'Ada has five crayons. Ada has seven crayons.')
    audit['guard_probes']['conflict_both'] = verify149f.detect_conflict(
        'Ada has both 5 and 7 crayons.')
    audit['guard_probes']['clean_case'] = verify149f.detect_conflict(
        'Ada has 5 crayons and receives 3 more. How many now?')
    audit['guard_probes']['abstention_missing_quantities'] = \
        active_d.diagnose(dict(status='abstained', detail='missing_quantities',
                               question='x', executed=False))['abstention_kind']
    audit['guard_probes']['slot_diagnosis_active'] = \
        slot_runtime.diagnose_slot_failure(['slot_out_of_range:2'])[
            'abstention_kind']

    # --- certification path (source-scoped, from direct inspection)
    audit['certification_path'] = dict(
        per_answer_entry='NEXUS-151/slotmodel151.py evaluate_rows_slot',
        guards=['empty input', 'verification149f.detect_conflict',
                'no extracted quantities'],
        candidate_generation=('charmodel150 beam search over the trained '
                              'char-encoder/slot-decoder (NEURAL; '
                              'checkpoint unavailable locally)'),
        verification_predicates=[
            'covered whole-program signature (memorization gate: signature '
            'must appear in train+dev rows; run.py:421)',
            'slot range (slot < len(quantities))',
            '>=2 distinct slots',
            'fraction invariants (whole match; 0<p<q)',
            'stepwise execution with rollback',
            'native arithmetic cross-check (math_runtime149b.execute)'],
        acceptance=('verification ok AND execution ok AND native agreement '
                    'AND confidence >= calibrated threshold (0.8)'),
        semantic_role_predicates='NONE in the runnable interface '
                                 '(no entity/role/relation/unit grounding '
                                 'predicate in verify_slot_program)',
        abstention=('slot_runtime151.diagnose_slot_failure / '
                    'active_abstention149d.diagnose: active/passive '
                    'taxonomy from runtime failure cues only, '
                    'fail_closed_no_answer_generation'),
        related_lineage_note=('NEXUS-149F verification149f.verify_program '
                              'has a stronger quantity_coverage_mismatch '
                              'predicate (Counter question numbers == '
                              'program quantities) that NEXUS-151 '
                              'slot_runtime151 deliberately does not use '
                              '(unused distractor quantities allowed)'))

    # --- classifications (dual taxonomy: capability x provenance)
    audit['classifications'] = {
        'neural_candidate_generation': dict(
            tril_status='not_independently_verifiable',
            klass='learned_neural', evidence='S/NV',
            note='checkpoint is an LFS pointer; arm BLOCKED/UNKNOWN'),
        'structural_verification': dict(
            tril_status='already_implemented_natively',
            klass='external_deterministic_python_in_lineage_runtime',
            evidence='S/E', note='executed locally via selfchecks + arms'),
        'stepwise_execution_and_native_crosscheck': dict(
            tril_status='already_implemented_natively',
            klass='external_deterministic_python_in_lineage_runtime',
            evidence='S/E'),
        'conflict_guard': dict(
            tril_status='already_implemented_natively',
            klass='external_deterministic_python_in_lineage_runtime',
            evidence='S/E', note='detect_conflict probes executed'),
        'active_abstention_diagnosis': dict(
            tril_status='already_implemented_natively',
            klass='external_deterministic_python_in_lineage_runtime',
            evidence='S/E'),
        'semantic_role_grounding_predicate': dict(
            tril_status='missing_in_runnable_interface',
            klass='n/a', evidence='S',
            note=('absent in the NEXUS-151 per-answer interface; NOT an '
                  'architecture-wide absence claim (other lineages such '
                  'as NEXUS-149F carry stronger coverage predicates)')),
        'confidence_threshold_calibration': dict(
            tril_status='not_independently_verifiable',
            klass='learned_neural', evidence='S/NV',
            note='requires the unavailable checkpoint and dev curves')}

    out = HERE / 'output' / 'runtime_audit.json'
    out.parent.mkdir(exist_ok=True)
    with open(out, 'w', encoding='utf-8') as handle:
        json.dump(audit, handle, indent=1, ensure_ascii=True, default=str)
    print(json.dumps(dict(
        source_revision=audit['source_revision'],
        source_clean=audit['source_clean'],
        selfchecks={k: v.get('all_ok') for k, v
                    in audit['selfchecks'].items()},
        checkpoint_available=audit['artifact_availability']
        ['neural_checkpoint']['available'],
        n_artifacts_scanned=len(artifacts)), indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
