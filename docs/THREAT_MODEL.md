# Threat model of the multi-agent system (STRIDE)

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