#!/usr/bin/env bash
# Resolve Git LFS pointer files to real content for a PUBLIC GitHub repo,
# verifying SHA-256 against the pointer oid. Usage:
#   ./resolve-lfs-pointers.sh <repo_dir> <owner> <repo> <branch> <path1> [path2 ...]
# Each path may be a file or directory (searched recursively for LFS pointers).
set -u
REPO_DIR="$1"; OWNER="$2"; REPO="$3"; BRANCH="$4"; shift 4
cd "$REPO_DIR" || exit 1
resolve_file() {
  local f="$1"
  # detect LFS pointer
  if ! head -c 60 "$f" 2>/dev/null | grep -q 'git-lfs.github.com/spec'; then
    return 0
  fi
  local expected size url actual
  expected=$(grep -oP 'oid sha256:\K[a-f0-9]+' "$f" | head -1)
  size=$(grep -oP '^size \K[0-9]+' "$f" | head -1)
  [ -z "$expected" ] && { echo "NO-OID $f"; return 1; }
  url="https://media.githubusercontent.com/media/${OWNER}/${REPO}/${BRANCH}/${f}"
  curl -sL -o "$f.real" "$url"
  actual=$(sha256sum "$f.real" | cut -d' ' -f1)
  if [ "$actual" = "$expected" ]; then
    mv "$f.real" "$f"
    echo "OK       $f ($(stat -c%s "$f")b) sha=VERIFIED"
  else
    echo "MISMATCH $f expected=$expected actual=$actual"
    rm -f "$f.real"
    return 1
  fi
}
for p in "$@"; do
  if [ -d "$p" ]; then
    find "$p" -type f | while read -r f; do resolve_file "$f"; done
  elif [ -f "$p" ]; then
    resolve_file "$p"
  else
    echo "MISSING  $p"
  fi
done
