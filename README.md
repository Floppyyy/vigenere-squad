# Vigenere-Squad

[![CI](https://github.com/Floppyyy/vigenere-squad/actions/workflows/ci.yml/badge.svg)](https://github.com/Floppyyy/vigenere-squad/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24953656.svg)](https://doi.org/10.5281/zenodo.24953656)

License: MIT.

A team of four LLM agents (**Classifier, Cryptanalyst, Linguist, Pedagogue**) plus an orchestrator that identifies and breaks
classical ciphers (Caesar, affine, Vigenere, autokey, Beaufort, monoalphabetic substitution) on French text and explains how.
**The LLM decides and explains; deterministic Python code computes** - no cryptographic or statistical operation is delegated to the model.
Project no. 1 of the course "Cryptographie appliquee et IA agentique" (2026).

Results page: https://floppyyy.github.io/vigenere-squad/ . Technical report: `docs/rapport.pdf` (source `docs/rapport.md`).
Design: `SYSTEM_CARD.md`, threat model: `docs/THREAT_MODEL.md`, audit procedure: `AUDIT.md`,
signature and checksums: `SIGNING.md`, AI-use declaration: `AI_USAGE.md`.

## Main results (from `results/metrics.json`)
| Configuration | Exact success | Time per item |
|---|---|---|
| No LLM, full corpus (180 ciphertexts, 3 repetitions) | 0.835 | 2.2 s |
| No LLM, 18-item LLM subset | 0.944 | 2.3 s |
| llama3.2:3b, same subset | 0.685 | 58.7 s |
| qwen3:4b, same subset (216 fallbacks to rules in 54 runs) | 0.944 | 179.2 s |

In this setting the LLM layer adds cost and failure modes without adding accuracy; see the report for the analysis and the limits.

## Install and run (5 commands)
```bash
git clone https://github.com/Floppyyy/vigenere-squad && cd vigenere-squad
python -m pip install -e ".[dev]"          # Python >= 3.11
ollama pull llama3.2:3b && ollama pull qwen3:4b && ollama pull qwen3:0.6b   # Ollama must be running
make reproduce                             # or: python scripts/reproduce.py   (tests, corpus, evaluation, figures, SHA256SUMS; the full evaluation took about 4 h on a laptop CPU)
make reproduce-small                       # CI-sized run with the tiny model (`make` is not available on Windows: use the python command)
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

To verify the deposited files before reproducing anything, see SIGNING.md.
