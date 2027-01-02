"""Loader for the PINNED upstream NEXUS-170-DESIGN-B-R2R2-R1 Draft 2020-12 schemas.

Schemas are the byte-exact pinned copies extracted in phase19 (git archive from
upstream commit 9b74b619d528dd175b4a8c35fbeb61341778d650) and are referenced
read-only from ../../phase19/schemas-r2. Their SHA-256 manifest is recorded in
phase21/PROVENANCE.json and phase21/MANIFEST.sha256. Evaluator-side only;
candidate R2 remains PENDING JOINT APPROVAL. Uses installed jsonschema +
referencing (established validators), same pattern as Phase18/19/20.
"""

import json
import os

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMAS_DIR = os.environ.get(
    "PHASE21_R2R2R1_SCHEMAS_DIR",
    os.path.normpath(os.path.join(HERE, "..", "schemas-r2r2r1")),
)

OPS = ["reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"]

ENTRY_POINTS = (
    ["request_envelope.schema.json", "response_envelope.schema.json"]
    + ["ops/%s.payload.schema.json" % op for op in OPS]
)

R2R2R1_VERSION = "0.4-proposed-joint-m1"
R2R2R1_SCHEMA_VERSION = "tril-educational-interface/0.4-proposed-joint-m1"
R2R2R1_PROFILE = "m1-candidate-r2"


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


class R2R2R1SchemaSet:
    """Validators for the pinned R2R2-R1 candidate profile (m1-candidate-r2)."""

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
        errs = sorted(self._validators["request_envelope.schema.json"].iter_errors(req),
                      key=lambda e: list(e.path))
        return [e.message for e in errs]

    def validate_response(self, resp):
        errs = sorted(self._validators["response_envelope.schema.json"].iter_errors(resp),
                      key=lambda e: list(e.path))
        return [e.message for e in errs]

    def validate_fixture(self, entry_point, obj):
        if entry_point not in self._validators:
            return ["unknown entry point: %s" % entry_point]
        errs = sorted(self._validators[entry_point].iter_errors(obj), key=lambda e: list(e.path))
        return [e.message for e in errs]

    def check_meta(self):
        problems = []
        for fn, doc in self._docs.items():
            try:
                jsonschema.Draft202012Validator.check_schema(doc)
            except jsonschema.SchemaError as exc:
                problems.append("%s: %s" % (fn, exc))
        return problems
