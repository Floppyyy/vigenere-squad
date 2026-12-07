# Audit procedure

Goal: verify the archived version (tag v1.0.0, Zenodo DOI) from a clean machine, without contacting the author.

## 0. Prerequisites
Python >= 3.11, git, Ollama (>= 0.40) running locally, about 8 GB free RAM, about 6 GB disk for models.

## 1. Integrity
1. Download the Zenodo archive (or `git clone` and `git checkout v1.0.0`).
2. Check the DOI page lists the same tag and commit as GitHub release v1.0.0.
3. Verify the signature of `SHA256SUMS` with the public key shipped in the repo (see `SIGNING.md`), then `sha256sum -c SHA256SUMS` (PowerShell: `Get-FileHash`). Expected: all files OK.

## 2. Reproduction
```
python -m pip install -e ".[dev]"
ollama pull llama3.2:3b && ollama pull qwen3:4b && ollama pull qwen3:0.6b
make reproduce            # or: python scripts/reproduce.py
```
Expected duration and memory: see the "Reproducibility" block of the deposit sheet and `results/ENVIRONMENT.json`.

## 3. Expected values and tolerances
| Quantity | Where | Tolerance |
|---|---|---|
| Corpus hash | `data/corpus.sha256` | exact |
| Unit tests (all pass), tools coverage >= 70% | pytest | exact |
| `configs.baseline.*` (no LLM) | `results/metrics.json` | exact (deterministic, seeds fixed) |
| `extras.*` (autokey/Kasiski, Shannon curve) | `results/metrics.json` | exact |
| `configs.<model>.exact_success_mean` | `results/metrics.json` | within 2 standard deviations of the published `exact_success_std` (3 repetitions) |
| LLM-dependent counters (calls, fallbacks) | `results/metrics.json` | within 2 standard deviations; may differ across Ollama versions |

## 4. Checklist (Annex B)
- [ ] DOI = tag v1.0.0; CI green on the tag
- [ ] SHA256SUMS signature valid, hashes match
- [ ] `make reproduce` runs without intervention; time/memory as announced
- [ ] deterministic metrics identical; model metrics within tolerance
- [ ] every value in the report and the deposit sheet appears in `metrics.json` (keys given on the sheet)
- [ ] `gitleaks` finds no secret; no personal data
- [ ] sample of `traces/*.jsonl`: each `tool_call` tool belongs to the agent's list in `src/vigenere_squad/registry.py`
- [ ] conclusion: reproducible / partially / not