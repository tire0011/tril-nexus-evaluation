"""TRIL-CJ-1 canonicalization for the phase21 evaluator candidate (R2R2-R1 pin).

Uses the established Trail of Bits `rfc8785` package (pinned 0.1.4) as the
canonical serializer -- NOT a homemade JCS. Adds the TRIL-CJ-1 profile
restrictions on the parse side: strict duplicate-key rejection (object_pairs_hook),
non-finite / unsafe-integer / lone-surrogate rejection, and domain-separated
SHA-256 digests per CANONICAL_SERIALIZATION_SPEC.md section 3.

Evaluator-side only. R2R2-R1 candidate 0.4-proposed-joint-m1 remains
PENDING JOINT APPROVAL. No native code is executed.
"""

import hashlib
import json

import rfc8785

APPROVED_DOMAINS = (
    "tril-admin-state-v1", "tril-snapshot-manifest-v1", "tril-continuation-v1",
    "tril-state-v1", "tril-manifest-v1", "tril-mutable-state-v1",
    "tril-event-v1", "tril-request-v1", "tril-response-v1", "tril-evidence-v1",
)

SAFE_INT_MAX = 2 ** 53 - 1


class CanonicalizationError(ValueError):
    """TRIL-CJ-1 profile violation (reject_parse / reject_value)."""


def _reject_duplicate_keys(pairs):
    seen = set()
    for k, _ in pairs:
        if k in seen:
            raise CanonicalizationError("duplicate_key: %r" % k)
        seen.add(k)
    return dict(pairs)


def _check_value(v):
    if isinstance(v, str):
        for ch in v:
            if 0xD800 <= ord(ch) <= 0xDFFF:
                raise CanonicalizationError("lone_surrogate")
    elif isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            raise CanonicalizationError("non_finite_number")
        # R2R2 numeric-domain closure: reject only when the canonical JCS text
        # is a bare integer literal outside the safe range (1e20 rejected,
        # 1e21 preserved as 1e+21 exponent form).
        if v.is_integer() and abs(v) > SAFE_INT_MAX:
            text = rfc8785.dumps(v).decode("ascii")
            if text.lstrip("-").isdigit():
                raise CanonicalizationError("unsafe_integer")
    elif isinstance(v, int) and abs(v) > SAFE_INT_MAX:
        raise CanonicalizationError("unsafe_integer")
    elif isinstance(v, dict):
        for k, val in v.items():
            _check_value(k)
            _check_value(val)
    elif isinstance(v, list):
        for val in v:
            _check_value(val)


def parse_strict(text):
    """Parse JSON text with TRIL-CJ-1 strict-parser restrictions.

    Returns the Python object. Raises CanonicalizationError on duplicate keys,
    non-finite numbers, unsafe integers or lone surrogates.
    """
    obj = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    _check_value(obj)
    return obj


def canonical_bytes(obj):
    """Canonical UTF-8 bytes per TRIL-CJ-1 (rfc8785 serializer)."""
    _check_value(obj)
    return rfc8785.dumps(obj)


def raw_sha256(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def domain_digest(domain, obj):
    """hex(SHA-256( ASCII(domain) || 0x00 || canonical_utf8_bytes ))."""
    if domain not in APPROVED_DOMAINS:
        raise CanonicalizationError("unapproved domain: %r" % domain)
    return hashlib.sha256(
        domain.encode("ascii") + b"\x00" + canonical_bytes(obj)
    ).hexdigest()


def normalize_manifest_path(p):
    """Manifest path normalization per CANONICAL_SERIALIZATION_SPEC.md section 2.

    Relative POSIX only; rejects absolute paths, drive letters, backslashes,
    empty segments, ./.. traversal and control characters.
    """
    if not isinstance(p, str) or not p:
        raise CanonicalizationError("invalid_path")
    if p.startswith("/") or p.startswith("\\"):
        raise CanonicalizationError("absolute_path")
    if len(p) >= 2 and p[1] == ":":
        raise CanonicalizationError("drive_letter_path")
    if "\\" in p:
        raise CanonicalizationError("backslash_path")
    segs = p.split("/")
    for s in segs:
        if s in ("", ".", ".."):
            raise CanonicalizationError("bad_segment")
        if any(ord(c) < 0x20 for c in s):
            raise CanonicalizationError("control_char")
    return "/".join(segs)


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
