# Phase 10 corrections established in Phase 11

**Status:** independent re-audit executed locally; this addendum is **local only and not pushed**.  
**Authoritative correction for:** `PHASE10-AUTONOMOUS-EXPERIMENTAL-LEARNING.md`,
`PHASE10-ENVIRONMENT-MODEL-LEARNING.md`, `results/phase10-results.json`, and
`results/phase10-evidence.jsonl` (local Phase 10 commit `31515dfb70f1cbc1106b65448b2586cb39266d12`).  
**Policy:** the original reports and result files are preserved as historical evidence. This addendum,
not the original headlines, states the currently supported conclusions. No upstream source or checkpoint
was modified.

## 1. What was wrong

The original Phase 10 comparison did not measure equivalent interaction budgets:

- Active **membership-only** steps were compared with passive **total dataset** steps.
- Active conformance-testing actions and resets were omitted from the headline cost.
- AALpy's `queries_eq_oracle` field was described as an equivalence-query count; in the
  random-walk oracle used here it corresponds to conformance restarts/resets. Actual conformance
  environment actions are in `steps_eq_oracle`.
- Cache hits were not reported, so uncached membership queries could be confused with all learner
  queries.
- Original passive labels were obtained by direct ground-truth traversal rather than measured through
  the same SUL interface.
- The original adaptation arm started a fresh SUL, oracle, and `run_Lstar`; it was **complete
  relearning**, not incremental revision.
- Original “detection” was an evaluator computing offline accuracy over 400 sequences against ground
  truth. It was not an autonomous online monitor.
- “Not found on PyPI under this name/import” was treated as proof that Symbolic Alchemy and
  XLand-MiniGrid were impractical. That inference was insufficient.

The first Phase 11 re-audit also used different held-out random seeds for different arms. Those
intermediate files are preserved with the suffix `initial_unpaired`; they are **not** used for the
final paired conclusions. The final harness uses the same evaluator seed and sequences for every arm
within a paired run and records whole-query cached queries.

## 2. Correct interaction accounting

**Implementation:** AALpy 2.1.0 unchanged; a counting SUL sits below the learner/cache boundary.
Learning membership queries/actions/resets, conformance actions/resets, passive collection, and
whole-query cache hits (`cached_queries`) are recorded separately. Held-out evaluation uses 400 evaluator-only sequences and is excluded
from learning totals. Passive RPNI data is collected through the same SUL interface.

**Fixtures:** four-state deterministic Mealy machines, seeds 11/22/33/44; random-walk conformance
budgets 250/1000/5000. `reset_after_cex=True` means the nominal conformance budget can be exceeded.
Total-action and total-reset budgets are matched exactly between active and passive-total arms.

### 2.1 Paired accuracy results

| Conformance budget | Active accuracy, mean (sample SD) | Passive-total accuracy, mean (sample SD) | Passive learning-only accuracy, mean | Equal accuracy pairs | Active minus passive mean difference |
|---:|---:|---:|---:|---:|---:|
| 250 | 0.998125 (0.00375) | 0.995000 (0.01000) | 0.892500 | 3/4 | +0.003125 |
| 1000 | 1.000000 (0) | 1.000000 (0) | 0.901250 | 4/4 | 0 |
| 5000 | 1.000000 (0) | 1.000000 (0) | 0.856250 | 4/4 | 0 |

At budget 250 the individual active accuracies are `[0.9925, 1, 1, 1]`; passive-total accuracies are
`[0.98, 1, 1, 1]`. Thus 11 of all 12 active/passive-total pairs are exactly equal and one differs by
0.0125. This is **not** evidence for the original 6–8× advantage. It is also not proof that active
learning never helps: the sample is small, the machines are small, and other oracles or structured
environments may produce different results.

### 2.2 Interaction costs (four seeds per budget)

