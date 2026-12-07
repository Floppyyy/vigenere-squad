"""The four specialised agents. Each has: role, versioned prompt file, closed tool list,
validated JSON output. In ablation config (a) the same decisions are taken by hard-coded rules."""
from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from .llm import LLMClient, LLMError, parse_json
from .registry import (AGENT_TOOLS, ATTACK_CIPHER, PLAUSIBLE_THRESHOLD, ToolBox)
from .schemas import (ActPlan, ClassifierOut, CIPHERS, CryptoDecision, LinguistVerdict)

PROMPT_DIR = Path(__file__).parent / "prompts"
MAX_LLM_RETRIES = 2

CIPHER_TO_TOOL = {v: k for k, v in ATTACK_CIPHER.items()}
MONO = ["caesar", "affine", "substitution"]
POLY = ["vigenere", "beaufort", "autokey"]


def load_prompt(agent: str) -> tuple[str, str]:
    text = (PROMPT_DIR / f"{agent}.md").read_text(encoding="utf-8")
    version = text.splitlines()[0].split(":", 1)[1].strip()
    return text, version


class Trace:
    """Append-only JSONL journal of every message, tool call and fault."""

    def __init__(self, path: Path | None = None):
        self.events: list[dict] = []
        self.path = path
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("", encoding="utf-8")

    def log(self, agent: str, kind: str, **data):
        ev = {"i": len(self.events), "agent": agent, "kind": kind, **data}
        self.events.append(ev)
        if self.path:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(ev, ensure_ascii=False, default=str) + "\n")


class Agent:
    def __init__(self, name: str, llm: LLMClient | None, trace: Trace, box: ToolBox):
        self.name, self.llm, self.trace, self.box = name, llm, trace, box
        self.system, self.prompt_version = load_prompt(name)
        self.allowed = AGENT_TOOLS[name]
        self.violations = 0
        self.llm_calls = 0
        self.fallbacks = 0

    # -- tools (closed list enforced here)
    def call_tool(self, tool: str, args: dict | None = None) -> dict:
        args = args or {}
        if tool not in self.allowed or tool not in self.box.tools:
            self.violations += 1
            self.trace.log(self.name, "violation", tool=tool, reason="tool not in this agent's closed list")
            return {"error": f"unknown or forbidden tool '{tool}'"}
        try:
            res = self.box.tools[tool](**args)
        except TypeError as e:
            self.violations += 1
            self.trace.log(self.name, "violation", tool=tool, reason=f"bad arguments: {e}")
            return {"error": f"bad arguments for '{tool}'"}
        except Exception as e:  # tool failure must not crash the run
            self.trace.log(self.name, "tool_error", tool=tool, error=str(e))
            return {"error": str(e)}
        shown = {k: (v[:60] + "..." if isinstance(v, str) and len(v) > 60 else v) for k, v in args.items()}
        self.trace.log(self.name, "tool_call", tool=tool, args=shown, result=res)
        return res

    # -- LLM with retry / fallback
    def ask(self, user: str, schema, json_mode: bool = True):
        """Return a validated schema object, or None if the model keeps failing (caller falls back)."""
        if self.llm is None:
            return None
        for attempt in range(1 + MAX_LLM_RETRIES):
            self.llm_calls += 1
            try:
                raw = self.llm.chat(self.system, user, json_mode)
            except LLMError as e:
                self.trace.log(self.name, "llm_error", attempt=attempt, error=str(e))
                continue
            self.trace.log(self.name, "llm_reply", attempt=attempt, raw=raw[:600])
            if not json_mode:
                return raw
            try:
                return schema(**parse_json(raw))
            except (ValueError, ValidationError) as e:
                self.trace.log(self.name, "invalid_output", attempt=attempt, error=str(e)[:200])
        self.fallbacks += 1
        self.trace.log(self.name, "fallback", reason="llm failed after retries; using rules")
        return None


