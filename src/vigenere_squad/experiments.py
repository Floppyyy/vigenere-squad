"""Required extras: (1) why Kasiski/IC fails on autokey, (2) minimal success length vs key length
compared with Shannon's unicity distance. Writes results into metrics.json and figures/."""
from __future__ import annotations

import json
import math
import random
import statistics as st
import sys
from pathlib import Path

from . import corpus
from .tools import ciphers as C
from .tools import stats as S
from .tools.attacks import crack_vigenere

ROOT = Path(__file__).resolve().parents[2]
FRENCH_ENTROPY_BITS = 1.5     # approx. entropy rate of French text per letter (Shannon-style estimate)
LOG2_26 = math.log2(26)
TEXT_LENGTHS = [20, 30, 40, 60, 80, 100, 150, 200, 300, 450, 700]
KEY_LENGTHS = [3, 4, 5, 6, 8, 10, 12]
SAMPLES = 30


def unicity_distance(key_len: int) -> float:
    """U = H(K) / D with H(K) = L log2(26) and redundancy D = log2(26) - H_rate (letters)."""
    return key_len * LOG2_26 / (LOG2_26 - FRENCH_ENTROPY_BITS)


def autokey_vs_vigenere(seed: int = 42, n: int = 60) -> dict:
    rng = random.Random(seed)
    body = C.normalize(corpus.read_body(corpus.CORPUS_FILES[1]))
    rows = {"vigenere": [], "autokey": []}
    for _ in range(n):
        L = rng.randint(3, 12)
        key = "".join(rng.choice(C.ALPHABET) for _ in range(L))
        s = rng.randrange(len(body) - 1000)
        pt = body[s:s + 1000]
        for name, enc in (("vigenere", C.vigenere_encrypt), ("autokey", C.autokey_encrypt)):
            ct = enc(pt, key)
            rows[name].append({"ic_at_true_len": S.mean_column_ic(ct, L),
                               "ic_global": S.index_of_coincidence(ct),
                               "kasiski_top3": [x for x, _ in S.kasiski(ct)[:3]], "key_len": L,
                               "periodic_attack_exact": crack_vigenere(ct)[1] == pt})
    out = {}
    for name, r in rows.items():
        out[name] = {"mean_column_ic_at_true_key_length": round(st.mean(x["ic_at_true_len"] for x in r), 4),
                     "mean_global_ic": round(st.mean(x["ic_global"] for x in r), 4),
                     "kasiski_true_length_in_top3_rate": round(st.mean(x["key_len"] in x["kasiski_top3"] for x in r), 3),
                     "periodic_attack_success_rate": round(st.mean(x["periodic_attack_exact"] for x in r), 3),
                     "n": len(r)}
    return out


def shannon_curve(seed: int = 42) -> dict:
    rng = random.Random(seed)
    body = C.normalize(corpus.read_body(corpus.CORPUS_FILES[2]))
    curve: dict[str, dict] = {}
    for L in KEY_LENGTHS:
        curve[str(L)] = {}
        for n in TEXT_LENGTHS:
            ok = 0
            for _ in range(SAMPLES):
                key = "".join(rng.choice(C.ALPHABET) for _ in range(L))
                s = rng.randrange(len(body) - n)
                pt = body[s:s + n]
                ok += crack_vigenere(C.vigenere_encrypt(pt, key), max_len=16)[1] == pt
            curve[str(L)][str(n)] = round(ok / SAMPLES, 3)
    min90 = {}
    for L in KEY_LENGTHS:
        ok = [n for n in TEXT_LENGTHS if curve[str(L)][str(n)] >= 0.9]
        min90[str(L)] = ok[0] if ok else None
    return {"samples_per_cell": SAMPLES, "curve": curve, "min_length_90pct": min90,
            "unicity_distance": {str(L): round(unicity_distance(L), 1) for L in KEY_LENGTHS},
            "assumed_french_entropy_bits_per_letter": FRENCH_ENTROPY_BITS}


def figure(shannon: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xs = [int(k) for k in shannon["min_length_90pct"]]
    obs = [shannon["min_length_90pct"][str(k)] for k in xs]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([x for x, o in zip(xs, obs) if o], [o for o in obs if o], "o-", label="observed min. length (90 % success)")
    ax.plot(xs, [shannon["unicity_distance"][str(k)] for k in xs], "s--", label="Shannon unicity distance (theory)")
    ax.set_xlabel("Vigenere key length")
    ax.set_ylabel("ciphertext length (letters)")
    ax.set_title("Statistical attack vs theoretical unicity distance (French)")
    ax.legend()
    ax.grid(alpha=0.3)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=140)


def main() -> int:
    mpath = ROOT / "results" / "metrics.json"
    metrics = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {"meta": {}, "configs": {}}
    metrics["extras"] = {"autokey_vs_vigenere": autokey_vs_vigenere(), "shannon": shannon_curve()}
    figure(metrics["extras"]["shannon"], ROOT / "results" / "figures" / "shannon_unicity.png")
    mpath.parent.mkdir(parents=True, exist_ok=True)
    mpath.write_text(json.dumps(metrics, indent=1), encoding="utf-8")
    print(json.dumps(metrics["extras"]["autokey_vs_vigenere"], indent=1))
    print(metrics["extras"]["shannon"]["min_length_90pct"])
    return 0


if __name__ == "__main__":
    sys.exit(main())