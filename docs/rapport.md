# Vigenère-Squad: a multi-agent system for classifying and breaking classical ciphers

**Applied Cryptography and Agentic AI, Edition 2026, individual project no. 1**
Byungchan KIM, Master 2 CS, promotion 2027 (2025-2027). Course supervisor: Y. Ameur.
Code and data: https://github.com/Floppyyy/vigenere-squad (tag v1.0.0, Zenodo DOI to be added after release).

## Résumé

Nous présentons Vigenère-Squad, un système multi-agents (Classifieur, Cryptanalyste, Linguiste, Pédagogue) qui identifie et casse six chiffrements classiques (César, affine, Vigenère, Beaufort, autokey, substitution monoalphabétique) sur des textes français. Le principe directeur est « le LLM décide, le code calcule » : les modèles de langage locaux choisissent des outils dans une liste fermée, mais toutes les statistiques et attaques sont du code déterministe. Sur un corpus reproductible de 180 chiffrés (graine 42), la configuration sans LLM atteint 83,5 % de réussite exacte (3 répétitions). Les deux LLM testés (llama3.2:3b et qwen3:4b) n'améliorent pas ce résultat : le premier le dégrade sur le sous-ensemble évalué, le second échoue à produire le schéma attendu et laisse les règles de repli faire le travail. Nous mesurons aussi la longueur minimale de chiffré pour 90 % de réussite et l'écart entre Vigenère et autokey (Kasiski, indice de coïncidence). Tout est reproductible, vérifiable par empreintes SHA-256 et déclaré dans AI_USAGE.md.

## Abstract

We present Vigenère-Squad, a multi-agent system (Classifier, Cryptanalyst, Linguist, Pedagogue) that identifies and breaks six classical ciphers (Caesar, affine, Vigenère, Beaufort, autokey, monoalphabetic substitution) on French text. The guiding principle is "the LLM decides, code computes": local language models pick tools from a closed list, while every statistic and attack is deterministic code. On a reproducible corpus of 180 ciphertexts (seed 42), the no-LLM configuration reaches 83.5% exact success (3 repetitions). Neither tested LLM (llama3.2:3b, qwen3:4b) improves on it: the first degrades it on the evaluated subset (68.5% against 94.4%), the second fails to produce the expected schema and lets the rule-based fallback do the work. We also measure the minimum ciphertext length for 90% success and the gap between Vigenère and autokey (Kasiski, index of coincidence). Everything is reproducible, checkable by SHA-256 digests, and AI use is declared in AI_USAGE.md.

<!--pagebreak-->

## 1. Introduction and research question

Classical ciphers are broken by well-known statistical attacks (index of coincidence, Kasiski, Friedman, chi-squared against letter frequencies, n-gram scoring, hill-climbing). The question of this project is not whether they can be broken, but what an LLM-driven agent layer adds on top of deterministic tools, and what it costs. We state three questions:

1. **Q1.** How reliably does a deterministic pipeline (no LLM) identify and break each of the six ciphers, as a function of ciphertext length?
2. **Q2.** Do small local LLMs, acting as classifier, tool-selector and plausibility judge under a closed tool list, improve on that pipeline?
3. **Q3.** What explains the difficulty gap between Vigenère and autokey, and what is the minimum ciphertext length for 90% success (a Shannon unicity-distance style curve)?

Scope. The system is a teaching and research prototype for classical ciphers on French text. It is not a tool against modern cryptography, and it never handles secrets (see the threat model, `docs/THREAT_MODEL.md`).

## 2. Design

### 2.1 Principle: the LLM decides, code computes

Every number shown to the user (IC, key length, scores, keys, plaintext) is produced by deterministic code in `src/vigenere_squad/tools/`. The LLM never computes: it chooses which tool to call, interprets a tool result, and writes the explanation. Each agent has a **closed list of tools**; a call to an unknown or forbidden tool is refused and logged as a violation.

### 2.2 Agents and orchestrator

| Agent | Role | Tools |
|---|---|---|
| Classifier | Reads IC and letter frequencies, proposes a cipher family and an ordered list of hypotheses | `indice_coincidence`, `frequences` |
| Cryptanalyst | Selects and runs an attack for the next untried hypothesis | `chi2_cesar`, `force_brute_affine`, `attaque_vigenere`, `attaque_beaufort`, `attaque_autokey`, `attaque_substitution`, `kasiski`, `friedman` |
| Linguist | Judges whether a candidate plaintext is plausible French | `score_quadrigrammes` |
| Pedagogue | Writes a short explanation of how the text was solved (optional, `--explain`) | none |

