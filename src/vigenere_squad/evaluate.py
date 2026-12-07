"""Evaluation and ablation: python -m vigenere_squad.evaluate [--small] [--models a,b] [--check]."""
from __future__ import annotations

import argparse
import json
import platform
import statistics as st
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

import requests

from . import corpus
from .llm import OllamaClient
from .orchestrator import solve

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
CFG_PATH = ROOT / "config" / "experiment.yaml"


def load_config() -> dict:
    cfg: dict = {}
    section = None
    for line in CFG_PATH.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].rstrip()
        if not line:
            continue
        if not line.startswith(" "):
            k, _, v = line.partition(":")
            v = v.strip().strip('"')
            if v:
                cfg[k] = int(v) if v.lstrip("-").isdigit() else (float(v) if v.replace(".", "", 1).isdigit() else v)
            else:
                cfg[k] = {}
                section = k
        else:
            k, _, v = line.strip().partition(":")
            v = v.strip().strip('"')
            if v.startswith("["):
                v = [int(x) for x in v.strip("[]").split(",")]
            cfg[section][k] = v
    return cfg


def char_accuracy(pred: str | None, truth: str) -> float:
    if not pred:
        return 0.0
    return sum(a == b for a, b in zip(pred, truth)) / len(truth)


def run_config(name: str, items: list[dict], scorer, llm_factory, reps: int, trace_dir: Path | None) -> list[dict]:
    rows = []
    for rep in range(reps):
        llm = llm_factory(rep) if llm_factory else None
        for it in items:
            tp = (trace_dir / f"{it['id']}-r{rep}.jsonl") if trace_dir and rep == 0 else None
            tracemalloc.start()
            r = solve(it["ciphertext"], scorer, llm, seed=rep, trace_path=tp)
            peak = tracemalloc.get_traced_memory()[1] / 1e6
            tracemalloc.stop()
            rows.append({"config": name, "rep": rep, "id": it["id"], "cipher": it["cipher"], "length": it["length"],
                         "exact": r["plaintext"] == it["plaintext"], "status": r["status"],
                         "found_cipher": r["cipher"], "cipher_ok": r["cipher"] == it["cipher"],
                         "char_acc": round(char_accuracy(r["plaintext"], it["plaintext"]), 4),
                         "iterations": r["iterations"], "seconds": r["seconds"], "llm_calls": r["llm_calls"],
                         "fallbacks": r["fallbacks"], "violations": r["violations"], "peak_mem_mb": round(peak, 2)})
    return rows


def aggregate(rows: list[dict]) -> dict:
    reps = sorted({r["rep"] for r in rows})
    per_rep = [st.mean(r["exact"] for r in rows if r["rep"] == k) for k in reps]

    def rate(sel):
        vals = [r for r in rows if sel(r)]
        return round(st.mean(v["exact"] for v in vals), 4) if vals else None

    ciphers = sorted({r["cipher"] for r in rows})
    lengths = sorted({r["length"] for r in rows})
    by_cl = {c: {str(L): rate(lambda r, c=c, L=L: r["cipher"] == c and r["length"] == L) for L in lengths} for c in ciphers}
    min90 = {}
    for c in ciphers:
        ok = [L for L in lengths if (by_cl[c][str(L)] or 0) >= 0.9]
        min90[c] = next((L for L in ok if all((by_cl[c][str(M)] or 0) >= 0.9 for M in lengths if M >= L)), None)
    return {
        "n_runs": len(rows), "repetitions": len(reps),
        "exact_success_mean": round(st.mean(per_rep), 4),
        "exact_success_std": round(st.pstdev(per_rep), 4) if len(per_rep) > 1 else 0.0,
        "by_cipher": {c: rate(lambda r, c=c: r["cipher"] == c) for c in ciphers},
        "by_length": {str(L): rate(lambda r, L=L: r["length"] == L) for L in lengths},
        "by_cipher_length": by_cl,
        "min_length_for_90pct": min90,
        "cipher_identified_rate": round(st.mean(r["cipher_ok"] for r in rows), 4),
        "char_accuracy_mean": round(st.mean(r["char_acc"] for r in rows), 4),
        "iterations_mean": round(st.mean(r["iterations"] for r in rows), 3),
        "seconds_mean": round(st.mean(r["seconds"] for r in rows), 3),
        "llm_calls_mean": round(st.mean(r["llm_calls"] for r in rows), 2),
        "fallbacks_total": sum(r["fallbacks"] for r in rows),
        "violations_total": sum(r["violations"] for r in rows),
        "peak_python_mem_mb_max": max(r["peak_mem_mb"] for r in rows),
    }


