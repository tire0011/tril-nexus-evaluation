#!/usr/bin/env python3
"""Pinned fetch of upstream NEXUS-170-DESIGN-B-R1R1 schemas/fixtures.

Why this exists: the upstream project TRIL-Nexus (DragOOneD01/TRIL-Nexus) is
licensed AGPL-3.0-only, and this evaluator repository is MIT. To avoid
redistributing AGPL-3.0-only artifacts inside an MIT history, the 75 upstream
JSON files are NOT vendored here. Instead this script fetches them on demand
from the pinned PUBLIC upstream commit into an ignored, isolated cache
directory (phase18/.upstream-cache/, see .gitignore) and verifies every file
byte-for-byte against the SHA-256 pin manifest in PROVENANCE.json /
SHA256SUMS.txt. Any mismatch aborts and nothing is written as verified.

Upstream stores most of these JSON files as Git LFS objects, so plain raw
fetches return LFS pointers; this script detects pointers and resolves them
through the public LFS batch API (read-only). A fully offline mode
(--offline-clone) resolves the same bytes from a local clone that has the
LFS objects, for reproduction without network access.

Standard library only. Read-only w.r.t. upstream. Exits non-zero on any
fetch or hash failure.

Usage:
  python phase18/fetch_upstream_r1r1.py                 # network fetch
  python phase18/fetch_upstream_r1r1.py --offline-clone /path/to/TRIL-Nexus
  PHASE18_UPSTREAM_CACHE=/custom/dir python phase18/fetch_upstream_r1r1.py
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import upstream_cache  # noqa: E402

UPSTREAM_OWNER = "DragOOneD01"
UPSTREAM_REPO = "TRIL-Nexus"
UPSTREAM_COMMIT = "5334647cba1ce42146328754347ecf628b49901b"
UPSTREAM_BASE_PATH = "NEXUS-170-DESIGN-B-R1R1"
RAW_BASE = ("https://raw.githubusercontent.com/%s/%s/%s/"
            % (UPSTREAM_OWNER, UPSTREAM_REPO, UPSTREAM_COMMIT))
LFS_BATCH_URL = ("https://github.com/%s/%s.git/info/lfs/objects/batch"
                 % (UPSTREAM_OWNER, UPSTREAM_REPO))


def load_pin_manifest():
    with open(os.path.join(HERE, "PROVENANCE.json"), encoding="utf-8") as fh:
        prov = json.load(fh)
    assert prov["pinned_upstream_commit"] == UPSTREAM_COMMIT, \
        "PROVENANCE.json pin does not match script pin"
    return prov["files"]


def upstream_relpath(local_rel):
    rel = local_rel.replace("\\", "/")
    for local_prefix, up_prefix in (("schemas-r1r1/", "schemas/"),
                                    ("fixtures-r1r1/", "fixtures/")):
        if rel.startswith(local_prefix):
            return UPSTREAM_BASE_PATH + "/" + up_prefix + rel[len(local_prefix):]
    raise ValueError("not a pinned upstream artifact: %s" % local_rel)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def http_get(url, timeout=60, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    return urllib.request.urlopen(req, timeout=timeout).read()


def parse_lfs_pointer(data):
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        return None
    lines = text.splitlines()
    if not lines or not lines[0].startswith("version https://git-lfs"):
        return None
    oid = size = None
    for line in lines:
        if line.startswith("oid sha256:"):
            oid = line.split(":", 1)[1].strip()
        elif line.startswith("size "):
            size = int(line.split()[1])
    if oid is None:
        return None
    return oid, size


def fetch_file(local_rel, cache_root):
    """Fetch one pinned file over the network, resolving LFS pointers via the
    public LFS batch API, and write it into the cache."""
    rel_up = upstream_relpath(local_rel)
    data = http_get(RAW_BASE + rel_up)
    ptr = parse_lfs_pointer(data)
    if ptr is not None:
        oid, size = ptr
        req = urllib.request.Request(
            LFS_BATCH_URL,
            data=json.dumps({
                "operation": "download",
                "transfers": ["basic"],
                "objects": [{"oid": oid, "size": size}],
            }).encode(),
            headers={"Accept": "application/vnd.git-lfs+json",
                     "Content-Type": "application/vnd.git-lfs+json",
                     "User-Agent": "phase18-pinned-fetch",
                     **({"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]}
                        if os.environ.get("GITHUB_TOKEN") else {})},
            method="POST")
        resp = json.loads(urllib.request.urlopen(req, timeout=60).read())
        obj = resp["objects"][0]
        if "error" in obj:
            raise RuntimeError("LFS batch error for %s: %s" % (local_rel, obj["error"]))
        href = obj["actions"]["download"]["href"]
        data = http_get(href, headers={
            **({"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]}
               if os.environ.get("GITHUB_TOKEN") else {})})
    dest = os.path.join(cache_root, local_rel.replace("\\", "/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as fh:
        fh.write(data)
    return data


def offline_bytes(local_rel, clone_dir):
    rel_up = upstream_relpath(local_rel)
    ptr = subprocess.run(
        ["git", "-C", clone_dir, "show", "%s:%s" % (UPSTREAM_COMMIT, rel_up)],
        capture_output=True, check=True).stdout
    parsed = parse_lfs_pointer(ptr)
    if parsed is None:
        return ptr
    oid, _size = parsed
    lfs_obj = os.path.join(clone_dir, ".git", "lfs", "objects",
                           oid[:2], oid[2:4], oid)
    if not os.path.isfile(lfs_obj):
        raise RuntimeError("LFS object missing in offline clone: %s" % oid)
    with open(lfs_obj, "rb") as fh:
        return fh.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline-clone", default=None,
                    help="resolve bytes from a local upstream clone (with LFS "
                         "objects) instead of the network")
    ap.add_argument("--cache", default=None,
                    help="override cache dir (default: phase18/.upstream-cache)")
    args = ap.parse_args()

    cache_root = args.cache or upstream_cache.cache_root()
    pins = load_pin_manifest()
    print("pinned upstream commit: %s (%d files)" % (UPSTREAM_COMMIT, len(pins)))
    print("cache dir: %s" % cache_root)

    failures = []
    for local_rel in sorted(pins):
        expected = pins[local_rel]
        try:
            if args.offline_clone:
                data = offline_bytes(local_rel, args.offline_clone)
                dest = os.path.join(cache_root, local_rel.replace("\\", "/"))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as fh:
                    fh.write(data)
            else:
                data = fetch_file(local_rel, cache_root)
            actual = sha256(data)
            if actual != expected:
                failures.append((local_rel, expected, actual))
                print("MISMATCH %s" % local_rel)
            else:
                print("ok       %s" % local_rel)
        except Exception as exc:  # noqa: BLE001
            failures.append((local_rel, expected, "ERROR %s" % exc))
            print("ERROR    %s: %s" % (local_rel, exc))

    if failures:
        print("\nFAILED: %d of %d files did not match the SHA-256 pin manifest"
              % (len(failures), len(pins)))
        return 1

    marker = os.path.join(cache_root, upstream_cache.VERIFIED_MARKER)
    os.makedirs(cache_root, exist_ok=True)
    with open(marker, "w", encoding="utf-8") as fh:
        fh.write("verified against PROVENANCE.json sha256 pins, upstream %s\n"
                 % UPSTREAM_COMMIT)
    print("\nAll %d files match the pin manifest. Marker written: %s"
          % (len(pins), marker))
    return 0


if __name__ == "__main__":
    sys.exit(main())
