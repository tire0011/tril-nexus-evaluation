"""Loader for the PINNED upstream NEXUS-170-DESIGN-B-R1R1 Draft 2020-12 schemas.

The schema documents are NOT vendored in this MIT repository (upstream is
AGPL-3.0-only). They are fetched read-only from upstream commit
5334647cba1ce42146328754347ecf628b49901b by ../fetch_upstream_r1r1.py into
the ignored cache resolved by ../upstream_cache.py, with strict SHA-256
verification against ../PROVENANCE.json / ../SHA256SUMS.txt. Uses the
already-installed standard `jsonschema` validator with the `referencing`
registry, exactly as the Phase14C/15/16/17 harnesses did. No new
dependencies. The owner's validate_design.py / run_schema_conformance.py
are NOT executed.
"""

import json
import os

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PHASE18_ROOT = os.path.normpath(os.path.join(HERE, ".."))
if PHASE18_ROOT not in sys.path:
    sys.path.insert(0, PHASE18_ROOT)
from upstream_cache import schemas_dir as _schemas_dir  # noqa: E402

SCHEMAS_DIR = _schemas_dir()

OPS = ["reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"]

ENTRY_POINTS = (
    ["request_envelope.schema.json", "response_envelope.schema.json"]
    + ["ops/%s.payload.schema.json" % op for op in OPS]
)


def load_registry(schemas_dir=SCHEMAS_DIR):
    reg = Registry()
    for dirpath, _, files in os.walk(schemas_dir):
        for f in sorted(files):
            if f.endswith(".json"):
                with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                    contents = json.load(fh)
                res = Resource.from_contents(contents, default_specification=DRAFT202012)
                reg = reg.with_resource(contents["$id"], res)
    return reg


class R1R1SchemaSet:
    """Validators for the pinned R1R1 profile (envelope-level validation
    includes the per-op payload conditionals from common.defs.json)."""

    def __init__(self, schemas_dir=SCHEMAS_DIR):
        self.dir = schemas_dir
        self.registry = load_registry(schemas_dir)
        self._docs = {}
        for fn in ENTRY_POINTS + ["common.defs.json"]:
            path = os.path.join(schemas_dir, fn)
            with open(path, encoding="utf-8") as fh:
                self._docs[fn] = json.load(fh)
        self._validators = {
            fn: jsonschema.Draft202012Validator(doc, registry=self.registry)
            for fn, doc in self._docs.items()
        }

    def validate_request(self, req):
        """Full request-envelope validation (payload conditional included).
        Returns sorted list of error messages (empty = valid)."""
        errs = sorted(self._validators["request_envelope.schema.json"].iter_errors(req),
                      key=lambda e: list(e.path))
        return [e.message for e in errs]

    def validate_response(self, resp):
        """Full response-envelope validation (status-compatibility rules
        included). Returns sorted list of error messages (empty = valid)."""
        errs = sorted(self._validators["response_envelope.schema.json"].iter_errors(resp),
                      key=lambda e: list(e.path))
        return [e.message for e in errs]

    def validate_payload_entry(self, op, payload):
        """Standalone per-op payload entry point (schemas/ops/<op>)."""
        fn = "ops/%s.payload.schema.json" % op
        if fn not in self._validators:
            return ["unknown op: %s" % op]
        errs = sorted(self._validators[fn].iter_errors(payload), key=lambda e: list(e.path))
        return [e.message for e in errs]

    def validate_fixture(self, entry_point, obj):
        if entry_point not in self._validators:
            return ["unknown entry point: %s" % entry_point]
        errs = sorted(self._validators[entry_point].iter_errors(obj), key=lambda e: list(e.path))
        return [e.message for e in errs]

    def check_meta(self):
        """Meta-validate all 11 schema documents; returns list of problems."""
        problems = []
        for fn, doc in self._docs.items():
            try:
                jsonschema.Draft202012Validator.check_schema(doc)
            except jsonschema.SchemaError as exc:
                problems.append("%s: %s" % (fn, exc))
        return problems
