# Task 1 — Investigation of the 015H/015IR2 provenance hash mismatch

> [!IMPORTANT]
> **CORRECTION (Task 2, 2026-12-29):** the root-cause conclusion in this report ("stale-provenance
> packaging bug") is **incorrect** and is hereby corrected. Independent verification
> (`PROVENANCE-VERIFICATION.md`) **confirmed the maintainer's CRLF/LF hypothesis**: the recorded
> hashes are the SHA-256 of the original Windows **CRLF** bytes, while the published Git LFS blobs
> contain **LF** bytes. CRLF-normalizing the stored content bytes reproduces every recorded hash and
> the logical content is identical. Mechanism: `nexus015c.write` uses `Path.write_text` (text mode ->
> CRLF on Windows) and `nexus015c.sha` hashes raw bytes. Upstream correction commit `9f7b6c4` restored
> the original CRLF bytes; a fresh clone + `git lfs pull` now reproduces all recorded hashes
> (independently validated). Task 1 missed this because it hashed LF/CRLF variants of the LFS
> **pointer text** and tested JSON **re-serialization**, but never converted the line endings of the
> actual **content** bytes. The original analysis below is **preserved unchanged** for the record.


**Hypothesis (from maintainer):** the mismatch is caused by Git LFS *pointer files* being hashed instead of the actual JSON artifacts.
**Verdict:** **DISPROVEN.** The mismatch is a genuine **stale-provenance / packaging inconsistency** in the upstream public release — the committed `summary.json` files record hashes of artifact content that **differs from the committed artifacts**. It is not an LFS-pointer artifact issue.

**Method:** read-only analysis. No validation gate bypassed or modified; no upstream file modified. Repo at pinned commit `91e14de5a00123b599ab3a6c4228b9351dd6d887`.

## The gate (what is actually compared)
`nexus021.py:71-77`:
```python
mdir = a.formal_memory or a.checkpoints/'NEXUS-015H-CURRICULUM-DISCOVERY'
mp,np,sp = mdir/'formal_memory.json', mdir/'notation_map.json', mdir/'summary.json'
sr = json.loads(sp.read_text(encoding='utf-8-sig'))
for p,k in ((mp,'memory_sha256'),(np,'notation_sha256')):
    self.paths[str(p)] = sha(p)                 # SHA-256 of raw on-disk bytes (binary mode)
    require(self.paths[str(p)] == sr[k], f'Formal memory integrity mismatch: {p}')
```
`sha()` (`nexus021.py:20-24`) reads the file in **binary** mode and hashes the exact bytes. So the gate compares the on-disk file's SHA-256 to the summary's top-level `memory_sha256`/`notation_sha256`.

## Evidence recorded (per artifact)

### NEXUS-015H-CURRICULUM-DISCOVERY  (summary.status = SYSTEM_CURRICULUM_DISCOVERY_PASS, protected_unchanged = True)
| File | recorded (summary) | actual content SHA-256 | LFS oid | recorded==actual? | recorded==pointer-text? |
|---|---|---|---|---|---|
| formal_memory.json | `5f6aeefc…7561a` | `e83d71aa…86b7c1` | `e83d71aa…86b7c1` | **False** | **False** (all LF/CRLF/trailing-NL variants) |
| notation_map.json | `a4386f19…51e73b` | `cd7ecb03…51203c2` | `cd7ecb03…51203c2` | **False** | **False** |

### NEXUS-015IR2-PERSISTENT-INVESTIGATION  (summary.status = SYSTEM_PERSISTENT_INVESTIGATION_PASS, protected_unchanged = True)
| File | recorded (summary) | actual content SHA-256 | LFS oid | recorded==actual? | recorded==pointer-text? |
|---|---|---|---|---|---|
| formal_memory.json | `d71d4a7f…a9410` | `c5c6e3ef…ab2ce` | `c5c6e3ef…ab2ce` | **False** | **False** |
| notation_map.json | `a4386f19…51e73b` | `cd7ecb03…51203c2` | `cd7ecb03…51203c2` | **False** | **False** |

## Tests performed (all negative for the LFS hypothesis)
1. **Working-tree files are real JSON, not pointers.** All six gate-relevant files begin with `{` and parse as JSON; none begin with `version https://git-lfs…`.
2. **Working-tree content is byte-identical to the committed LFS objects.** For all six files, `sha256(working-tree) == LFS oid` (verified via `git cat-file -p HEAD:<path>`). So the retrieved artifacts are the genuine committed content.
3. **LFS pointer-text hashing does not reproduce the recorded hashes.** Hashed the exact git-blob pointer bytes in four variants (LF as-in-git, CRLF, LF-no-trailing-newline, CRLF-no-trailing-newline); none equal the recorded values.
4. **Re-serialization of the same logical JSON does not reproduce the recorded hashes.** Re-serialized the parsed content with multiple `json.dumps` options (indent=2, compact, sort_keys, ±trailing newline, utf-8/utf-8-sig); none equal the recorded values. So it is not a formatting/serialization artifact of the *same* content.
5. **No sibling artifact matches.** Hashed every `formal_memory.json` / `notation_map.json` / `*notation.json` / `*committed_memory.json` in the repo; none match the recorded values.
6. **Single committed version.** `git log` shows only one commit (`30ed8d44 Initial public release`) ever touched these files — there is no other committed version whose hash could equal the recorded value.
7. **Full LFS retrieval does not fix it.** `git lfs pull` (git-lfs 3.8.1) successfully downloaded all available objects for these run dirs (5/5, 1.1 MB); re-running the check leaves the mismatch **identical**.

## Root cause
The committed `summary.json` files were generated against a **different local state** of `formal_memory.json`/`notation_map.json` than the versions ultimately committed in the initial public release. The recorded hashes correspond to content that was **never committed** (only one commit exists). This is a stale-provenance packaging bug: the summaries were not regenerated after the artifacts changed. Notably, both summaries record the *same* `notation_sha256` (`a4386f19…`) while the committed `notation_map.json` is `cd7ecb03…` in both — consistent with an earlier shared notation_map that was later changed without regenerating the summaries.

## Consequence for the provenance gate
The gate **correctly fails closed**: the recorded hashes genuinely do not match the committed artifacts. Because (a) the committed content is intact and available, (b) the recorded hashes match no committed content, and (c) modifying upstream artifacts or weakening the gate is out of scope, **the provenance check cannot be made to succeed from the public snapshot alone.**

**To resolve (owner action required — upstream change, not performed here):**
- Regenerate `summary.json` from the committed `formal_memory.json`/`notation_map.json`, **or**
- Commit the artifact versions whose content hashes equal the recorded values.

## Remaining engine blockers (unchanged from Phase 2; owner-run)
1. **This provenance mismatch** (015H/015IR2) — root cause now precisely identified as above (not LFS pointers).
2. **Undeclared `spacy` + `transformers`/HuggingFace deps** in the full Engine import chain (contradicts the torch+numpy-only `requirements.txt` and the no-external-LLM claim at import level). The clean core imports neither.

Both require owner action; neither was bypassed. Full data: `results/task1_provenance_investigation.json`; scripts: `harness/investigate_provenance.py`, `harness/investigate_provenance2.py`.
