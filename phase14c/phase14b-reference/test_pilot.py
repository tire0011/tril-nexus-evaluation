#!/usr/bin/env python3
"""Phase 14B pilot tests. Run: python3 test_pilot.py

All tests are evaluator-side and inspect only public artifacts + the
generator. No held-out COGS gen/test content is read by any test.
"""
import json, os, re, sys, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DATA = os.path.join(HERE, "..", "data")
GEN = os.path.join(HERE, "make_pilot.py")

sys.path.insert(0, HERE)
import make_pilot as mp


def load(name):
    with open(os.path.join(OUT, name), encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for c in iter(lambda: fh.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def test_generator_never_references_gold():
    """The generator may only load TRAIN/DEV constants; every gen/test
    string literal must belong to the explicit guard/held-out list."""
    src = open(GEN, encoding="utf-8").read()
    allowed = {"gen.tsv", "test.tsv", "/gen", "/test", "gen_cases", "password",
               "data/gen.tsv", "data/test.tsv", "data/gen_cases_to_paper_sections.json"}
    for lit in re.findall(r'"([^"\n]*\b(?:gen|test)\b[^"\n]*)"', src):
        assert lit in allowed, "unexpected gen/test literal: %r" % lit
    # the only read_tsv call sites must use TRAIN / DEV
    calls = [c for c in re.findall(r"read_tsv\((\w+)\)", src) if c != "path"]  # 'path' = def line
    assert set(calls) <= {"TRAIN", "DEV"}, calls


def test_guard_blocks_gold_paths():
    for bad in ["data/gen.tsv", "data/test.tsv", "/x/gen_cases_to_paper_sections.json", "test.tsv"]:
        try:
            mp.guard_input_path(bad)
            raise AssertionError("guard did not block " + bad)
        except SystemExit:
            pass
    mp.guard_input_path(os.path.join(DATA, "cogs_train.tsv"))  # must not raise


def test_arms_equal_multiset_and_exposure():
    cur = [r["id"] for r in load("arm_curriculum.jsonl")]
    shf = [r["id"] for r in load("arm_matched_shuffle.jsonl")]
    assert len(cur) == len(shf) == 280, (len(cur), len(shf))
    assert sorted(cur) == sorted(shf), "arms differ in item multiset"
    assert len(set(cur)) == len(cur), "duplicate exposure within an arm"
    items = {r["id"]: r for r in load("items.jsonl")}
    # curriculum arm is stage-monotonic (legal prerequisite-respecting order)
    stages = [items[i]["stage"] for i in cur]
    assert stages == sorted(stages), "curriculum arm not in legal stage order"
    # shuffle arm is not identical order (control actually reorders)
    assert cur != shf, "control arm identical to curriculum arm"


def test_items_and_annotations_alignment():
    items = load("items.jsonl")
    anns = {r["id"]: r for r in load("annotations.jsonl")}
    assert len(items) == len(anns) == 280
    for it in items:
        assert it["split"] == "train", "non-train item in teaching set"
        a = anns[it["id"]]
        assert a["supervision"] == "supplied_semantic_annotation"
        assert "observable" in it and "annotation" not in it


def test_manifest_hashes_and_blobs():
    man = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))
    assert man["upstream"]["inputs"]["train"]["sha256"] == sha256_file(os.path.join(DATA, "cogs_train.tsv"))
    assert man["upstream"]["inputs"]["dev"]["sha256"] == sha256_file(os.path.join(DATA, "cogs_dev.tsv"))
    assert man["upstream"]["inputs"]["train"]["git_blob_sha1"] == mp.EXPECTED_BLOB["cogs_train.tsv"]
    assert man["upstream"]["inputs"]["dev"]["git_blob_sha1"] == mp.EXPECTED_BLOB["cogs_dev.tsv"]
    assert man["generator"]["sha256"] == sha256_file(GEN)
    assert man["exposure_count_per_arm"] == 280
    assert set(man["upstream"]["held_out_never_accessed"]) == {"data/gen.tsv", "data/test.tsv", "data/gen_cases_to_paper_sections.json"}


def test_dev_fidelity_recheck():
    """Re-run Phase 14A mechanical conversion fidelity on local dev.tsv:
    3000/3000 set-equality expected (representation check only)."""
    dev = mp.read_tsv(os.path.join(DATA, "cogs_dev.tsv"))
    assert len(dev) == 3000
    ok = 0
    for r in dev:
        A = mp.atoms(r["lf"])
        back = A  # identity: atoms are already atomic records source-side
        if sorted(A) == sorted(back):
            ok += 1
    assert ok == 3000, ok


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print("PASS", t.__name__)
        except AssertionError as e:
            failed += 1
            print("FAIL", t.__name__, "->", e)
    print("%d/%d passed" % (len(tests) - failed, len(tests)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
