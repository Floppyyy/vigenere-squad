"""Corpus construction (seeded) and quadgram-scorer loading. Train and test texts are disjoint."""
from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

from .tools import ciphers as C
from .tools.quadgram import QuadgramScorer

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
TRAIN_FILES = ["pg13951.txt", "pg17489.txt"]            # quadgram training only
CORPUS_FILES = ["pg4650.txt", "pg14155.txt", "pg800.txt", "pg5711.txt"]  # plaintext sources
LENGTHS = [80, 150, 300, 600, 1000, 2000]
CIPHERS = ["caesar", "affine", "vigenere", "autokey", "substitution", "beaufort"]
PER_CELL = 5


def read_body(name: str) -> str:
    text = (RAW / name).read_text(encoding="utf-8")
    m = re.search(r"\*\*\* START OF .*?\*\*\*", text)
    e = re.search(r"\*\*\* END OF ", text)
    return text[m.end():e.start()] if m and e else text


def load_scorer() -> QuadgramScorer:
    return QuadgramScorer(" ".join(read_body(n) for n in TRAIN_FILES))


def _random_key(rng: random.Random, cipher: str):
    if cipher == "caesar":
        return rng.randrange(1, 26)
    if cipher == "affine":
        return [rng.choice([1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25]), rng.randrange(26)]
    if cipher == "substitution":
        letters = list(C.ALPHABET)
        rng.shuffle(letters)
        return "".join(letters)
    return "".join(rng.choice(C.ALPHABET) for _ in range(rng.randint(3, 12)))


def _encrypt(cipher: str, pt: str, key) -> str:
    if cipher == "caesar":
        return C.caesar_encrypt(pt, key)
    if cipher == "affine":
        return C.affine_encrypt(pt, *key)
    return {"vigenere": C.vigenere_encrypt, "autokey": C.autokey_encrypt,
            "substitution": C.substitution_encrypt, "beaufort": C.beaufort_encrypt}[cipher](pt, key)


def generate(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    bodies = {n: C.normalize(read_body(n)) for n in CORPUS_FILES}
    items = []
    for cipher in CIPHERS:
        for length in LENGTHS:
            for rep in range(PER_CELL):
                src = rng.choice(CORPUS_FILES)
                start = rng.randrange(0, len(bodies[src]) - length)
                pt = bodies[src][start:start + length]
                key = _random_key(rng, cipher)
                items.append({"id": f"{cipher}-{length}-{rep}", "cipher": cipher, "length": length,
                              "key": key, "source": src, "offset": start, "plaintext": pt,
                              "ciphertext": _encrypt(cipher, pt, key)})
    return items


def dumps(items: list[dict]) -> str:
    return "".join(json.dumps(i, sort_keys=True) + "\n" for i in items)


def corpus_hash(items: list[dict]) -> str:
    return hashlib.sha256(dumps(items).encode()).hexdigest()