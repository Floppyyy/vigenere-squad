"""Cryptanalysis tools. Every function is deterministic given its arguments (and seed)."""
from __future__ import annotations

import random
from math import gcd

import numpy as np

from .ciphers import (ALPHABET, affine_decrypt, autokey_decrypt, beaufort_decrypt, caesar_decrypt, normalize,
                      substitution_decrypt, vigenere_decrypt)
from .quadgram import QuadgramScorer, to_array
from .stats import FR_FREQ, best_caesar_shift, columns, mean_column_ic


def crack_caesar(ct: str) -> tuple[int, str]:
    k = best_caesar_shift(ct)
    return k, caesar_decrypt(ct, k)


def brute_force_affine(ct: str, scorer: QuadgramScorer) -> tuple[tuple[int, int], str]:
    best = None
    for a in range(1, 26):
        if gcd(a, 26) != 1:
            continue
        for b in range(26):
            p = affine_decrypt(ct, a, b)
            s = scorer.score(p)
            if best is None or s > best[0]:
                best = (s, (a, b), p)
    return best[1], best[2]


def estimate_key_length(ct: str, max_len: int = 16, tolerance: float = 0.92) -> int:
    """Smallest length whose mean column IC is within `tolerance` of the best one."""
    ics = {L: mean_column_ic(ct, L) for L in range(1, max_len + 1)}
    top = max(ics.values())
    return min(L for L, ic in ics.items() if ic >= tolerance * top)


def crack_vigenere(ct: str, key_len: int | None = None, max_len: int = 16) -> tuple[str, str]:
    L = key_len or estimate_key_length(ct, max_len)
    key = "".join(ALPHABET[best_caesar_shift(col)] for col in columns(ct, L))
    return key, vigenere_decrypt(ct, key)


def _autokey_dec_arr(c: np.ndarray, key: list[int]) -> np.ndarray:
    L = len(key)
    p = np.empty_like(c)
    ci = c.tolist()
    out = [0] * len(ci)
    for i, v in enumerate(ci):
        out[i] = (v - (key[i] if i < L else out[i - L])) % 26
    p[:] = out
    return p


def _autokey_dec_arr(c: np.ndarray, key: list[int]) -> np.ndarray:
    L = len(key)
    out = [0] * len(c)
    for i, v in enumerate(c.tolist()):
        out[i] = (v - (key[i] if i < L else out[i - L])) % 26
    return np.array(out, dtype=np.int64)


def crack_autokey(ct: str, scorer: QuadgramScorer, min_len: int = 3, max_len: int = 12,
                  passes: int = 6, seed: int = 0) -> tuple[str, str]:
    """Hill-climb on the primer key for each candidate length, scored by quadgrams.

    Kasiski/IC attacks fail here because the key stream is the plaintext itself (not periodic)."""
    c = to_array(ct)
    rng = random.Random(seed)
    best = (-1e9, None)
    for L in range(min_len, max_len + 1):
        key = [rng.randrange(26) for _ in range(L)]
        cur = scorer.score_array(_autokey_dec_arr(c, key))
        for _ in range(passes):
            improved = False
            for j in range(L):
                for cand in range(26):
                    if cand == key[j]:
                        continue
                    trial = key.copy()
                    trial[j] = cand
                    s = scorer.score_array(_autokey_dec_arr(c, trial))
                    if s > cur:
                        cur, key, improved = s, trial, True
            if not improved:
                break
        if cur > best[0]:
            best = (cur, key.copy())
    k = "".join(ALPHABET[i] for i in best[1])
    return k, autokey_decrypt(ct, k)


def crack_beaufort(ct: str, key_len: int | None = None, max_len: int = 16) -> tuple[str, str]:
    """Beaufort: C = K - P, so -C = P - K is a Vigenere encryption with key -K."""
    neg = "".join(ALPHABET[(-ALPHABET.index(x)) % 26] for x in normalize(ct))
    vkey, _ = crack_vigenere(neg, key_len, max_len)
    key = "".join(ALPHABET[(-ALPHABET.index(x)) % 26] for x in vkey)
    return key, beaufort_decrypt(ct, key)

def _initial_substitution_key(ct: str) -> list[int]:
    """Map the most frequent cipher letters onto the most frequent French letters."""
    a = to_array(ct)
    counts = np.bincount(a, minlength=26)
    cipher_rank = list(np.argsort(-counts, kind="stable"))
    plain_rank = sorted(range(26), key=lambda i: (-FR_FREQ[i], i))
    dec = [0] * 26          # dec[cipher letter] = plain letter
    for c, p in zip(cipher_rank, plain_rank):
        dec[c] = p
    return dec


def _polish(table: np.ndarray, a: np.ndarray, scorer: QuadgramScorer, cur: float) -> tuple[np.ndarray, float]:
    """Steepest-ascent over all pair swaps until no swap improves the score."""
    improved = True
    while improved:
        improved = False
        for x in range(25):
            for y in range(x + 1, 26):
                table[x], table[y] = table[y], table[x]
                s = scorer.score_array(table[a])
                if s > cur + 1e-12:
                    cur, improved = s, True
                else:
                    table[x], table[y] = table[y], table[x]
    return table, cur


def crack_substitution(ct: str, scorer: QuadgramScorer, iters: int = 20000, seed: int = 0,
                       restarts: int = 2, t0: float = 0.002) -> tuple[str, str]:
    """Simulated annealing over decryption tables, then pair-swap polish; returns (key, plaintext)."""
    a = to_array(ct)
    rng = random.Random(seed)
    best_overall = (-1e9, None)
    for r in range(restarts):
        dec = _initial_substitution_key(ct)
        if r > 0:
            rng.shuffle(dec)
        table = np.array(dec)
        cur = scorer.score_array(table[a])
        best = (cur, table.copy())
        for i in range(iters):
            temp = max(1e-5, t0 * (1 - i / iters))
            x, y = rng.sample(range(26), 2)
            table[x], table[y] = table[y], table[x]
            s = scorer.score_array(table[a])
            if s > cur or rng.random() < np.exp((s - cur) / temp):
                cur = s
                if s > best[0]:
                    best = (s, table.copy())
            else:
                table[x], table[y] = table[y], table[x]
        polished, ps = _polish(best[1].copy(), a, scorer, best[0])
        if ps > best_overall[0]:
            best_overall = (ps, polished)
    table = best_overall[1]
    enc = [""] * 26   # encryption key: key[p] = cipher letter whose decryption is p
    for c in range(26):
        enc[int(table[c])] = ALPHABET[c]
    key = "".join(enc)
    return key, substitution_decrypt(ct, key)