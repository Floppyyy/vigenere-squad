"""Quadgram log-likelihood scorer (the 'Linguist' tool). Needs numpy."""
from __future__ import annotations

import numpy as np

from .ciphers import ALPHABET, normalize

_IDX = {c: i for i, c in enumerate(ALPHABET)}


def to_array(text: str) -> np.ndarray:
    return np.fromiter((_IDX[c] for c in normalize(text)), dtype=np.int64)


class QuadgramScorer:
    """Average log10 probability per quadgram, trained on a reference text."""

    def __init__(self, training_text: str):
        a = to_array(training_text)
        if len(a) < 1000:
            raise ValueError("training text too short")
        idx = self._indices(a)
        counts = np.bincount(idx, minlength=26 ** 4).astype(np.float64)
        self.table = np.log10((counts + 0.01) / (counts.sum() + 0.01 * 26 ** 4))

    @staticmethod
    def _indices(a: np.ndarray) -> np.ndarray:
        return ((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]

    def score_array(self, a: np.ndarray) -> float:
        if len(a) < 4:
            return float(self.table.min())
        return float(self.table[self._indices(a)].mean())

    def score(self, text: str) -> float:
        return self.score_array(to_array(text))