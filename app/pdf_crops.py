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
HEADER_WORDS = ("Ministerul", "Centrul", "Evaluare", "Ministry", "National", "Centre")
FOOTER_WORDS = ("Probă", "Proba", "Variant")
EN = ROOT / "data" / "en" / "matematica"     # the English copies (app.en_docs): cut the same way, saved as *.en.png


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
    # a page with no running header (page 2 of the English copies) starts at its first line
    header = max((w[3] for w in words if w[1] < 60 and w[4] in HEADER_WORDS),
                 default=min([36] + [w[1] - 2 for w in words]))
    footer = min((w[1] for w in words if w[1] > page.rect.height * 0.85 and w[4] in FOOTER_WORDS), default=800)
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
            if t.startswith("SUBIECTUL") or t == "SUBJECT":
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
                    # the label is on the same row; under a tall formula it can sit up to ~8pt lower
                    near = [v for v in words if abs(v[1] - y0) < 10 and v[0] <= LEFT_COL and re.match(r"^(\d\.|[abc]\))$", v[4])]
                    lab = min(near, key=lambda v: abs(v[1] - y0))[4] if near else ""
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


def _cut(doc, markers, folder: Path, suffix: str, ext: str = ".png") -> dict:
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
        name = f"{label}_{kind}{ext}"
        _save(parts, folder / name)
        files[f"{label}:{kind}"] = {"file": name, "page": pn + 1}
    return files


def _trim(pix):
    """Drop the empty white rows at the bottom (the last item of a page reaches down to the footer)."""
    w, h, data = pix.width, pix.height, pix.samples
    stride = len(data) // h if h else 0
    last = h
    while last > 8 and min(data[(last - 1) * stride:(last - 1) * stride + w]) > 245:
        last -= 1
    last = min(h, last + 8)
    if last >= h:
        return pix
    pix.set_origin(0, 0)              # a clipped render keeps the page position as its origin
    out = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, w, last), False)
    out.clear_with(255)
    out.copy(pix, pymupdf.IRect(0, 0, w, last))
    return out


def _save(parts, path: Path):
    if len(parts) == 1:
        _trim(parts[0]).save(path)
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
    _trim(out).save(path)


