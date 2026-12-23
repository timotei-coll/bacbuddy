"""English copy of an official PDF made by writing the translation over the original page.

Used for Informatics, whose papers are full of drawings (graphs, pseudocode brackets, matrices)
and C/C++ code that must stay exactly as printed. Only the Romanian text is replaced: code
(Courier), drawings, tables and images are kept untouched, in the same place.

    python -m app.en_overlay extract informatica/01_2026_iunie_subiect   # -> data/en/<name>.tr.json
    (fill in "en" for every segment; repeated lines come from GLOSSARY automatically)
    python -m app.en_overlay apply  informatica/01_2026_iunie_subiect    # -> data/en/<name>.pdf
    python -m app.en_overlay apply                                       # every .tr.json

A segment is one paragraph of the page; its text uses <b>, <i> and <code> (Courier in the PDF),
and the translation must keep every <code>…</code> exactly as it is (checked by `apply`).
"""
import html
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
EN_DIR = ROOT / "data" / "en"
GLOSSARY_FILE = EN_DIR / "glossary.json"
RO_LETTERS = re.compile(r"[A-Za-zĂÂÎȘȚăâîșțŞŢşţ]{2,}")


def _style(span):
    f = span["font"].lower()
    mono = "courier" in f or "mono" in f
    bold = "bold" in f or span["flags"] & 16
    ital = "italic" in f or "oblique" in f or span["flags"] & 2
    return mono, bool(bold), bool(ital)


def _line_markup(line):
    out, prev = [], None
    for sp in line["spans"]:
        t = sp["text"]
        if not t:
            continue
        st = _style(sp)
        if st == prev and out:
            out[-1][1] += t
        else:
            out.append([st, t])
            prev = st
    parts = []
    for (mono, bold, ital), t in out:
        e = html.escape(t, quote=False)
        if mono and t.strip():
            lead, core, trail = re.match(r"^(\s*)(.*?)(\s*)$", e, re.S).groups()
            e = f"{lead}<code>{core}</code>{trail}"
        elif not t.strip():
            pass
        else:
            if bold:
                e = f"<b>{e}</b>"
            if ital:
                e = f"<i>{e}</i>"
        parts.append(e)
    s = "".join(parts)
    s = re.sub(r"</b>(\s*)<b>", r"\1", s)
    s = re.sub(r"</i>(\s*)<i>", r"\1", s)
    return s


def _translatable(line):
    text = "".join(sp["text"] for sp in line["spans"] if not _style(sp)[0])
    return bool(RO_LETTERS.search(text))


def _rules(page):
    """Table borders: thin vertical (x, y0, y1) and horizontal (y, x0, x1) lines of the page."""
    vert, hor = [], []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "re":
                r = it[1]
                if r.width < 1.6 and r.height > 3:
                    vert.append(((r.x0 + r.x1) / 2, r.y0, r.y1))
                elif r.height < 1.6 and r.width > 3:
                    hor.append(((r.y0 + r.y1) / 2, r.x0, r.x1))
            elif it[0] == "l":
                p1, p2 = it[1], it[2]
                if abs(p1.x - p2.x) < 1 and abs(p1.y - p2.y) > 3:
                    vert.append((p1.x, min(p1.y, p2.y), max(p1.y, p2.y)))
                elif abs(p1.y - p2.y) < 1 and abs(p1.x - p2.x) > 3:
                    hor.append((p1.y, min(p1.x, p2.x), max(p1.x, p2.x)))
    return vert, hor


def _rule_between(vert, xa, xb, y0, y1):
    return any(xa - 0.5 <= x <= xb + 0.5 and y0 < yb - 1 and yt < y1 - 1 for x, yt, yb in vert)


def _hrule_between(hor, x0, x1, ya, yb):
    return any(ya - 0.5 <= y <= yb + 0.5 and xa < x1 and x0 < xb for y, xa, xb in hor)


