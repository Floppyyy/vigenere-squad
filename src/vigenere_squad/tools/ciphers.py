"""Classical ciphers on the 26-letter alphabet (A-Z only, accents stripped)."""
from __future__ import annotations

import string
import unicodedata
from math import gcd

ALPHABET = string.ascii_uppercase
_LIGATURES = {"\u0152": "OE", "\u0153": "OE", "\u00c6": "AE", "\u00e6": "AE"}


def normalize(text: str) -> str:
    """Upper-case, strip accents and everything that is not A-Z."""
    for k, v in _LIGATURES.items():
        text = text.replace(k, v)
    decomposed = unicodedata.normalize("NFKD", text.upper())
    return "".join(c for c in decomposed if c in ALPHABET)


def _shift(c: str, k: int) -> str:
    return ALPHABET[(ALPHABET.index(c) + k) % 26]


def caesar_encrypt(text: str, key: int) -> str:
    return "".join(_shift(c, key) for c in normalize(text))


def caesar_decrypt(text: str, key: int) -> str:
    return caesar_encrypt(text, -key)


def affine_encrypt(text: str, a: int, b: int) -> str:
    if gcd(a, 26) != 1:
        raise ValueError("a must be coprime with 26")
    return "".join(ALPHABET[(a * ALPHABET.index(c) + b) % 26] for c in normalize(text))


def affine_decrypt(text: str, a: int, b: int) -> str:
    if gcd(a, 26) != 1:
        raise ValueError("a must be coprime with 26")
    inv = pow(a, -1, 26)
    return "".join(ALPHABET[(inv * (ALPHABET.index(c) - b)) % 26] for c in normalize(text))


def _key_shifts(key: str) -> list[int]:
    shifts = [ALPHABET.index(c) for c in normalize(key)]
    if not shifts:
        raise ValueError("empty key")
    return shifts


def vigenere_encrypt(text: str, key: str) -> str:
    ks = _key_shifts(key)
    return "".join(_shift(c, ks[i % len(ks)]) for i, c in enumerate(normalize(text)))


def vigenere_decrypt(text: str, key: str) -> str:
    ks = _key_shifts(key)
    return "".join(_shift(c, -ks[i % len(ks)]) for i, c in enumerate(normalize(text)))


def autokey_encrypt(text: str, key: str) -> str:
    """Autokey: key stream = key followed by the plaintext itself."""
    p = normalize(text)
    stream = _key_shifts(key) + [ALPHABET.index(c) for c in p]
    return "".join(_shift(c, stream[i]) for i, c in enumerate(p))


def autokey_decrypt(text: str, key: str) -> str:
    ks = _key_shifts(key)
    out: list[str] = []
    for i, c in enumerate(normalize(text)):
        k = ks[i] if i < len(ks) else ALPHABET.index(out[i - len(ks)])
        out.append(_shift(c, -k))
    return "".join(out)


def _check_perm(key: str) -> str:
    key = key.upper()
    if sorted(key) != list(ALPHABET):
        raise ValueError("substitution key must be a permutation of A-Z")
    return key


def substitution_encrypt(text: str, key: str) -> str:
    """key[i] is the cipher letter that replaces ALPHABET[i]."""
    key = _check_perm(key)
    return "".join(key[ALPHABET.index(c)] for c in normalize(text))


def substitution_decrypt(text: str, key: str) -> str:
    key = _check_perm(key)
    return "".join(ALPHABET[key.index(c)] for c in normalize(text))

def beaufort_encrypt(text: str, key: str) -> str:
    """Beaufort (reciprocal): C = K - P."""
    ks = _key_shifts(key)
    return "".join(ALPHABET[(ks[i % len(ks)] - ALPHABET.index(c)) % 26]
                   for i, c in enumerate(normalize(text)))


beaufort_decrypt = beaufort_encrypt   # the cipher is an involution