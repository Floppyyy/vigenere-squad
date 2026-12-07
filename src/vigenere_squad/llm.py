"""LLM clients. The model decides and explains; it never computes."""
from __future__ import annotations

import json
from typing import Callable, Protocol

import requests


class LLMError(Exception):
    """Timeout, transport error, or empty reply."""


class LLMClient(Protocol):
    label: str

    def chat(self, system: str, user: str, json_mode: bool = True) -> str: ...


class OllamaClient:
    def __init__(self, model: str, host: str = "http://localhost:11434", temperature: float = 0.0,
                 seed: int = 42, num_ctx: int = 4096, timeout: float = 180.0):
        self.model, self.host, self.timeout = model, host, timeout
        self.options = {"temperature": temperature, "seed": seed, "num_ctx": num_ctx}
        self.label = f"ollama:{model}"

    def chat(self, system: str, user: str, json_mode: bool = True) -> str:
        body = {"model": self.model, "stream": False, "think": False, "options": self.options,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if json_mode:
            body["format"] = "json"
        try:
            r = requests.post(f"{self.host}/api/chat", json=body, timeout=(10.0, self.timeout))
            r.raise_for_status()
            text = r.json()["message"]["content"]
        except (requests.RequestException, KeyError, ValueError) as e:
            raise LLMError(str(e)) from e
        if not text or not text.strip():
            raise LLMError("empty reply")
        return text


class ScriptedClient:
    """Test double: replies are strings, exceptions, or callables(system, user) -> str."""

    def __init__(self, replies: list, label: str = "scripted"):
        self.replies, self.label, self.calls = list(replies), label, []

    def chat(self, system: str, user: str, json_mode: bool = True) -> str:
        self.calls.append((system, user))
        if not self.replies:
            raise LLMError("script exhausted")
        r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(r, Exception):
            raise r
        return r(system, user) if isinstance(r, Callable) else r


def parse_json(raw: str) -> dict:
    """Parse a JSON object, tolerating code fences and surrounding prose."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw[raw.find("{"):] if "{" in raw else raw
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        i, j = raw.find("{"), raw.rfind("}")
        if i < 0 or j <= i:
            raise
        obj = json.loads(raw[i:j + 1])
    if not isinstance(obj, dict):
        raise ValueError("JSON root must be an object")
    return obj