def crop_session(session: str) -> dict:
    folder = OUT / session
    folder.mkdir(parents=True, exist_ok=True)
    result = {}
    for suffix in ("subiect", "barem"):
        with pymupdf.open(DATA / f"{session}_{suffix}.pdf") as doc:
            result.update(_cut(doc, _markers(doc, suffix), folder, suffix))
        en = EN / f"{session}_{suffix}.pdf"
        if en.exists():
            with pymupdf.open(en) as doc:
                result.update({k + ":en": v for k, v in _cut(doc, _markers(doc, suffix), folder, suffix, ".en.png").items()})
    (folder / "crops.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


# ---------- Informatics: only the barem, shown with the official solution ----------
# Subiectul I is one row of answers ("1c 2d 3b 4a 5d"): every I.n shows that row.
# Subiectul II: 1.a-d, 2., 3.; Subiectul III: 1., 2., 3. (with its own a./b. inside).
# The English copies are the same pages with the text written over (app.en_overlay), so they are
# cut at the very same places as the Romanian original.
INFO = ROOT / "data" / "informatica"
INFO_EN = ROOT / "data" / "en" / "informatica"
INFO_OUT = OUT / "informatica"


def _markers_info(doc):
    out, section, group = [], -1, None
    for pn, page in enumerate(doc):
        boxes = _rows(page)
        floor = 0
        words = sorted(page.get_text("words"), key=lambda w: (round(w[1]), w[0]))
        # papers differ in margins: the columns are measured from the "SUBIECTUL" word
        left = min((w[0] for w in words if w[4] == "SUBIECTUL"), default=57)

        def add(y0, y1, label):
            nonlocal floor
            out.append((pn, _top(boxes, y0, y1, floor), y0, label))
            floor = y1

        for w in words:
            x0, y0, x1, y1, t = w[:5]
            x0 -= left - 57
            if x0 < 70 and t == "SUBIECTUL":
                section += 1
                group = None
                out.append((pn, y0, y0, f"#{ROMAN[section]}"))
                floor = y1
                if section == 0:
                    out.append((pn, y0, y0, "I"))     # the "SUBIECTUL I" row and the answers under it
                continue
            if section < 1:
                continue
            sec = ROMAN[section]
            if x0 < 70 and re.match(r"^\d\)$", t):          # footnotes under the table end the item above
                out.append((pn, y0, y0, "#note"))
                floor = y1
            elif x0 < 70 and re.match(r"^\d\.$", t):
                group = t[0]
                add(y0, y1, f"{sec}.{group}")
            elif sec == "II" and group == "1" and 70 <= x0 < 82 and re.match(r"^[a-d]\.$", t):
                add(y0, y1, f"II.1.{t[0]}")
    # "1." and "a." on the same row: the group itself has no image of its own
    return [m for i, m in enumerate(out)
            if not (i + 1 < len(out) and out[i + 1][0] == m[0] and abs(out[i + 1][2] - m[2]) < 3 and not m[3].startswith("#"))]


def _cut_info(doc, markers, folder: Path, ext: str) -> dict:
    files = {}
    for i, (pn, top, _lt, label) in enumerate(markers):
        if label.startswith("#"):
            continue
        page = doc[pn]
        lo, hi = _limits(page)
        nxt = markers[i + 1] if i + 1 < len(markers) else None
        same_page = nxt is not None and nxt[0] == pn
        bottom = (nxt[2] - MARGIN) if same_page else hi
        parts = [_pix(page, max(lo, top - MARGIN), min(hi, bottom))]
        if not same_page and pn + 1 < len(doc):
            nlo, nhi = _limits(doc[pn + 1])
            end = (nxt[1] - MARGIN) if nxt is not None else nhi
            if end - nlo > 12:
                parts.append(_pix(doc[pn + 1], nlo, end))
        name = f"{label}_barem{ext}"
        _save(parts, folder / name)
        files[label + (":en" if ext != ".png" else "")] = {"file": name, "page": pn + 1}
    return files


def _cut_answers(path: Path, markers, folder: Path, ext: str) -> dict:
    """Subiectul I: one image per item (I.1 ... I.5) where the other four answers are covered in
    white, so the barem of one item never gives away the others."""
    files = {}
    row = next(m for m in markers if m[3] == "I")
    nxt = markers[markers.index(row) + 1]
    for n in range(1, 6):
        with pymupdf.open(path) as doc:          # a fresh copy each time: the white boxes are never saved
            page = doc[row[0]]
            for w in page.get_text("words"):
                if row[2] - 2 < w[1] < nxt[2] and re.match(r"^[1-5][a-d]$", w[4]) and w[4][0] != str(n):
                    page.draw_rect(pymupdf.Rect(w[:4]) + (-1, -1, 1, -0.4), color=None, fill=(1, 1, 1))
            lo, hi = _limits(page)
            name = f"I.{n}_barem{ext}"
            _save([_pix(page, max(lo, row[1] - MARGIN), min(hi, nxt[2] - MARGIN))], folder / name)
            files[f"I.{n}" + (":en" if ext != ".png" else "")] = {"file": name, "page": row[0] + 1}
    return files


def crop_info_session(session: str) -> dict:
    folder = INFO_OUT / session
    folder.mkdir(parents=True, exist_ok=True)
    src = INFO / f"{session}_barem.pdf"
    with pymupdf.open(src) as doc:
        markers = _markers_info(doc)
    rest = [m for m in markers if m[3] != "I"]
    with pymupdf.open(src) as doc:
        result = _cut_info(doc, rest, folder, ".png")
    result.update(_cut_answers(src, markers, folder, ".png"))
    en = INFO_EN / f"{session}_barem.pdf"
    if en.exists():
        with pymupdf.open(en) as doc:
            result.update(_cut_info(doc, rest, folder, ".en.png"))
        result.update(_cut_answers(en, markers, folder, ".en.png"))
    (folder / "crops.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    sessions = sys.argv[1:] or sorted({p.name.rsplit("_", 1)[0] for p in DATA.glob("*_subiect.pdf")})
    for s in sessions:
        res = crop_session(s)
        items = sorted({k.split(":")[0] for k in res if ":enunt" not in k and not k.endswith(":en")})
        ro = {k for k in res if not k.endswith(":en")}; en = {k[:-3] for k in res if k.endswith(":en")}
        if en and en != ro:
            print(f"  ! English cut differs: missing {sorted(ro - en)} extra {sorted(en - ro)}")
        print(f"{s}: {len(res)} imagini, {len(items)} cerințe -> {', '.join(items)}")
    if not sys.argv[1:]:
        for s in sorted({p.name.rsplit("_", 1)[0] for p in INFO.glob("*_barem.pdf")}):
            res = crop_info_session(s)
            print(f"informatica {s}: {', '.join(k for k in res if not k.endswith(':en'))}")