def _pieces(page, vert):
    """Text lines of the page, cut where a table border crosses them."""
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for line in b["lines"]:
            # bullets stay printed as they are; only the text after them is replaced
            spans = [sp for sp in line["spans"] if sp["text"] and sp["text"].strip() not in ("•", "", "·")
                     or (sp["text"] and not sp["text"].strip())]
            while spans and not spans[0]["text"].strip():
                spans.pop(0)
            if not spans:
                continue
            y0, y1 = line["bbox"][1], line["bbox"][3]
            cur, last_end = [spans[0]], spans[0]["bbox"][2]
            for sp in spans[1:]:
                if not sp["text"].strip():
                    cur.append(sp)
                    continue
                if _rule_between(vert, last_end - 0.5, sp["bbox"][0] + 0.5, y0, y1):
                    while cur and not cur[-1]["text"].strip():
                        cur.pop()
                    out.append(cur)
                    cur = [sp]
                else:
                    cur.append(sp)
                last_end = sp["bbox"][2]
            while cur and not cur[-1]["text"].strip():
                cur.pop()
            if cur:
                out.append(cur)
    pieces = []
    for spans in out:
        x0 = min(sp["bbox"][0] for sp in spans); x1 = max(sp["bbox"][2] for sp in spans)
        y0 = min(sp["bbox"][1] for sp in spans); y1 = max(sp["bbox"][3] for sp in spans)
        ln = {"spans": spans, "bbox": [x0, y0, x1, y1]}
        if "".join(sp["text"] for sp in spans).strip():
            pieces.append(ln)
    return pieces


MARKER = re.compile(r"^(•|·|[a-d]\.|[a-d]\)|\d+\.|\d+\.\s?[a-d][.)]|\d+\))$")


def _markers(page):
    """Item labels printed in their own column ("1.", "a.", "•", "2.a)"): (x1, y0) of each."""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            for sp in line["spans"]:
                t = sp["text"].strip()
                if t and MARKER.match(t):
                    out.append((sp["bbox"][2], sp["bbox"][1], sp["bbox"][3]))
    return out


def segments(pdf: Path):
    """Paragraphs of Romanian text, with their line rectangles, in reading order."""
    doc = pymupdf.open(pdf)
    segs = []
    for pno, page in enumerate(doc):
        W = page.rect.width
        vert, hor = _rules(page)
        marks = _markers(page)
        pieces = [p for p in _pieces(page, vert) if _translatable(p)]
        pieces.sort(key=lambda p: (round(p["bbox"][1]), p["bbox"][0]))
        # 1) words of one justified line that the PDF stores apart -> one line (same cell only)
        lines = []
        for pc in pieces:
            x0, y0, x1, y1 = pc["bbox"]
            size = max(sp["size"] for sp in pc["spans"])
            prev = next((l for l in reversed(lines) if abs(l["y0"] - y0) < 1.6 and 0 <= x0 - l["x1"] < 45
                         and abs(l["size"] - size) < 0.6 and not _rule_between(vert, l["x1"], x0, y0, y1)), None)
            if prev:
                prev["x1"] = x1; prev["y1"] = max(prev["y1"], y1)
                prev["markup"] += " " + _line_markup(pc).strip()
            else:
                lines.append({"x0": x0, "y0": y0, "x1": x1, "y1": y1, "size": size, "base": pc["spans"][0]["origin"][1],
                              "markup": _line_markup(pc).strip()})
        lines.sort(key=lambda l: (l["y0"], l["x0"]))
        # 2) consecutive lines of one paragraph (same left edge, just below, no border between)
        open_ = []
        for l in lines:
            centered = abs((l["x0"] + l["x1"]) / 2 - W / 2) < 12 and l["x0"] > 120
            right = l["x0"] > W / 2 and l["x1"] > W - 70
            par = None
            # a list item, a note or a numbered item starts its own paragraph (it is aligned with
            # its points on the right, so it must keep its own line)
            starts = re.match(r"^(<[bi]>)*\s*(-|–|\(\*|\d+\)|[a-d]\.\s|\d+\.\s|Exemplu|Exemple)", l["markup"])
            marked = any(0 <= l["x0"] - mx < 26 and my0 < l["y1"] - 2 and l["y0"] + 2 < my1 for mx, my0, my1 in marks)
            if not centered and not right and not starts and not marked:
                for c in reversed(open_):
                    last = c["lines"][-1]
                    if (not c["centered"] and not c["right"] and abs(l["x0"] - c["x0"]) < 4
                            and -1 <= l["y0"] - last[3] < l["size"] * 0.9 and abs(l["size"] - c["size"]) < 0.6
                            and not _hrule_between(hor, l["x0"], l["x1"], last[3] - 1, l["y0"] + 1)):
                        par = c
                        break
            if par:
                par["lines"].append([l["x0"], l["y0"], l["x1"], l["y1"], l["base"]])
                par["ro"] += " " + l["markup"]
            else:
                par = {"page": pno, "x0": l["x0"], "size": l["size"], "centered": centered, "right": right,
                       "lines": [[l["x0"], l["y0"], l["x1"], l["y1"], l["base"]]], "ro": l["markup"]}
                open_.append(par)
        segs += open_
    for i, s in enumerate(segs):
        s["id"] = i
        s["ro"] = norm(s["ro"])
    return segs


