"""Orchestrator: typed shared state, correction loop (implausible plaintext -> new hypothesis)."""
from __future__ import annotations

import time
from pathlib import Path

from .agents import Classifier, Cryptanalyst, Linguist, Pedagogue, Trace
from .llm import LLMClient
from .registry import ToolBox
from .tools.quadgram import QuadgramScorer

MAX_ITERATIONS = 4


def solve(ciphertext: str, scorer: QuadgramScorer, llm: LLMClient | None = None, seed: int = 0,
          explain: bool = False, trace_path: Path | None = None, max_iterations: int = MAX_ITERATIONS) -> dict:
    t0 = time.time()
    trace = Trace(trace_path)
    box = ToolBox(ciphertext, scorer, seed)
    agents = {"classifieur": Classifier("classifieur", llm, trace, box),
              "cryptanalyste": Cryptanalyst("cryptanalyste", llm, trace, box),
              "linguiste": Linguist("linguiste", llm, trace, box),
              "pedagogue": Pedagogue("pedagogue", llm if explain else None, trace, box)}
    state = {"status": "failed", "cipher": None, "key": None, "plaintext": None, "score": None,
             "iterations": 0, "tried": []}
    try:
        cls = agents["classifieur"].run()
        tried: set[str] = set()
        best = None
        for it in range(1, max_iterations + 1):
            cand = agents["cryptanalyste"].run(cls.hypotheses, tried)
            if cand is None:
                break
            state["iterations"] = it
            plausible, score = agents["linguiste"].run(cand)
            tried.add(cand["cipher"])
            state["tried"] = sorted(tried)
            if best is None or score > best["score"]:
                best = {**cand, "score": score}
            trace.log("orchestrateur", "iteration", n=it, cipher=cand["cipher"], score=score, plausible=plausible)
            if plausible:
                state.update(status="solved", **{k: cand[k] for k in ("cipher", "key", "plaintext")}, score=score)
                break
        else:
            pass
        if state["status"] != "solved" and best:
            state.update(status="best_effort", **{k: best[k] for k in ("cipher", "key", "plaintext", "score")})
        if explain:
            state["explanation"] = agents["pedagogue"].run(
                {k: state[k] for k in ("status", "cipher", "key", "score", "iterations", "tried")})
    except Exception as e:   # clean stop: never crash the caller
        state["status"] = "aborted"
        state["error"] = repr(e)
        trace.log("orchestrateur", "abort", error=repr(e))
    state.update(llm_calls=sum(a.llm_calls for a in agents.values()),
                 fallbacks=sum(a.fallbacks for a in agents.values()),
                 violations=sum(a.violations for a in agents.values()),
                 seconds=round(time.time() - t0, 2))
    trace.log("orchestrateur", "end", **{k: state[k] for k in ("status", "iterations", "llm_calls", "fallbacks")})
    return state