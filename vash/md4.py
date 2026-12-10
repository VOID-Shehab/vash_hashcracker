"""Pure-Python MD4 (RFC 1320) - used for NTLM since hashlib in some builds
(OpenSSL 3.x with the legacy provider disabled) does not expose 'md4'.
shortcut: one-shot digest only (no streaming update()); fine for NTLM
password hashing where inputs are short. Upgrade: swap for hashlib.new('md4')
if the target environment's OpenSSL build supports it.
"""
from __future__ import annotations
import struct


def _lrot(x: int, n: int) -> int:
    x &= 0xFFFFFFFF
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def _f(x, y, z):
    return (x & y) | (~x & z)


def _g(x, y, z):
    return (x & y) | (x & z) | (y & z)


def _h(x, y, z):
    return x ^ y ^ z


_S1 = [3, 7, 11, 19]
_S2 = [3, 5, 9, 13]
_S3 = [3, 9, 11, 15]
_ORDER2 = [0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14, 3, 7, 11, 15]
_ORDER3 = [0, 8, 4, 12, 2, 10, 6, 14, 1, 9, 5, 13, 3, 11, 7, 15]


def md4(data: bytes) -> bytes:
    """Return the 16-byte MD4 digest of data."""
    msg = bytearray(data)
    bitlen = (len(data) * 8) & 0xFFFFFFFFFFFFFFFF
    msg.append(0x80)
    while len(msg) % 64 != 56:
        msg.append(0)
    msg += struct.pack("<Q", bitlen)

    a, b, c, d = 0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476

    for off in range(0, len(msg), 64):
        x = struct.unpack_from("<16I", msg, off)
        aa, bb, cc, dd = a, b, c, d

        for i in range(16):
            t = (a + _f(b, c, d) + x[i]) & 0xFFFFFFFF
            a, b, c, d = d, _lrot(t, _S1[i % 4]), b, c

        for i, k in enumerate(_ORDER2):
            t = (a + _g(b, c, d) + x[k] + 0x5A827999) & 0xFFFFFFFF
            a, b, c, d = d, _lrot(t, _S2[i % 4]), b, c

        for i, k in enumerate(_ORDER3):
            t = (a + _h(b, c, d) + x[k] + 0x6ED9EBA1) & 0xFFFFFFFF
            a, b, c, d = d, _lrot(t, _S3[i % 4]), b, c

        a = (a + aa) & 0xFFFFFFFF
        b = (b + bb) & 0xFFFFFFFF
        c = (c + cc) & 0xFFFFFFFF
        d = (d + dd) & 0xFFFFFFFF

    return struct.pack("<4I", a, b, c, d)


if __name__ == "__main__":
    vectors = {
        b"": "31d6cfe0d16ae931b73c59d7e0c089c0",
        b"a": "bde52cb31de33e46245e05fbdbd6fb24",
        b"abc": "a448017aaf21d8525fc10ae87aa6729d",
        b"message digest": "d9130a8164549fe818874806e1c7014b",
    }
    ok = True
    for msg, expected in vectors.items():
        got = md4(msg).hex()
        status = "OK" if got == expected else "FAIL"
        if got != expected:
            ok = False
        print(f"[{status}] md4({msg!r}) = {got}  (expected {expected})")

    ntlm = md4("password".encode("utf-16-le")).hex()
    expected_ntlm = "8846f7eaee8fb117ad06bdd830b7586c"
    status = "OK" if ntlm == expected_ntlm else "FAIL"
    if ntlm != expected_ntlm:
        ok = False
    print(f"[{status}] NTLM('password') = {ntlm}  (expected {expected_ntlm})")

    print("\nALL PASS" if ok else "\nSOME FAILED")
