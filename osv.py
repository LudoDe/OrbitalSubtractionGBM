#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OSV - orbital background subtraction for Fermi/GBM.

Usage
-----
    python osv.py                 # start the Tk GUI
    python osv.py --help          # command line data options
    python osv.py ver             # print the version
    python osv.py convert DATE    # UT date -> Fermi MET
    python osv.py getdata ...     # download daily GBM files
    python osv.py doconfig        # edit the user configuration
    python osv.py checkdeps       # verify the Python dependencies
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from osv_gui.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
