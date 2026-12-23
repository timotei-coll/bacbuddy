"""Cut each exam item out of the official PDFs as an image, so the original always looks exactly right.

Usage:
    python -m app.pdf_crops                 # all math sessions -> index/crops/
    python -m app.pdf_crops 01_2026_iunie   # one session

For every session it writes index/crops/<session>/<item>_subiect.png, <item>_barem.png and,
for items that share a statement (II.1, II.2, III.1, III.2), <group>_enunt.png.
Item positions come from the PDF itself (the "5p" column in the exam paper, the item labels
in the barem table), so nothing is typed by hand. index/crops/<session>/crops.json lists them.

Boundary rule: an image ends just above the next item's label and starts at the top of its
own first row (tall formulas reach above their label). Nothing is ever cut off; at worst a
few lines of the next item show at the bottom of a shared statement.
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "matematica"
OUT = ROOT / "index" / "crops"
ROMAN = ["I", "II", "III"]
ZOOM = 2.0          # 144 dpi: sharp formulas, small files
LEFT_COL = 140      # labels live in the left column (points)
MARGIN = 2
HEADER_WORDS = ("Ministerul", "Centrul", "Evaluare")
FOOTER_WORDS = ("Probă", "Proba")


def _rows(page):
    """Vertical extents of everything drawn on the page: text lines and vector paths."""
    boxes = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            boxes.append((line["bbox"][1], line["bbox"][3]))
    for d in page.get_drawings():
        r = d["rect"]
        # keep fraction bars, brackets, roots; skip table borders (vertical cell lines, long rules)
        if r.width > 3 and r.height < 60 and r.width < page.rect.width * 0.6:
            boxes.append((r.y0, r.y1))
    return boxes


def _top(boxes, y0, y1, floor):
    """Grow upward over anything that really overlaps the label's row, never above `floor`."""
    changed = True
    while changed:
        changed = False
        for a, b in boxes:
            # must really overlap (line boxes of neighbouring text lines touch by ~1pt)
            if a < y1 - 2 and b > y0 + 2 and a < y0 and a >= floor:
                y0, changed = a, True
    return y0


def _limits(page):
    """Content area: below the running header, above the footer."""
    words = page.get_text("words")
    header = max((w[3] for w in words if w[1] < 60 and w[4] in HEADER_WORDS), default=36)
    footer = min((w[1] for w in words if w[1] > 740 and w[4] in FOOTER_WORDS), default=800)
    return header + 2, footer - 2


def _markers(doc, kind):
    """Item starts in reading order: (page, top, label_top, label).

    label is like I.3, II.1.b, or II.1 for a shared statement; "#II" marks a section header."""
    out, section, group = [], -1, None
    for pn, page in enumerate(doc):
        boxes = _rows(page)
        floor = 0   # bottom of the previous label: an item never starts above it
        words = sorted(page.get_text("words"), key=lambda w: (round(w[1]), w[0]))

        def add(y0, y1, label):
            nonlocal floor
            out.append((pn, _top(boxes, y0, y1, floor), y0, label))
            floor = y1

        for w in words:
            x0, y0, x1, y1, t = w[:5]
            if x0 > LEFT_COL:
                continue
            if t.startswith("SUBIECTUL"):
                section += 1
                group = None
                out.append((pn, y0, y0, f"#{ROMAN[section]}"))
                floor = y1
                continue
            if section < 0:
                continue
            sec = ROMAN[section]
            if kind == "barem":
                m = re.match(r"^(\d)\.(?:([abc])\))?$|^([abc])\)$", t)
                if not m:
                    continue
                if sec == "I":
                    label = f"I.{m.group(1)}"
                else:
                    if m.group(1):
                        group = m.group(1)
                    label = f"{sec}.{group}.{m.group(2) or m.group(3)}"
                add(y0, y1, label)
            else:  # subiect: items carry "5p"; shared statements are "1."/"2." without "5p"
                same_line = [v[4] for v in words if abs(v[1] - y0) < 4.5 and v[0] <= LEFT_COL]
                if t == "5p":
                    lab = next((s for s in same_line if re.match(r"^(\d\.|[abc]\))$", s)), "")
                    if sec == "I":
                        label = f"I.{lab.rstrip('.')}"
                    else:
                        label = f"{sec}.{group}.{lab.rstrip(')')}"
                    add(y0, y1, label)
                elif re.match(r"^\d\.$", t) and "5p" not in same_line and sec != "I":
                    group = t[0]
                    add(y0, y1, f"{sec}.{group}")
    return out


def _pix(page, y0, y1):
    clip = pymupdf.Rect(40, y0, page.rect.width - 40, y1)
    return page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), clip=clip, colorspace=pymupdf.csGRAY)


def _cut(doc, markers, folder: Path, suffix: str) -> dict:
    files = {}
    for i, (pn, top, _label_top, label) in enumerate(markers):
        if label.startswith("#"):
            continue
        page = doc[pn]
        lo, hi = _limits(page)
        nxt = markers[i + 1] if i + 1 < len(markers) else None
        same_page = nxt is not None and nxt[0] == pn
        bottom = (nxt[2] - MARGIN) if same_page else hi
        parts = [_pix(page, max(lo, top - MARGIN), min(hi, bottom))]
        # an item that runs past the page end continues at the top of the next page
        if not same_page and pn + 1 < len(doc):
            nlo, nhi = _limits(doc[pn + 1])
            # stop at the next item's own top (its formulas may start above its label)
            end = (nxt[1] - MARGIN) if nxt is not None else nhi
            if end - nlo > 12:
                parts.append(_pix(doc[pn + 1], nlo, end))
        kind = "enunt" if label.count(".") == 1 and not label.startswith("I.") else suffix
        name = f"{label}_{kind}.png"
        _save(parts, folder / name)
        files[f"{label}:{kind}"] = {"file": name, "page": pn + 1}
    return files


def _save(parts, path: Path):
    if len(parts) == 1:
        parts[0].save(path)
        return
    w = max(p.width for p in parts)
    h = sum(p.height for p in parts)
    out = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, w, h), False)
    out.clear_with(255)
    y = 0
    for p in parts:
        p.set_origin(0, y)
        out.copy(p, p.irect)
        y += p.height
    out.save(path)


def crop_session(session: str) -> dict:
    folder = OUT / session
    folder.mkdir(parents=True, exist_ok=True)
    result = {}
    for suffix in ("subiect", "barem"):
        with pymupdf.open(DATA / f"{session}_{suffix}.pdf") as doc:
            result.update(_cut(doc, _markers(doc, suffix), folder, suffix))
    (folder / "crops.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    sessions = sys.argv[1:] or sorted({p.name.rsplit("_", 1)[0] for p in DATA.glob("*_subiect.pdf")})
    for s in sessions:
        res = crop_session(s)
        items = sorted({k.split(":")[0] for k in res if not k.endswith(":enunt")})
        print(f"{s}: {len(res)} imagini, {len(items)} cerințe -> {', '.join(items)}")