def norm(t: str) -> str:
    """One spelling for the same text: single spaces, no space before a closing tag, ş/ţ -> ș/ț."""
    while True:
        u = _norm1(t)
        if u == t:
            return u
        t = u


def _norm1(t: str) -> str:
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s+</(b|i|code)>", r"</\1> ", t)
    t = re.sub(r"<(b|i)>\s+", r" <\1>", t)
    t = re.sub(r"</(b|i)>(\s*)<\1>", r"\2", t)
    t = t.translate(str.maketrans("şţŞŢ", "șțȘȚ"))
    return re.sub(r"\s+", " ", t).strip()


PATTERNS = [   # lines that differ only by a number
    (r"^(<b>)?Varianta (\d+)(</b>)?$", r"\1Variant \2\3"),
    (r"^Pagina (<b>)?(\d+)(</b>)? din (<b>)?(\d+)(</b>)?$", r"Page \1\2\3 of \4\5\6"),
    (r"^<b>Examenul național de bacalaureat (\d{4})</b>$", r"<b>National Baccalaureate Exam \1</b>"),
    (r"^<b>([a-d]\. )?Răspuns corect:</b> (<code>[^<]*</code>)$", r"<b>\1Correct answer:</b> \2"),
]


def _auto(ro: str) -> str:
    for pat, rep_ in PATTERNS:
        if re.match(pat, ro):
            return re.sub(pat, rep_, ro)
    return ""


# Pseudocode keywords: Romanian -> English (the usual English pseudocode words).
# Longest phrases first; quoted strings in code are never touched.
KEYWORDS = [("până când", "until"), ("cât timp", "while"), ("execută", "do"), ("repetă", "repeat"),
            ("pentru", "for"), ("dacă", "if"), ("atunci", "then"), ("altfel", "else"),
            ("citește", "read"), ("scrie", "write")]
LOGIC = [("sau", "or"), ("și", "and")]        # only on pseudocode lines that already have a keyword
_KW_RE = [(re.compile(r"(?<![\wăâîșț])" + re.escape(ro).replace(r"\ ", r"\s+") + r"(?![\wăâîșț])"), en)
          for ro, en in KEYWORDS]
_LOGIC_RE = [(re.compile(r"(?<![\wăâîșț])" + ro + r"(?![\wăâîșț])"), en) for ro, en in LOGIC]


