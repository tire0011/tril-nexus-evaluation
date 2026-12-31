"""Loader for the pinned Phase14C Draft 2020-12 schemas (reused read-only).

Uses the already-installed standard `jsonschema` 4.25.1 validator with the
`referencing` registry, exactly as the Phase14C/15 harness did. No new
dependencies.
"""

import json
import os

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

OPS = ["reset", "teach", "observe", "feedback", "query", "save", "reload", "inspect"]


def load_registry(schemas_dir):
    reg = Registry()
    for dirpath, _, files in os.walk(schemas_dir):
        for f in sorted(files):
            if f.endswith(".json"):
                with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                    contents = json.load(fh)
                res = Resource.from_contents(contents, default_specification=DRAFT202012)
                reg = reg.with_resource(contents["$id"], res)
    return reg


class SchemaSet:
    """Per-op request/response validators for one profile's schema directory."""

    def __init__(self, schemas_dir):
        self.dir = schemas_dir
        self.registry = load_registry(schemas_dir)
        self._ops = {}
        for op in OPS:
            path = os.path.join(schemas_dir, "ops", op + ".schema.json")
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
            self._ops[op] = {
                "request": jsonschema.Draft202012Validator(doc["request"], registry=self.registry),
                "response": jsonschema.Draft202012Validator(doc["response"], registry=self.registry),
            }
        with open(os.path.join(schemas_dir, "common.defs.json"), encoding="utf-8") as fh:
            common = json.load(fh)
        self._envelope_response = jsonschema.Draft202012Validator(
            {"$ref": common["$id"] + "#/$defs/response_envelope"}, registry=self.registry)

    def validate_request(self, op, req):
        """Return sorted list of validation error messages (empty = valid)."""
        if op not in self._ops:
            return ["unknown op: %s" % op]
        errs = sorted(self._ops[op]["request"].iter_errors(req), key=lambda e: list(e.path))
        return [e.message for e in errs]

    def validate_response(self, op, resp):
        if op not in self._ops:
            return ["unknown op: %s" % op]
        errs = sorted(self._ops[op]["response"].iter_errors(resp), key=lambda e: list(e.path))
        return [e.message for e in errs]

    def validate_envelope_response(self, resp):
        """Envelope-level response check used for transport_error responses,
        whose payload carries error_detail (not valid under the op payload)."""
        errs = sorted(self._envelope_response.iter_errors(resp), key=lambda e: list(e.path))
        return [e.message for e in errs]
