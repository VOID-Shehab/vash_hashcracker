#!/usr/bin/env python3
"""CLI entry point for Vash.

Usage:
    python main.py hash identify <hash>
    python main.py hash crack <hash> -t MD5 -w wordlist.txt
    python main.py encode <text> --type base64
    python main.py history crack

Identical to running `python -m vash.cli` - this file just exposes that
same CLI as `python main.py` (no logic of its own).
"""
import sys

from vash.cli import main

if __name__ == "__main__":
    sys.exit(main())
