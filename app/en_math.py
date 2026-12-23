"""Build the English JSON of every Mathematics paper (subject + barem) from the hand-checked
translations in barem_steps.json / quiz_bank.json, in the order and on the pages of the PDF.

    python -m app.en_math            # writes data/en/matematica/*.json (keeps hand-edited files)
    python -m app.en_docs            # then renders the PDFs
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "en" / "matematica"
HEADER = ["Ministry of Education and Research", "National Centre for Curriculum and Assessment"]
TRACKS = ["Theoretical track, science profile, mathematics-informatics specialisation",
          "Vocational track, military profile, mathematics-informatics specialisation"]
SUBJ_RULES = ["All subjects are compulsory. Ten points are given ex officio.",
              "The actual working time is three hours."]
BAREM_RULES = ["For any correct solution, even if different from the one in the barem, the corresponding points are awarded.",
               "No fractions of a point are awarded, but intermediate points may be awarded for partial solutions, within the limits of the points shown in the barem.",
               "Ten points are given ex officio. The final grade is obtained by dividing the total points awarded for the paper by ten."]
SECTIONS = {"I": "SUBJECT I", "II": "SUBJECT II", "III": "SUBJECT III"}


def _variant(pdf: Path) -> str:
    m = re.search(r"Varianta\s+(\d+)", pymupdf.open(pdf)[0].get_text())
    return f"Variant {m.group(1)}" if m else "Variant"


def _sentences(t: str):
    """Split on '. ' outside $...$ so formulas are never cut."""
    out, cur, math = [], "", False
    for i, ch in enumerate(t):
        cur += ch
        if ch == "$":
            math = not math
        if ch == "." and not math and (i + 1 == len(t) or t[i + 1] == " "):
            out.append(cur.strip())
            cur = ""
    if cur.strip():
        out.append(cur.strip())
    return out


def _clean(t: str) -> str:
    """Drop the quiz-only reminders of earlier results ("It is known that ..."): not in the PDF."""
    return " ".join(x for x in _sentences(t) if not x.startswith("It is known that"))


def _split_stem(texts):
    """Common leading sentences of the sub-items = the stem printed once above a), b), c)."""
    parts = [_sentences(_clean(t)) for t in texts]
    k = 0
    while all(len(p) > k + 1 for p in parts) and len({p[k] for p in parts}) == 1:
        k += 1
    if k == 0 and all(len(p) > 1 for p in parts) and len({" ".join(p[0].split()[:3]) for p in parts}) == 1:
        k = 1          # same setup written slightly differently in each quiz item: keep a)'s wording
    return " ".join(parts[0][:k]), [" ".join(p[k:]) for p in parts]


def _items():
    steps = json.loads((ROOT / "app" / "barem_steps.json").read_text(encoding="utf-8"))["problems"]
    bank = json.loads((ROOT / "app" / "quiz_bank.json").read_text(encoding="utf-8"))
    bank = {b["id"]: b for b in (bank if isinstance(bank, list) else bank.get("items", []))}
    sessions = {}
    for key, v in steps.items():
        sess, item = v["ref"].split("/")[1], v["ref"].split("/")[2]
        p = v.get("problem_data") or bank[key]
        sessions.setdefault(sess, []).append({"item": item, "points": v["points"], "text": p["problem"]["en"],
                                              "page": p["page"], "barem_page": v["barem"]["page"],
                                              "lines": [[s["en"], f"{s['points']}p"] for s in v["steps"]]})
    order = lambda it: [({"I": 1, "II": 2, "III": 3}.get(x) or (int(x) if x.isdigit() else ord(x)))
                        for x in it["item"].split(".")]
    return {s: sorted(v, key=order) for s, v in sessions.items()}


def build(sess: str, items: list, force=False):
    year = re.match(r"\d+_(\d{4})", sess).group(1)
    variant = _variant(ROOT / "data" / "matematica" / f"{sess}_subiect.pdf")
    title = [f"National Baccalaureate Exam {year}", "Test E. c)", "Mathematics M_mate-info"]
    foot = ["Written test in mathematics M_mate-info"]
    subj, barem = [], []
    for sec in ("I", "II", "III"):
        its = [i for i in items if i["item"].split(".")[0] == sec]
        s_rows, b_rows = [], []
        groups = {}
        for it in its:
            parts = it["item"].split(".")
            groups.setdefault(parts[1] if len(parts) == 3 else it["item"], []).append(it)
        prev_page, prev_bpage = None, None
        for gkey, grp in groups.items():
            if len(grp) > 1:                       # e.g. II.1.a/b/c with a shared stem
                stem, rest = _split_stem([g["text"] for g in grp])
                first = True
                for g, q in zip(grp, rest):
                    if first:
                        s_rows.append({"p": "", "n": f"{gkey}.", "stem": True, "text": stem or ""})
                    s_rows.append({"p": f"{g['points']}p", "n": g["item"].split(".")[2] + ")", "text": q,
                                   "_page": g["page"]})
                    first = False
            else:
                g = grp[0]
                s_rows.append({"p": f"{g['points']}p", "n": g["item"].split(".")[-1] + ".", "text": g["text"],
                               "_page": g["page"]})
            for g in grp:
                parts = g["item"].split(".")
                n = f"{parts[1]}." if len(parts) == 2 else (f"{parts[1]}.{parts[2]})" if parts[2] == "a" else f"{parts[2]})")
                b_rows.append({"n": n, "lines": g["lines"], "_page": g["barem_page"]})
        subj.append({"name": SECTIONS[sec], "points": "(30 points)", "items": s_rows})
        barem.append({"name": SECTIONS[sec], "points": "(30 points)", "items": b_rows})
    # page breaks where the original PDF turns the page; a section whose first item is on a new
    # page starts on that page (heading included)
    for secs in (subj, barem):
        last = None
        for sec_ in secs:
            for idx, r in enumerate(sec_["items"]):
                pg = r.pop("_page", None)
                if pg is None:                      # a stem: takes the page of the next item
                    nxt = next((x.get("_page") for x in sec_["items"][idx + 1:] if x.get("_page")), None)
                    pg = nxt
                if last is not None and pg is not None and pg > last:
                    if idx == 0:
                        sec_["page_break"] = True
                    else:
                        r["page_break"] = True
                if pg is not None:
                    last = pg
    docs = {
        "subiect": {"kind": "subiect", "source": f"matematica/{sess}_subiect.pdf", "header": HEADER, "title": title,
                    "variant": variant, "tracks": TRACKS, "rules": SUBJ_RULES, "footer": foot + TRACKS, "sections": subj},
        "barem": {"kind": "barem", "source": f"matematica/{sess}_barem.pdf", "header": HEADER,
                  "title": title + ["MARKING AND GRADING SCHEME (BAREM)"], "variant": variant, "tracks": TRACKS,
                  "rules": BAREM_RULES, "footer": foot + ["Marking and grading scheme"] + TRACKS, "sections": barem},
    }
    for kind, doc in docs.items():
        dst = OUT / f"{sess}_{kind}.json"
        if dst.exists() and not force and json.loads(dst.read_text(encoding="utf-8")).get("hand_edited"):
            continue
        dst.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", dst.relative_to(ROOT))


def main(args):
    OUT.mkdir(parents=True, exist_ok=True)
    for sess, items in _items().items():
        if not args or sess in args:
            build(sess, items, force=bool(args))


if __name__ == "__main__":
    main(sys.argv[1:])