class Classifier(Agent):
    def run(self) -> ClassifierOut:
        stats = {"ic": self.call_tool("indice_coincidence"), "freq": self.call_tool("frequences")}
        out = self.ask("Statistics (input data): " + json.dumps(stats) + "\n\nNow give your classification as a JSON object with the keys family, hypotheses, reason.", ClassifierOut)
        if out is not None:
            out.hypotheses = list(dict.fromkeys(h.strip().lower() for h in out.hypotheses if isinstance(h, str) and h.strip().lower() in CIPHERS))
            if not out.hypotheses:
                out = None
        if out is None:   # rule: IC close to French => monoalphabetic
            mono = stats["ic"]["ic"] >= 0.06
            out = ClassifierOut(family="mono" if mono else "poly", hypotheses=MONO if mono else POLY,
                                reason="rule-based: IC threshold 0.06")
        else:
            # keep the family consistent, then append untried ciphers so the loop can always continue
            rest = [c for c in (MONO if out.family == "mono" else POLY) + (POLY if out.family == "mono" else MONO)
                    if c not in out.hypotheses]
            out.hypotheses += rest
        self.trace.log(self.name, "decision", family=out.family, hypotheses=out.hypotheses, reason=out.reason)
        return out


class Cryptanalyst(Agent):
    def run(self, hypotheses: list[str], tried: set[str]) -> dict | None:
        todo = [h for h in hypotheses if h not in tried]
        if not todo:
            return None
        plan = self.ask(json.dumps({"phase": "act", "hypotheses": todo, "excluded": sorted(tried)}) + "\n\nNow answer with the JSON object {\"calls\": [...]} for phase act.", ActPlan)
        ran: list[str] = []
        results: dict[str, dict] = {}
        if plan is not None:
            for call in plan.calls[:3]:
                call.tool = call.tool.strip().lower()
                results[call.tool] = self.call_tool(call.tool, call.args)
                if call.tool in ATTACK_CIPHER and "error" not in results[call.tool]:
                    ran.append(call.tool)
        # a plan that runs no valid attack (or an attack for an excluded cipher only) is replaced by the rule
        ran = [t for t in ran if ATTACK_CIPHER[t] not in tried]
        if not ran:
            if self.llm is not None:
                self.trace.log(self.name, "fallback", reason="no valid attack planned; running first untried hypothesis")
                self.fallbacks += 1
            else:
                self.trace.log(self.name, "rule", reason="rule-based policy: first untried hypothesis")
            tool = CIPHER_TO_TOOL[todo[0]]
            results[tool] = self.call_tool(tool)
            ran = [tool]
        view = {t: {k: results[t].get(k) for k in ("cipher", "key", "score", "preview")} for t in ran}
        decision = self.ask(json.dumps({"phase": "decide", "results": view}) + "\n\nNow answer with the JSON object {\"adopt\": ..., \"reason\": ...} for phase decide.", CryptoDecision) if len(ran) > 1 else None
        adopt = decision.adopt.strip().lower() if decision and decision.adopt.strip().lower() in ran else max(ran, key=lambda t: self.box.candidates[t]["score"])
        self.trace.log(self.name, "decision", adopt=adopt, ran=ran)
        return {"tool": adopt, **self.box.candidates[adopt]}


class Linguist(Agent):
    def run(self, candidate: dict) -> tuple[bool, float]:
        score = self.call_tool("score_quadrigrammes", {"text": candidate["plaintext"]})["score"]
        verdict = self.ask("Input data: " + json.dumps({"score": score, "start": candidate["plaintext"][:80]}) + "\n\nNow give your verdict as a JSON object with the keys plausible, reason.", LinguistVerdict)
        plausible = verdict.plausible if verdict is not None else score > PLAUSIBLE_THRESHOLD
        self.trace.log(self.name, "decision", plausible=plausible, score=score,
                       rule_agrees=(score > PLAUSIBLE_THRESHOLD) == plausible)
        return plausible, score


class Pedagogue(Agent):
    def run(self, summary: dict) -> str:
        txt = self.ask("Trace summary: " + json.dumps(summary, default=str), None, json_mode=False)
        if txt is None:
            txt = (f"The text was identified as {summary['cipher']} (key {summary['key']}) after "
                   f"{summary['iterations']} attempt(s).")
        self.trace.log(self.name, "explanation", text=txt[:2000])
        return txt