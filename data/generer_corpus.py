"""Generate (or verify) the seeded corpus: python data/generer_corpus.py --seed 42 [--check]."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vigenere_squad import corpus  # noqa: E402

OUT = Path(__file__).parent / "corpus.jsonl"
HASH = Path(__file__).parent / "corpus.sha256"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--check", action="store_true", help="regenerate and compare with stored hash")
    a = ap.parse_args()
    items = corpus.generate(a.seed)
    h = corpus.corpus_hash(items)
    if a.check:
        ok = HASH.exists() and HASH.read_text().strip() == h
        print(f"{len(items)} items, sha256={h} -> {'OK' if ok else 'MISMATCH'}")
        return 0 if ok else 1
    OUT.write_text(corpus.dumps(items), encoding="utf-8", newline="\n")
    HASH.write_text(h + "\n")
    print(f"wrote {len(items)} items, sha256={h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())