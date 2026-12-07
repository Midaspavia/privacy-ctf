"""Hashes the answers (flags) with scrypt and checks a player's answer against the stored hash.

A hash is a one-way street: from the answer we get a check value, but the answer cannot be
calculated back from it. We can only test whether an input gives the same check value
(docs/backend-entscheide.md, section 3 and 15).

The input is always a normalized string (app/normalize.py). The build script hashes the
normalized reference answer, the endpoint hashes every candidate of the player's answer:

    stored = make_hash("1234")                                  # build script, once
    check(candidates("id", "T-1234", prefix="T"), stored)       # endpoint -> True

The stored text contains everything needed for the check, separated by "$":

    scrypt$16384$8$1$<salt as hex>$<hash as hex>

So the cost parameters can be changed later without breaking hashes that already exist.
"""

import hashlib
import hmac
import os
from typing import Iterable

# Cost of one hash. n = memory and time (power of 2), r = block size, p = parallel runs.
# n=2**14, r=8 needs 16 MiB and about 25 ms. A text answer hashes every word on its own
# (up to about 67 different words for 200 characters), so one hash must stay cheap (section 15).
N = 2**14
R = 8
P = 1
SALT_BYTES = 16  # a new random salt for every hash
KEY_BYTES = 32  # length of the hash

PREFIX = "scrypt"


def _scrypt(text: str, salt: bytes, n: int, r: int, p: int, dklen: int) -> bytes:
    # maxmem: OpenSSL refuses more than 32 MiB by default ("memory limit exceeded").
    # scrypt needs about 128 * n * r bytes, we allow twice that.
    return hashlib.scrypt(
        text.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=dklen, maxmem=2 * 128 * n * r + 1024 * 1024
    )


def make_hash(normalized: str, salt: bytes | None = None) -> str:
    """Hashes one normalized answer. Without a salt, a new random one is chosen.

    Passing a salt is only meant for tests (same input -> same output).
    """
    if salt is None:
        salt = os.urandom(SALT_BYTES)
    digest = _scrypt(normalized, salt, N, R, P, KEY_BYTES)
    return f"{PREFIX}${N}${R}${P}${salt.hex()}${digest.hex()}"


def _parse(stored: str) -> tuple[int, int, int, bytes, bytes]:
    """Splits the stored text into n, r, p, salt and hash. ValueError if it is broken."""
    parts = stored.split("$")
    if len(parts) != 6 or parts[0] != PREFIX:
        raise ValueError("not a scrypt hash")
    n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
    return n, r, p, bytes.fromhex(parts[4]), bytes.fromhex(parts[5])


def find_match(candidates: Iterable[str], stored: str) -> str | None:
    """Returns the first candidate whose hash equals the stored hash, or None.

    The matching candidate is the normalized reference answer. Step 7 derives the decryption
    key from it, so for a text answer we must know which word matched (section 16).

    hmac.compare_digest compares in constant time: it always looks at all bytes, so the time it
    takes does not tell how many bytes at the start were right.
    """
    n, r, p, salt, expected = _parse(stored)
    for candidate in candidates:
        if hmac.compare_digest(_scrypt(candidate, salt, n, r, p, len(expected)), expected):
            return candidate
    return None


def check(candidates: Iterable[str], stored: str) -> bool:
    """True if the hash of any candidate equals the stored hash."""
    return find_match(candidates, stored) is not None
