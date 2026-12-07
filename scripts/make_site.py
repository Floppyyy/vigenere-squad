"""Generate site/index.html (GitHub Pages) from results/metrics.json. Every number comes from the file."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def table(headers, rows):
    h = "".join(f"<th>{html.escape(str(x))}</th>" for x in headers)
    b = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def main() -> None:
    m = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))
    cfgs = m["configs"]
    names = list(cfgs)
    rows = [[n, c["n_runs"], f"{pct(c['exact_success_mean'])} +/- {100 * c['exact_success_std']:.1f}",
             pct(c["cipher_identified_rate"]), pct(c["char_accuracy_mean"]), c["iterations_mean"],
             c["seconds_mean"], c["llm_calls_mean"], c["fallbacks_total"], c["violations_total"]]
            for n, c in cfgs.items()]
    t1 = table(["config", "runs", "exact plaintext (mean +/- std over reps)", "cipher identified", "char accuracy",
                "mean iterations", "mean s/ciphertext", "mean LLM calls", "fallbacks", "tool violations"], rows)
    ciphers = sorted(next(iter(cfgs.values()))["by_cipher"])
    t2 = table(["config"] + ciphers, [[n] + [pct(cfgs[n]["by_cipher"].get(c)) for c in ciphers] for n in names])
    t3 = table(["config"] + ciphers, [[n] + [cfgs[n]["min_length_for_90pct"].get(c) or "not reached" for c in ciphers] for n in names])
    extra = ""
    ex = m.get("extras", {}).get("autokey_vs_vigenere")
    if ex:
        extra = "<h2>Why Kasiski/IC fails on autokey</h2>" + table(
            ["cipher", "column IC at true key length", "global IC", "true length in Kasiski top-3", "periodic attack exact"],
            [[k, v["mean_column_ic_at_true_key_length"], v["mean_global_ic"], pct(v["kasiski_true_length_in_top3_rate"]),
              pct(v["periodic_attack_success_rate"])] for k, v in ex.items()])
    fig = '<h2>Minimal success length vs key length (Shannon)</h2><img src="shannon_unicity.png" alt="Shannon figure" width="560">' \
        if (ROOT / "results" / "figures" / "shannon_unicity.png").exists() else ""
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Vigenere-Squad results</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1000px;margin:2em auto;padding:0 1em}}
table{{border-collapse:collapse;margin:1em 0;font-size:.9em}}td,th{{border:1px solid #bbb;padding:.3em .6em}}th{{background:#eef}}</style>
<h1>Vigenere-Squad - results</h1>
<p>Generated from <code>results/metrics.json</code> (corpus sha256 <code>{m['meta'].get('corpus_sha256','')[:16]}...</code>,
repetitions {m['meta'].get('reps')}, LLM temperature {m['meta'].get('temperature')}).</p>
<h2>Ablation: baseline (no LLM) vs agents with two local models</h2>{t1}
<h2>Exact-plaintext rate per cipher</h2>{t2}
<h2>Minimal ciphertext length reaching 90% (per cipher)</h2>{t3}{extra}{fig}
<p>Source and audit procedure: see the repository (AUDIT.md, SYSTEM_CARD.md).</p></html>"""
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site" / "index.html").write_text(page, encoding="utf-8")
    fig_src = ROOT / "results" / "figures" / "shannon_unicity.png"
    if fig_src.exists():
        (ROOT / "site" / "shannon_unicity.png").write_bytes(fig_src.read_bytes())
    print("site/index.html written")


if __name__ == "__main__":
    main()