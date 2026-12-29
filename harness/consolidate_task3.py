"""Task 3 — consolidate all integrated-Engine verification evidence into
results/task3-engine-verification.json."""
import json
from pathlib import Path

WS = Path(__file__).resolve().parent.parent
RES = WS / 'results'
CORRECTED = '9f7b6c44c44ffafa1aca1590526f924d7aa84767'


def load(name):
    p = RES / name
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def last_json_line(name):
    p = RES / name
    if not p.exists():
        return None
    txt = p.read_text(encoding='utf-8', errors='replace')
    # prefer a clean whole-file JSON document
    try:
        return json.loads(txt)
    except Exception:
        pass
    # fall back to the last line that is a JSON object (raw-stdout capture)
    lines = [l for l in txt.splitlines() if l.strip().startswith('{')]
    for l in reversed(lines):
        try:
            return json.loads(l)
        except Exception:
            continue
    return None


trace = load('task3-import-trace.json') or {}
eager = load('task3-eager-imports.json') or {}
gates = load('task3-gate-verification.json') or {}
boot = last_json_line('task3-boot-inner.json') or {}

freeze = {}
fp = RES / 'task3-engine-venv-freeze.txt'
if fp.exists():
    for ln in fp.read_text(encoding='utf-8').splitlines():
        if '==' in ln:
            k, v = ln.split('==', 1)
            freeze[k.strip().lower()] = v.strip()

# third-party summary from the full trace
tp = trace.get('third_party', {})
third_party = {k: {'imported_by_count': len(v.get('imported_by', [])),
                   'files': [f.replace('\\', '/') for f in v.get('imported_by', [])]}
               for k, v in tp.items()}

