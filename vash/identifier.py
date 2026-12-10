"""
Phase 1 - Hash Identifier
==========================
Identifies hash types (MD5, SHA-1, SHA-256, NTLM, bcrypt) based on:
  1. Length
  2. Format / regex pattern
  3. A simple scoring system for conflicts (especially MD5 versus NTLM,
     since both are 32 hex characters and cannot be distinguished with 100%
     certainty without context)

Inspired by the operation of the hashID tool (length + regex signatures).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Regex signatures for each type
# ---------------------------------------------------------------------------
HEX32_RE = re.compile(r"^[a-fA-F0-9]{32}$")        # MD5 / NTLM
HEX40_RE = re.compile(r"^[a-fA-F0-9]{40}$")        # SHA-1
HEX64_RE = re.compile(r"^[a-fA-F0-9]{64}$")        # SHA-256
BCRYPT_RE = re.compile(r"^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$")  # bcrypt


@dataclass
class HashGuess:
    """One guess for the hash type with a confidence score."""
    name: str
    confidence: int  # 0-100
    note: str = ""


@dataclass
class IdentificationResult:
    raw_input: str
    guesses: list[HashGuess] = field(default_factory=list)

    @property
    def best(self) -> HashGuess | None:
        if not self.guesses:
            return None
        return max(self.guesses, key=lambda g: g.confidence)

    def __str__(self) -> str:
        if not self.guesses:
            return f"[!] Hash type could not be identified: {self.raw_input!r}"
        lines = [f"[*] Entered hash: {self.raw_input}"]
        for g in sorted(self.guesses, key=lambda x: -x.confidence):
            marker = "*" if g is self.best else " "
            lines.append(f"  {marker} {g.name:<10} Confidence: {g.confidence:>3}%  {g.note}")
        return "\n".join(lines)


def identify(hash_string: str) -> IdentificationResult:
    """
    Identifies possible hash types. Returns an IdentificationResult containing
    all possibilities ordered by confidence (useful for conflicts such as MD5
    versus NTLM).
    """
    h = hash_string.strip()
    result = IdentificationResult(raw_input=h)

    if not h:
        return result

    # bcrypt - The easiest case because it has a distinctive prefix; check it first
    if BCRYPT_RE.match(h):
        result.guesses.append(
            HashGuess("bcrypt", 100, "Exact match for bcrypt format ($2a$/$2b$/$2y$ + cost + salt+hash)")
        )
        return result

    # SHA-256 - 64 hex characters; no real conflict with another type in this list
    if HEX64_RE.match(h):
        result.guesses.append(
            HashGuess("SHA-256", 95, "64 hex characters - exactly matches the SHA-256 length")
        )
        return result

    # SHA-1 - 40 hex characters
    if HEX40_RE.match(h):
        result.guesses.append(
            HashGuess("SHA-1", 90, "40 hex characters - exactly matches the SHA-1 length")
        )
        return result

    # MD5 vs NTLM - both are exactly the same length (32 hex characters), with no
    # structural difference between them. Use a simple scoring system: MD5 is much
    # more common in general use, so it gets slightly higher confidence as the
    # first guess, while NTLM remains a clear possibility.
    if HEX32_RE.match(h):
        result.guesses.append(
            HashGuess("MD5", 55, "32 hex characters - the statistically most common probability for this length")
        )
        result.guesses.append(
            HashGuess("NTLM", 45, "32 hex characters - a likely possibility with the same structural signature; context (hash source) is needed for confirmation")
        )
        return result

    # No match with any known type
    return result


# ---------------------------------------------------------------------------
# Direct execution for quick testing outside the CLI
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    samples = [
        "5f4dcc3b5aa765d61d8327deb882cf99",   # MD5-length example (fake)
        "da39a3ee5e6b4b0d3255bfef95601890afd80709",  # SHA-1-length example (fake)
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",  # SHA-256-length (fake)
        "$2b$12$abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0",  # bcrypt shape (fake, 53 chars after $2b$12$)
        "not_a_hash_at_all",
    ]
    for s in samples:
        print(identify(s))
        print()
