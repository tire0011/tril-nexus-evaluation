"""Resolution of the pinned upstream NEXUS-170-DESIGN-B-R1R1 artifacts.

Upstream (DragOOneD01/TRIL-Nexus, AGPL-3.0-only) artifacts are NOT vendored in
this MIT-licensed repository. They are fetched on demand by
``fetch_upstream_r1r1.py`` from the pinned public upstream commit into an
ignored, isolated cache directory, with strict SHA-256 verification against
``PROVENANCE.json`` / ``SHA256SUMS.txt``. Tests and the schema loader resolve
paths through this module; if the verified cache is absent they fail closed
with instructions instead of silently reading unverified files.
"""

import os

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CACHE = os.path.join(HERE, ".upstream-cache")
VERIFIED_MARKER = ".verified-sha256"


def cache_root():
    return os.environ.get("PHASE18_UPSTREAM_CACHE", DEFAULT_CACHE)


def schemas_dir():
    return os.path.join(cache_root(), "schemas-r1r1")


def fixtures_dir():
    return os.path.join(cache_root(), "fixtures-r1r1")


def require_verified():
    """Return cache root if the verified marker is present, else raise."""
    root = cache_root()
    marker = os.path.join(root, VERIFIED_MARKER)
    if not os.path.isfile(marker):
        raise RuntimeError(
            "Verified upstream cache not found at %s. Run: "
            "python phase18/fetch_upstream_r1r1.py  "
            "(pinned fetch + strict SHA-256 verification; the upstream "
            "AGPL-3.0-only artifacts are intentionally not vendored in this "
            "MIT repository)." % root)
    return root
