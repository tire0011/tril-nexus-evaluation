"""Independent validation of the PINNED R1R1 schemas/fixtures (repeat of the
Phase 17 checks, now against the phase18 pinned fetch), plus cross-profile
fail-closed checks and Phase 16 result-manifest re-verification.

Read-only w.r.t. upstream: validates the pinned upstream artifacts in the
ignored verified cache (phase18/.upstream-cache/, populated by
fetch_upstream_r1r1.py with strict SHA-256 pin verification); the AGPL-3.0-only
upstream files are NOT vendored in this MIT repo. Does NOT execute the
owner's validate_design.py / run_schema_conformance.py or any native code.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from framework import test  # noqa: E402  (Phase 16 runner, reused)
from helpers_r1r1 import ROOT, PROTOCOL, VERSION  # noqa: E402

from evalproto_r1r1.schemas import R1R1SchemaSet, ENTRY_POINTS  # noqa: E402

from upstream_cache import schemas_dir as _schemas_dir, fixtures_dir as _fixtures_dir  # noqa: E402

SCHEMAS = _schemas_dir()
FIXTURES = _fixtures_dir()
PHASE16 = os.path.normpath(os.path.join(ROOT, "..", "phase16", "PHASE16-EVALUATOR-PROTOCOL-R1"))
PHASE14C_SCHEMAS = os.path.normpath(os.path.join(ROOT, "..", "phase14c", "schemas"))


@test("conformance.pinned_files_match_sha256_manifest", "conformance")
def _():
    # Upstream AGPL-3.0-only artifacts are not vendored; they live in the
    # ignored, isolated cache populated by fetch_upstream_r1r1.py with strict
    # SHA-256 verification. Verify the cache against the pin manifest.
    import upstream_cache
    upstream_cache.require_verified()
    cache = upstream_cache.cache_root()
    with open(os.path.join(ROOT, "SHA256SUMS.txt"), encoding="utf-8") as fh:
        entries = [l.split() for l in fh if l.strip()]
    assert len(entries) == 75, "expected 75 pinned files, got %d" % len(entries)
    for digest, rel in entries:
        p = os.path.join(cache, rel)
        actual = hashlib.sha256(open(p, "rb").read()).hexdigest()
        assert actual == digest, "pinned file changed: %s" % rel
    prov = json.load(open(os.path.join(ROOT, "PROVENANCE.json"), encoding="utf-8"))
    assert prov["pinned_upstream_commit"] == "5334647cba1ce42146328754347ecf628b49901b"


@test("conformance.schemas_meta_valid_and_refs_resolve", "conformance")
def _():
    from urllib.parse import urljoin
    ss = R1R1SchemaSet(SCHEMAS)
    assert ss.check_meta() == [], str(ss.check_meta())
    # all $refs across all 11 docs resolve (relative refs against the doc $id)
    unresolved = []

    def walk(node, base_id):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "$ref" and isinstance(v, str):
                    target = urljoin(base_id, v)
                    base, _, frag = target.partition("#")
                    try:
                        res = ss.registry.get_or_retrieve(base)
                        contents = res.value.contents
                        if frag and frag.strip("/").split("/")[-1] not in \
                                contents.get("$defs", {}):
                            unresolved.append(v)
                    except Exception:
                        unresolved.append(v)
                else:
                    walk(v, base_id)
        elif isinstance(node, list):
            for v in node:
                walk(v, base_id)

    for fn in ENTRY_POINTS + ["common.defs.json"]:
        doc = json.load(open(os.path.join(SCHEMAS, fn), encoding="utf-8"))
        walk(doc, doc["$id"])
    assert unresolved == [], "unresolved refs: %s" % unresolved[:5]


@test("conformance.upstream_63_public_fixtures_behave_as_labeled", "conformance")
def _():
    ss = R1R1SchemaSet(SCHEMAS)
    valid_dir = os.path.join(FIXTURES, "valid")
    neg_dir = os.path.join(FIXTURES, "negative")
    valid = sorted(f for f in os.listdir(valid_dir) if f.endswith(".json"))
    neg = sorted(f for f in os.listdir(neg_dir) if f.endswith(".json"))
    assert len(valid) == 26 and len(neg) == 37, (len(valid), len(neg))
    bad = []
    for f in valid:
        obj = json.load(open(os.path.join(valid_dir, f), encoding="utf-8"))
        entry = "request_envelope.schema.json" if f.startswith("request") else \
            "response_envelope.schema.json" if f.startswith("response") else None
        if entry is None:
            op = f.replace("payload_", "").replace("_valid.json", "")
            entry = "ops/%s.payload.schema.json" % op
        if ss.validate_fixture(entry, obj):
            bad.append(f)
    for f in neg:
        obj = json.load(open(os.path.join(neg_dir, f), encoding="utf-8"))
        entry = "request_envelope.schema.json" if f.startswith("request") else \
            "response_envelope.schema.json" if f.startswith("response") else None
        if entry is None:
            op = f.replace("payload_", "").replace("_valid.json", "")
            entry = "ops/%s.payload.schema.json" % op
        if not ss.validate_fixture(entry, obj):
            bad.append("negative-accepted:" + f)
    assert bad == [], str(bad)


@test("conformance.evaluator_negative_controls_rejected", "conformance")
def _():
    """Evaluator-authored synthetic negative controls (public content only)."""
    ss = R1R1SchemaSet(SCHEMAS)
    base = json.load(open(os.path.join(FIXTURES, "valid", "request_query_raw.json"),
                          encoding="utf-8"))
    cases = []
    # mixed raw+structured query payload
    mixed = json.loads(json.dumps(base))
    mixed["payload"]["tokens"] = ["a", "b"]
    mixed["payload"]["probe_type"] = "controlled_tokens"
    mixed["payload"]["diagnostic_label"] = "structured_diagnostic_evaluation"
    cases.append(("mixed_raw_structured_query", mixed))
    # tutor-prescribed recovery policy field (no such field exists)
    fb = json.load(open(os.path.join(FIXTURES, "valid", "request_feedback.json"),
                        encoding="utf-8"))
    fb["payload"]["feedbacks"][0]["requested_policy"] = "retract"
    cases.append(("tutor_requested_policy", fb))
    # event id format violation
    bad_ev = json.loads(json.dumps(base))
    bad_ev["event_id"] = "not-an-event-id"
    cases.append(("bad_event_id", bad_ev))
    # wrong version constant
    bad_v = json.loads(json.dumps(base))
    bad_v["version"] = "0.1-draft"
    cases.append(("v01_version_in_r1r1_envelope", bad_v))
    for name, obj in cases:
        errs = ss.validate_request(obj)
        assert errs, "negative control accepted: %s" % name


@test("conformance.cross_profile_no_silent_conversion", "conformance")
def _():
    """R1R1 valid requests must be rejected by the evaluator 0.1-draft
    envelope and vice versa - the profiles are wire-incompatible; no silent
    semantic conversion exists."""
    sys.path.insert(0, PHASE16)
    from evalproto import schemas as p16_schemas  # noqa: E402
    old = p16_schemas.SchemaSet(PHASE14C_SCHEMAS)
    ss = R1R1SchemaSet(SCHEMAS)
    valid_dir = os.path.join(FIXTURES, "valid")
    reqs = [f for f in sorted(os.listdir(valid_dir)) if f.startswith("request")]
    assert len(reqs) == 9
    for f in reqs:
        obj = json.load(open(os.path.join(valid_dir, f), encoding="utf-8"))
        op = obj["op"]
        assert old.validate_request(op, obj), "0.1-draft accepted R1R1 request %s" % f
        assert ss.validate_request(obj) == [], "R1R1 pinned schema rejected its own valid fixture %s" % f


@test("repeat.phase16_results_manifest_still_valid", "repeat")
def _():
    res = os.path.join(PHASE16, "results")
    sums = {}
    with open(os.path.join(res, "SHA256SUMS.txt"), encoding="utf-8") as fh:
        for l in fh:
            d, f = l.split()
            sums[f] = d
    for f, d in sums.items():
        actual = hashlib.sha256(open(os.path.join(res, f), "rb").read()).hexdigest()
        assert actual == d, "phase16 published result changed: %s" % f
    r = json.load(open(os.path.join(res, "results.json"), encoding="utf-8"))
    assert r["counts"] == {"pass": 35, "fail": 0, "not_run": 1, "total": 36}, r["counts"]


@test("repeat.phase16_suite_rerun_reproduces_35_0_1", "repeat")
def _():
    """Re-run the Phase 16 suite in a scratch copy; counts must reproduce."""
    scratch = tempfile.mkdtemp(prefix="p18-p16-rerun-")
    shutil.copytree(PHASE16, os.path.join(scratch, "p16"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    p = subprocess.run([sys.executable, os.path.join(scratch, "p16", "tests", "run_all.py")],
                       capture_output=True, text=True, timeout=280, cwd=os.path.join(scratch, "p16"))
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    total = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")][-1]
    assert "35 pass, 0 fail, 1 not_run of 36" in total, total
