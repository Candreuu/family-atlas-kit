#!/usr/bin/env python3
"""Family Atlas Kit. Run: python3 atlas.py --help"""
import sys

if sys.version_info < (3, 10):
    sys.exit("Family Atlas Kit needs Python 3.10 or newer. You have " + sys.version.split()[0])
from atlas.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
