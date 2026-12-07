"""Single entry point behind `make reproduce` / `make reproduce-small` (cross-platform).

Steps: fetch + verify texts -> regenerate corpus (seed 42) and check hash -> unit tests with coverage ->
evaluation (+ ablation) -> required-extras experiments -> results page -> SHA256SUMS."""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONHASHSEED": "0"}


def run(*args: str) -> None:
    print("\n$", " ".join(args), flush=True)
    subprocess.run([sys.executable, *args], cwd=ROOT, env=ENV, check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--small", action="store_true", help="tiny model, few items (CI)")
    a = ap.parse_args()
    t0 = time.time()
    run("data/fetch_texts.py")
    run("data/generer_corpus.py", "--seed", "42", "--check")
    run("-m", "pytest", "-q", "--cov=src/vigenere_squad/tools", "--cov-fail-under=70")
    if a.small:   # CI smoke run: separate output, does not touch the published results/
        run("-m", "vigenere_squad.evaluate", "--small", "--out", "results/small/metrics.json")
        run("-m", "vigenere_squad.evaluate", "--check", "--out", "results/small/metrics.json")
    else:
        run("-m", "vigenere_squad.evaluate")
        run("-m", "vigenere_squad.experiments")
        run("scripts/make_site.py")
        run("scripts/checksums.py")
    print(f"\nDone in {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())