import pytest

from sample_text import SAMPLE_FR
from vigenere_squad.tools import ciphers as C
from vigenere_squad.tools import stats as S
from vigenere_squad.tools.attacks import (brute_force_affine, crack_caesar, crack_vigenere,
                                          estimate_key_length)
from vigenere_squad.tools.quadgram import QuadgramScorer

PT = C.normalize(SAMPLE_FR)


def test_normalize_strips_accents_and_punctuation():
    assert C.normalize("\u00c9t\u00e9, o\u00f9 l'\u0153uvre!") == "ETEOULOEUVRE"


@pytest.mark.parametrize("enc,dec,key", [
    (C.caesar_encrypt, C.caesar_decrypt, 7),
    (C.vigenere_encrypt, C.vigenere_decrypt, "CLEF"),
    (C.autokey_encrypt, C.autokey_decrypt, "SECRET"),
    (C.substitution_encrypt, C.substitution_decrypt, "QWERTYUIOPASDFGHJKLZXCVBNM"),
])
def test_roundtrip(enc, dec, key):
    assert dec(enc(PT, key), key) == PT


def test_affine_roundtrip_and_validation():
    assert C.affine_decrypt(C.affine_encrypt(PT, 5, 8), 5, 8) == PT
    with pytest.raises(ValueError):
        C.affine_encrypt(PT, 2, 3)


def test_bad_keys_rejected():
    with pytest.raises(ValueError):
        C.vigenere_encrypt(PT, "123")
    with pytest.raises(ValueError):
        C.substitution_encrypt(PT, "ABC")


def test_known_vigenere_vector():
    assert C.vigenere_encrypt("ATTACKATDAWN", "LEMON") == "LXFOPVEFRNHR"


def test_autokey_known_vector():
    assert C.autokey_encrypt("ATTACKATDAWN", "QUEENLY") == "QNXEPVYTWTWP"


def test_ic_distinguishes_mono_from_poly():
    mono = C.caesar_encrypt(PT, 3)
    poly = C.vigenere_encrypt(PT, "CLEFSECRETE")
    assert S.index_of_coincidence(mono) > 0.06
    assert S.index_of_coincidence(poly) < S.index_of_coincidence(mono)
    assert S.index_of_coincidence("A") == 0.0


def test_frequencies_sum():
    assert sum(S.frequencies(PT)) == len(PT)


def test_friedman_and_kasiski_estimates():
    ct = C.vigenere_encrypt(PT * 3, "LUNE")
    assert 2 < S.friedman_key_length(ct) < 8
    top = [L for L, _ in S.kasiski(ct)[:3]]
    assert 4 in top
    assert S.friedman_key_length("AAAA") == float("inf") or S.friedman_key_length("AAAA") > 0


def test_crack_caesar():
    k, p = crack_caesar(C.caesar_encrypt(PT, 11))
    assert (k, p) == (11, PT)


def test_affine_bruteforce():
    scorer = QuadgramScorer(PT * 4)
    key, p = brute_force_affine(C.affine_encrypt(PT, 7, 3), scorer)
    assert key == (7, 3) and p == PT


def test_vigenere_attack():
    ct = C.vigenere_encrypt(PT * 2, "CLEFS")
    assert estimate_key_length(ct) == 5
    key, p = crack_vigenere(ct)
    assert key == "CLEFS" and p == C.normalize(PT * 2)


def test_chi2_best_shift_is_zero_for_plain():
    assert S.best_caesar_shift(PT) == 0


def test_quadgram_prefers_real_text():
    scorer = QuadgramScorer(PT * 4)
    scrambled = "".join(sorted(PT))
    assert scorer.score(PT) > scorer.score(scrambled)
    with pytest.raises(ValueError):
        QuadgramScorer("ABC")

