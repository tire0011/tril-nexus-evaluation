"""Shared, source-scoped Phase 11 mechanism classifications.

S = direct source inspection; E = independent execution in this or an earlier phase;
M = maintainer/upstream-authored claim; NV = not independently verifiable from available
artifacts.  A source classification is never treated as proof of runtime behavior.
"""

TRIL_REV = "d4a53b14714d93a7deb8ae14088c5ec6c57d5215"
PHASE10_REV = "06fea2940a991c0231ee3426b346e583097cd8bc"

MECHANISMS = [
    {
        "mechanism": "Language encoding and semantic grounding",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/E/M/NV",
        "source_refs": ["upstream:NEXUS-078/native.py:32-45,81-158", "upstream:nexus_academy_learn.py:120-141", "upstream:DOCS/docs/CURRENT_ARCHITECTURE.md:20-55"],
        "finding": "Frozen learned encoders and Academy bindings exist; Engine uses Academy diagnostically. Prior encoding-level execution does not establish current open-domain semantic grounding.",
        "runtime": "Current integrated behavior not rerun; checkpoints and LFS run artifacts are unavailable in the sparse source clone.",
    },
    {
        "mechanism": "Evidence extraction",
        "tril_status": "external_diagnostic_harness",
        "class": "external_deterministic",
        "evidence": "S/M/NV",
        "source_refs": ["upstream:DOCS/docs/CURRENT_ARCHITECTURE.md:11-18,51-55", "upstream:NEXUS-141/induce141.py:1-155", "upstream:NEXUS-142/progressive142.py:1-142"],
        "finding": "Structured observations and hypothesis/evidence updates are owned by external capability code; unconstrained natural-conversation extraction is not demonstrated.",
        "runtime": "No independent current-runtime extraction evaluation; do not infer absence in every other lineage.",
    },
    {
        "mechanism": "Hypothesis generation and enumeration",
        "tril_status": "external_diagnostic_harness",
        "class": "hybrid",
        "evidence": "S/M/NV",
        "source_refs": ["upstream:nexus_academy_procedural.py:35-98", "upstream:NEXUS-141/induce141.py:26-91", "upstream:NEXUS-078/native.py:160-206"],
        "finding": "Bounded LGG/rule induction and fixed-catalog proposal mechanisms exist, but the inspected Academy induction and executor are external Python. Open-ended native induction remains undemonstrated, not proven absent everywhere.",
        "runtime": "NEXUS-141 has an IMPLEMENTED_NOT_RUN report and a conflicting diagnostic narrative; no independent execution.",
    },
    {
        "mechanism": "Hypothesis selection",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/E/M/NV",
        "source_refs": ["upstream:NEXUS-078/native.py:169-179", "upstream:NEXUS-128R1/selector128r1.py:1-90", "upstream:nexus_academy_organize.py:87-113"],
        "finding": "Frozen HLR/HRL reachability or semantic scoring is invoked with external graph construction, shortlists, uniqueness rules and readout. NEXUS-125's external encoding must not be generalized to 126-128.",
        "runtime": "Prior Phase 7A evidence is reachability-specific; current candidate-local selection artifacts are LFS pointers and NEXUS-128R1's own report is FAIL.",
    },
    {
        "mechanism": "Planning and scheduling",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/M/NV",
        "source_refs": ["upstream:NEXUS-078/native.py:21-28,169-202", "upstream:NEXUS-142/progressive142.py:18-22,188-209", "upstream:NEXUS-150/planner150.py:32-75"],
        "finding": "A fixed operation DAG and external schedulers coexist with HRL invocation that only schedules operations in the NEXUS-142R2 arm; goal content remains external.",
        "runtime": "No current end-to-end planning run; a deterministic-Python docstring claiming '100% native' is a maintainer claim, not independent classification.",
    },
    {
        "mechanism": "Verification",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/E/M/NV",
        "source_refs": ["upstream:NEXUS-078/native.py:181-206", "upstream:nexus_academy_procedural.py:190-221", "upstream:NEXUS-151A/runs/audit-v1/REPORT.md:40-58"],
        "finding": "Native symbolic replay/checks, frozen neural verifiers and external Python comparisons are separate responsibilities. Structural/executable validity is not necessarily semantic justification.",
        "runtime": "Prior component tests do not verify every current pipeline; NEXUS-151A is a maintainer audit, not independent execution.",
    },
    {
        "mechanism": "Memory management and persistence",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/E/M/NV",
        "source_refs": ["upstream:NEXUS-078/native.py:12,164,199-203,208-217", "upstream:nexus_academy_organize.py:71-76,157-164,203", "upstream:NEXUS-141/induce141.py:119-135"],
        "finding": "Journal/Record and formal AST storage are native symbolic; numeric Index retrieval, JSON study memory and external journals are deterministic/host mechanisms. Full pipelines may invoke frozen learned models.",
        "runtime": "Source presence does not prove current restart persistence or retrieval accuracy; earlier persistence results are interface-specific.",
    },
    {
        "mechanism": "Competency acquisition and composition",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/E/M/NV",
        "source_refs": ["upstream:NEXUS-078/native.py:21-28,160-206", "upstream:nexus_academy_compose.py:11-61", "upstream:nexus_academy_compiler.py:239-279"],
        "finding": "Engine acquisition is a bounded two-port association with a fixed CATALOG, not arbitrary program synthesis. Academy composition is explicit external rule/fact composition.",
        "runtime": "No current acquisition run; importing or executing a supplied competency is not autonomous discovery.",
    },
    {
        "mechanism": "Learning-objective formulation",
        "tril_status": "not_independently_verifiable",
        "class": "hybrid",
        "evidence": "S/M/NV",
        "source_refs": ["upstream:DOCS/docs/CURRENT_ARCHITECTURE.md:20-55", "upstream:nexus_academy_organize.py:78-100,166-180", "upstream:NEXUS-147B-1/evidence_planning147b.py:17-45"],
        "finding": "Documentation says a frozen concept-grounded model supplies candidate objectives; inspected schedulers derive goals from feedback or evidence gaps in external Python.",
        "runtime": "Autonomous open-ended objective formulation is not independently demonstrated; this is not an architecture-wide absence proof.",
    },
    {
        "mechanism": "Contradiction detection and revision",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/E/M/NV",
        "source_refs": ["upstream:NEXUS-078/native.py:150-158", "upstream:NEXUS-142/progressive142.py:100-123", "upstream:acl_controller.py:19-45", "upstream:nexus_academy_learn.py:201-216"],
        "finding": "Revision/tombstone, feedback-route, rollback, retraction-flag and external progressive mechanisms exist in several lineages. Engine acquisition calls feedback_route; the full 075R3 recovery loop was not shown in that path.",
        "runtime": "NEXUS-142's own run report is FAIL with a logging TypeError; retraction narrative is not executed proof. Earlier absence claims scoped to nexus015g must not be expanded.",
    },
    {
        "mechanism": "Procedural learning and chunking",
        "tril_status": "external_diagnostic_harness",
        "class": "hybrid",
        "evidence": "S/M/NV",
        "source_refs": ["upstream:nexus_academy_procedural.py:1-6,35-98,290-302", "upstream:NEXUS-150/planner150.py:32-75", "upstream:NEXUS-151/slot_runtime151.py:26-70"],
        "finding": "Academy LGG induction is external symbolic Python; newer slot/char-model lineages use learned neural candidate generation over fixed signatures plus external execution/verification. No Soar-like native chunk-creation mechanism was verified in the inspected interfaces/revisions; integrated native absence remains UNKNOWN.",
        "runtime": "No independent current chunking or transfer run; fixed-signature coverage is not open-ended abstraction discovery.",
    },
    {
        "mechanism": "Active experimentation and attention/knowledge selection",
        "tril_status": "external_diagnostic_harness",
        "class": "hybrid",
        "evidence": "S/M/NV",
        "source_refs": ["upstream:nexus_academy_organize.py:87-113,157-180,248-250", "upstream:nexus_academy_procedural.py:200-221", "upstream:NEXUS-149D/active_abstention149d.py:1-19"],
        "finding": "Select/acquire/re-probe loops, distractor-containing shortlists, empirical resource utility and abstention taxonomies are external control around frozen networks and native checks.",
        "runtime": "No independent current active-learning benefit measurement; source existence is not evidence of improvement.",
    },
    {
        "mechanism": "Retention and transfer",
        "tril_status": "partially_implemented",
        "class": "hybrid",
        "evidence": "S/E/M/NV",
        "source_refs": ["upstream:nexus_academy_learn.py:186-216", "upstream:nexus_academy_compiler.py:264-279", "upstream:nexus_academy_compose.py:55-60", "upstream:NEXUS-150/runs/planning-v1/REPORT.md:31-49"],
        "finding": "Replay scheduling, mastery floors, distillation toward a frozen teacher and group/block holdouts are visible in source; reported retention/transfer numbers are maintainer claims with LFS-backed artifacts unavailable here.",
        "runtime": "No independent current retention or cross-family transfer result; do not promote narrative metrics.",
    },
]

