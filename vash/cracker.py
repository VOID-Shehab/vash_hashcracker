"""
Phase 2 - Dictionary Cracker
=============================
Pure Python, parallelized with multiprocessing (not threading - this is what
actually bypasses the GIL and uses both cores). Supports all 5 types from
identifier.py: MD5, SHA-1, SHA-256, NTLM, bcrypt.

Salted hashes (21 Nov 2026): crack() takes an optional `salt`. Default is
None - no salt, exactly the original behavior, untouched. When a salt is
given (MD5/SHA-1/SHA-256/NTLM only), each candidate is tried both as
word+salt and salt+word, since the concatenation order isn't standard and
guessing wrong silently would just look like "not found". bcrypt never
takes an external salt - its salt is already embedded in the hash string
itself, so passing one is a usage error (raises ValueError).

CANCELLED IDEA (20 Nov 2026): a GPU/OpenCL engine (--engine cpu|gpu) was
explored and briefly added here, with the C/kernel code kept at vash/gpu/
for reference. It was never verified on real GPU hardware and the decision
was reversed the same day - back to CPU-only, as originally planned. The
vash/gpu/ files are left in place (each now says "CANCELLED" at the top)
in case this is revisited later, but crack() no longer calls them.
"""

from __future__ import annotations

import hashlib
import multiprocessing
import sys

from vash.md4 import md4

# Below this many words, just hash sequentially in-process - spawning a
# multiprocessing.Pool costs more than it saves for a small wordlist. The
# cost is worst on Windows (spawn-based: each worker re-imports Python and
# every module from scratch, which can take hundreds of ms per process),
# but even on Linux it's pure overhead for a job that finishes in
# microseconds either way.
# shortcut: fixed threshold, not measured per-machine. Upgrade: benchmark
# Pool startup cost at runtime if this number ever needs tuning.
MIN_WORDS_FOR_POOL = 5000

_CPU_HASHERS = {
    "MD5": lambda w: hashlib.md5(w.encode()).hexdigest(),
    "SHA-1": lambda w: hashlib.sha1(w.encode()).hexdigest(),
    "SHA-256": lambda w: hashlib.sha256(w.encode()).hexdigest(),
    "NTLM": lambda w: md4(w.encode("utf-16-le")).hex(),
}


def _read_wordlist(wordlist_path: str) -> list[str]:
    with open(wordlist_path, encoding="utf-8", errors="ignore") as f:
        return [line.rstrip("\n\r") for line in f if line.strip()]


def _check_chunk(args: tuple[list[str], str, str, str | None]) -> str | None:
    """Run in a worker process: try every word in `words` against the target.

    With no salt, tries the word alone (original, unchanged behavior). With a
    salt, tries both word+salt and salt+word, since concatenation order isn't
    standardized.
    """
    words, target_hash, hash_type, salt = args
    hasher = _CPU_HASHERS[hash_type]
    target = target_hash.strip().lower()
    for w in words:
        if salt is None:
            if hasher(w) == target:
                return w
        else:
            if hasher(w + salt) == target or hasher(salt + w) == target:
                return w
    return None


def _crack_bcrypt(hash_value: str, words: list[str]) -> str | None:
    # bcrypt's own cost factor already dominates the time, and bcrypt.checkpw
    # needs the C extension's internal state per call, so this stays sequential
    # (multiprocessing overhead would not pay for itself here).
    import bcrypt

    target = hash_value.strip().encode()
    for w in words:
        try:
            if bcrypt.checkpw(w.encode(), target):
                return w
        except ValueError:
            # malformed bcrypt hash string - not our problem here, let crack() surface it
            raise
    return None


def crack(hash_value: str, hash_type: str, wordlist_path: str,
          processes: int | None = None, salt: str | None = None) -> str | None:
    """
    Try to recover the plaintext behind `hash_value` of type `hash_type` using
    the words in `wordlist_path`. Returns the matching word, or None.

    `salt`, if given, is combined with each candidate word (both orders are
    tried - see module docstring) before hashing. Default is None: no salt,
    same behavior as before salting was added.
    """
    words = _read_wordlist(wordlist_path)
    if not words:
        return None

    if hash_type == "bcrypt":
        if salt is not None:
            raise ValueError(
                "bcrypt already has its salt embedded in the hash string - "
                "do not pass --salt for bcrypt."
            )
        return _crack_bcrypt(hash_value, words)

    if hash_type not in _CPU_HASHERS:
        raise ValueError(f"Unsupported hash type for cracking: {hash_type!r}")

    n = processes or multiprocessing.cpu_count()
    n = max(1, min(n, len(words)))
    small_job = len(words) < MIN_WORDS_FOR_POOL
    chunk_size = max(1, -(-len(words) // n))  # ceil division
    chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]
    tasks = [(c, hash_value, hash_type, salt) for c in chunks]

    if n == 1 or small_job:
        for t in tasks:
            found = _check_chunk(t)
            if found is not None:
                return found
        return None

    with multiprocessing.Pool(n) as pool:
        for found in pool.imap_unordered(_check_chunk, tasks):
            if found is not None:
                pool.terminate()
                return found
    return None


if __name__ == "__main__":
    # Quick manual check: python -m vash.cracker <hash> <type> <wordlist>
    if len(sys.argv) != 4:
        print("usage: python -m vash.cracker <hash> <type> <wordlist>")
        sys.exit(1)
    result = crack(sys.argv[1], sys.argv[2], sys.argv[3])
    print(result if result else "NOT FOUND")