def environment(models: list[str]) -> dict:
    env = {"python": sys.version.split()[0], "platform": platform.platform(), "machine": platform.machine()}
    try:
        import numpy, pydantic, requests as rq  # noqa: E401
        env["packages"] = {"numpy": numpy.__version__, "pydantic": pydantic.__version__, "requests": rq.__version__}
    except Exception:
        pass
    try:
        tags = requests.get("http://localhost:11434/api/tags", timeout=5).json()["models"]
        env["ollama_models"] = {m["name"]: m["digest"][:16] for m in tags if m["name"] in models}
        env["ollama_version"] = requests.get("http://localhost:11434/api/version", timeout=5).json()["version"]
    except Exception:
        env["ollama_models"] = {}
    try:
        env["ram_gb"] = round(int(subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"]
        ).strip()) / 2**30, 1)
    except Exception:
        pass
    return env


def check_metrics(path: Path) -> int:
    m = json.loads(path.read_text(encoding="utf-8"))
    need = {"meta", "configs"}
    if not need <= set(m) or "baseline" not in m["configs"]:
        print("metrics.json: missing keys", file=sys.stderr)
        return 1
    for name, c in m["configs"].items():
        if not {"exact_success_mean", "by_cipher", "min_length_for_90pct"} <= set(c):
            print(f"metrics.json: config {name} incomplete", file=sys.stderr)
            return 1
    print("metrics.json OK:", ", ".join(m["configs"]))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--small", action="store_true", help="reproduce-small: tiny model, few items")
    ap.add_argument("--models", help="comma-separated Ollama models (default: config small,second)")
    ap.add_argument("--no-baseline", action="store_true")
    ap.add_argument("--out", default=str(RESULTS / "metrics.json"))
    ap.add_argument("--check", action="store_true", help="only validate an existing metrics.json")
    a = ap.parse_args(argv)
    if a.check:
        return check_metrics(Path(a.out))
    cfg = load_config()
    reps = 1 if a.small else int(cfg["repetitions"])
    models = a.models.split(",") if a.models else ([cfg["models"]["ci"]] if a.small else [cfg["models"]["small"], cfg["models"]["second"]])
    scorer = corpus.load_scorer()
    items = [json.loads(x) for x in (ROOT / "data" / "corpus.jsonl").read_text(encoding="utf-8").splitlines()]
    sub_len, suffix = cfg["llm_subset"]["lengths"], cfg["llm_subset"]["replicate_suffix"]
    subset = [i for i in items if i["length"] in sub_len and i["id"].endswith(suffix)]
    if a.small:
        subset = [i for i in subset if i["length"] == 600]
        items = [i for i in items if i["length"] in (300, 600)]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.parent / "raw"
    raw.mkdir(exist_ok=True)
    metrics = {"meta": {"corpus_sha256": (ROOT / "data" / "corpus.sha256").read_text().strip(), "reps": reps,
                        "temperature": cfg["temperature"], "small": a.small,
                        "llm_subset_size": len(subset), "baseline_size": len(items),
                        "generated_unix": int(time.time())},
               "configs": {}}
    all_rows = []
    if not a.no_baseline:
        rows = run_config("baseline", items, scorer, None, reps, None)
        all_rows += rows
        metrics["configs"]["baseline"] = aggregate(rows)
        sub_ids = {i["id"] for i in subset}
        metrics["configs"]["baseline_on_llm_subset"] = aggregate([r for r in rows if r["id"] in sub_ids])
        print("baseline", metrics["configs"]["baseline"]["exact_success_mean"], flush=True)
        (raw / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in all_rows), encoding="utf-8")
        out.write_text(json.dumps(metrics, indent=1), encoding="utf-8")
    for model in models:
        factory = lambda rep, m=model: OllamaClient(m, temperature=cfg["temperature"], seed=int(cfg["seed"]) + rep,
                                                    num_ctx=int(cfg["context_tokens"]))
        rows = run_config(model, subset, scorer, factory, reps, out.parent.parent / "traces" / model.replace(":", "_"))
        all_rows += rows
        metrics["configs"][model] = aggregate(rows)
        print(model, metrics["configs"][model]["exact_success_mean"], flush=True)
        (raw / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in all_rows), encoding="utf-8")
        out.write_text(json.dumps(metrics, indent=1), encoding="utf-8")   # incremental save
    (raw / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in all_rows), encoding="utf-8")
    metrics["meta"]["environment"] = environment(models)
    out.write_text(json.dumps(metrics, indent=1), encoding="utf-8")
    (out.parent / "ENVIRONMENT.json").write_text(json.dumps(metrics["meta"]["environment"], indent=1), encoding="utf-8")
    return check_metrics(out)


if __name__ == "__main__":
    sys.exit(main())