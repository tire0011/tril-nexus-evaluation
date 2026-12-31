#!/usr/bin/env python3
"""Phase 14B public curriculum pilot generator.

Builds a small, inspectable public teaching set from the licensed COGS
train split (MIT) plus dev metadata only. The held-out COGS gen/test splits
are NEVER read: this script refuses any input path containing 'gen' or
'test' (see guard_input_path), and test_pilot.py statically asserts that.

Supervision model (stated explicitly):
  - `observable` field = the surface sentence only. This is what a learner
    could observe in a raw-language interface.
  - `annotation` = the COGS logical form, i.e. SUPPLIED semantic
    supervision (paired semantic parse), stored separately in
    annotations.jsonl. It is NOT observable evidence and NOT grounding.
  - Therefore this pilot offers *supervised semantic parsing* supervision
    over public COGS train/dev. It is not a grounding environment and no
    TRIL-native acquisition is claimed or simulated here.

Arms (pre-registered, equal exposure):
  - arm_curriculum: items ordered by competency stage (prerequisite-
    respecting legal order, stages listed in STAGES).
  - arm_matched_shuffle: the SAME multiset of items, shuffled with a fixed
    documented seed (matched-order control).
  Both arms expose each selected item exactly once (fixed equal exposure
  count = number of selected items).

Inputs are pinned by upstream git blob SHA (see manifest) at COGS commit
165a7b669eade971fa47bf568a2e51925360fed8.
"""
import json, re, sys, os, hashlib, random

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "out")
TRAIN = os.path.join(DATA, "cogs_train.tsv")
DEV = os.path.join(DATA, "cogs_dev.tsv")

COGS_COMMIT = "165a7b669eade971fa47bf568a2e51925360fed8"
EXPECTED_BLOB = {
    "cogs_train.tsv": "eb101d5755415c4eea7071fb37d32ed56e610ef8",
    "cogs_dev.tsv": "a1b43fa194defad85fe8e3bbcfbae2f6d10e56ee",
}
SHUFFLE_SEED = 20261231
PER_COMPETENCY = 40  # fixed equal per-competency sample size (deterministic: first N rows)

# Competency stages, prerequisite-respecting order (aligned with the
# Phase 14A competency DAG nodes W1, C2, C1, Q2).
STAGES = [
    "W1_intransitive",
    "C2_transitive",
    "C2_ditransitive",
    "C2_passive",
    "C1_pp_relation",
    "C2_embedded_clause",
    "Q2_quantification",
]
# NOTE on stage order: prerequisite-respecting means simpler argument
# structure before modification/embedding; quantification staged last as
# it is orthogonal to argument structure in COGS.

FORBIDDEN = ("gen.tsv", "test.tsv", "/gen", "/test", "gen_cases", "password")


def guard_input_path(path):
    """Refuse any path that could touch held-out gold splits."""
    low = path.lower()
    for f in FORBIDDEN:
        if f in low:
            raise SystemExit("BLOCKED: input path matches held-out gold pattern %r: %s" % (f, path))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path):
    """Compute git blob SHA-1 ('blob <size>\\0<content>') without git binary."""
    import hashlib
    size = os.path.getsize(path)
    h = hashlib.sha1()
    h.update(("blob %d\0" % size).encode())
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def atoms(lf):
    return [s.strip() for s in re.split(r"\s+(?:AND|;)\s+", lf) if s.strip()]


def roles_of(lf):
    roles = set()
    for a in atoms(lf):
        m = re.search(r"\.\s*([a-z_]+)\s*\(", a)
        if m:
            roles.add(m.group(1))
        if re.search(r"\.\s*nmod\s*\.", a):
            roles.add("nmod")
    return roles


def competency(sentence, lf):
    """Primary competency = most complex construction present (mutually
    exclusive, deterministic). Quantification is staged last: an item is
    Q2_quantification only when quantification is its distinguishing
    feature (no embedding, PP, dative, or passive)."""
    roles = roles_of(lf)
    has_quant = any(a.startswith("* ") for a in atoms(lf))
    passive = " was " in sentence
    if roles & {"ccomp", "xcomp"}:
        return "C2_embedded_clause"
    if "nmod" in roles:
        return "C1_pp_relation"
    if "recipient" in roles:
        return "C2_ditransitive"
    if passive:
        return "C2_passive"
    if {"agent", "theme"} <= roles:
        return "C2_transitive"
    if has_quant:
        return "Q2_quantification"
    return "W1_intransitive"