| Budget | Active total actions | Passive-total actions | Active total resets | Passive-total resets | Active learning membership queries | Active conformance actions | Active cached queries (whole-query) |
|---:|---|---|---|---|---|---|---|
| 250 | 331, 469, 413, 403 | same | 52, 66, 65, 67 | same | 27, 49, 45, 45 | 250, 268, 263, 256 | 3, 9, 13, 12 |
| 1000 | 1439, 1188, 1209, 1184 | same | 150, 145, 143, 141 | same | 49, 48, 46, 48 | 1230, 1009, 1030, 1005 | 10, 8, 11, 8 |
| 5000 | 5287, 5197, 5156, 5150 | same | 522, 515, 511, 502 | same | 44, 49, 46, 45 | 5121, 5011, 5006, 5004 | 14, 8, 11, 11 |

**Units:** `membership_queries` counts whole queries reaching the counting SUL (CacheSUL misses), and
one such query can execute multiple environment actions. `cached_queries` is AALpy's
`cache_saved`/`num_cached_queries`: whole-query cache hits that execute no environment action. Neither
is an action count; `actions` counts environment input symbols separately.

The active learning-only action counts are much smaller than total actions because conformance testing
is included in the total. Passive learning-only arms receive only the active learning action/reset
budget and therefore are not a matched-total control; their lower accuracy must not be used to claim an
active advantage at equal total interaction cost.

All 12 active L* counter cross-checks match AALpy's corresponding fields for learning membership,
learning actions, conformance actions, and conformance resets. The raw cross-checks are retained in the
JSON. The revision harness also preserves L# counter fields where their membership semantics differ;
those differences are not silently normalized.

**Corrected capability conclusion:** on these fixtures, active L* and passive RPNI are near-equivalent
when total environment actions and resets are matched. The original efficiency claim is **FAIL as
stated / withdrawn**, while the underlying AALpy executions remain valid evidence about what those
algorithms did under their actual budgets.

## 3. Revision and adaptation re-audit

The final revision harness compares complete fresh L*, fresh L#, and Adaptive L# with the previous
model supplied as a reference (`rebuilding=True`, `state_matching="Approximate"`). All models are
evaluated on the same changed-environment held-out sequences. A separate online diagnostic monitor
uses only old-model predictions and environment outputs.

| Seed | Mutation | Old-model accuracy on changed env | Detection actions / resets | Complete L* total actions | Fresh L# total actions | Adaptive L# total actions | Complete/adaptive total ratio | Complete/adaptive learning-action ratio |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 99 | `s4`, input `a`, output `1→0` | 0.6975 | 15 / 1 | 1135 | 1074 | 1154 | 0.9835 | 0.9167 |
| 100 | `s1`, input `b`, output `1→0` | 0.4475 | 21 / 2 | 1168 | 1126 | 1087 | 1.0745 | 1.8736 |
| 101 | `s2`, input `c`, output `0→1` | 0.6575 | 2 / 1 | 1140 | 1063 | 1071 | 1.0644 | 1.8592 |

All three complete, fresh, and adaptive models reached held-out accuracy 1.0. Complete-relearning
fields (`learned_states`, `learning_membership_queries`, `cached_queries` (AALpy `cache_saved`), and
`learning_rounds`) are populated in the final JSON. Adaptive L# still performs approximately 1000 conformance actions per run
and shows no consistent total-cost advantage. It is therefore reported as **reference-assisted
relearning**, not proven incremental belief revision.

The online monitor detected a mismatch after 15, 21, and 2 actions respectively. This supports a narrow
Diagnostic detection result only; it does not show autonomous identification of the correct replacement
rule or dependency-aware revision.

## 4. Environment blocker corrections

### 4.1 XLand-MiniGrid — executable

The official distribution package is **`xminigrid`**, not the previously probed `xland-minigrid` name.
Using `xminigrid 0.9.3`, JAX 0.10.2 on CPU:

- 44 registered environments and 6 registered benchmarks were visible.
- Benchmark `trivial-21k`, environment `XLand-MiniGrid-R9-25x25` reset successfully.
- Reset observation shape was `[5,5,2]`; actions 0–3 all returned valid `[5,5,2]` observations,
  `step_type=1`, reward 0.0, and discount 1.0.
- Reset/step timings are recorded in `xminigrid_smoke_results.json`; they are single-run smoke
  measurements and vary between runs, not latency benchmarks.
