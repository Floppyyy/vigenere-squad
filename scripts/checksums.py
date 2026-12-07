"""Write SHA256SUMS for the published artefacts (results, docs, metadata, corpus)."""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = ["results/metrics.json", "results/ENVIRONMENT.json", "results/raw/*.jsonl", "results/figures/*.png",
            "data/corpus.jsonl", "data/corpus.sha256", "data/texts.sha256", "config/experiment.yaml",
            "docs/rapport.pdf", "docs/rapport.md", "SYSTEM_CARD.md", "AUDIT.md", "AI_USAGE.md",
            "site/index.html", "traces/**/*.jsonl", "CITATION.cff", "LICENSE"]


def check() -> int:
    bad = 0
    for ln in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = ln.split("  ", 1)
        p = ROOT / name
        ok = p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == digest
        bad += not ok
        print(("OK      " if ok else "MISMATCH ") + name)
    return 1 if bad else 0


def main() -> None:
    if "--check" in sys.argv:
        raise SystemExit(check())
    files = sorted({p for pat in PATTERNS for p in ROOT.glob(pat) if p.is_file()})
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}" for p in files]
    (ROOT / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"SHA256SUMS: {len(lines)} files")


if __name__ == "__main__":
    main()