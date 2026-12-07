# Vigenere-Squad

[![CI](https://github.com/Floppyyy/vigenere-squad/actions/workflows/ci.yml/badge.svg)](https://github.com/Floppyyy/vigenere-squad/actions/workflows/ci.yml)
License: MIT.

A team of four LLM agents (**Classifier, Cryptanalyst, Linguist, Pedagogue**) plus an orchestrator that identifies and breaks
classical ciphers (Caesar, affine, Vigenere, autokey, Beaufort, monoalphabetic substitution) on French text and explains how.
**The LLM decides and explains; deterministic Python code computes** - no cryptographic or statistical operation is delegated to the model.
Project no. 1 of the course "Cryptographie appliquee et IA agentique" (2026).

Results page: see the GitHub Pages link on the deposit sheet. Design: `SYSTEM_CARD.md`, threat model: `docs/THREAT_MODEL.md`,
audit procedure: `AUDIT.md`, AI-use declaration: `AI_USAGE.md`.

## Install and run (5 commands)
```bash
git clone https://github.com/Floppyyy/vigenere-squad && cd vigenere-squad
python -m pip install -e ".[dev]"          # Python >= 3.11
ollama pull llama3.2:3b && ollama pull qwen3:4b && ollama pull qwen3:0.6b   # Ollama must be running
make reproduce                             # or: python scripts/reproduce.py   (tests, corpus, evaluation, figures, SHA256SUMS)
make reproduce-small                       # CI-sized run with the tiny model
```

## Replay one ciphertext and show the trace
```bash
python -m vigenere_squad.cli solve --cipher-id vigenere-600-0 --model llama3.2:3b --explain --show-trace
python -m vigenere_squad.cli solve --text "KHOOR ZRUOG ..." --no-llm
```
Traces are JSONL files (`traces/`): every message, tool call, fault and decision.

## Layout
`src/vigenere_squad/{tools,agents.py,orchestrator.py,registry.py,llm.py,evaluate.py,experiments.py}`, `src/vigenere_squad/prompts/`
(versioned prompts, see `docs/PROMPTS.md`), `tests/`, `data/` (seeded corpus generator), `config/experiment.yaml`,
`results/` (raw runs, `metrics.json`, figures, `ENVIRONMENT.json`), `traces/`, `site/` (results page), `docs/`.
