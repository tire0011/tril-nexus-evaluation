# Task 2 — Independent Provenance Verification (CRLF/LF hypothesis)

**Date:** 2026-12-29 (UTC)
**Evaluator:** independent, read-only
**Evaluated upstream commit (pinned):** `91e14de5a00123b599ab3a6c4228b9351dd6d887`
**Upstream correction commit (validated):** `9f7b6c44c44ffafa1aca1590526f924d7aa84767`
**References:** upstream Issue #8 ("Provenance: historical SHA-256 hashes differ from Git LFS blobs due to CRLF/LF normalization"); discussion #6 comment `20876397`.
**Status:** prepared for review — **not published**; no upstream repository modified; no GitHub comments posted.

---

## 1. Question

The maintainer proposed that the historical 015H/015IR2 provenance hash mismatch (which blocked the
integrated Engine in Phase 2) is caused by **CRLF→LF line-ending normalization** between the original
Windows runs and the published Git LFS blobs — not by missing/corrupted data. This task independently
reproduces that diagnosis, audits why the earlier Task 1 investigation did not identify it, and
validates the upstream correction.

## 2. Verdict (summary)

| Question | Answer |
|---|---|
| Is the CRLF/LF hypothesis correct? | **CONFIRMED** — on all six affected artifacts. |
| Is the artifact content intact? | **YES** — logical content is byte-for-byte equivalent across line endings; only line endings differ. |
| Was the Task 1 "stale-provenance packaging bug" conclusion correct? | **NO — corrected.** Root cause is line-ending normalization, not stale/different content. |
| Is an official upstream correction available? | **YES** — commit `9f7b6c4`, independently validated from a fresh clone. |
| Is the integrated Engine ready for end-to-end testing? | **NO — not yet.** Provenance blocker resolved, but a separate undeclared `spacy`/`transformers` dependency blocker remains. |

## 3. Method

For each affected artifact the verification:

1. Reads the **actual Git LFS object bytes directly from `.git/lfs/objects/<oid>`** — no smudge/clean
   filter and no automatic newline conversion.
2. Computes SHA-256 over several explicit in-memory byte representations: `original_as_stored`,
   `LF_normalized`, `CRLF_normalized`, and trailing-newline variants.
3. Compares each against (a) the **historical recorded SHA-256** (from `summary.json` / `*.seal.json`)
   and (b) the **committed LFS object ID**.
4. Parses the content (JSON / JSONL) and checks that the **logical content is identical** across all
   line-ending representations.

All transformations are performed **in memory only**. No integrity gate is bypassed, no historical
manifest is modified, and the evaluated source tree is not changed. The correction was validated in a
**separate fresh clone** (the evaluated tree remains pinned at `91e14de`).

## 4. Results — diagnosis on the pinned commit `91e14de`

All six LFS objects are **pure LF** (0 `CR` bytes). In every case the `original_as_stored` hash equals
the committed **LFS object ID** (content intact and correctly retrieved), and the **`CRLF_normalized`
hash equals the historical recorded hash**:

| # | Artifact | Recorded SHA-256 (source) | LFS oid = LF-byte SHA-256 | CRLF repro. recorded? | Logical content identical? |
|---|---|---|---|---|---|
| 1 | `runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json` | `5f6aeefc…7561a` (summary `memory_sha256`) | `e83d71aa…86b7c1` | **YES** | YES (json) |
| 2 | `runs/NEXUS-015H-CURRICULUM-DISCOVERY/notation_map.json` | `a4386f19…51e73b` (summary `notation_sha256`) | `cd7ecb03…1203c2` | **YES** | YES (json) |
| 3 | `runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/formal_memory.json` | `d71d4a7f…a9410` (summary `memory_sha256`) | `c5c6e3ef…ab2ce` | **YES** | YES (json) |
| 4 | `runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION/notation_map.json` | `a4386f19…51e73b` (summary `notation_sha256`) | `cd7ecb03…1203c2` | **YES** | YES (json) |
| 5 | `NEXUS-086R1/runs/1797858871160117600/operations.jsonl` | `1511c45a…e7c82` (`operations.seal.json`) | `889920d8…fc39c` | **YES** | YES (jsonl) |
| 6 | `NEXUS-088/runs/1797871399427487700/transformations.jsonl` | `5a0dd2bb…b761` (`transformations.seal.json`) | `51f3fbf7…d09c8` | **YES** | YES (jsonl) |

Notes:
- Artifacts #2 and #4 share the **same LFS object** (`cd7ecb03…`, 91 bytes) and therefore the same
  recorded `notation_sha256` — a single shared `notation_map.json`, not a copy/paste error.
- For the two JSONL artifacts the recorded hash lives in a sibling **`*.seal.json`** file, not in
  `summary.json` (their `summary.json` files are `IMPLEMENTED_NOT_RUN`). Issue #8's reference to a
  "NEXUS-117R1 native setup" could not be located in the pinned commit (no `NEXUS-117*` directory
  exists at `91e14de`); the seal files are the authoritative recorded-hash source here.