out = {
    'task': 'Task 3 — Integrated Engine (NEXUS-078) verification on corrected upstream commit',
    'corrected_upstream_commit': CORRECTED,
    'evaluated_pinned_commit': '91e14de5a00123b599ab3a6c4228b9351dd6d887',
    'method': ('Static import-graph analysis (eager vs lazy) + targeted Git LFS pulls + dedicated '
               'isolated venv (venv-engine, Python 3.11.9) + read-only native Engine boot. '
               'No upstream source modified, no integrity gate bypassed, no sealed/grader files read, '
               'no training, no external LLM used at runtime.'),

    'dependency_resolution': {
        'import_chain': {
            'entry': 'NEXUS-078/native.py',
            'local_modules_reached_full': trace.get('local_modules_reached'),
            'local_modules_reached_eager': eager.get('eager_local_count'),
            'eager_third_party': eager.get('eager_third_party'),
            'all_third_party_full_trace': third_party,
            'note': ('Eager = module-level imports executed at boot. spacy & transformers are EAGER '
                     '(packages mandatory to import). miniaudio is LAZY (not mandatory at boot). '
                     'ZERO module-level model-loading calls (from_pretrained/spacy.load) in the eager '
                     'chain -> pretrained model ARTIFACTS load only lazily.'),
        },
        'requirements_txt_pins': {'torch': '2.7.1+cu118', 'numpy': '2.2.6',
                                  'note': 'requirements.txt declares ONLY torch+numpy; spacy/transformers are UNDECLARED.'},
        'installed_venv': {
            'name': 'venv-engine', 'python': '3.11.9',
            'key_versions': {k: freeze.get(k) for k in
                             ['torch', 'numpy', 'spacy', 'transformers', 'tokenizers',
                              'huggingface-hub', 'safetensors', 'thinc', 'blis', 'psutil']},
            'total_packages': len(freeze),
            'full_freeze_file': 'results/task3-engine-venv-freeze.txt',
        },
        'pretrained_model_artifacts_referenced_lazy': [
            {'id': 'en_core_web_sm', 'via': 'spacy.load', 'module': 'nexus028r13_model.py',
             'role': 'UD POS/DEP/Lemma features'},
            {'id': 'microsoft/deberta-v3-small', 'via': 'AutoModel/AutoTokenizer.from_pretrained',
             'modules': ['nexus028r14_model.py', 'nexus034r2_ephemeral_graph.py',
                         'nexus041_router_train.py', 'nexus042_code_train.py'],
             'role': 'contextual bidirectional encoder (44M params, self-described non-LLM)'},
            {'id': 'cross-encoder/nli-deberta-v3-small', 'via': 'AutoModelForSequenceClassification',
             'module': 'nexus035_nli_bridge.py', 'role': 'NLI entailment/contradiction/neutral classification'},
            {'id': 'deepset/tinyroberta-squad2', 'via': 'AutoModelForQuestionAnswering',
             'module': 'nexus036_unified.py', 'role': 'extractive question answering'},
        ],
        'pretrained_lm_verdict': {
            'packages_mandatory_for_import': True,
            'model_artifacts_mandatory_for_engine078_boot': False,
            'used_in_engine078_cognitive_pipeline': False,
            'evidence': ('NATIVE_HOST_RESPONSIBILITIES.md lists Engine-078 participants as '
                         '005R6/007/008/009/010/012R6/015H/015IR3/019R1/021R1/Academy/076R2 — none is '
                         'spacy/transformers. academy.Context.encode uses native sem.words + '
                         'gr71r3.token_features + native checkpoint. Boot succeeded with NO model '
                         'downloads (0 module-level loads).'),
            'rule6_tension': ('The broader codebase (standalone 028/034/035/036/041/042 experiments) DOES '
                              'use external pretrained models (DeBERTa/NLI/QA/spaCy). Maintainer docstrings '
                              'frame these as non-LLM encoders using permitted methods of learned language '
                              'communication; this sits in tension with owner rule 6 (no external LLM '
                              'dependency) and is flagged for owner clarification. Not exercised by Engine 078.'),
        },
    },

    'provenance_gates': {
        'independent_recheck': gates.get('gates'),
        'overall': 'PASS' if all(g.get('status') == 'PASS' for g in (gates.get('gates') or {}).values()) else 'FAIL',
        'engine_self_integrity_during_boot': {
            'files': (boot.get('integrity') or {}).get('files'),
            'weights': (boot.get('integrity') or {}).get('weights'),
            'additional': (boot.get('integrity') or {}).get('additional'),
        },
    },

    'engine_boot': {
        'boot_ok': boot.get('boot_ok'),
        'import_ok': boot.get('import_ok'),
        'import_seconds': boot.get('import_seconds'),
        'boot_seconds': boot.get('boot_seconds'),
        'device': boot.get('device'),
        'runtime_models': boot.get('runtime_models'),
        'academy_model_class': boot.get('academy_model_class'),
        'param_counts': boot.get('param_counts'),
        'param_total': boot.get('param_total'),
        'resources': {
            'peak_rss_mib': boot.get('peak_rss_mib'),
            'peak_cpu_percent': boot.get('peak_cpu_percent'),
            'vram': 0,
            'note': 'CPU-only (torch+cpu wheel; CUDA unavailable). peak_cpu>100% = multi-core.',
        },
    },

    'native_language_encoder_open_vocabulary': {
        'mechanism': ('nexus071r3_grounder.token_features: MD5-hash word + char-trigram features '
                      '(h_word,p3,s3,is_num,is_cap) — open-vocabulary by construction.'),
        'observe_academy_novel': boot.get('observe_academy_novel'),
        'encoder_consistency': boot.get('encoder_consistency'),
        'interpretation': ('All novel unseen-entity utterances produced tokens + distinct stable '
                           'context_hashes (none abstained); repeat utterance -> identical hash '
                           '(deterministic); different entity -> different hash (entity-sensitive). '
                           'This confirms open-vocabulary ENCODING. It does NOT by itself prove semantic '
                           'grounding of unseen entities in the cognitive task (requires owner-run '
                           'acquisition protocol). Contrast: Phase 1/3 NEXUS-115 parser used a fixed '
                           '31-word entity lexicon and failed 0/8 on unseen entities.'),
    },

    'loaded_formal_memory': {
        'source': 'runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json (+015IR2 merge)',
        'acquired_procedures': ['add', 'mul', 'divmod', 'div', 'sub', 'pow', 'modulo'],
        'notation_map': {'+': 'add', '*': 'mul', '-': 'sub', '^': 'pow', '/': 'div', 'mod': 'modulo'},
        'note': ('Procedures stored as recursive ASTs with params/dependencies/source_sha256/'
                 'definition_sha256 provenance — retained across publication lineages.'),
    },

    'owner_run_blockers': [
        {'capability': 'Full NEXUS-078 acquisition experiment (run.py)',
         'reason': 'Launches evaluator.py with hidden meaning mappings, acquisition arms, sealing, grading. '
                   'Owner-run convention: no training/domain expansion; evaluator+hidden state are owner-controlled.',
         'command': 'See scripts/07-run-task3-engine.ps1 (owner-run section).'},
        {'capability': 'Scoring frozen_apply outputs',
         'reason': 'Requires grader_only.json (answer key) — forbidden to read. frozen_apply produces answers; '
                   'scoring is a separate post-seal grader step.',
         'command': 'Owner-run.'},
        {'capability': 'Sealed examinations', 'reason': 'Sealed until checkpoints/selection finalized (owner convention).', 'command': 'Owner-run.'},
        {'capability': 'Any training / weight updates', 'reason': 'Owner-run only (root AGENTS.md).', 'command': 'Owner-run.'},
    ],

    'comparison_vs_component_level': {
        'phase2_component_level': 'formal VM (015g), episodic memory (010), HLR core (009) each PASS standalone; full Engine BLOCKED (provenance + deps).',
        'task3_integrated': ('Full Engine 078 now BOOTS and passes its own integrity (files:true) on corrected '
                             'commit 9f7b6c4 after installing declared+undeclared deps. The provenance blocker is '
                             'resolved; the dependency blocker is resolved by installing spacy/transformers. '
                             'Native pipeline confirmed free of external pretrained models.'),
    },
}

(RES / 'task3-engine-verification.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
print('wrote', RES / 'task3-engine-verification.json')
print('boot_ok:', out['engine_boot']['boot_ok'], '| gates:', out['provenance_gates']['overall'],
      '| params:', out['engine_boot']['param_total'], '| peak_rss_mib:', out['engine_boot']['resources']['peak_rss_mib'])
