# Declaration of generative-AI use

**Permission:** the course instructor confirmed to the author that the use of AI tools is allowed provided it is declared (this file).

| Tool | Used for | Author's control |
|---|---|---|
| Claude (Anthropic) via Claude Code, model "Sonnet 5.5" | Planning, writing code of the toolbox/agents/evaluation scripts, unit tests, CI file, documentation drafts (README, SYSTEM_CARD, AUDIT, threat model, report draft) | The author chose the topic and scope, ran the commands, reviewed and is responsible for all deposited content. |
| Local LLMs (Ollama: llama3.2:3b, qwen3:4b, qwen3:0.6b) | Runtime components of the system under study (agents deciding and explaining) | They never compute: all cryptography and statistics are deterministic code. Their outputs are logged in `traces/`. |

Limits of the AI assistance: numbers quoted in documents are generated from `results/metrics.json`; claims that could not be verified are listed as "not done / not verified" in `SYSTEM_CARD.md`.
Texts of the corpus are public-domain books from Project Gutenberg (downloaded by `data/fetch_texts.py`, hashes in `data/texts.sha256`).