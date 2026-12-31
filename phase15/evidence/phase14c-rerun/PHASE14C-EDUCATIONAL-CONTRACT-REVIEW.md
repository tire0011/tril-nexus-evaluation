# Phase 14C — Educational contract v0.1 review and evaluator-side protocol preparation

Date: 2026-12-31 (UTC). Evaluator-original. Published 2026-12-31 as DRAFT v0.1 on
branch research/phase14-contract-review of tire0011/tril-nexus-evaluation for joint
review with the maintainer. Still: no PR, no public comments, no upstream/fork
modifications, no model training, no large downloads, no external LLM in any
experimental runtime. Held-out COGS `gen.tsv`/`test.tsv`/
`gen_cases_to_paper_sections.json`, upstream sealed exams, and evaluator answer keys
were **not** read. R169-A/B remain immutable maintainer-reported results.

Context: maintainer Dragos (Discussion #6 comments 20951199, 20951927) confirmed **no
unified validated native staged learner currently exists** and asked for a joint review
before implementation; he assigned us public curriculum + independent exam design. Our
reply 20952593 proposed versioned schemas with provenance, isolation, seed/resource
budgets, read-only query in exam, explicit statuses, external scorer, matched shuffled
control, consumed-vs-offered evidence, and no-teaching / selected-competency ablations.
**Everything in `phase14c/` is a proposal (v0.1-draft), not an accepted final API.**

---

## A. Contract artifacts (evaluator-side protocol draft)

### A.1 What was built

```
phase14c/
├── schemas/
│   ├── common.defs.json            # envelope, ids, budgets, status taxonomy, evidence refs
│   └── ops/{reset,teach,observe,feedback,query,save,reload,inspect}.schema.json
├── transport/mock_transport.py     # TEST TRANSPORT ONLY - not native cognition, not simulated learning
├── fixtures/
│   ├── make_fixtures.py            # deterministic generator (synthetic content only)
│   ├── valid/   (8 files, one per op)
│   └── negative/ (15 negative controls)
├── tests/run_conformance.py        # tier-separated conformance runner
├── repro/run-phase14c.sh
├── results.json                    # machine-readable protocol results
└── evidence.jsonl
```

Draft operations (per Dragos' list): **reset, teach, observe, feedback, query, save,
reload, inspect** — request/response JSON Schema (Draft 2020-12, validated with the
standard `jsonschema` 4.25.1 library; no custom learning algorithm anywhere).

Key design points, mapped to the reply 20952593 proposals:

- **Versioned envelope**: `protocol=tril-nexus-educational-contract`,
  `version=0.1-draft`, `op`, `request_id` (uuid4), `session_id`, `arm_id`, `seed`,
  `budgets` (max teach/observe/feedback items, max query chars, wall seconds), `payload`.
  `additionalProperties:false` everywhere — unknown fields are rejected.
- **Status taxonomy**: `transport_status` (`ok`/`transport_error`) is a separate field
  from `learner_outcome` (`accepted`/`abstain`/`unsupported`/`error`). Abstention is
  counted separately and never scored as correct; `unsupported` is a capability
  statement, not an error.
- **Provenance**: every evidence item carries `evidence_id`, `type`
  (surface_utterance / paired_annotation / context_observation / feedback_observation)
  and `origin` (public_dataset / interaction / evaluator_fixture / owner_supplied).
  Annotations are allowed only on `paired_annotation` items and must be tagged
  `supervision: supplied_semantic_annotation` — supplied supervision, never observable
  evidence, never grounding.
- **Isolation & identity**: `reset` is scoped to `(session_id, arm_id)` with
  `fresh_memory:true` and pins `expected_core_hash`; `save`/`reload` carry
  `state_hash` + `core_hash` + seed, and a reload whose session/arm/seed/core identity
  does not match returns `identity_match:false` + `learner_outcome:error` (no silent
  partial restore).
- **Query is read-only during evaluation**: `mode:"evaluation"` only; response must
  report `state_hash_before == state_hash_after` and `read_only_confirmed:true`. Query
  accepts raw text + `context_refs` to legitimately available evidence only. Labels,
  gold logical forms, target role assignments, and evaluator fields are **disallowed**
  (syntactically impossible via `additionalProperties:false`; semantic leakage inside
  free text is a procedural control — see A.3).
- **Inspect is diagnostic-only**: allow-listed fields, `diagnostic_only:true`,
  non-mutating (`state_hash_unchanged`).
- **Evidence/feedback linking without hypotheses**: `feedback` references
  `target_evidence_id` with `feedback_type` ∈ positive/negative/correction/
  clarification_request. No learner hypotheses, repairs, or scoring are produced during
  inference; scoring is external (evaluator-side).
- **Offered vs consumed vs rejected** counts are returned by teach/observe/feedback —
  no silent drops.

### A.2 Conformance results (executed, reproducible)

`tests/run_conformance.py` separates three tiers:

| Tier | Meaning | Result |
|---|---|---|
| 1 syntax | JSON Schema validation of 8 valid + 15 negative fixtures | 23/23 PASS (8 valid accepted; 8 syntax-negative rejected; 7 lifecycle-negative syntax-valid as expected) |
| 2 lifecycle | mock-transport invariants | 18/18 PASS |
| 3 learner integrity | actual learner behavior | **SKIPPED — requires the native adapter (not supplied; not simulated)** |

**TOTAL: 41 pass, 0 fail, 1 skipped of 42.** Machine-readable: `results.json`,
`evidence.jsonl`.

Lifecycle checks exercised: reset/core-hash pinning; offered/consumed/rejected counts;
conflicting duplicate evidence rejected; feedback linked vs missing evidence;
read-only query (state hash unchanged across query, response schema conformance);
free-text gold tripwire; request_id replay detection; cross-arm context reference
rejected; wrong baseline/seed rejected at reset; save→reload identity match and
mismatch; unsupported capability → `learner_outcome:unsupported` with
`transport_status:ok`; status taxonomy field separation; inspect diagnostic-only and
non-mutating.

Negative controls covered: unknown fields, query with gold LF field, leakage via
nested context blob, invalid request_id, replay, conflicting duplicate, cross-arm
state leak, wrong baseline/seed, save/reload identity mismatch, status/coverage
misattribution (fabricated response rejected by response schema), read-only query
state-hash change, missing evidence reference, unsupported capabilities, annotation
smuggled into observe, annotation on a surface-only teach item.

Reproduce from the public review branch, at the repository root:

```bash
python3 phase14c/fixtures/make_fixtures.py    # 8 valid, 15 negative
python3 phase14c/tests/run_conformance.py    # 41 pass, 0 fail, 1 skipped
# or: bash phase14c/repro/run-phase14c.sh
# After obtaining public COGS train/dev as described in phase14b-reference/README.md:
python3 phase14c/phase14b-reference/make_pilot.py
python3 phase14c/phase14b-reference/test_pilot.py   # 6/6 (Phase 14B re-verified)
```

Use Python 3 with `jsonschema` 4.25.1 and `referencing`. The local rerun used Python 3.14; select the appropriate executable on Windows.

### A.3 Honest limitation: schema ≠ semantic leakage detection

JSON Schema proves structure, not meaning. `negative/query_text_carries_gold.json` is
**syntax-valid** (the gold content sits inside the allowed `text` field) and is caught
only by the lifecycle tripwire / procedural reviewer check. This is recorded in
`results.json.caveat`. Any final protocol must therefore pair schema validation with
(e) evaluator-side content review of query text and (f) a hard rule that evaluator
fields never enter the payload at all.

### A.4 Mock labeling

`transport/mock_transport.py` is labeled **TEST TRANSPORT ONLY** in its docstring: it
routes messages, hashes state, and enforces invariants. It contains no learner model,
no learning algorithm, no weights; its `response_text` is a fixed placeholder. Nothing
about native TRIL cognition is claimed or simulated.

---

## B. Research design and public teaching (design only)

### B.1 Audit of the Phase 14B 280-example pilot (re-verified this phase)

- Re-ran `phase14b/pilot/test_pilot.py`: **6/6 PASS** (gold-access static + runtime
  guards, arm multiset equality + equal exposure 280 + legal order, item/annotation
  alignment, manifest hashes and a dev-row-count/identity smoke check). Review correction:
  the sixth test compares the atom list with itself (`back = A`), so it does not
  independently re-check Phase 14A conversion fidelity; preserve the 6/6 test-run
  count without treating that identity check as evidence of a conversion round trip.
  Input blob SHAs re-verified:
  train `eb101d57…`, dev `a1b43fa1…` (COGS @ `165a7b66`, MIT).
- 280 items = 40 × 7 competency stages (W1_intransitive 1,637 → Q2_quantification 703
  in train); arms: curriculum (stage order) vs matched shuffle (seed 20261231);
  manifest pins sha256/blob SHAs and lists the never-accessed held-out files.
- Supervision declared in the manifest: observable = surface sentence;
  annotation = supplied COGS LF (`supplied_semantic_annotation`). **This is supervised
  semantic parsing over public COGS train/dev — not grounded world interaction, and no
  claim is made that COGS annotation teaches grounded semantics.**

### B.2 Distinctions the design must preserve

1. The **seven grouped structural competencies** (W1, C2 transitive/d passive/
   ditransitive, C1 pp-relation, C2 embedded clause, Q2 quantification) are a
   *grouping of COGS phenomena*; they are **not** equivalent to the full
   L→W→P→C→S curriculum chain, and neither is equivalent to "parallel form–meaning".
   Curriculum **stage/order** is a property of the teaching sequence; **type and
   availability of evidence** (observable vs supplied annotation vs interaction
   feedback) is a separate axis. Conflating them invalidates any causal claim.
2. Public COGS train/dev permissible use: public teaching material + smoke fixtures
   under MIT with held-out splits untouched. Declared supervision: paired
   sentence→LF (semantic parsing). No grounding environment exists.

### B.3 Order/exposure contract and arms (pre-registered)

| Arm | Definition | Status |
|---|---|---|
| A | Cumulative staged curriculum (existing TRIL L→W→P→C→S chain) | owner-run only (no public native raw-language interface; 169B abstains) |
| B | Parallel form–meaning: same total budget, form and meaning evidence offered in parallel | design |
| C | Matched shuffle control: identical multiset, seeded shuffle (seed 20261231), applied **only where prerequisite constraints permit**; where a legal prerequisite-respecting order cannot be matched fairly (e.g. embedding before argument structure), the mismatch is disclosed, not hidden | Pilot multiset and exposure verified (280/280); existing shuffle is unrestricted, not a verified prerequisite-legal schedule. A constrained schedule remains to be prepared if needed. |
| D | No-teaching control: query-only arm, zero exposure | design |

All arms: identical offered evidence multiset where the comparison requires it; track
**offered / consumed / rejected counts + budget + seed** per arm (protocol fields from
section A); freeze baselines, seeds, exclusions before runs.

### B.4 Predefined evaluation metrics (with denominators)

- On supported exam items, report end-to-end accuracy = correct / all supported items,
  answered-only accuracy = correct / answered supported items, and coverage =
  answered supported items / all supported items. Explicitly report abstentions,
  unsupported outcomes and errors. An abstention is not a correct answer to a
  supported item. On separately declared negative controls, report the false-accept
  rate = accepted invalid/unsupported inputs / all negative controls, and justified
  abstention/rejection rate = appropriately abstained or rejected / all negative
  controls. Report counts and denominators; zero-denominator rates are undefined.
  This is a proposed metric clarification, not a change to any executed result.
- transfer/retention: fresh held-out items + re-probe after N intervening episodes and
  after cold restart (save/reload identity-verified).
- contradictory feedback: revision events that change the contradicted mapping without
  destroying unrelated knowledge.
- causal ablation: A vs B vs C vs D deltas; protocol-integrity verdict (hashes,
  isolation, read-only query, status attribution) reported **separately** from the
  cognition verdict (accuracy/abstention/transfer). A clean protocol with bad cognition
  and a dirty protocol with good cognition are different findings.

### B.5 Independent examination protocol — categories and procedure only

No secret exam examples were created, exposed, or accessed. Categories only:

1. **Lexical generalization** — unseen word↔meaning pairings within taught structures.
2. **Structural generalization** — held-out combinations of taught constructions.
3. **Compositional transfer** — combinations never seen in any teaching arm.
4. **Negative controls / false-accept probes** — ungrammatical or unsupported inputs
   that must be abstained on or rejected.
5. **Feedback robustness** — contradictory/corrective feedback handling.
6. **Cold-restart retention** — save → reload → re-probe with identity hashes.

Procedure: evaluator-only scoring, custody log, per-artifact SHA-256, query op in
evaluation mode (read-only), external scorer, no gold in any learner-visible field.

### B.6 Smallest discriminating native experiment (recommendation)

After the v0.1 API is jointly agreed: an initial order-control run can compare
arm A vs arm C (matched shuffle, with prerequisite constraints checked) vs arm D
(no-teaching), to the extent that the
public 280-item pilot's evidence can be supplied through the native staged interface.
This does not test the central A vs B hypothesis by itself. A vs B (cumulative vs
parallel form–meaning) requires a carefully matched evidence schedule and prerequisites;
use the category-only exam protocol above and independent held-out examples. Do not
build a bespoke learner. No native run was executed or simulated in this phase.

---

## C. Babel unblock assessment (external research reference only)

### C.1 Verified state (read-only checks executed this phase)

- WSL Ubuntu: `apt-cache policy sbcl` → candidate **2:2.2.9-1ubuntu2** (noble/universe) —
  matches the extracted package already under
  `~/.local/share/tril-phase14b/sbcl` (SBCL 2.2.9.debian verified in Phase 14B).
- **New finding:** `apt-cache policy cl-quicklisp` → candidate **20150128-1**
  (noble/universe). Quicklisp is available as a **distro package**, so the
  quicklisp.org download blocker has a legitimate distro alternative.
- Babel clone @ `baff19f` (master 2026-06-19, Apache-2.0): 2,941 tracked files,
  1,905 materialized; remainder blocked by gitlab.ai.vub.ac.be **HTTP 429** on lazy
  promisor fetches (server-side rate limit; not retried, not circumvented).

### C.2 Precisely reported denials / blocked actions (not circumvented)

1. **SBCL script execution** (`--eval`/`--script`/stdin project scripts): denied by
   session approval policy in Phase 14B; not retried. Owner action required: run
   through the installed runtime's normal controls after owner review.
2. **Multi-package apt metadata query** (`apt-cache policy` loop over
   cl-alexandria/cl-ppcre/cl-split-sequence/cl-cl-store/cl-closer-mop/cl-cl-who):
   **denied by smart-approve this phase** ("network-adjacent … outside explicitly
   scoped workspace activity"). Reported as-is; single-package `apt-cache policy`
   queries for `sbcl` and `cl-quicklisp` were permitted. Not retried via alternates.
3. **External dependency clones** (quicklisp.org, GitHub mirrors of split-sequence,
   cl-ppcre, closer-mop, cl-who, cl-store, alexandria): denied as unauthorized network
   access in Phase 14B. Distro packages may cover several (only cl-quicklisp confirmed
   this phase); the rest remain owner-action items.
4. **GitLab lazy blob fetches**: HTTP 429; no forced retry.

### C.3 Conclusion

The execution part stays **BLOCKED**: a small Lisp preflight or acquisition experiment
is appropriate **only** after the owner resolves the SBCL-script-execution denial
through normal controls and dependencies come from legitimate sources (distro
packages and/or the already-cloned repo). Until then, no FCG run, no tutorial run, no
acquisition claim. Minimal owner path (unchanged from Phase 14B, now with the distro
Quicklisp option): install `sbcl` + `cl-quicklisp` from Ubuntu noble/universe, register
the official babel clone in Quicklisp local-projects, `(ql:quickload :fcg)`, then run
the documented `tutorial/naming-game` (grounded guessing game) or
`experiments/clevr-grammar-learning` (2025.cxgsnlp-1.9 line; needs CLEVR data). A
tutorial parse with hand-supplied rules is **not** acquisition; evidence of
acquisition requires the learning experiments. FCG remains an external reference,
never a TRIL runtime component.

---

## D. Tested revision, limitations, blockers

- Tested: this workspace at Phase 14C; upstream HEAD as inventoried in Phase 14A
  (`02fd8b4e`); COGS @ `165a7b66` train/dev only; Babel @ `baff19f`. R169-A/B immutable,
  maintainer-reported, not reproduced.
- Limitations: schemas are v0.1-draft and negotiable; schema validation cannot detect
  semantic leakage in free text (procedural control required); tier-3 learner-integrity
  tests not run (native adapter not supplied); mock transport proves protocol mechanics
  only — **protocol conformance is not cognitive learning**; arm A owner-run only.
- Blocker requiring owner: (1) joint review/acceptance of the v0.1 API; (2) native
  staged teaching interface implementation; (3) resolution of the SBCL script-execution
  denial + dependency sourcing if the Babel track is to proceed.
- Published as DRAFT v0.1 on branch `research/phase14-contract-review` (review-only;
  no PR, no public comments, no upstream modifications); all artifacts under
  `phase14c/` in that branch.
