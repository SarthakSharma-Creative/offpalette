#!/usr/bin/env python3
"""Entry point for the skill. Uses the vendored package next to this file, or a pip-installed one."""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(_here, "_vendor"), os.path.join(_here, "..", "..", "..", "src")):
    if os.path.isdir(os.path.join(_p, "offpalette")):
        sys.path.insert(0, _p)
        break

from offpalette.core import main  # noqa: E402

if __name__ == "__main__":
    main()
