# System card: Vigenère-Squad

Version 1.0.0 (prompts v1.1). Author: Byungchan KIM. Numbers below are copied from `results/metrics.json`; if they disagree, the JSON file wins.

## Purpose and scope
A teaching and research prototype that identifies and breaks six classical ciphers (Caesar, affine, Vigenère, Beaufort, autokey, monoalphabetic substitution) on French text, with a multi-agent layer (Classifier, Cryptanalyst, Linguist, Pedagogue) over deterministic tools.
**Not for:** attacking modern cryptography, processing real secrets, or any use that needs guaranteed correctness.

## Architecture in one paragraph
Four agents share a typed state under an orchestrator. The LLM chooses tools from a closed per-agent list and writes explanations; all statistics and attacks are deterministic code. Outputs are validated (Pydantic), retried twice, then replaced by a rule-based decision. A correction loop tries the next hypothesis if the Linguist finds the plaintext implausible (max 4 iterations). Every step is traced to JSONL.

## Components and data
- Models (local, Ollama): llama3.2:3b, qwen3:4b; qwen3:0.6b only for the CI smoke run. No cloud model is called at runtime.
- Corpus: 180 ciphertexts, seed 42, SHA-256 in `data/corpus.sha256`. Plaintexts are public-domain French books (Project Gutenberg); the quadgram scorer is trained on different books.
- Prompts: `src/vigenere_squad/prompts/`, versioned, changelog in `docs/PROMPTS.md`.

## Measured performance
Exact plaintext recovery, 3 repetitions.

| Configuration (18-item subset, 3 reps) | Exact success | Time per item | LLM calls per item | Fallbacks (54 runs) | Policy violations |
|---|---|---|---|---|---|
| (a) Baseline, no LLM | 0.944 | 2.3 s | 0 | 0 | 0 |
| (b) llama3.2:3b | 0.685 (std 0.052) | 58.7 s | 5.7 | 36 | 18 |
| (c) qwen3:4b | 0.944 (std 0.000) | 179.2 s | 9.1 | 216 | 0 |

Baseline on the full corpus (180 items, 540 runs): exact success 0.835, character accuracy 0.960. By cipher: Caesar 1.00, affine 1.00, autokey 0.97, Vigenère 0.77, Beaufort 0.77, substitution 0.51. Minimum length for 90% success: Caesar and affine 80, autokey 150, Vigenère and Beaufort 300, substitution not reached.

## Known failure modes (observed)
- Vigenère and Beaufort fail below about 300 letters; substitution is unstable (annealing local optima), including a dip at 1000 letters.
- llama3.2:3b misclassifies some Caesar ciphertexts as polyalphabetic and can exhaust the 4-iteration budget before trying substitution (0% on substitution).
- qwen3:4b echoes a different JSON object than the requested schema for the Cryptanalyst, so validation fails and the rules take over.
- The Linguist (LLM) can accept a locally plausible but wrong plaintext; the rule check (quadgram score) is logged next to it.

## Safety and misuse
Closed tool lists, violation logging, no network access for the agents, hash-pinned data. See `docs/THREAT_MODEL.md` (STRIDE) for prompt injection through ciphertext content and other threats.

## Not done / not verified
- LLM results rest on 18 items x 3 repetitions per model: wide uncertainty, one replicate per cell.
- No test on English or other languages, on short noisy text, or on larger models.
- Prompts were not tuned on the evaluation corpus; the qwen3:4b schema issue is unresolved.
- Extras not built: Gradio demo, exercise generator, Playfair/Hill.
- Latency and memory depend on the machine; see `results/ENVIRONMENT.json`.

## AI use
Declared in `AI_USAGE.md`.