- Full per-artifact hash tables: `results/provenance-crlf-diagnosis.json`.

## 5. Mechanistic root cause (why the recorded hash is the CRLF hash)

The provenance codec `nexus015c.py` explains the mismatch precisely:

```python
def write(p,x): Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:          # RAW bytes
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
```

- **`write`** uses `Path.write_text(...)` in text mode with the default `newline=None`. On Windows this
  translates every `\n` to `\r\n`, so the **original run wrote CRLF bytes** to disk.
- **`sha`** opens the file in **`'rb'` (raw binary)** and hashes the raw bytes — so the **recorded hash
  is the hash of the CRLF bytes** originally written on Windows.
- **`read`** uses `read_text`, which performs universal-newline translation on read — so the logical
  content is **line-ending agnostic** and was never corrupted.
- The gate (`nexus015h.py:149`) compares `c.sha(file)` (raw bytes) to the recorded value:
  `CHECK(c.sha(mp)==prev['memory_sha256'] and c.sha(np)==prev['notation_sha256'], …)`.

Sequence: original Windows run wrote CRLF and hashed raw CRLF → publication normalized the blobs to LF
→ a fresh checkout yields LF bytes whose raw-byte hash ≠ the recorded CRLF hash → **the gate fails**,
even though the parsed content is identical. The gate is behaving as coded (raw-byte comparison); the
provenance gap is the absence of an explicit canonical line-ending policy between run and publication.

## 6. Audit of Task 1 — why the CRLF/LF explanation was missed

Task 1 concluded a **"stale-provenance packaging bug"** (that `summary.json` recorded hashes of a
different local artifact state). That conclusion was **incorrect / overly strong** and is **corrected
here**. The original Task 1 report and evidence are preserved unchanged; this section is the correction.

Three **distinct** operations were conflated, and only the third reproduces the recorded hash:

1. **Hashing the LFS pointer text.** `investigate_provenance.py` computed LF/CRLF variants of the Git
   LFS **pointer file** (the small `version/oid/size` text), **not** of the actual artifact **content
   bytes**. No variant of the pointer text could ever match a content hash.
2. **JSON re-serialization.** `investigate_provenance2.py` tested `json.dumps` re-serializations
   (different indent/separator/sort formats). These both **change formatting** and **emit LF** line
   endings; they never tested a pure line-ending conversion of the stored bytes.
3. **Converting the line endings of the actual artifact bytes** — `sha256(content.replace(LF, CRLF))` —
   **was never computed in Task 1.** This is the operation that reproduces every recorded hash.

Because Task 1 hashed the wrong byte sequence (pointer text) and the wrong transformation
(re-serialization), it could not detect that the **content** bytes, when CRLF-normalized, match the
recorded hashes exactly. The corrected root cause is **CRLF→LF line-ending normalization during
publication**, with content fully intact.

## 7. Upstream correction status and independent validation

- **Correction available:** commit `9f7b6c44c44ffafa1aca1590526f924d7aa84767`
  ("Fix provenance: restore original CRLF bytes and document related discussion", 2026-12-29T16:41:48Z),
  with a confirming comment on Issue #8.
- **Independent validation (separate fresh clone):** cloned upstream at `9f7b6c4` with
  `GIT_LFS_SKIP_SMUDGE=1`, ran a **targeted** `git lfs pull` of only the affected artifacts, and hashed
  the resulting **working-tree bytes**. **All six reproduce their recorded SHA-256 hashes exactly.**
  (This workstation has `core.autocrlf=true`, yet the hashes match — the LFS `-text` attribute bypasses
  autocrlf conversion, so the smudged bytes are the exact stored CRLF bytes.)
- **New LFS object IDs equal the recorded hashes** (e.g. `5f6aeefc…`, `a4386f19…`, `d71d4a7f…`,
  `1511c45a…`, `5a0dd2bb…`), confirming the original artifacts were the CRLF bytes and the correction
  restored them byte-for-byte.
- **Scope of the correction commit** (diff `91e14de..9f7b6c4`): it changed **only** the six data
  artifacts (`M`) plus one new documentation file (`A DOCS/docs/TRAINING_ORDER_PRINCIPLE.md`). **No
  source (`.py`), checkpoint, or manifest (`summary.json`/`*.seal.json`) was modified**, and the
  integrity gate was not bypassed — matching the maintainer's claim.
- Full validation output: `results/provenance-freshclone-9f7b6c4.json`.

## 8. Per-artifact classification

Classification reflects the final provenance-verification status (content integrity + traceability),
with the raw-byte gate behaviour on the originally evaluated commit noted separately.

