"""Statistical tools: letter frequencies, index of coincidence, Kasiski, Friedman, chi-squared."""
from __future__ import annotations

from collections import Counter, defaultdict

from .ciphers import ALPHABET, normalize

# Reference letter frequencies of French (percent), A..Z.
FR_FREQ = [7.636, 0.901, 3.260, 3.669, 14.715, 1.066, 0.866, 0.737, 7.529, 0.613,
           0.074, 5.456, 2.968, 7.095, 5.796, 2.521, 1.362, 6.693, 7.948, 7.244,
           6.311, 1.838, 0.049, 0.427, 0.128, 0.326]
KAPPA_FR = 0.0778   # IC of French text
KAPPA_RANDOM = 1 / 26


def frequencies(text: str) -> list[int]:
    t = normalize(text)
    c = Counter(t)
    return [c.get(a, 0) for a in ALPHABET]


def index_of_coincidence(text: str) -> float:
    t = normalize(text)
    n = len(t)
    if n < 2:
        return 0.0
    return sum(f * (f - 1) for f in frequencies(t)) / (n * (n - 1))


def friedman_key_length(text: str) -> float:
    """Friedman estimate of the key length of a polyalphabetic cipher."""
    n = len(normalize(text))
    ic = index_of_coincidence(text)
    denom = (n - 1) * ic - KAPPA_RANDOM * n + KAPPA_FR
    if denom <= 0:
        return float("inf")
    return (KAPPA_FR - KAPPA_RANDOM) * n / denom


def kasiski(text: str, max_key: int = 20, ngram_sizes=(3, 4, 5)) -> list[tuple[int, int]]:
    """Return [(length, votes)] sorted by votes: divisors of distances between repeated n-grams."""
    t = normalize(text)
    votes: Counter = Counter()
    for size in ngram_sizes:
        pos: dict[str, list[int]] = defaultdict(list)
        for i in range(len(t) - size + 1):
            pos[t[i:i + size]].append(i)
        for places in pos.values():
            for a in range(len(places)):
                for b in range(a + 1, len(places)):
                    d = places[b] - places[a]
                    for div in range(2, max_key + 1):
                        if d % div == 0:
                            votes[div] += 1
    return sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))


def columns(text: str, length: int) -> list[str]:
    t = normalize(text)
    return [t[i::length] for i in range(length)]


def mean_column_ic(text: str, length: int) -> float:
    cols = [c for c in columns(text, length) if len(c) > 1]
    return sum(index_of_coincidence(c) for c in cols) / len(cols) if cols else 0.0


def chi2_shifts(column: str) -> list[float]:
    """Chi-squared of the column decrypted with each Caesar shift 0..25 (lower is better)."""
    t = normalize(column)
    n = len(t)
    f = frequencies(t)
    out = []
    for s in range(26):
        chi = 0.0
        for i in range(26):
            observed = f[(i + s) % 26]
            expected = FR_FREQ[i] / 100 * n
            chi += (observed - expected) ** 2 / expected
        out.append(chi)
    return out


def best_caesar_shift(column: str) -> int:
    chis = chi2_shifts(column)
    return min(range(26), key=chis.__getitem__)