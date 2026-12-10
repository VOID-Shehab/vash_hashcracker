"""
Phase 5 - Encoding/Decoding Module
====================================
A module completely separate from hashing logic, because encoding is reversible
and fundamentally different from hashing, which is one-way.

Currently supported scheme: Base64 (via the standard library). The
`scheme` parameter is kept so more schemes (Hex, URL encoding, ROT13, ...)
can be added later without changing the public encode()/decode() signature
or cli.py.

Base64 is an encoding format, not encryption. It does not provide
confidentiality - anyone can decode it back to the original text.
"""

from __future__ import annotations

import base64
import binascii


def _encode_base64(text: str) -> str:
    """Encode a Unicode string (including Arabic or English) as Base64.

    Raises:
        TypeError: If text is not a string.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    encoded_bytes = base64.b64encode(text.encode("utf-8"))
    return encoded_bytes.decode("ascii")


def _decode_base64(encoded_text: str) -> str:
    """Decode Base64 text back into its original Unicode string.

    Raises:
        TypeError: If encoded_text is not a string.
        ValueError: If the input is not valid Base64 or does not contain
            valid UTF-8 text.
    """
    if not isinstance(encoded_text, str):
        raise TypeError("encoded_text must be a string")

    try:
        decoded_bytes = base64.b64decode(encoded_text, validate=True)
        return decoded_bytes.decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise ValueError(
            "Invalid input: expected valid Base64 containing UTF-8 text."
        ) from exc


# Scheme registry - add new schemes here (e.g. "hex", "rot13") without
# touching encode()/decode() or cli.py.
_ENCODERS = {
    "base64": _encode_base64,
}
_DECODERS = {
    "base64": _decode_base64,
}


def encode(text: str, scheme: str) -> str:
    """Encode `text` using `scheme`. Currently only 'base64' is supported."""
    if scheme not in _ENCODERS:
        raise ValueError(f"Unsupported encoding scheme: {scheme!r}")
    return _ENCODERS[scheme](text)


def decode(text: str, scheme: str) -> str:
    """Decode `text` using `scheme`. Currently only 'base64' is supported."""
    if scheme not in _DECODERS:
        raise ValueError(f"Unsupported encoding scheme: {scheme!r}")
    return _DECODERS[scheme](text)
