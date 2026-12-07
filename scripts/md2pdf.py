"""Minimal Markdown -> HTML -> PDF converter (no third-party dependency).

Supports: headings, paragraphs, bullet/numbered lists, tables, fenced code,
images, bold/italic/inline code, horizontal rules, page breaks (<!--pagebreak-->).
PDF is produced by headless Edge or Chrome if found.

Usage: python scripts/md2pdf.py docs/rapport.md docs/rapport.pdf
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

CSS = """
@page { size: A4; margin: 22mm 20mm; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 11pt; line-height: 1.45; color: #111; }
h1 { font-size: 20pt; margin: 0 0 6pt; } h2 { font-size: 15pt; margin: 18pt 0 6pt; border-bottom: 1px solid #999; }
h3 { font-size: 12.5pt; margin: 12pt 0 4pt; }
code { font-family: Consolas, monospace; font-size: 9.5pt; background: #f3f3f3; padding: 0 2px; }
pre { background: #f3f3f3; padding: 6pt; font-size: 8.5pt; overflow-wrap: anywhere; white-space: pre-wrap; }
table { border-collapse: collapse; margin: 8pt 0; font-size: 9.5pt; } td, th { border: 1px solid #888; padding: 2pt 6pt; }
th { background: #e8e8e8; } img { max-width: 100%; } .pb { page-break-after: always; }
"""


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2">', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def convert(md: str) -> str:
    out, lines, i = [], md.splitlines(), 0
    para: list[str] = []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            flush()
            i += 1
            buf = []
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            out.append("<pre>" + "\n".join(buf) + "</pre>")
        elif ln.strip() == "<!--pagebreak-->":
            flush()
            out.append('<div class="pb"></div>')
        elif m := re.match(r"(#{1,3}) (.*)", ln):
            flush()
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif ln.strip() in ("---", "***"):
            flush()
            out.append("<hr>")
        elif ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            i -= 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            t = "<table>" + "".join(
                "<tr>" + "".join(f"<{'th' if k == 0 else 'td'}>{inline(c)}</{'th' if k == 0 else 'td'}>" for c in r) + "</tr>"
                for k, r in enumerate(rows)) + "</table>"
            out.append(t)
        elif re.match(r"\s*([-*]|\d+\.) ", ln):
            flush()
            tag = "ol" if re.match(r"\s*\d+\.", ln) else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*([-*]|\d+\.) ", lines[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.) ", "", lines[i]))
                i += 1
            i -= 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
        elif not ln.strip():
            flush()
        else:
            para.append(ln.strip())
        i += 1
    flush()
    return "\n".join(out)


def find_browser() -> str | None:
    for c in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if Path(c).exists():
            return c
    return shutil.which("chrome") or shutil.which("msedge")


def main(argv: list[str]) -> int:
    src, dst = Path(argv[1]), Path(argv[2])
    body = convert(src.read_text(encoding="utf-8"))
    page = f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    html_path = dst.with_suffix(".html")
    html_path.write_text(page, encoding="utf-8")
    exe = find_browser()
    if not exe:
        print("no Edge/Chrome found; open", html_path, "and print to PDF")
        return 1
    subprocess.run([exe, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={dst.resolve()}", html_path.resolve().as_uri()], check=True, timeout=120)
    print("wrote", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