def kw_text(s: str, logic=False) -> str:
    """Romanian pseudocode keywords of s in English, outside "quoted strings"."""
    parts = re.split(r'("[^"]*")', s.replace("ş", "ș").replace("ţ", "ț"))
    for i in range(0, len(parts), 2):
        p, hit = parts[i], False
        for rx, en in _KW_RE:
            p, n = rx.subn(en, p)
            hit = hit or n > 0
        if logic and hit:
            for rx, en in _LOGIC_RE:
                p = rx.sub(en, p)
        parts[i] = p
    return "".join(parts)


def kw_markup(s: str) -> str:
    """kw_text on a translated segment, then drop repeats such as "(do...while, do...while etc.)"."""
    s = kw_text(s)

    def dedupe(m):
        items, seen = m.group(1).split(","), []
        for it in items:
            key = re.sub(r"[\s.…]+", "", it.replace("etc", "")).lower()
            if key and key in [k for k, _ in seen]:
                if "etc" in it and seen:
                    seen[-1] = (seen[-1][0], seen[-1][1] + " etc.")
                continue
            seen.append((key, it))
        return "(" + ",".join(t for _, t in seen) + ")"
    return re.sub(r"\(([^()]*(?:while|until|repeat|for\.)[^()]*)\)", dedupe, s)


SYMBOL_FONTS = {"wingdings": "seguisym.ttf", "symbol": "seguisym.ttf"}
WINGDINGS = {"\uf0df": "<-"}     # the Wingdings ← assignment arrow, drawn again as lines (_arrow)
ARROW_ADVANCE = 0.978             # its width in the original, as a part of the font size


def _arrow(page, x, y, size):
    """The bold ← of the Wingdings font, as lines: shaft and an open head, on the text centre line."""
    mid, w = y - 0.34 * size, ARROW_ADVANCE * size
    tip, end, head = x + 0.1 * size, x + w - 0.08 * size, 0.36 * size
    sh = page.new_shape()
    sh.draw_line((tip + 0.05 * size, mid), (end, mid))
    sh.draw_polyline([(tip + head, mid - head), (tip, mid), (tip + head, mid + head)])
    sh.finish(color=(0, 0, 0), width=0.12 * size, closePath=False, lineJoin=0, lineCap=0)
    sh.commit()


def _pseudo_runs(page, skip):
    """Pseudocode lines outside the translated segments that hold a Romanian keyword.
    From the first monospace run with a keyword to the end of the line, every span is written again
    (keywords in English, the ← arrows in their own font), so the line closes up with no gaps.
    Returns [(rect to clear, origin, [(text, font file or None for code, size)])]."""
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for line in b.get("lines", []):
            spans = [sp for sp in line["spans"] if sp["chars"]]
            start = None
            for i, sp in enumerate(spans):
                if not _style(sp)[0]:
                    continue
                j = i
                while j > 0 and _style(spans[j - 1])[0]:
                    j -= 1
                run = "".join(c["c"] for x in spans[j:] if _style(x)[0] for c in x["chars"])
                k = i
                text = ""
                while k < len(spans) and _style(spans[k])[0]:
                    text += "".join(c["c"] for c in spans[k]["chars"])
                    k += 1
                full = "".join(c["c"] for x in spans[j:k] for c in x["chars"])
                if kw_text(full, logic=True) != full.replace("ş", "ș").replace("ţ", "ț"):
                    start = j
                    break
            if start is None:
                continue
            parts, rect = [], None
            for sp in spans[start:]:
                f = sp["font"].lower()
                sym = next((v for k_, v in SYMBOL_FONTS.items() if k_ in f), None)
                if not _style(sp)[0] and not sym:
                    break                                   # a comment in another font: leave it
                t = "".join(c["c"] for c in sp["chars"])
                if "wingdings" in f:
                    if any(ch not in WINGDINGS for ch in t):
                        break                               # a glyph we cannot write again: stop here
                    t = "".join(WINGDINGS[ch] for ch in t)
                    sym = "arrow"
                if parts and parts[-1][1] is None and sym is None:
                    parts[-1] = (parts[-1][0] + t, None, sp["size"])
                else:
                    parts.append((t, sym, sp["size"]))
                for c in sp["chars"]:
                    rect = pymupdf.Rect(c["bbox"]) if rect is None else rect | pymupdf.Rect(c["bbox"])
            if any(rect.intersects(r) and (rect & r).get_area() > 0.3 * rect.get_area() for r in skip):
                continue
            parts = [(kw_text(t, logic=True) if sym is None else t, sym, size) for t, sym, size in parts]
            out.append((rect, spans[start]["chars"][0]["origin"], parts))
    return out


