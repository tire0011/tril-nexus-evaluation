"""
Phase 2 consolidation: merge native-core results into evaluation-results.json
and evidence.jsonl, PRESERVING all Phase 1 findings. Updates capability statuses
that Phase 2 resolved (several BLOCKED -> PASS/PARTIAL) and adds new ones.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / 'results'


def load(p):
    return json.load(open(p))


def main():
    res = load(RESULTS / 'evaluation-results.json')
    mem = load(RESULTS / 'phase2_memory.json')
    vm = load(RESULTS / 'phase2_vm.json')
    hlr = load(RESULTS / 'phase2_hlr.json')
    boot = load(RESULTS / 'phase2_engine_boot.json')

    evidence = []
    def ev(**kw):
        evidence.append(kw)

    # ---------- Phase 2 evidence lines ----------
    ev(type='phase2', sub='artifact_scope',
       full_lfs_chain_GiB=37.29, full_lfs_files=32009,
       downloaded_native_core_MiB=156, all_sha256_verified=True,
       note='Downloaded minimal native-core subset, not the full 37 GiB chain (impractical). Every file SHA-256-verified against its LFS pointer oid.')

    # Formal VM
    ev(type='phase2', sub='formal_vm', capability='symbolic_procedure_acquisition',
       cold_abstention=vm['cold_abstention']['mul_3_4_before']['answer'] is None,
       acquisition=vm['acquisition']['acquired_procedures'],
       acquisition_correct=vm['acquisition']['correct'],
       transfer_correct=vm['transfer']['correct'],
       composition_correct=vm['composition']['correct'],
       persistence_correct=vm['persistence']['correct'],
       persistence_fresh_process=vm['persistence']['fresh_process'],
       reuse_no_reacquisition=vm['reuse']['no_reacquisition'],
       counterfactual_abstains=vm['counterfactual_ablation']['abstains_not_fabricates'],
       recovery_gates_abstain=vm['recovery_gates']['both_abstain'],
       negative_controls=vm['negative_controls'],
       vm_matches_baseline=vm['vm_matches_baseline'],
       final_mem_state=vm['final_mem_state'])

    # Memory
    ev(type='phase2', sub='memory', capability='episodic_content_addressed_memory',
       persistence=mem['persistence'],
       retrieval=mem['retrieval'],
       validation_gates=mem['validation_gates'],
       negative_controls=mem['negative_controls'],
       exact_vs_hybrid=mem['exact_vs_hybrid'],
       baseline_exact_dict=mem['baseline_exact_dict'],
       caveat='operates over synthetic bipolar keys, not learned semantic embeddings')

    # HLR core
    ev(type='phase2', sub='hlr_core', capability='learned_compositional_reasoning',
       config=hlr['config'], load_seconds=hlr['load_seconds'],
       checkpoint_hashes=hlr['checkpoint_hashes'],
       expected=hlr['expected'],
       aggregate=hlr['aggregate'],
       propose_verify=hlr['propose_verify'],
       caveat='generalizes over graph topology/task within trained domain (16 symbols, R/S ops); not out-of-domain')

    # Integrity gates
    ev(type='phase2', sub='integrity_gates',
       passing=['4 core checkpoints', '005R6 soft_corrupt', '012R6 premise_verifier', '071R4R13 academy'],
       failing=['015H formal_memory provenance', '015IR2 formal_memory provenance'],
       detail='015H formal_memory recorded 5f6aeefc vs actual e83d71aa; notation recorded a4386f19 vs actual cd7ecb03. 015IR2 formal_memory recorded d71d4a7f vs actual c5c6e3ef. Gate fails closed (correct).',
       engine_booted=boot.get('engine_booted'),
       engine_gates=boot.get('gates'))

    # Dependency finding
    ev(type='phase2', sub='dependency_hygiene',
       undeclared=['spacy (nexus028r13_model)', 'transformers/HuggingFace DeBERTa (nexus028r14_model, nexus036_unified)'],
       import_chain='nexus075r3_core->nexus075r2_core->nexus069_general_causal->...->nexus047_brave_search->nexus045_safe_search->nexus031_research->nexus028r1x_model',
       contradicts=['requirements.txt lists only torch+numpy', 'no-external-LLM invariant (at import level)'],
       clean_core_imports_neither=True,
       note='Clean core (nexus009/010/015g/005r3/005r7/006/008) imports neither spacy nor transformers; contamination isolated to full Engine wrapper. Both lazy (from_pretrained/load inside functions).')

    # ---------- Update / add capabilities ----------
    caps = {c['id']: c for c in res['capabilities']}

    def setcap(cid, **kw):
        if cid in caps:
            caps[cid].update(kw)
        else:
            caps[cid] = dict(id=cid, **kw)

    setcap('hlr_hrl_backbone', status='PARTIAL', executed=True, phase=2,
           evidence='Booted via nexus009.load_models; all 4 checkpoint sha256 gates PASS. On 5 independent graphs: clean 5/5 path+distance; generalizes to novel graph instances within domain.',
           limitations='Generalizes within trained domain (16 symbols A-P, R/S ops) only; architecture hardcoded to that domain. Full Engine wrapper still blocked (see integration).')
    setcap('frontier', status='PARTIAL', executed=True, phase=2,
           evidence='Frontier head boots; route() predicts distance correctly incl UNREACH=16 for unreachable goal (reason=ABSENT) across clean/single/double modes.',
           limitations='Within trained domain; route start = last typed-trace symbol.')
    setcap('native_vm', status='PARTIAL', executed=True, phase=2,
           evidence='015G formal VM fully functional standalone: self_test 17/17; independent fixture shows cold-abstention, acquisition w/ prerequisite discovery, transfer, composition, persistence-across-restart, reuse, counterfactual-abstain, recovery gates, negative controls — all correct vs independent Python answers.',
           limitations='VM mechanism PASS; but loading the owner PRE-ACQUIRED 015H/015IR2 formal memory is BLOCKED by a provenance hash mismatch (summary.json recorded hash != committed data file). Symbolic, not neural.')
    setcap('memory', status='PASS', executed=True, phase=2,
           evidence='nexus010: persistence across process restart (exact 64/64); associative retrieval 64/64 top-1 even at severe noise (32/128 bits+6 flips); all validation gates reject invalid revision/key/tombstone; negative controls (unknown keys score ~0.2 vs known ~1.0, 0 wrong-accepts @ strict threshold); exact-authoritative hybrid protocol. Beats exact-dict baseline on noisy cues (64/64 vs 0/64).',
           limitations='Operates over synthetic bipolar keys (random ±1), not learned semantic embeddings.')
    setcap('counterfactual', status='PARTIAL', executed=True, phase=2,
           evidence='VM counterfactual/ablation: inverted or invalid Selector -> abstain (None), does not fabricate a branch output. HLR ablation -> abstain.',
           limitations='Demonstrated as abstention-on-bad-evidence at VM/HLR level; automated paired-premise counterfactual examiner still not found in runtime path.')
    setcap('learning_online', status='PARTIAL', executed=True, phase=2,
           evidence='Symbolic procedure acquisition demonstrated (VM): cold-abstain -> study() acquires AST definitions w/ recursive prerequisite discovery -> transfer to unseen inputs -> reuse. Knowledge state (mem keys + definition_sha256) traced before/after.',
           limitations='This is SYMBOLIC procedure acquisition (importing AST definitions into content-addressed memory), NOT neural weight/online learning. No gradient updates at inference.')
    setcap('persistence', status='PASS', executed=True, phase=2,
           evidence='Both memory systems persist across a process restart: VM procedure memory (JSON serialize -> fresh subprocess recomputes mul/dub correctly, keys match) and nexus010 journal (save -> fresh-process restore exact 64/64).',
           limitations='Persists acquired symbolic procedures / episodic records; no neural weights are updated online.')
    setcap('transfer', status='PASS', executed=True, phase=2,
           evidence='VM transfer: acquired mul/add applied to unseen inputs (5*6=30, 7+8=15) with zero re-acquisition. HLR core generalizes to novel graph instances (5/5 clean).',
           limitations='Within the trained/symbolic domain; not cross-domain transfer.')
    setcap('integration', status='FAIL', executed=False, phase=2,
           evidence='Full integrated Engine (078) boot BLOCKED by two independent issues: (1) 015H/015IR2 formal-memory PROVENANCE mismatch (summary.json recorded hash != committed data file) — integrity gate fails closed; (2) undeclared heavy deps (spacy + transformers/HuggingFace) in the boot import chain. Lineages remain disjoint (Phase 1).',
           limitations='Not reproducible end-to-end from the public snapshot. Owner local artifacts likely match (summaries generated against them).')

    # new Phase 2 capabilities
    setcap('verification_recovery_core', status='PASS', executed=True, phase=2,
           kind='hybrid (learned verifier + deterministic repair loop)',
           evidence='HLR repair4_learned recovers exact trace from single AND double injected faults (5/5 joint); verifier localizes first_reject correctly; verifier scores correct candidate 8.15 vs negative for wrong. VM abstains on broken Selector.',
           limitations='Within trained domain; repair4_limited (small budget) only partial.')
    setcap('negative_controls_core', status='PASS', executed=True, phase=2,
           kind='deterministic + learned',
           evidence='Unreachable goal -> UNREACH=16 (no fabricated distance); unknown memory keys rejected @ threshold; unknown VM operators -> abstain; unsafe syntax (__import__) rejected.',
           limitations='Domain-bounded.')
    setcap('dependency_hygiene', status='FAIL', executed=True, phase=2,
           kind='architectural/dependency analysis',
           evidence='Full Engine boot import chain pulls undeclared spacy + transformers(HuggingFace DeBERTa) via web-research/chat modules, contradicting requirements.txt (torch+numpy only) and the no-external-LLM claim at import level. Clean core is unaffected.',
           limitations='Dependencies are lazy (not loaded at import); whether used in acquire path untested (boot blocked earlier by provenance gate).')
    setcap('artifact_provenance', status='FAIL', executed=True, phase=2,
           kind='integrity analysis',
           evidence='015H and 015IR2 summary.json recorded memory/notation sha256 do NOT match the committed data files (systemic). Model checkpoints all match. Integrity gates fail closed correctly.',
           limitations='Public snapshot internally inconsistent; full integrated runtime not reproducible from it alone.')

    res['capabilities'] = list(caps.values())
    # recompute status counts
    from collections import Counter
    res['summary_status_counts'] = dict(Counter(c['status'] for c in res['capabilities']))
    res['phase2'] = dict(
        date='2026-12-28',
        scope='native cognitive core (HLR/Frontier/memory/formal-VM/Academy)',
        artifacts_downloaded_MiB=156, full_lfs_chain_GiB=37.29,
        engine_booted=boot.get('engine_booted'),
        headline=('Clean cognitive core (HLR learned reasoning, symbolic formal VM, episodic memory) '
                  'boots with model-checkpoint integrity gates passing and PASSES independent tests for '
                  'reasoning, acquisition, persistence, transfer, composition, counterfactual-abstention, '
                  'verification/recovery and negative controls — within narrow synthetic domains. '
                  'The full integrated Engine boot is BLOCKED by a formal-memory provenance mismatch '
                  '(integrity gate fails closed) and by undeclared spacy/transformers dependencies.'))

    # write back
    with open(RESULTS / 'evaluation-results.json', 'w') as f:
        json.dump(res, f, indent=2, default=str)

    # append evidence (preserve existing)
    with open(RESULTS / 'evidence.jsonl', 'a') as f:
        for e in evidence:
            f.write(json.dumps(e, default=str) + '\n')

    print('capability status counts:', res['summary_status_counts'])
    print('total capabilities:', len(res['capabilities']))
    print('appended', len(evidence), 'phase2 evidence lines')
    print('wrote evaluation-results.json and appended evidence.jsonl')


if __name__ == '__main__':
    main()
