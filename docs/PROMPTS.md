# Prompt changelog (versioned prompts, effect measured on metrics)

Prompt files: `src/vigenere_squad/prompts/*.md` (first line `version: x.y`).

| Date | Prompt | Change | Observed effect |
|---|---|---|---|
| 2026-12-07 | all agents | v1.0 initial | Smoke test (1 classifier call per model, `logs_timing.py`): llama3.2:3b answered with capitalised names ("Vigenere") which the validator rejected; qwen3:4b echoed the statistics instead of the schema. Both would trigger the rule-based fallback. |
| 2026-12-07 | classifieur, cryptanalyste, linguiste | v1.1: lowercase names required, one example, "do not repeat the input"; validator lowercases names | Effect on fallback rate is measured in results/metrics.json (fallbacks_total per model); v1.0 vs v1.1 comparison: see report. |