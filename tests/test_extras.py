import pytest

from sample_text import SAMPLE_FR
from vigenere_squad import corpus
from vigenere_squad.tools import ciphers as C
from vigenere_squad.tools import stats as S
from vigenere_squad.tools.attacks import (crack_autokey, crack_beaufort, crack_substitution,
                                          crack_vigenere)
from vigenere_squad.tools.quadgram import QuadgramScorer

PT = C.normalize(SAMPLE_FR)
SCORER = QuadgramScorer(PT * 4)
KEY = "QWERTYUIOPASDFGHJKLZXCVBNM"


def test_substitution_annealing_recovers_plaintext():
    ct = C.substitution_encrypt(PT, KEY)
    key, p = crack_substitution(ct, SCORER, iters=6000, restarts=2, seed=1)
    assert p == PT


def test_autokey_attack_recovers_key():
    ct = C.autokey_encrypt(PT, "SOLEIL")
    key, p = crack_autokey(ct, SCORER, min_len=4, max_len=8)
    assert p == PT


def test_kasiski_ic_attack_fails_on_autokey_but_not_on_vigenere():
    """Why Kasiski fails: the autokey key stream is the plaintext, so it is not periodic."""
    auto = C.autokey_encrypt(PT, "SOLEIL")
    vig = C.vigenere_encrypt(PT, "SOLEIL")
    assert crack_vigenere(vig)[1] == PT
    assert crack_vigenere(auto)[1] != PT
    assert S.mean_column_ic(vig, 6) > S.mean_column_ic(auto, 6) + 0.02


def test_beaufort_attack():
    ct = C.beaufort_encrypt(PT * 2, "LUNE")
    key, p = crack_beaufort(ct)
    assert p == C.normalize(PT * 2) and key == "LUNE"
    assert C.beaufort_decrypt(C.beaufort_encrypt(PT, "AB"), "AB") == PT


@pytest.mark.skipif(not (corpus.RAW / "pg4650.txt").exists(), reason="run data/fetch_texts.py first")
def test_corpus_is_deterministic_and_well_formed():
    a, b = corpus.generate(42), corpus.generate(42)
    assert corpus.corpus_hash(a) == corpus.corpus_hash(b)
    assert len(a) >= 150
    assert {i["cipher"] for i in a} == set(corpus.CIPHERS)
    assert all(len(i["plaintext"]) == i["length"] == len(i["ciphertext"]) for i in a)
    assert corpus.corpus_hash(corpus.generate(7)) != corpus.corpus_hash(a)
    assert set(corpus.TRAIN_FILES).isdisjoint(corpus.CORPUS_FILES)