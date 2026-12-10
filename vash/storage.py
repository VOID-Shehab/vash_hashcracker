"""
Phase 4 - Storage (now backed by SQLite via database.py)
==========================================================
This module is the public save/load API used by cli.py.
It delegates all persistence to vash.database so that cli.py
doesn't need to know about SQL at all.
"""

from __future__ import annotations

from vash.database import (
    save_identify_result,
    save_crack_result,
    load_identify_results,
    load_crack_results,
)

__all__ = [
    "save_identify_result",
    "save_crack_result",
    "load_identify_results",
    "load_crack_results",
]
