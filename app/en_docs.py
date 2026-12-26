"""English versions of the official Baccalaureate PDFs (subject + barem), laid out like the originals.

Each document is described in data/en/<subject>/<name>.json (translated by hand, checked against
the PDF) and rendered to data/en/<subject>/<name>.pdf with the same structure: ministry header,
exam title, "Variant", the per-item points column, the barem tables, the page footer.

    python -m app.en_docs                      # render every JSON that has no PDF yet (or is newer)
    python -m app.en_docs matematica/01_2026_iunie_subiect   # render one

The site serves the English PDF instead of the Romanian one when the student uses the site in
English (see server.py); when a translation does not exist yet, the original is served.
Every new paper added to the site must also get its English JSON (rule for the "new subjects" agent).
"""
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN_DIR = ROOT / "data" / "en"
BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "/usr/bin/chromium", "/usr/bin/google-chrome"]
KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist"

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; }
body { font-family: "Times New Roman", Times, serif; font-size: 11pt; color: #000; line-height: 1.22; }
.page { width: 210mm; height: 296.5mm; padding: 9mm 13mm 8mm 13mm; display: flex; flex-direction: column;
        break-after: page; overflow: hidden; }
.page:last-child { break-after: auto; }
.content { flex: 1 1 auto; }
.head { text-align: center; font-size: 9.6pt; line-height: 1.15; margin-bottom: 7pt; }
.title { text-align: center; font-weight: bold; font-size: 11.6pt; line-height: 1.2; }
.variant { text-align: right; font-weight: bold; font-size: 11.6pt; margin-top: -1pt; }
.track { font-weight: bold; font-style: italic; font-size: 10.2pt; line-height: 1.2; }
ul.rules { margin: 1pt 0 3pt 0; padding-left: 16pt; font-weight: bold; font-size: 10.2pt; }
ul.rules li { margin: 0.5pt 0; }
.sec { display: flex; justify-content: space-between; font-weight: bold; border-bottom: 1.1pt solid #000;
       margin-top: 4pt; padding-bottom: 1pt; }
table.items { width: 100%; border-collapse: collapse; }
table.items td { vertical-align: top; padding: 1.6pt 4pt; }
table.items td.p { width: 26pt; font-weight: bold; border-right: 1pt solid #000; }
table.items td.stem { padding-top: 4pt; }
table.barem { width: 100%; border-collapse: collapse; margin-top: 2pt; }
table.barem td { border: 1pt solid #000; padding: 1.7pt 5pt; vertical-align: middle; }
table.barem td.n { width: 34pt; font-weight: bold; vertical-align: top; }
table.barem td.p { width: 30pt; text-align: center; font-weight: bold; }
.foot { font-size: 9pt; line-height: 1.15; border-top: 0; }
.foot .r { float: right; } .foot i { display: block; }
.foot .pg { text-align: center; font-style: normal; margin-top: 1pt; }
.note { font-size: 8pt; color: #555; text-align: center; margin: 0 0 3pt; font-style: italic; }
.katex { font-size: 1em; }
"""


def _text(s: str) -> str:
    """Escape text but keep $...$ math (KaTeX renders it) and **bold**."""
    s = html.escape(s, quote=False)
    # the official PDFs print every fraction, integral and limit full size
    s = re.sub(r"\$([^$]+)\$", lambda m: "$\\displaystyle " + m.group(1) + "$", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s.replace("\n", "<br>")


def render_html(doc: dict) -> str:
    """Pages break exactly where the JSON says ("page_break": true on an item or a section),
    to match the original PDF page by page."""
    pages, cur, table = [], [], [None]

    def close_table():
        if table[0]:
            cur.append("</table>")
            table[0] = None

    def open_table(kind):
        if table[0] != kind:
            close_table()
            cur.append(f"<table class='{kind}'>")
            table[0] = kind

    def new_page():
        close_table()
        pages.append("".join(cur))
        cur.clear()

    cur += ["<div class='note'>Unofficial English translation by BacBuddy. The Romanian original is the official version.</div>",
            "<div class='head'>" + "<br>".join(map(_text, doc["header"])) + "</div>",
            "<div class='title'>" + "<br>".join(map(_text, doc["title"])) + "</div>",
            f"<div class='variant'>{_text(doc['variant'])}</div>",
            "<div class='track'>" + "<br>".join(map(_text, doc["tracks"])) + "</div>",
            "<ul class='rules'>" + "".join(f"<li>{_text(r)}</li>" for r in doc["rules"]) + "</ul>"]
    for sec in doc["sections"]:
        if sec.get("page_break"):
            new_page()
        close_table()
        cur.append(f"<div class='sec'><span>{_text(sec['name'])}</span><span>{_text(sec['points'])}</span></div>")
        for it in sec["items"]:
            if it.get("page_break"):
                new_page()
            if doc["kind"] == "subiect":
                open_table("items")
                cls = "stem" if it.get("stem") else ""
                num = f"<b>{_text(it['n'])}</b> " if it.get("n") else ""
                cur.append(f"<tr><td class='p'>{_text(it.get('p', ''))}</td><td class='{cls}'>{num}{_text(it['text'])}</td></tr>")
            else:
                open_table("barem")
                lines = it["lines"]
                for i, (txt, pts) in enumerate(lines):
                    n = f"<td class='n' rowspan='{len(lines)}'>{_text(it['n'])}</td>" if i == 0 else ""
                    cur.append(f"<tr>{n}<td>{_text(txt)}</td><td class='p'>{_text(pts)}</td></tr>")
    new_page()
    total = len(pages)
    foot = "".join(f"<i>{_text(x)}</i>" for x in doc["footer"])
    body = "".join(f"<div class='page'><div class='content'>{c}</div><div class='foot'><span class='r'>{_text(doc['variant'])}</span>"
                   f"{foot}<div class='pg'>Page {i + 1} of {total}</div></div></div>" for i, c in enumerate(pages))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="{KATEX}/katex.min.css">
<script src="{KATEX}/katex.min.js"></script><script src="{KATEX}/contrib/auto-render.min.js"></script>
<style>{CSS}</style></head><body>{body}
<script>renderMathInElement(document.body, {{delimiters: [{{left: "$$", right: "$$", display: true}}, {{left: "$", right: "$", display: false}}], throwOnError: false}});
// overflow check (python -m app.en_docs --check): pages whose text does not fit
document.body.dataset.overflow = [...document.querySelectorAll(".content")].map((c, i) => c.scrollHeight > c.clientHeight + 1 ? i + 1 : 0).filter(Boolean).join(",") || "none";</script></body></html>"""


def _browser() -> str:
    for b in BROWSERS:
        if Path(b).exists():
            return b
    raise SystemExit("No Edge/Chrome/Chromium found to print the PDF")


def check(name: str) -> str:
    """Pages (1-based) whose content is cut off; 'none' when everything fits."""
    doc = json.loads((EN_DIR / f"{name}.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "doc.html"
        page.write_text(render_html(doc), encoding="utf-8")
        r = subprocess.run([_browser(), "--headless=new", "--disable-gpu", "--virtual-time-budget=15000",
                            "--window-size=794,1123", "--dump-dom", page.as_uri()],
                           capture_output=True, timeout=120, text=True, encoding="utf-8")
    m = re.search(r'data-overflow="([^"]*)"', r.stdout)
    return m.group(1) if m else "?"


def render(name: str) -> Path:
    src = EN_DIR / f"{name}.json"
    doc = json.loads(src.read_text(encoding="utf-8"))
    dst = src.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "doc.html"
        page.write_text(render_html(doc), encoding="utf-8")
        subprocess.run([_browser(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--virtual-time-budget=15000", f"--print-to-pdf={dst}", page.as_uri()],
                       check=True, capture_output=True, timeout=120)
    return dst


def main(args):
    if args and args[0] == "--check":
        for n in args[1:] or [str(p.relative_to(EN_DIR).with_suffix("")).replace("\\", "/") for p in sorted(EN_DIR.rglob("*.json")) if not p.name.endswith(".tr.json") and p.name != "glossary.json"]:
            print(n, "overflow:", check(n))
        return
    names = args or [str(p.relative_to(EN_DIR).with_suffix("")).replace("\\", "/")
                     for p in sorted(EN_DIR.rglob("*.json"))
                     if not p.name.endswith(".tr.json") and p.name != "glossary.json"
                     and (not p.with_suffix(".pdf").exists() or p.stat().st_mtime > p.with_suffix(".pdf").stat().st_mtime)]
    for n in names:
        print("rendered", render(n).relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
