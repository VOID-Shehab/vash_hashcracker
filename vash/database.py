"""
Phase 4 - Database Layer (SQLite)
===================================
Stores every CLI output (identify + crack results) in a local SQLite database.
Uses only the Python standard library — no extra pip dependencies.

Database location: results/vash.db  (auto-created on first run)

Tables
------
  identify_results
      id          INTEGER  PRIMARY KEY AUTOINCREMENT
      hash_value  TEXT     NOT NULL
      best_guess  TEXT              -- best hash type name, or NULL if unknown
      confidence  INTEGER           -- best guess confidence (0-100), or NULL
      all_guesses TEXT              -- JSON string: [{name, confidence, note}, ...]
      created_at  TEXT     NOT NULL -- ISO-8601 UTC timestamp

  crack_results
      id          INTEGER  PRIMARY KEY AUTOINCREMENT
      hash_value  TEXT     NOT NULL
      hash_type   TEXT     NOT NULL
      wordlist    TEXT     NOT NULL -- path used
      salt        TEXT              -- NULL when no salt was given
      password    TEXT              -- NULL when not found
      success     INTEGER  NOT NULL -- 1 = found, 0 = not found
      created_at  TEXT     NOT NULL -- ISO-8601 UTC timestamp
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


# ---------------------------------------------------------------------------
# Default DB path — relative to project root (results/vash.db)
# ---------------------------------------------------------------------------
_DEFAULT_DB = Path(__file__).parent.parent / "results" / "vash.db"


def _now_utc() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open (and initialise if necessary) the SQLite database."""
    path = Path(db_path) if db_path else _DEFAULT_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    """Create tables if they don't exist yet (idempotent)."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS identify_results (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            hash_value  TEXT    NOT NULL,
            best_guess  TEXT,
            confidence  INTEGER,
            all_guesses TEXT,
            created_at  TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS crack_results (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            hash_value  TEXT    NOT NULL,
            hash_type   TEXT    NOT NULL,
            wordlist    TEXT    NOT NULL,
            salt        TEXT,
            password    TEXT,
            success     INTEGER NOT NULL,
            created_at  TEXT    NOT NULL
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Public write helpers
# ---------------------------------------------------------------------------

def save_identify_result(
    hash_value: str,
    best_guess: str | None,
    confidence: int | None,
    all_guesses: list[dict],
    db_path: str | Path | None = None,
) -> int:
    """
    Persist an identify-command result.

    Parameters
    ----------
    hash_value  : The raw hash string the user submitted.
    best_guess  : Name of the top-scored guess, or None if unrecognised.
    confidence  : Confidence score (0–100) of the best guess, or None.
    all_guesses : Full list of HashGuess dicts (name, confidence, note).
    db_path     : Override the default DB path (useful in tests).

    Returns the new row's id.
    """
    with _get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO identify_results
                (hash_value, best_guess, confidence, all_guesses, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                hash_value,
                best_guess,
                confidence,
                json.dumps(all_guesses, ensure_ascii=False),
                _now_utc(),
            ),
        )
        conn.commit()
        return cur.lastrowid


def save_crack_result(
    hash_value: str,
    hash_type: str,
    wordlist: str,
    password: str | None,
    salt: str | None = None,
    db_path: str | Path | None = None,
) -> int:
    """
    Persist a crack-command result.

    Parameters
    ----------
    hash_value : The hash that was attacked.
    hash_type  : e.g. "MD5", "SHA-1", "bcrypt".
    wordlist   : Path to the wordlist file.
    password   : The recovered plaintext, or None if not found.
    salt       : The salt used (if any), or None.
    db_path    : Override the default DB path (useful in tests).

    Returns the new row's id.
    """
    with _get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO crack_results
                (hash_value, hash_type, wordlist, salt, password, success, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                hash_value,
                hash_type,
                os.path.abspath(wordlist),
                salt,
                password,
                1 if password is not None else 0,
                _now_utc(),
            ),
        )
        conn.commit()
        return cur.lastrowid


# ---------------------------------------------------------------------------
# Public read helpers (used by `vash history`)
# ---------------------------------------------------------------------------

def load_identify_results(
    limit: int = 50,
    db_path: str | Path | None = None,
) -> list[sqlite3.Row]:
    """Return the most recent `limit` identify results, newest first."""
    with _get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM identify_results ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return rows


def load_crack_results(
    limit: int = 50,
    db_path: str | Path | None = None,
) -> list[sqlite3.Row]:
    """Return the most recent `limit` crack results, newest first."""
    with _get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM crack_results ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return rows


def get_db_path(db_path: str | Path | None = None) -> Path:
    """Return the resolved database path (creates results/ dir if needed)."""
    path = Path(db_path) if db_path else _DEFAULT_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
