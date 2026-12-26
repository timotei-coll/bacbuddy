"""Every automatic check of the exercises, in one run (the gate before new material goes out).

    python -m app.verify_all          # exit code 0 = all good; the problems are printed

1. multiple-choice answers (informatics I) = the key in the official barem PDF
2. II.1.a answers = the barem ("Răspuns corect: ...")
3. II.1.b / II.2 / II.3 exact checks: the official answer gets 6/6 in RO and EN, "0" and "" get less
4. II.1.d pseudocode: the model gets 6/6, the algorithm copied unchanged is not "solved"
5. barem steps (app/barem_review checks): steps add up to the points, whole points, PDFs exist
The C++ programs (II.1.c, II.3, III) are checked on the server's judge by app.programs_build
(it refuses a model that does not get the full rubric)."""
import logging
import re
import sys
from pathlib import Path

logging.disable(logging.WARNING)
from pypdf import PdfReader  # noqa: E402

from app import info_ii, quiz as Q  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"
_cache = {}


def _barem(subject: str, session: str) -> str:
    key = (subject, session)
    if key not in _cache:
        f = DATA / subject / f"{session}_barem.pdf"
        _cache[key] = re.sub(r"\s+", " ", " ".join(p.extract_text() for p in PdfReader(f).pages)) if f.exists() else ""
    return _cache[key]


def main() -> int:
    problems, counts = [], {}

    def bad(msg):
        problems.append(msg)

    for b in Q.BANK:
        sub, sess, item = b["ref"].split("/")
        if b.get("options"):
            counts["grila"] = counts.get("grila", 0) + 1
            m = re.search(r"SUBIECTUL I\b.*?\(\s*\d+ de puncte\)(.*?)\d+x\d+p", _barem(sub, sess))
            key = dict(re.findall(r"(\d)\s*([abcd])\b", m.group(1))) if m else {}
            if not key:                   # 2027 layout: "1. Răspuns corect: A 4p." on each row
                m = re.search(r"SUBIECTUL I\b(.*?)SUBIECTUL al II", _barem(sub, sess))
                key = {n: x.lower() for n, x in re.findall(r"(\d)\.\s*R\s?ăspuns corect:\s*([A-D])\b", m.group(1) if m else "")}
            if key.get(item.split(".")[1]) != b["answer"]:
                bad(f"grila {b['ref']}: bank {b['answer']} vs barem {key.get(item.split('.')[1])}")
        elif sub == "informatica" and item == "II.1.a":
            counts["II.1.a"] = counts.get("II.1.a", 0) + 1
            m = re.search(r"a\.\s*R\s?ăspuns corect:?\s*(.*?)\s*6p", _barem(sub, sess))
            if not m or re.sub(r"\s", "", m.group(1)) != re.sub(r"\s", "", str(b["answer"])):
                bad(f"II.1.a {b['ref']}: bank {b['answer']!r} vs barem {m.group(1) if m else None!r}")
        if b.get("check"):
            counts["exact"] = counts.get("exact", 0) + 1
            for lang in ("ro", "en"):
                exp = b.get("answer_en") if lang == "en" and b.get("answer_en") else b["answer"]
                if info_ii.check(b["check"], exp, lang)["points"] != 6:
                    bad(f"exact {b['ref']} {lang}: the official answer does not get 6/6")
                if info_ii.check(b["check"], "0", lang)["points"] == 6 or info_ii.check(b["check"], "", lang)["points"] == 6:
                    bad(f"exact {b['ref']} {lang}: a wrong answer gets 6/6")
    for it in info_ii.pseudo_items():
        counts["II.1.d"] = counts.get("II.1.d", 0) + 1
        for lang in ("ro", "en"):
            if info_ii.run_pseudo(it, it["solution"])["rubric"]["score"] != 6:
                bad(f"II.1.d {it['ref']} {lang}: the model does not get 6/6")
            r = info_ii.run_pseudo(it, it["starter"][lang])["rubric"]
            if r["score"] == r["max"]:
                bad(f"II.1.d {it['ref']} {lang}: the unchanged algorithm gets full marks")
    try:
        from app import barem_review
        issues = barem_review.check(*barem_review.load())
        for i in issues or []:
            bad(f"barem steps: {i}")
    except Exception as exc:          # the review module is optional here
        bad(f"barem_review could not run: {exc}")
    print("checked:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print("problems:", len(problems))
    for p in problems:
        print("  -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