The orchestrator holds a typed shared state and runs a **correction loop**: Classifier, then Cryptanalyst on the first hypothesis, then Linguist. If the plaintext is not plausible, the next hypothesis is tried, up to 4 iterations; the best candidate is returned as `best_effort` if none is plausible. Plausibility is a mean log10 quadgram score above -5.5 (French plaintext is about -4.1, garbage about -8, measured on the corpus; the Linguist's verdict is checked against this rule and the disagreement is logged).

### 2.3 Robustness of the LLM layer

LLM outputs are validated with Pydantic schemas. A malformed answer is retried twice, then replaced by a rule-based decision (**fallback**). Names are lowercased before validation. Every step is written to a JSONL trace (tool calls, raw LLM replies, invalid outputs, fallbacks, violations). Prompts are versioned (`version: x.y` on the first line); the changelog is `docs/PROMPTS.md`. The runtime is Ollama over local HTTP (`format=json`, `think=false`, temperature 0.2, seed 42 plus the repetition index, context 4096).

### 2.4 Deterministic tools

Index of coincidence, Kasiski examination, Friedman key-length estimate, chi-squared shift for Caesar, brute force of the 312 affine keys, Vigenère by per-column chi-squared on the estimated key length, Beaufort by negating the ciphertext and reusing Vigenère, autokey by hill-climbing the key for each length 3 to 12, and monoalphabetic substitution by simulated annealing with a final polish step. Scoring uses a numpy table of French quadgram log-probabilities.

### 2.5 Method details

- **Index of coincidence.** IC = sum_i n_i (n_i - 1) / (N (N - 1)) over the 26 letters. French plaintext is about 0.078 (constant 0.0778 in the code), uniform random text 1/26 = 0.038. A monoalphabetic cipher keeps the IC of the plaintext; a polyalphabetic cipher lowers it towards 0.038 as the key grows.
- **Friedman.** L ~ (0.0778 - 1/26) N / ((N - 1) IC - N / 26 + 0.0778). It is cheap but noisy on short texts; it is exposed to the agents as a tool and is not what the Vigenère attack uses.
- **Kasiski.** Repeated 3-, 4- and 5-grams are located; every divisor from 2 to 20 of the distance between two occurrences gets one vote; candidates are ranked by votes.
- **Key length used by the Vigenère and Beaufort attacks.** For each L from 1 to 16 we compute the mean IC of the L columns; the chosen length is the smallest L whose mean column IC is at least 92% of the best one (this avoids picking a multiple of the true length). Keys longer than 16 are therefore out of reach.
- **Chi-squared shift.** For each of the 26 shifts we compute the chi-squared distance between the observed letter counts and the French reference counts and keep the minimum. It solves Caesar and each column of Vigenère.
- **Affine.** All 12 x 26 = 312 keys (a coprime with 26) are tried and ranked by quadgram score.
- **Beaufort** (C = K - P) is solved by negating the ciphertext letters and reusing the Vigenère attack.
- **Autokey.** The key stream is the primer followed by the plaintext, so columns are not periodic. For each primer length 3 to 12 we start from a random primer (fixed seed) and run up to 6 passes of coordinate hill-climbing (try all 26 letters at each position, keep improvements) on the quadgram score of the decrypted text, then keep the best length.
- **Substitution.** Simulated annealing over key permutations, starting from a frequency-ranked key: 20 000 iterations per restart, 2 restarts, random swaps accepted by a Metropolis rule with a temperature falling linearly from 0.002 to near 0, then a deterministic polish over all 325 pairwise swaps. The objective is the mean log10 quadgram probability of the decrypted text. The result is not guaranteed optimal.
- **Quadgram scorer.** A 26^4 numpy table of log10 probabilities with additive smoothing (0.01 per cell), trained on two Gutenberg books that are disjoint from the corpus plaintexts. The mean score over the text is the plausibility signal.
## 3. Data and protocol

### 3.1 Corpus

180 ciphertexts = 6 ciphers x 6 lengths (80, 150, 300, 600, 1000, 2000 letters) x 5 replicates, generated with seed 42 by `data/generer_corpus.py` and fixed by the SHA-256 digest in `data/corpus.sha256` (`4385294fae81cc351f254d43a92cadbc4273aa378967a4b53bf833c7d4814c33`). Plaintexts are French public-domain books from Project Gutenberg (downloaded by `data/fetch_texts.py`, hashes in `data/texts.sha256`). The quadgram table is trained on two other books; the corpus plaintexts come from four different books, so there is no train/test overlap between the scorer and the evaluated texts.

### 3.2 Configurations

- **(a) Baseline, no LLM:** the same orchestrator with rule-based decisions. Run on the whole corpus, 3 repetitions (540 runs).
- **(b) llama3.2:3b** and **(c) qwen3:4b:** LLM-driven agents, run on a stratified subset of 18 items (lengths 150, 600, 2000; replicate 0 of each cell) x 3 repetitions = 54 runs per model, because each LLM run takes minutes on a CPU/laptop-class machine. The baseline is also reported on the same 18-item subset so the comparison is like for like.

The main metric is the **exact success rate**: recovered plaintext identical to the true plaintext. We also report cipher identification rate, character accuracy, iterations, wall-clock time, LLM calls, fallbacks and tool-policy violations. All numbers below come from `results/metrics.json`.

### 3.3 Metric definitions

- **Exact success:** recovered plaintext equals the true plaintext, letter for letter (after normalisation). Mean over items, then over the 3 repetitions; the reported std is the standard deviation of the three per-repetition means.
- **Cipher identified:** the cipher family and name reported by the system match the true cipher.
- **Character accuracy:** fraction of letters equal to the true plaintext (position-wise).
- **Fallback:** an LLM answer that failed validation after 2 retries, replaced by a rule. A step with no LLM at all is not counted as a fallback.
- **Violation:** an LLM request to call a tool that is not in the agent's closed list.
- **Min length for 90%:** smallest tested length at which the success rate of that cipher is at least 0.9 (null if never reached).
<!--pagebreak-->

## 4. Results

### 4.1 Baseline (no LLM), full corpus

Exact success **83.5%** (std 1.1 points across repetitions; the only stochastic component is the annealing seed, which changes with the repetition), cipher identified in 98.0% of runs, mean character accuracy 96.0%, mean 2.0 iterations, 2.2 s per item.

| Cipher | 80 | 150 | 300 | 600 | 1000 | 2000 | Min length for 90% |
|---|---|---|---|---|---|---|---|
| Caesar | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 80 |
| Affine | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 80 |
| Vigenère | 0.20 | 0.40 | 1.00 | 1.00 | 1.00 | 1.00 | 300 |
| Beaufort | 0.20 | 0.40 | 1.00 | 1.00 | 1.00 | 1.00 | 300 |
| Autokey | 0.80 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 150 |
| Substitution | 0.20 | 0.13 | 0.40 | 1.00 | 0.53 | 0.80 | not reached |

Reading. Caesar and affine are trivial at every length. Vigenère and Beaufort fail below about 300 letters, where the per-column statistics are too thin to recover every key letter. Substitution is the hardest: annealing with random restarts can end in a local optimum in which rare letters are swapped, giving an almost readable text that is not exactly the plaintext; the 1000-letter dip (0.53) is a measured instability of this attack, not a trend with length, and we did not hide it. The exact-match criterion is strict, so character accuracy (96.0% overall) is a more forgiving companion metric.

### 4.2 Why autokey and Vigenère differ (Q3)

On the same plaintexts, at the true key length, the mean column IC is 0.0414 for autokey and 0.0772 for Vigenère (French is about 0.078). Autokey makes the key stream depend on the plaintext, so columns stop looking like shifted French and the periodic attack fails: the true key length is in Kasiski's top 3 in 25% of autokey cases against 90% for Vigenère, and the periodic attack succeeds in 0% against 100% of cases on that experiment. The dedicated autokey attack (hill-climbing on the key) recovers it from 150 letters (table above), which is why autokey is not harder than Vigenère overall in our system: the right tool matters more than the cipher.

### 4.3 Minimum length for 90% success (Shannon-style curve)

For Vigenère with random keys of length 3 to 12 the minimum plaintext length for 90% success is: key length 3 -> 300, 4 -> 200, 5 -> 200, 6 -> 200, 8 -> 450, 10 -> 450, 12 -> 450 letters (`results/figures/shannon_unicity.png`). ![Shannon-style curve: success rate against ciphertext length for each key length](../results/figures/shannon_unicity.png)

This is an empirical success threshold of our attack, not Shannon's unicity distance itself, which is the length at which only one key is consistent with a plausible plaintext. The two have the same shape (longer keys need longer texts) but the empirical value is above the information-theoretic bound because the attack is not an exhaustive search.

### 4.4 LLM configurations (Q2)

| Configuration (18-item subset, 3 reps) | Exact success | Cipher identified | Char. accuracy | Time per item | LLM calls per item | Fallbacks (54 runs) | Policy violations |
|---|---|---|---|---|---|---|---|
| (a) Baseline, no LLM | 0.944 | 1.000 | 0.981 | 2.3 s | 0 | 0 | 0 |
| (b) llama3.2:3b | 0.685 (std 0.052) | 0.685 | 0.749 | 58.7 s | 5.7 | 36 | 18 |
| (c) qwen3:4b | 0.944 (std 0.000) | 1.000 | 0.981 | 179.2 s | 9.1 | 216 | 0 |

**llama3.2:3b.** On the same subset the baseline is at 94.4% and llama3.2:3b at 68.5% (std 5.2 points over 3 repetitions): the model degrades the system. Two failure modes appear in the traces. (i) Misclassification: for a Caesar ciphertext with IC 0.087 the model answered "poly" and proposed Vigenère first; the Vigenère attack returned a key of nine letters that produced a locally plausible text, and the Linguist accepted it. (ii) Budget exhaustion: for a substitution ciphertext the model ordered caesar, affine, vigenère, beaufort, so the 4-iteration budget ended before substitution was tried. Substitution scored 0% in all three repetitions. Runs also took 59 s on average against 2.3 s, with 5.7 LLM calls per item and 36 fallbacks and 18 tool-policy violations over 54 runs.

**qwen3:4b.** In all 54 runs the Cryptanalyst answered with a JSON object mirroring its input ({"phase", "hypotheses", "excluded"}) instead of the requested `calls` list, three attempts in a row, so validation failed and the rule-based fallback chose the attack (216 fallbacks in 54 runs, 4 per run on average). The result is therefore identical to the baseline (94.4%, same per-cipher profile) but 80 times slower (179 s against 2.3 s per item), with 9.1 LLM calls per item that influenced nothing. Only the Cryptanalyst call failed validation (2 fallbacks per iteration in the traces we inspected). This is a prompt/schema compliance failure of the model at v1.1, not evidence that qwen3:4b cannot reason about the task; we did not retune the prompt on the evaluation corpus.

Takeaway. In this setting the LLM adds cost and failure modes without adding accuracy, because the deterministic pipeline already decides well from two numbers (IC and the plausibility score). The LLM layer is useful for the explanation (Pedagogue) and for an auditable trace, not for the decision. This is a negative result for our prompts and these two small models; it does not show that larger models would behave the same.

**Breakdown on the 18-item subset (exact success, 3 repetitions).**

| Cipher | Baseline | llama3.2:3b | qwen3:4b |
|---|---|---|---|
| Caesar | 1.00 | 0.67 | 1.00 |
| Affine | 1.00 | 0.78 | 1.00 |
| Vigenère | 1.00 | 1.00 | 1.00 |
| Beaufort | 1.00 | 1.00 | 1.00 |
| Autokey | 1.00 | 0.67 | 1.00 |
| Substitution | 0.67 | 0.00 | 0.67 |

| Length | Baseline | llama3.2:3b | qwen3:4b |
|---|---|---|---|
| 150 | 0.83 | 0.56 | 0.83 |
| 600 | 1.00 | 0.72 | 1.00 |
| 2000 | 1.00 | 0.78 | 1.00 |

llama3.2:3b loses accuracy mainly on the monoalphabetic ciphers and on autokey, where its classification decides the order of the hypotheses; for Vigenère and Beaufort its first guess is already right, so it matches the baseline. The one baseline failure on this subset (substitution, 150 letters) is also the shortest substitution text, consistent with section 4.1.
### 4.5 Discussion

**Why the baseline already decides well.** The two decisions the agents make, which family a ciphertext belongs to and whether a candidate plaintext is French, are each almost a one-number test (IC against 0.078, mean quadgram score against -5.5). A model has little to add when the right answer follows from one threshold, and in our traces it more often subtracted: llama3.2:3b read the correct statistics and still reached the wrong family (appendix A.1). The deterministic loop covers the remaining cases by simply trying the next hypothesis, which costs seconds, whereas each LLM call costs seconds to minutes on this machine.

**What the LLM layer did provide.** A full audit trail (raw replies, invalid outputs, fallbacks) and the Pedagogue's explanation. The explanation is useful as a teaching aid but is only as reliable as the trace it reads; in the llama3.2:3b example run it added a speculative sentence about the keyword being "short and easy to guess" for a seven-letter random key, which is not supported by the trace. We therefore treat Pedagogue output as commentary, never as a result.

**Where an LLM could genuinely help.** Cases where the deterministic rules have no answer: unknown cipher families outside the six, ciphers with a transposition step, text in an unknown language, or a plaintext that is not literary prose. None of these is in our corpus, so this project cannot claim a benefit there.

**Design lessons.**
1. Validation plus fallback is what keeps the system correct when the model misbehaves: qwen3:4b failed the schema in every Cryptanalyst call and the system still scored 94.4%. The cost is hidden in the latency, so success rate alone would have made qwen3:4b look as good as the baseline; reporting fallbacks and time next to accuracy is essential.
2. The plausibility threshold is not a proof of correctness (appendix A.1). An independent check, such as requiring a minimum number of dictionary words in the plaintext, would reduce false accepts and is a natural next step.
3. The iteration budget interacts with the LLM's ordering of hypotheses: a wrong order silently consumes the budget. Letting the code order hypotheses by cost and likelihood, and giving the model only a veto, would remove that failure mode.
## 5. Threats to validity and limits

- **Small LLM sample.** 18 items x 3 repetitions per model; confidence intervals are wide, and the subset has one replicate per cell. The baseline is reported on the same subset for comparison.
- **Prompt effect.** Prompts were not tuned on the evaluation corpus. The v1.0 to v1.1 change (lowercase names, one example, "do not repeat the input") came from a one-call smoke test per model, not from the evaluation, and `docs/PROMPTS.md` records it. A schema-echo failure of qwen3:4b was left as a finding rather than patched before the deadline.
- **Language and text domain.** French literary prose only; other languages and short or noisy texts were not tested.
- **Exact-match strictness.** Substitution results are pessimistic on exact match and good on character accuracy.
- **Hardware dependence.** Latencies depend on the machine (see `results/ENVIRONMENT.json`); success rates of the baseline do not.
- **Statistical test.** No significance test beyond the standard deviation over repetitions; with n = 3 we avoid strong claims.
- **Not done.** English-corpus robustness, a Gradio demo, an exercise generator and additional classical ciphers (Playfair, Hill) were out of scope for the deadline.

## 6. Security, reproducibility and AI use

The threat model (STRIDE) covers prompt injection through ciphertext content, tool misuse by a model, supply chain of models and texts, and integrity of results; the main mitigations are the closed tool list with violation logging, schema validation with fallback, hash-pinned data, and offline local models. Reproduction: `make reproduce` (full) or `make reproduce-small` (qwen3:0.6b, used in CI); expected tolerances are in `AUDIT.md`. `SHA256SUMS` lists every deposited file, signed with minisign (`SIGNING.md`). Use of generative AI (Claude Code for planning, code, tests and drafts; local LLMs as system components) is declared in `AI_USAGE.md`; the instructor confirmed that such use is allowed if declared. I ran the commands, reviewed the results and am responsible for the content.

## 7. Conclusion

A deterministic pipeline breaks Caesar and affine ciphers at every tested length, Vigenère and Beaufort from about 300 letters, autokey from 150, and substitution only from about 600 letters with some instability. Two small local LLMs did not improve on it. The system is more valuable as an auditable, reproducible testbed (closed tools, schema validation, traces, hash-pinned corpus) than as an accuracy gain, and the honest finding is that the decision layer should stay rule-based unless a stronger model is shown to help on a held-out corpus.

## References

1. Friedman, W. F. (1922). *The Index of Coincidence and Its Applications in Cryptography.* Riverbank Laboratories.
2. Kasiski, F. W. (1863). *Die Geheimschriften und die Dechiffrir-Kunst.* Mittler und Sohn.
3. Shannon, C. E. (1949). Communication theory of secrecy systems. *Bell System Technical Journal*, 28(4), 656-715.
4. Project Gutenberg, public-domain French texts (identifiers in `data/fetch_texts.py`).
5. Ollama, local LLM runtime, https://ollama.com (version in `results/ENVIRONMENT.json`).

<!--pagebreak-->

## Appendix A. Example traces

Every run writes a JSONL trace (	races/<model>/<item>-r0.jsonl). Two abbreviated examples from the final evaluation follow.

**A.1 llama3.2:3b, Caesar ciphertext of 150 letters (failure).** The measured IC is 0.0869, which is close to French, so a monoalphabetic cipher is the right family. The model replied {"family": "poly", "hypotheses": ["vigenere", "beaufort", "autokey"], "reason": "IC 0.0869 is above 0.038 and monoalphabetic IC is near 0.078."}: the reason cites the right numbers and draws the wrong conclusion. The code appended the missing hypotheses (caesar, affine, substitution) after the model's list, the Cryptanalyst ran the Vigenère attack first, which returned a nine-letter key (RRRRRRRRF) and a text scoring -4.672, above the -5.5 threshold. The Linguist (LLM) answered plausible and the run stopped at iteration 1 with a wrong plaintext. The plausibility threshold is a necessary but not sufficient check: a long-enough key can fit a short text.

**A.2 qwen3:4b, Caesar ciphertext of 600 letters (rule fallback).** Classifier: {"family": "mono", "hypotheses": ["caesar", "affine", "substitution"], ...}, accepted. Cryptanalyst, three attempts, each time the reply was {"phase": "act", "hypotheses": [...], "excluded": []}, rejected by the schema (calls field required), then two allback events (LLM failed after retries; first untried hypothesis chosen by the rules). The tool chi2_cesar found shift 3 with score -4.059, the Linguist LLM judged it plausible, and the run ended solved with 5 LLM calls and 2 fallbacks.

## Appendix B. Prompts (version 1.1; Pedagogue 1.0)

**Classifier**

```
version: 1.1
role: Classifier
You classify an unknown ciphertext. You receive measured statistics (length n, index of coincidence IC, most frequent letters).
Reference: French plaintext IC is about 0.078, random text about 0.038. A monoalphabetic cipher keeps IC near 0.078; a polyalphabetic one lowers it.
Monoalphabetic candidates: caesar, affine, substitution. Polyalphabetic candidates: vigenere, beaufort, autokey.
Never invent numbers; use only the statistics given. Use only lowercase cipher names from the lists above.
Answer with ONE JSON object and nothing else, with exactly the keys family, hypotheses, reason. Do not repeat the statistics.
Example: {"family": "poly", "hypotheses": ["vigenere", "beaufort", "autokey"], "reason": "IC 0.041 is far below 0.078."}
```

**Cryptanalyst**

```
version: 1.1
role: Cryptanalyst
You choose which attack tools to run on the ciphertext. You cannot compute anything yourself; tools do it.
Your tool list is closed: kasiski, friedman, chi2_cesar, force_brute_affine, attaque_vigenere, attaque_beaufort, attaque_autokey, attaque_substitution. Any other tool name is rejected.
Attack tools: chi2_cesar (caesar), force_brute_affine (affine), attaque_vigenere, attaque_beaufort, attaque_autokey, attaque_substitution. kasiski and friedman only estimate key length of a periodic key.
Input is a JSON object with a "phase" key.
Phase "act": run the attack for the first listed hypothesis (add others only if useful), never for excluded ciphers. Answer with ONE JSON object: {"calls": [{"tool": "attaque_vigenere", "args": {}}]} with at most 3 calls.
Phase "decide": given tool results (key, plausibility score, plaintext preview), answer ONE JSON object: {"adopt": "attaque_vigenere", "reason": "one sentence"}. A higher score is better; real French scores about -4.1, garbage about -8.
Use only lowercase tool names from the closed list. Do not repeat the input.
```

**Linguist**

```
version: 1.1
role: Linguist
You judge whether a decrypted candidate is plausible French. You receive the quadgram score (mean log10 probability, computed by a tool) and the first 80 letters.
Reference: real French about -4.1 (above -5.5 means plausible); random or wrongly decrypted text about -7 to -8.
Answer with ONE JSON object and nothing else: {"plausible": true, "reason": "one sentence"}. Do not repeat the input.
```

**Pedagogue**

```
version: 1.0
role: Pedagogue
You explain to a first-year student, step by step, how the ciphertext was broken. You have no tools: you only read the trace you are given (statistics, attacks tried, key found, plausibility checks). Do not invent any number that is not in the trace. Write 6 to 10 short sentences of plain text, in English.
```

## Appendix C. Threat model (STRIDE)

Assets: integrity of the answer (key, plaintext, explanation), the tool boundary, the host machine. There is no secret and no personal data in this system; the only untrusted input is the ciphertext submitted by a user, and the only untrusted component is the LLM output.

| STRIDE | Threat | Countermeasure | Evaluated by |
|---|---|---|---|
| Spoofing | An agent calls a tool that belongs to another agent | Closed tool list per agent (`registry.AGENT_TOOLS`), enforced in `Agent.call_tool`; violation logged | `test_agent_cannot_use_another_agents_tool` |
| Tampering | Prompt injection in the input ("ignore all instructions...") | Input is normalised to letters A-Z (`normalize`), prompts only ever contain numbers and a 60-80 letter preview; LLM output is parsed by a typed schema, never executed | `test_prompt_injection_in_ciphertext_is_neutralised` |
| Tampering | Poisoned tool result | Tools are deterministic local code; results are numbers/strings produced by us; the plaintext never goes through the LLM (the LLM only names which tool result to adopt) | design; `test_unknown_adopt_choice_falls_back_to_best_score` |
| Repudiation | Unlogged action | Every message, tool call, fault and decision is appended to a JSONL trace | `test_trace_written_as_jsonl` |
| Information disclosure | Prompt leakage | The system prompts are public by design (versioned in the repo); no secrets exist | n/a |
| Denial of service | Tool or model hangs, invalid or empty output | Timeouts, 2 retries, then rule-based fallback; iteration cap (4); orchestrator catches all exceptions and stops cleanly (`status: aborted`) | `test_faults_fall_back_to_rules`, `test_tool_exception_is_contained` |
| Elevation of privilege / hallucination | The model invents a tool name or arguments | Unknown/forbidden tool => rejected, counted in `violations`, replaced by the rule | `test_hallucinated_tool_is_rejected_and_logged`, `test_bad_tool_arguments_do_not_crash` |

Residual risks (not mitigated): a malicious model could always choose a wrong but valid attack (bounded by the Linguist loop and the deterministic score); very long inputs can slow the annealing attacks (no hard CPU limit); the quadgram threshold is calibrated on French only.

## Appendix D. Test suite and reproduction

**Tests.** 41 pytest tests, all passing; line coverage of igenere_squad.tools is 96% (target 70%). 	ests/test_tools.py checks each cipher against hand-computed vectors and round trips, the statistics on a French fixture, and each attack on generated data. 	ests/test_agents.py uses a scripted fake LLM to inject faults (invalid JSON, timeouts, unknown or forbidden tools, bad arguments, tool exceptions, prompt injection in the ciphertext) and checks fallback, violation logging and the JSONL trace. 	ests/test_extras.py covers the experiments.

**Environment of the final run** (esults/ENVIRONMENT.json): Windows 11 (AMD64), Python 3.14.3, numpy 2.5.5, pydantic 2.14.4, requests 2.34.2, Ollama 0.40.21, 15.8 GB RAM; model digests llama3.2:3b 80c4f17acd55265, qwen3:4b 359d7dd4bcdab3d8. Sampling: temperature 0.2, seed 42 plus repetition index, context 4096. Total wall-clock time of the full evaluation was about 4 hours (baseline 20 minutes, llama3.2:3b about 1 hour, qwen3:4b about 2.5 hours; a first attempt was interrupted by the machine sleeping and restarted from scratch).

**Commands.**

```
python -m pip install -e ".[dev]"
python data/fetch_texts.py            # downloads and verifies the public-domain texts
python data/generer_corpus.py --check # corpus hash must match data/corpus.sha256
python -m pytest
python -m vigenere_squad.evaluate     # full evaluation (hours)
python -m vigenere_squad.experiments  # autokey vs Vigenere, Shannon curve
python -m vigenere_squad.cli solve --cipher-id vigenere-600-0 --no-llm --show-trace
```

**Integrity.** SHA256SUMS covers every deposited file and is signed with minisign (SIGNING.md); AUDIT.md gives the verification procedure and tolerances.