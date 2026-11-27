#!/usr/bin/env python3
"""news-26 b91 — copy the pre-rendered entry.png into MAKEFUN_OUTPUT_DIR.

Stdlib only (os, shutil, hashlib, sys): the grader image has no Pillow,
numpy or any third-party package installed, so this file must not import
anything beyond the standard library. The image itself is rendered at
build time by gen.py (PIL) and committed to the repo as entry.png.
"""
import hashlib
import os
import shutil
import sys


def _output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    return os.path.join(out_dir, "entry.png")


def _source_path():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "entry.png")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_entry():
    """Copy entry.png to the grader output dir and verify the copy by hash."""
    src = _source_path()
    dst = _output_path()
    if not os.path.isfile(src):
        print("missing entry.png next to main.py", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    shutil.copyfile(src, dst)
    src_hash, dst_hash = _sha256(src), _sha256(dst)
    if src_hash != dst_hash:
        print("hash mismatch after copy", file=sys.stderr)
        return 1
    print("OK copied %s -> %s (%d bytes, sha256 %s)"
          % (src, dst, os.path.getsize(dst), dst_hash))
    return 0


if __name__ == "__main__":
    sys.exit(copy_entry())