- The pinned dataset is 134,954 bytes with SHA-256 `36b11a3aaec1d00d768283644d978a93897d3bf93f15415dcfa1b1c083878086`, verified before deserialization. The official dataset README/API receipt records Apache-2.0 and is staged as `xland_dataset_provenance.json`.
- Ruleset ID `10022` out of 21,000 was recorded; hidden ruleset contents were not logged.

This is an environment smoke test, not RL training, active learning, or a TRIL result. The earlier
`BLOCKED / VERIFIED` classification is corrected to **PASS (environment availability) / VERIFIED**.

### 4.2 Symbolic Alchemy — executable, with two reproduced setup hazards

The official symbolic Python environment was built from source in separate copies; Unity and Docker
were not needed for this interface. The basic symbolic smoke test passed with a `[39]` observation,
action range 0–39, and four bounded steps. Its serialized result contains action specs, observation
shapes, and hashes only. Full official-suite raw logs contain official test fixture/expected-output
payloads; published copies redact those payloads and official test identifiers while retaining generic
sequential case IDs, test counts, and status. Hidden runtime state is not inferred either way.

The initial official-suite errors were diagnosed rather than accepted as a project blocker:

1. **Binary checkout corruption.** In the original Windows checkout, the file
   `dm_alchemy/ideal_observer/data/perceptual_mapping_randomized_with_random_bottleneck/no_effect_from_partial_chem`
   had 38,021 bytes and SHA-256 `9f0893776c842292c2f5e906b1646948d173c965d3f3ff985d93f6b668a7403e`.
   The canonical Git blob has 34,565 bytes and SHA-256
   `c9b575efd0f0d1c909b7e370886b2b4e0dc6d034c329b6a48eef941cfa5187d4`.
   Replacing every worktree CRLF pair with LF reproduces the canonical blob exactly: 3,456 binary
   `0x0a` bytes had been expanded to `0x0d 0x0a`. This caused protobuf `DecodeError` failures; it was
   not an LFS pointer.
2. **Legacy numerical API compatibility.** Canonical bytes with current NumPy 2.4.6 (and with 1.26.4)
   produced 10 errors because this 2023 code passes generators to `np.stack`, which newer NumPy rejects.
   NumPy 1.23.5 also requires a compatible older SciPy; the successful isolated combination was
   **NumPy 1.23.5 + SciPy 1.10.1**.

**Reproduction setup (fresh targets only; do not reuse a stale `build/lib`).** From the workspace
root in Git Bash, with the official clone already at revision `68a26254b5c0f15e84fa0c15d66bf0c626ede8e0`:

```bash
mkdir external/phase11/dm_alchemy-build-canonical
git -C external/phase11/dm_alchemy -c core.autocrlf=false archive HEAD | tar -x -C external/phase11/dm_alchemy-build-canonical
```

Then use the isolated Python 3.11.9 environment in PowerShell:

```powershell
.\venv-alchemy\Scripts\python.exe -m pip install --no-deps --no-build-isolation --target .\external\phase11\alchemy-canonical-site .\external\phase11\dm_alchemy-build-canonical
.\venv-alchemy\Scripts\python.exe -m pip install --no-deps --target .\external\phase11\alchemy-numpy123 numpy==1.23.5
.\venv-alchemy\Scripts\python.exe -m pip install --no-deps --target .\external\phase11\alchemy-scipy110 scipy==1.10.1
.\venv-alchemy\Scripts\python.exe -B .\experiment\PHASE11-COGNITIVE-ARCH-R1\alchemy_run_historical_tests.py
```

The target directories must be new/empty; if they already exist, stop and create a fresh experimental
workspace rather than deleting evidence or reusing stale build products. The runner writes
`alchemy_historical_environment.json` with actual versions/module paths before executing the tests.

With canonical bytes obtained using `git -c core.autocrlf=false archive HEAD` in a separate build copy,
and the historical numerical dependencies, the official result is:

```text
Ran 88 tests ...
OK
```

An independent invocation of the packaged runner `alchemy_run_historical_tests.py` also reproduced
**88/88 `OK` test cases**, ending in `OK`. Exact times and raw/sanitized log hashes are recorded in
`alchemy_reproduction_audit.json` and the current evidence files rather than hard-coded here.

