"""Command line: replay one run and display its trace.

  python -m vigenere_squad.cli solve --cipher-id vigenere-600-0 [--model llama3.2:3b | --no-llm] [--explain] [--show-trace]
  python -m vigenere_squad.cli solve --text "..." --no-llm
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import corpus
from .llm import OllamaClient
from .orchestrator import solve

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vigenere_squad")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("solve", help="break one ciphertext")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--cipher-id", help="id from data/corpus.jsonl, e.g. autokey-600-0")
    g.add_argument("--text", help="ciphertext (letters; other characters are dropped)")
    s.add_argument("--model", default="llama3.2:3b")
    s.add_argument("--no-llm", action="store_true", help="rule-based baseline (ablation a)")
    s.add_argument("--explain", action="store_true")
    s.add_argument("--show-trace", action="store_true")
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--trace-file", default=str(ROOT / "traces" / "last_run.jsonl"))
    a = ap.parse_args(argv)

    truth = None
    if a.cipher_id:
        for line in (ROOT / "data" / "corpus.jsonl").read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item["id"] == a.cipher_id:
                text, truth = item["ciphertext"], item
                break
        else:
            print(f"unknown id {a.cipher_id}", file=sys.stderr)
            return 2
    else:
        text = a.text
    llm = None if a.no_llm else OllamaClient(a.model, temperature=0.2, seed=42 + a.seed)
    res = solve(text, corpus.load_scorer(), llm, seed=a.seed, explain=a.explain, trace_path=Path(a.trace_file))
    print(json.dumps({k: (v if k != "plaintext" else (v or "")[:120] + "...") for k, v in res.items()}, indent=1, ensure_ascii=False))
    if truth:
        print("exact plaintext:", res["plaintext"] == truth["plaintext"], "| true cipher:", truth["cipher"], "| true key:", truth["key"])
    if a.show_trace:
        print("\n--- trace ---")
        for line in Path(a.trace_file).read_text(encoding="utf-8").splitlines():
            ev = json.loads(line)
            print(f"[{ev['i']:02d}] {ev['agent']:<14} {ev['kind']:<14} " + json.dumps({k: v for k, v in ev.items() if k not in ('i', 'agent', 'kind')}, ensure_ascii=False)[:230])
    return 0


if __name__ == "__main__":
    sys.exit(main())