# Evidence tags apply to the named fields, not as a combined row-level provenance
# rating.  In particular, prior interface-specific execution does not verify the
# current integrated runtime, and maintainer claims remain separately labeled.
for _row in MECHANISMS:
    _tags = _row.pop("evidence")
    _row["evidence_by_claim"] = {
        "source": ["source_refs", "finding", "tril_status", "class"] if "S" in _tags else [],
        "executed": ["runtime"] if "E" in _tags else [],
        "maintainer": ["runtime"] if "M" in _tags else [],
        "unverified": ["runtime"] if "NV" in _tags else [],
    }
    _row["evidence_scope"] = "Field-level mapping; read runtime as separate prior-execution, maintainer, and current-unverified claims."

ARCHITECTURES = [
    {"name": "Soar", "revision": "6956c1942254c5b3f428bdd634a2a071511fe4c3", "license": "BSD-2-Clause", "url": "https://github.com/SoarGroup/Soar", "execution": "official soar-sml 9.6.5; unmodified Blocks World chunking demo and chunk always/never ablation", "capability_status": "PASS", "provenance_status": "VERIFIED"},
    {"name": "OpenNARS for Applications", "revision": "dc4efd0abd520cdb79bf53bfa3c285ebb24f2e8a", "license": "MIT", "url": "https://github.com/opennars/OpenNARS-for-Applications", "execution": "official static Linux/musl NAR build under WSL2; C tests and four official NAL examples", "capability_status": "PASS", "provenance_status": "VERIFIED"},
    {"name": "ICARUS", "revision": None, "license": "UNKNOWN", "url": "http://www.isle.org/~langley/papers/manual.pdf", "execution": "official manual retrieved; no official implementation obtained", "capability_status": "NOT_RUN", "provenance_status": "UNKNOWN"},
    {"name": "OpenCog Hyperon", "revision": "3f76dc460da6961f57f69f6c3e550c59c74ada83", "license": "MIT", "url": "https://github.com/trueagi-io/hyperon-experimental", "execution": "hyperon 0.2.10; four official Metta scripts and two official Python unittest suites", "capability_status": "PASS", "provenance_status": "VERIFIED"},
]
