"""Typed outputs of each agent (validated with Pydantic)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

CIPHERS = ["caesar", "affine", "vigenere", "autokey", "substitution", "beaufort"]


class ToolCall(BaseModel):
    tool: str
    args: dict = Field(default_factory=dict)


class ActPlan(BaseModel):
    calls: list[ToolCall] = Field(max_length=4)


class ClassifierOut(BaseModel):
    family: Literal["mono", "poly"]
    hypotheses: list[str]
    reason: str = ""


class CryptoDecision(BaseModel):
    adopt: str
    reason: str = ""


class LinguistVerdict(BaseModel):
    plausible: bool
    reason: str = ""