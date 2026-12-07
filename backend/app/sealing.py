"""Encrypts ("seals") challenge texts with a key that is derived from the right answer.

Only who knows the answer can open the text (docs/backend-entscheide.md, sections 5, 6 and 16):

    key = derive_key("1234", key_salt)        # build script and endpoint, same result
    stored = seal(key, "Striker = athlete T-1234")
    open_sealed(key, stored)                  # -> "Striker = athlete T-1234"

AES-GCM encrypts and also adds a tag (a check value). With a wrong key or a changed text the
tag does not match and open_sealed fails, instead of returning unreadable bytes.

The stored text contains everything needed to open it except the key, separated by "$":

    aesgcm$<nonce as hex>$<ciphertext with tag as hex>
"""

import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.hashing import N, P, R, _scrypt

KEY_BYTES = 32  # AES-256
NONCE_BYTES = 12  # the size AES-GCM is made for
SALT_BYTES = 16

PREFIX = "aesgcm"


def new_salt() -> bytes:
    """A new random key salt. The build script stores one per challenge in content.db.

    It must be a different salt than the one of the answer hash. With the same salt the key
    would be equal to the hash in game.db, and everybody could open the texts (section 16).
    """
    return os.urandom(SALT_BYTES)


def derive_key(normalized: str, salt: bytes) -> bytes:
    """Derives the AES key from a normalized answer (app/normalize.py) with scrypt.

    Same answer and same salt always give the same key. That is how the endpoint gets the key
    the build script used, without the key being stored anywhere before the challenge is solved.
    """
    return _scrypt(normalized, salt, N, R, P, KEY_BYTES)


def seal(key: bytes, plaintext: str) -> str:
    """Encrypts a text. Every call uses a new random nonce, so the same text never looks the same.

    A nonce ("number used once") must never repeat with the same key. Otherwise AES-GCM
    leaks how the two texts differ.
    """
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), None)
    return f"{PREFIX}${nonce.hex()}${ciphertext.hex()}"


def open_sealed(key: bytes, stored: str) -> str:
    """Decrypts a sealed text. ValueError if it is broken, the key is wrong or the text was changed."""
    parts = stored.split("$")
    if len(parts) != 3 or parts[0] != PREFIX:
        raise ValueError("not a sealed text")
    nonce, ciphertext = bytes.fromhex(parts[1]), bytes.fromhex(parts[2])
    if len(nonce) != NONCE_BYTES:
        raise ValueError("wrong nonce length")
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, None).decode("utf-8")
    except InvalidTag:
        raise ValueError("wrong key or changed text") from None