def read_tsv(path):
    guard_input_path(path)
    rows = []
    with open(path, encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            line = line.rstrip("\n").rstrip("\r")
            if "\t" not in line:
                continue
            s, lf, label = (line.split("\t") + ["", ""])[:3]
            rows.append({"row_index": i, "sentence": s, "lf": lf, "label": label})
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    for p in (TRAIN, DEV):
        guard_input_path(p)
        blob = git_blob_sha1(p)
        assert blob == EXPECTED_BLOB[os.path.basename(p)], "input blob mismatch: %s -> %s" % (p, blob)

    train = read_tsv(TRAIN)
    dev = read_tsv(DEV)

    # competency stats over full train (metadata only, no held-out data)
    stats = {st: 0 for st in STAGES}
    for r in train:
        stats[competency(r["sentence"], r["lf"])] += 1
    dev_stats = {"rows": len(dev), "labels": sorted({r["label"] for r in dev})}

    # deterministic per-competency sample: first PER_COMPETENCY train rows per stage
    selected = []
    per_comp_counts = {}
    for st in STAGES:
        n = 0
        for r in train:
            if competency(r["sentence"], r["lf"]) == st:
                item = {
                    "id": "train:%06d" % r["row_index"],
                    "split": "train",
                    "row_index": r["row_index"],
                    "competency": st,
                    "stage": STAGES.index(st),
                    "observable": r["sentence"],
                }
                ann = {
                    "id": item["id"],
                    "supervision": "supplied_semantic_annotation",
                    "annotation": r["lf"],
                    "label": r["label"],
                }
                selected.append((item, ann))
                n += 1
                if n >= PER_COMPETENCY:
                    break
        per_comp_counts[st] = n

    items = [it for it, _ in selected]
    anns = [a for _, a in selected]

    arm_curriculum = [it["id"] for it in items]  # items already in stage order
    rng = random.Random(SHUFFLE_SEED)
    shuffled = list(items)
    rng.shuffle(shuffled)
    arm_matched = [it["id"] for it in shuffled]

    def wjsonl(name, rows):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    wjsonl("items.jsonl", items)
    wjsonl("annotations.jsonl", anns)
    wjsonl("arm_curriculum.jsonl", [{"position": i + 1, "id": x} for i, x in enumerate(arm_curriculum)])
    wjsonl("arm_matched_shuffle.jsonl", [{"position": i + 1, "id": x} for i, x in enumerate(arm_matched)])

    manifest = {
        "phase": "14B",
        "pilot": "public-cogs-teaching-set",
        "upstream": {
            "repo": "najoungkim/COGS",
            "commit": COGS_COMMIT,
            "license": "MIT (data/COGS-LICENSE captured from same commit)",
            "inputs": {
                "train": {"file": "data/cogs_train.tsv", "git_blob_sha1": EXPECTED_BLOB["cogs_train.tsv"], "sha256": sha256_file(TRAIN), "rows": len(train)},
                "dev": {"file": "data/cogs_dev.tsv", "git_blob_sha1": EXPECTED_BLOB["cogs_dev.tsv"], "sha256": sha256_file(DEV), "rows": len(dev)},
            },
            "held_out_never_accessed": ["data/gen.tsv", "data/test.tsv", "data/gen_cases_to_paper_sections.json"],
        },
        "competency_stages": STAGES,
        "train_competency_stats": stats,
        "dev_stats": dev_stats,
        "per_competency_selected": per_comp_counts,
        "total_items": len(items),
        "exposure_count_per_arm": len(items),
        "arms": {
            "arm_curriculum": {"order": "competency stage order (prerequisite-respecting)", "file": "out/arm_curriculum.jsonl"},
            "arm_matched_shuffle": {"order": "seeded shuffle of identical multiset", "seed": SHUFFLE_SEED, "file": "out/arm_matched_shuffle.jsonl"},
        },
        "supervision_statement": "observable = surface sentence only; annotation = supplied COGS logical form (supervised semantic parsing). No grounding environment; no TRIL-native acquisition simulated.",
        "generator": {"script": "pilot/make_pilot.py", "sha256": sha256_file(os.path.join(HERE, "make_pilot.py"))},
    }
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)

    print(json.dumps({
        "train_rows": len(train), "dev_rows": len(dev), "items": len(items),
        "train_competency_stats": stats, "per_competency_selected": per_comp_counts,
        "exposure_per_arm": len(items), "seed": SHUFFLE_SEED,
    }, indent=2))


if __name__ == "__main__":
    main()