The original checkout/current-dependency run (88 tests, 10 `DecodeError`s), canonical/current-NumPy run
(88 tests, 10 `TypeError`s), and both successful historical-dependency runs are preserved in the audit
JSON and logs. The corrected status is **PASS (official environment and test-suite reproduction) /
VERIFIED**, with the dependency/checkout caveat explicit. This does not demonstrate autonomous learning.

## 5. TRIL attribution and absence-scope correction

Phase 10's statement that `nexus015g` lacks an active-automaton query loop is a component/interface
observation, not proof that no such mechanism exists anywhere in the integrated architecture. Phase 11's
current-source audit likewise finds bounded hypothesis proposal, planning, memory, verification, and
revision mechanisms in several other lineages. Some are native symbolic, some learned neural, and many
are external Python or hybrid. Current integrated runtime behavior and maintainer-reported metrics are
not independently verified where checkpoints/run artifacts are unavailable.

Accordingly:

- Do not repeat “native induction/revision is absent throughout TRIL” as an architecture-wide claim.
- Do not relabel external AALpy, Soar, OpenNARS, Hyperon, Alchemy, or XLand results as TRIL capabilities.
- Do not treat source presence as executed behavior, or an unavailable artifact as a failed cognitive
  capability.
- See `PHASE11-TRIL-MECHANISM-MAP.md` for the source-scoped classifications and evidence tags.

## 6. Corrected taxonomy and evidence references

| Topic | Original status | Correct Phase 11 status |
|---|---|---|
| Active 6–8× total-interaction advantage | PASS / VERIFIED | **FAIL as stated / VERIFIED**; paired re-audit shows near-equivalence |
| Adaptation as incremental revision | PASS / VERIFIED | **PARTIAL / VERIFIED**; complete relearning and reference-assisted relearning distinguished |
| Online autonomous detection | PASS / VERIFIED | **PASS for separate diagnostic monitor / VERIFIED**; original was offline evaluator detection |
| XLand-MiniGrid availability | BLOCKED / VERIFIED | **PASS / VERIFIED** for official CPU smoke test |
| Symbolic Alchemy availability | BLOCKED / VERIFIED | **PASS / VERIFIED** for symbolic environment and 88-test suite with documented setup |
| Architecture-wide absence from `nexus015g` | UNSUPPORTED / VERIFIED | **Not supported**; component-scoped finding only, current map **PARTIAL / UNKNOWN** |
| Native TRIL improvement | not claimed | **NOT_RUN / UNKNOWN**; proposal only |

Primary evidence:

- `experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_interaction_reaudit.py`,
  `phase10_interaction_reaudit_results.json`, and `phase10_interaction_reaudit_paired.txt` (final run).
- `experiment/PHASE11-COGNITIVE-ARCH-R1/phase10_revision_reaudit.py`,
  `phase10_revision_reaudit_results.json`, and `phase10_revision_reaudit_paired.txt` (final run).
- `experiment/PHASE11-COGNITIVE-ARCH-R1/xminigrid_smoke_results.json` and
  `xland_dataset_provenance.json` (pinned bytes, ruleset ID, and license/API receipt).
- `experiment/PHASE11-COGNITIVE-ARCH-R1/alchemy_reproduction_audit.json`,
  `alchemy_historical_environment.json`, `alchemy_symbolic_smoke_results.json`,
  `alchemy_run_historical_tests.py`, `alchemy_official_tests_rerun.txt` (original failure),
  `alchemy_official_tests_canonical.txt` (current-NumPy failure), and
  `alchemy_official_tests_historical_runner.txt` (successful test-count/status summary). These are
  sanitized copies with detailed fixture/expected-output payloads redacted; raw local `.log` files
  and their hashes remain in the workspace audit.
- `experiment/PHASE11-COGNITIVE-ARCH-R1/icarus_manual_receipt.json`,
  `phase11_run_context.json`, and `phase11_run_context.sha256` (retrieval, frozen-run, and finalized
  context-digest receipts).
- `results/phase11-results.json`, `results/phase11-results.sha256`, and
  `results/phase11-evidence.jsonl`.
- Runner: `scripts/14-run-phase11.ps1`.

No external LLM was used in any cognitive runtime. No hidden answer key, sealed grader, upstream
modification, integrity-gate bypass, or deletion of unique experimental data was used.
