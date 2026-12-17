#!/usr/bin/env python3
"""Copy src/offpalette into the skill folder so `npx skills add` installs a self-contained skill.
Run after any change under src/. A test fails if the copy has drifted."""
import filecmp
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "offpalette")
DST = os.path.join(ROOT, "skills", "offpalette", "scripts", "_vendor", "offpalette")


def files(base):
    out = []
    for d, ds, fs in os.walk(base):
        ds[:] = [x for x in ds if x != "__pycache__"]
        out += [os.path.relpath(os.path.join(d, f), base) for f in fs if not f.endswith(".pyc")]
    return sorted(out)


def in_sync():
    if not os.path.isdir(DST) or files(SRC) != files(DST):
        return False
    return all(filecmp.cmp(os.path.join(SRC, f), os.path.join(DST, f), shallow=False) for f in files(SRC))


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if in_sync() else 1)
    shutil.rmtree(DST, ignore_errors=True)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print("synced", len(files(DST)), "files")
