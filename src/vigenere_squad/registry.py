"""Per-run tool registry: closed tool list per agent. Tools receive the ciphertext implicitly,
so the LLM never copies or computes text; it only picks tools and small parameters."""
from __future__ import annotations

from typing import Callable

from .tools import attacks as A
from .tools import stats as S
from .tools.ciphers import normalize
from .tools.quadgram import QuadgramScorer

PLAUSIBLE_THRESHOLD = -5.5   # mean log10 quadgram probability; real French ~ -4.1, garbage ~ -8

# which cipher each attack tool targets
ATTACK_CIPHER = {"chi2_cesar": "caesar", "force_brute_affine": "affine",
                 "attaque_vigenere": "vigenere", "attaque_beaufort": "beaufort",
                 "attaque_autokey": "autokey", "attaque_substitution": "substitution"}

AGENT_TOOLS = {
    "classifieur": {"indice_coincidence", "frequences"},
    "cryptanalyste": {"kasiski", "friedman", *ATTACK_CIPHER},
    "linguiste": {"score_quadrigrammes"},
    "pedagogue": set(),
}


class ToolBox:
    def __init__(self, ct: str, scorer: QuadgramScorer, seed: int = 0):
        self.ct, self.scorer, self.seed = normalize(ct), scorer, seed
        self.candidates: dict[str, dict] = {}   # attack tool name -> {cipher,key,plaintext,score}
        self.tools: dict[str, Callable[..., dict]] = {
            "indice_coincidence": self.indice_coincidence, "frequences": self.frequences,
            "kasiski": self.kasiski, "friedman": self.friedman,
            "chi2_cesar": self.chi2_cesar, "force_brute_affine": self.force_brute_affine,
            "attaque_vigenere": self.attaque_vigenere, "attaque_beaufort": self.attaque_beaufort,
            "attaque_autokey": self.attaque_autokey, "attaque_substitution": self.attaque_substitution,
            "score_quadrigrammes": self.score_quadrigrammes,
        }

    # -- analysis tools
    def indice_coincidence(self) -> dict:
        return {"n": len(self.ct), "ic": round(S.index_of_coincidence(self.ct), 4)}

    def frequences(self) -> dict:
        f = S.frequencies(self.ct)
        n = max(1, sum(f))
        top = sorted(((chr(65 + i), round(100 * v / n, 1)) for i, v in enumerate(f)), key=lambda x: -x[1])[:6]
        return {"top_letters_percent": top}

    def kasiski(self) -> dict:
        return {"top_lengths_votes": S.kasiski(self.ct)[:5]}

    def friedman(self) -> dict:
        v = S.friedman_key_length(self.ct)
        return {"estimate": None if v == float("inf") else round(v, 2)}

    def score_quadrigrammes(self, text: str | None = None) -> dict:
        return {"score": round(self.scorer.score(text if text else self.ct), 3)}

    # -- attack tools (each stores a candidate; plaintext never goes through the LLM)
    def _store(self, tool: str, key, plaintext: str) -> dict:
        score = round(self.scorer.score(plaintext), 3)
        self.candidates[tool] = {"cipher": ATTACK_CIPHER[tool], "key": key, "plaintext": plaintext, "score": score}
        return {"cipher": ATTACK_CIPHER[tool], "key": key, "score": score, "preview": plaintext[:60]}

    def chi2_cesar(self) -> dict:
        k, p = A.crack_caesar(self.ct)
        return self._store("chi2_cesar", k, p)

    def force_brute_affine(self) -> dict:
        key, p = A.brute_force_affine(self.ct, self.scorer)
        return self._store("force_brute_affine", list(key), p)

    def attaque_vigenere(self, key_len: int | None = None) -> dict:
        key, p = A.crack_vigenere(self.ct, int(key_len) if key_len else None)
        return self._store("attaque_vigenere", key, p)

    def attaque_beaufort(self, key_len: int | None = None) -> dict:
        key, p = A.crack_beaufort(self.ct, int(key_len) if key_len else None)
        return self._store("attaque_beaufort", key, p)

    def attaque_autokey(self) -> dict:
        key, p = A.crack_autokey(self.ct, self.scorer, seed=self.seed)
        return self._store("attaque_autokey", key, p)

    def attaque_substitution(self) -> dict:
        key, p = A.crack_substitution(self.ct, self.scorer, seed=self.seed, restarts=4)
        return self._store("attaque_substitution", key, p)