| # | Artifact | Raw-byte gate on `91e14de` | Content intact (CRLF repro.) | Correction `9f7b6c4` fresh clone | **Final** |
|---|---|---|---|---|---|
| 1 | 015H `formal_memory.json` | FAIL (LF≠recorded) | PASS | PASS | **PASS** |
| 2 | 015H `notation_map.json` | FAIL (LF≠recorded) | PASS | PASS | **PASS** |
| 3 | 015IR2 `formal_memory.json` | FAIL (LF≠recorded) | PASS | PASS | **PASS** |
| 4 | 015IR2 `notation_map.json` | FAIL (LF≠recorded) | PASS | PASS | **PASS** |
| 5 | 086R1 `operations.jsonl` | FAIL (LF≠recorded) | PASS | PASS | **PASS** |
| 6 | 088 `transformations.jsonl` | FAIL (LF≠recorded) | PASS | PASS | **PASS** |

**None are FAIL** (no content was ever corrupted or missing) and **none are BLOCKED** (all LFS objects
were retrieved and validated). All six are **PASS**: content is intact and, with the upstream correction
`9f7b6c4`, a fresh clone reproduces every recorded hash. On the *originally evaluated* commit `91e14de`
the raw-byte gate legitimately failed because the published bytes were LF while the recorded hashes are
CRLF — a line-ending canonicalization gap, now corrected upstream.

## 9. Engine readiness

- **Provenance blocker (Phase 2 blocker "a"): RESOLVED** by correction commit `9f7b6c4`
  (independently validated above). The 015H/015IR2 raw-byte integrity gate can now pass from a fresh
  clone.
- **Remaining blocker (Phase 2 blocker "b"): UNCHANGED.** The full integrated Engine (NEXUS-078) had a
  **second, independent** blocker: **undeclared `spacy`/`transformers` module-level dependencies**
  (`ModuleNotFoundError` on boot). The provenance correction did not touch source or dependencies, so
  this blocker remains.
- **Conclusion:** we **no longer need to wait for the provenance correction** — it is published and
  validated. However, the integrated Engine is **not yet ready for full end-to-end testing**: booting it
  additionally requires resolving/declaring the `spacy`/`transformers` dependencies (owner action or a
  documented install). Actually booting the Engine is a follow-on activity, out of scope for this
  provenance-verification task, and would still be subject to the project's owner-run conventions.

## 10. Reproducibility

Scripts (workspace `harness/`), all read-only:

```powershell
# Diagnosis on the pinned commit (reads LFS object bytes directly; in-memory LF/CRLF transforms):
.\venv\Scripts\python.exe -B .\harness\verify_provenance_crlf.py `
    --out .\results\provenance-crlf-diagnosis.json

# Validate the correction from a SEPARATE fresh clone:
git clone https://github.com/DragOOneD01/TRIL-Nexus repo\tril-nexus-fresh-9f7b6c4
cd repo\tril-nexus-fresh-9f7b6c4; git checkout 9f7b6c44c44ffafa1aca1590526f924d7aa84767; cd ..\..
#   (targeted pull of only the affected artifacts, then:)
.\venv\Scripts\python.exe -B .\harness\verify_provenance_freshclone.py `
    --repo .\repo\tril-nexus-fresh-9f7b6c4 --out .\results\provenance-freshclone-9f7b6c4.json

# Consolidated deliverable:
.\venv\Scripts\python.exe -B .\harness\consolidate_provenance_verification.py
#   -> .\results\provenance-verification.json
```

Evidence files:
- `results/provenance-crlf-diagnosis.json` — per-artifact original/LF/CRLF hashes on `91e14de`.
- `results/provenance-freshclone-9f7b6c4.json` — working-tree hash validation on the correction clone.
- `results/provenance-verification.json` — consolidated result (diagnosis + audit + correction +
  classification + readiness).

## 11. Limitations

- The diagnosis covers the **six artifacts listed in Issue #8**. Other historical artifacts may share
  the same CRLF/LF class of mismatch but were not enumerated in the issue and were not exhaustively
  scanned here (a full-repo scan is large; targeted manifests should be used).
- The mechanistic root cause (`write_text` newline translation + raw-byte `sha`) is established from
  `nexus015c.py` as used by the 015H/015IR2 gate; the identical codec pattern should be confirmed for
  the 086R1/088 seal producers if those are verified separately.
- "Engine not ready" reflects the previously observed `spacy`/`transformers` import blocker; this task
  did not re-attempt a full Engine boot (out of scope, and subject to owner-run conventions).
- The correction was validated on this Windows workstation (`core.autocrlf=true`); behaviour on other
  platform/Autocrlf settings was not separately tested, though the LFS `-text` attribute should make the
  smudged bytes exact regardless.

---

**Correction to prior record:** the Task 1 conclusion of a "stale-provenance packaging bug" is hereby
**corrected**. The verified root cause is **CRLF→LF line-ending normalization** between the original
Windows runs and the published LFS blobs; artifact content is intact, and upstream correction commit
`9f7b6c4` restores the original CRLF bytes (independently validated). The original Task 1 report
(`TASK1-PROVENANCE-INVESTIGATION.md`) and its evidence are preserved unmodified for the record.
