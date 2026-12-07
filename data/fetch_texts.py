"""Download the public-domain French texts (Project Gutenberg) and verify their SHA-256."""
import hashlib
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "raw"
IDS = [4650, 14155, 800, 5711, 13951, 17489]


def main() -> int:
    RAW.mkdir(exist_ok=True)
    expected = dict(line.split()[::-1] for line in (HERE / "texts.sha256").read_text().splitlines() if line)
    for i in IDS:
        name = f"pg{i}.txt"
        path = RAW / name
        if not path.exists():
            urllib.request.urlretrieve(f"https://www.gutenberg.org/cache/epub/{i}/{name}", path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected[name]:
            print(f"HASH MISMATCH {name}", file=sys.stderr)
            return 1
        print("ok", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())