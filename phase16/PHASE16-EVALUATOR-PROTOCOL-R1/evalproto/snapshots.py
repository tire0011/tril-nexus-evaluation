"""Independent filesystem snapshot + SHA-256 verification helpers.

Used to (a) detect exam mutation via before/after snapshots, and (b) verify
learner snapshot/journal manifests by independently recomputing digests.
Fails closed on path traversal, symlinks, missing/extra files and digest
mismatch. Standard library only.
"""

import hashlib
import os


class SnapshotError(Exception):
    """Corruption / traversal / symlink / digest mismatch - always fail closed."""


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_relpath(root, path):
    root_real = os.path.realpath(root)
    full = os.path.realpath(path)
    if os.path.commonpath([root_real, full]) != root_real:
        raise SnapshotError("path escapes root (traversal): %r" % path)
    return os.path.relpath(full, root_real)


def snapshot_dir(root):
    """Return {relpath: sha256} for all regular files under root.

    Symlinks are rejected (fail closed), as is any path escaping root.
    """
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for d in list(dirnames):
            p = os.path.join(dirpath, d)
            if os.path.islink(p):
                raise SnapshotError("symlinked directory rejected: %r" % p)
        for f in filenames:
            p = os.path.join(dirpath, f)
            if os.path.islink(p):
                raise SnapshotError("symlink rejected: %r" % p)
            rel = _safe_relpath(root, p)
            out[rel] = sha256_file(p)
    return out


def diff_snapshots(before, after):
    """Return dict describing differences between two snapshot maps."""
    diff = {"added": sorted(set(after) - set(before)),
            "removed": sorted(set(before) - set(after)),
            "changed": sorted(k for k in set(before) & set(after)
                              if before[k] != after[k])}
    diff["identical"] = not (diff["added"] or diff["removed"] or diff["changed"])
    return diff


def verify_manifest(root, manifest):
    """Independently recompute digests listed in a manifest.

    manifest: {"files": {relpath: sha256}}. Returns list of problems; empty =
    OK. Any problem means fail closed. Also rejects traversal/symlink entries
    and files present on disk but missing from the manifest (when
    'expect_exact' is true).
    """
    problems = []
    listed = set(manifest.get("files", {}))
    for rel, digest in sorted(manifest.get("files", {}).items()):
        p = os.path.join(root, rel)
        if os.path.islink(p):
            problems.append("symlink in manifest: %s" % rel)
            continue
        try:
            _safe_relpath(root, p)
        except SnapshotError as exc:
            problems.append(str(exc))
            continue
        if not os.path.isfile(p):
            problems.append("missing file: %s" % rel)
            continue
        actual = sha256_file(p)
        if actual != digest:
            problems.append("digest mismatch: %s (manifest %s, actual %s)"
                            % (rel, digest, actual))
    if manifest.get("expect_exact"):
        on_disk = set(snapshot_dir(root))
        for extra in sorted(on_disk - listed):
            problems.append("unexpected file on disk not in manifest: %s" % extra)
    return problems