def _glossary():
    return json.loads(GLOSSARY_FILE.read_text(encoding="utf-8")) if GLOSSARY_FILE.exists() else {}


def extract(name: str):
    pdf = ROOT / "data" / f"{name}.pdf"
    dst = EN_DIR / f"{name}.tr.json"
    old = {}
    if dst.exists():
        old = {s["ro"]: s["en"] for s in json.loads(dst.read_text(encoding="utf-8"))["segments"] if s.get("en")}
    gl = _glossary()
    segs = segments(pdf)
    out = []
    for s in segs:
        out.append({"id": s["id"], "page": s["page"] + 1, "ro": s["ro"], "en": old.get(s["ro"]) or gl.get(s["ro"], "") or _auto(s["ro"])})
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps({"source": f"{name}.pdf", "segments": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    todo = sum(1 for s in out if not s["en"])
    print(f"{name}: {len(out)} segments, {todo} to translate -> {dst.relative_to(ROOT)}")
    return out


def _codes(s):
    return re.findall(r"<code>(.*?)</code>", s)


FONT_DIRS = [Path("C:/Windows/Fonts"), Path("/usr/share/fonts/truetype/msttcorefonts")]
FONT_FILES = {(False, False, False): "arial.ttf", (False, True, False): "arialbd.ttf",
              (False, False, True): "ariali.ttf", (False, True, True): "arialbi.ttf"}
_fonts = {}


SYMBOL_FONT = "seguisym.ttf"


def _font(style):
    """(name in the PDF, pymupdf.Font, file) for (code, bold, italic): Arial, bold Courier for code."""
    fn = SYMBOL_FONT if style == "sym" else "courbd.ttf" if style[0] else FONT_FILES[(False, style[1], style[2])]
    if fn not in _fonts:
        path = next((d / fn for d in FONT_DIRS if (d / fn).exists()), None)
        if path is None:
            raise SystemExit(f"font {fn} not found")
        _fonts[fn] = (f"bb{fn.split('.')[0]}", pymupdf.Font(fontfile=str(path)), str(path))
    return _fonts[fn]


def _tokens(markup: str):
    """Words of the translation with their style: [text, (code, bold, italic), space_before]."""
    out, code, bold, ital, space = [], False, False, False, False
    for part in re.split(r"(</?(?:b|i|code)>)", markup):
        if part in ("<b>", "</b>", "<i>", "</i>", "<code>", "</code>"):
            on, tag = not part.startswith("</"), part.strip("</>")
            if tag == "code":
                code = on
            elif tag == "b":
                bold = on
            else:
                ital = on
            continue
        for w in re.split(r"( +)", html.unescape(part)):
            if not w:
                continue
            if w.isspace():
                space = True
                continue
            st = (code, bold, ital)
            f = _font(st)[1]
            # characters the font lacks (∈, ≤, ⇒ ...) are drawn with a symbol font
            chunks = re.findall(r"(?:(?!\uffff).)", w)
            cur, cur_sym = "", None
            for ch in w:
                sym = not f.has_glyph(ord(ch))
                if cur and sym != cur_sym:
                    out.append([cur, "sym" if cur_sym else st, space]); space = False; cur = ""
                cur += ch; cur_sym = sym
            if cur:
                out.append([cur, "sym" if cur_sym else st, space])
            space = False
    return out


def _obstacles(page):
    """Everything on the page that is not Romanian text: code, numbers, drawings, images."""
    d = page.get_text("dict")
    rects = [pymupdf.Rect(b["bbox"]) for b in d["blocks"] if b["type"] == 1]
    rects += [pymupdf.Rect(x["rect"]) for x in page.get_drawings()]
    for b in d["blocks"]:
        for line in b.get("lines", []):
            for sp in line["spans"]:
                if sp["text"].strip():
                    rects.append(pymupdf.Rect(sp["bbox"]))
    return rects


SHRUNK = []


def _write(page, sg, markup, obstacles):
    W = page.rect.width
    toks = _tokens(markup)
    lines = sg["lines"]
    size0 = sg["size"]
    n = len(lines)
    # room of each line: as in the original; the last line (or a single line) may grow to the
    # right, up to the next thing printed on the page (code, a drawing, a table border)
    caps = []
    for i, (x0, y0, x1, y1, base) in enumerate(lines):
        if i == n - 1 and not sg["centered"] and not sg["right"]:
            limit = W - 52
            for r in obstacles:
                if r.x0 >= x1 - 0.5 and r.y0 < y1 - 1.5 and y0 + 1.5 < r.y1 and r.width < W - 100:
                    limit = min(limit, r.x0 - 3)
            ref = max((l[2] for l in lines[:-1]), default=x1 + 80)
            x1 = max(x1, min(limit, ref))
        if sg["centered"]:                              # a centred title may grow on both sides
            c, half = (x0 + x1) / 2, max((x1 - x0) / 2, 170)
            x0, x1 = c - half, c + half
        caps.append((x0, x1))

    def layout(size):
        rows, row, w = [[] for _ in lines], 0, 0.0
        sp_w = _font((False, False, False))[1].text_length(" ", size)
        for t in toks:
            tw = _font(t[1])[1].text_length(t[0], size)
            gap = sp_w if (t[2] and rows[row]) else 0
            if rows[row] and w + gap + tw > caps[row][1] - caps[row][0] + 0.5:
                if row + 1 >= len(rows):
                    return None
                row, w, gap = row + 1, 0.0, 0
            rows[row].append((t, tw, gap))
            w += gap + tw
        return rows

    size = size0
    rows = layout(size)
    global SHRUNK
    while rows is None and size > size0 * 0.62:
        size -= 0.25
        rows = layout(size)
    if rows is None:                                   # never drop text silently
        raise SystemExit(f"segment {sg['id']} does not fit: {markup[:60]}")
    if size < size0 * 0.9:
        SHRUNK.append((sg["id"], round(size / size0, 2), markup[:70]))
    used = [i for i, r in enumerate(rows) if r]
    last = used[-1] if used else 0
    for i, row in enumerate(rows):
        if not row:
            continue
        x0, x1 = caps[i]
        base = lines[i][4]
        width = sum(tw + gap for _, tw, gap in row)
        gaps = sum(1 for _, _, gap in row if gap)
        extra = 0.0
        if sg["centered"]:
            x = (lines[i][0] + lines[i][2]) / 2 - width / 2
        elif sg["right"]:
            x = lines[i][2] - width
        else:
            x = x0
            if i < last and gaps:                      # justified, like the original
                extra = (x1 - x0 - width) / gaps
                if extra > size * 0.8 or extra < 0:
                    extra = 0.0
        for (text, style, _), tw, gap in row:
            if gap:
                x += gap + extra
            name, font, path = _font(style)
            page.insert_text((x, base), text, fontsize=size, fontname=name, fontfile=path)
            x += tw


CSS = """
* { font-family: sans-serif; }
code { font-family: monospace; font-weight: bold; }
"""


def apply(name: str) -> Path:
    pdf = ROOT / "data" / f"{name}.pdf"
    tr = json.loads((EN_DIR / f"{name}.tr.json").read_text(encoding="utf-8"))
    gl = _glossary()
    en = {s["id"]: kw_markup(s["en"] or gl.get(s["ro"], "") or _auto(s["ro"])) for s in tr["segments"]}
    segs = segments(pdf)
    if [s["ro"] for s in segs] != [s["ro"] for s in tr["segments"]]:
        raise SystemExit(f"{name}: the PDF changed since extract; run extract again")
    problems = []
    for s in segs:
        e = en[s["id"]]
        if not e:
            problems.append(f"segment {s['id']} not translated: {s['ro'][:60]}")
        elif sorted(_codes(e)) != sorted(kw_text(c) for c in _codes(s["ro"])):   # same code, any order
            problems.append(f"segment {s['id']} code changed: {_codes(s['ro'])} -> {_codes(e)}")
    if problems:
        raise SystemExit(f"{name}:\n  " + "\n  ".join(problems))
    doc = pymupdf.open(pdf)
    # 0) pseudocode lines outside the segments: Romanian keywords -> English, same place and size
    pseudo = {}
    for pno, page in enumerate(doc):
        skip = [pymupdf.Rect(l[:4]) for s in segs if s["page"] == pno for l in s["lines"]]
        pseudo[pno] = _pseudo_runs(page, skip)
        for rect, _, _ in pseudo[pno]:
            h = rect.height
            page.add_redact_annot(pymupdf.Rect(rect.x0 + 0.3, rect.y0 + h * 0.22, rect.x1 - 0.3, rect.y1 - h * 0.22),
                                  fill=False)
    # 1) remove the Romanian text (only the text: drawings, images and code lines stay)
    for s in segs:
        page = doc[s["page"]]
        for x0, y0, x1, y1, _ in s["lines"]:
            h = y1 - y0
            page.add_redact_annot(pymupdf.Rect(x0, y0 + h * 0.22, x1, y1 - h * 0.22), fill=False)
    for page in doc:
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    # 2) write the English text on the same lines as the Romanian one
    for pno, page in enumerate(doc):
        for _, origin, parts in pseudo[pno]:
            x, y = origin
            for text, sym, size in parts:
                if sym == "arrow":
                    for _ in range(len(text) // 2):
                        _arrow(page, x, y, size)
                        x += ARROW_ADVANCE * size
                    continue
                if sym is None:
                    fname, font, ffile = _font((True, True, False))
                else:
                    path = next(d / sym for d in FONT_DIRS if (d / sym).exists())
                    fname, font, ffile = "bb" + sym.split(".")[0], pymupdf.Font(fontfile=str(path)), str(path)
                page.insert_text((x, y), text, fontname=fname, fontfile=ffile, fontsize=size)
                x += font.text_length(text, fontsize=size)
        obstacles = _obstacles(page)
        for sg in (x for x in segs if x["page"] == pno):
            if re.match(r"\s*<code>[│┌└]", sg["ro"]):  # a pseudocode line is never a centred title
                sg["centered"] = sg["right"] = False
            _write(page, sg, en[sg["id"]], obstacles)
    doc.subset_fonts()
    dst = EN_DIR / f"{name}.pdf"
    doc.save(dst, garbage=3, deflate=True)
    return dst


def main(args):
    if not args:
        raise SystemExit(__doc__)
    cmd, names = args[0], args[1:]
    if cmd == "apply" and not names:
        names = [str(p.relative_to(EN_DIR)).replace("\\", "/")[:-len(".tr.json")] for p in sorted(EN_DIR.rglob("*.tr.json"))]
    for n in names:
        if cmd == "extract":
            extract(n)
        elif cmd == "apply":
            SHRUNK.clear()
            print("wrote", apply(n).relative_to(ROOT))
            for sid, k, t in SHRUNK:
                print(f"   small text ({k:.0%}) segment {sid}: {t}")


if __name__ == "__main__":
    main(sys.argv[1:])
