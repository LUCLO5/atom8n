"""Check that a Solana address is well formed: base58 that decodes to exactly 32 bytes.

This proves the format only. It cannot show who controls the wallet.
"""

import sys

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def decode(s: str) -> bytes:
    n = 0
    for ch in s:
        n = n * 58 + ALPHABET.index(ch)  # raises ValueError on 0, O, I, l
    body = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return b"\0" * (len(s) - len(s.lstrip("1"))) + body


def on_curve(b: bytes) -> bool:
    """True if the bytes are an Ed25519 point, as ordinary wallet keys are."""
    p = 2**255 - 19
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    if y >= p:
        return False
    d = -121665 * pow(121666, -1, p) % p
    x2 = (y * y - 1) * pow(d * y * y + 1, -1, p) % p
    return x2 == 0 or pow(x2, (p - 1) // 2, p) == 1


def valid(s: str) -> bool:
    try:
        return len(decode(s)) == 32
    except ValueError:
        return False


if __name__ == "__main__":
    a = sys.argv[1]
    ok = valid(a)
    print(f"{a}: {'valid 32-byte address' if ok else 'INVALID'}{', ordinary wallet key' if ok and on_curve(decode(a)) else ''}")
    raise SystemExit(not ok)
