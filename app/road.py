"""The road to the student's grade: what is missing, in points, per chapter (no AI, nothing to pay).

A real paper is 90 points (+10 "din oficiu"); every place of it (I.1 ... III.3) has fixed points
(simulare.SLOTS). From the official sessions in the bank we know how many points each chapter brings
on an average paper (its weight). The student's history says how much of a chapter they get right
(their share). Then:
    expected points  = sum over chapters of weight x share   (a chapter never tried counts at PRIOR)
    estimated grade  = (expected + 10) / 10
    missing points   = target x 10 - 10 - expected
and the road is the chapters where the most points are lost (weight x (1 - share)), in that order,
until they cover the missing points. The week plan spreads that road over the next days, with the
mistakes to redo (app/mission.py) on the days they are due.
"""
import datetime

from app import chapters, db
from app import quiz as Q
from app.simulare import SLOTS

PRIOR = 0.5                   # the share assumed for a chapter not tried yet (shown as "netestat")
MIN_TRIED = 8                 # fewer exercises: the estimate is shown as rough


def _slot_points(subject: str, item: str) -> int:
    """The points of a place of the paper: "II.1.b" -> 6 (info); math items are all 5."""
    pts = dict(SLOTS.get(subject, []))
    if item in pts:
        return pts[item]
    head = ".".join(item.split(".")[:2])          # "II.1" for an "II.1.x" missing from the table
    return pts.get(head, 5)


def _weights() -> dict:
    """{subject: {chapter: points per paper}}, from the official sessions in the bank."""
    out = {}
    for s in ("matematica", "informatica"):
        items = [b for b in Q.BANK if b["subject"] == s and b.get("ref")]
        sessions = {b["ref"].split("/")[1] for b in items} or {""}
        w = {}
        for b in items:
            c = Q.chapter_of(b)
            if c:
                w[c] = w.get(c, 0) + _slot_points(s, b.get("item", ""))
        out[s] = {c: v / len(sessions) for c, v in w.items()}
    return out


WEIGHTS = _weights()


def road(owner: str, subject: str, target: float, lang: str = "ro") -> dict:
    """{"expected", "grade", "missing", "tried", "rough", "steps": [{"chapter", "name", "points", "share", "gain"}]}"""
    weights = WEIGHTS.get(subject, {})
    mine = {r["chapter"]: r for r in db.progress(owner) if r["subject"] == subject and r["chapter"]} if owner else {}
    tried = sum(r["n"] for r in mine.values())
    rows, expected = [], 0.0
    for c, w in weights.items():
        share = mine[c]["avg"] if c in mine else None
        got = w * (share if share is not None else PRIOR)
        expected += got
        rows.append({"chapter": c, "name": chapters.name(c, lang), "points": round(w, 1),
                     "share": None if share is None else round(share * 100), "gain": round(w - got, 1)})
    rows.sort(key=lambda r: -r["gain"])
    target_points = max(0.0, min(90.0, float(target) * 10 - 10))
    missing = max(0.0, target_points - expected)
    steps, covered = [], 0.0
    for r in rows:                     # the chapters that together cover what is missing
        if covered >= missing and steps:
            break
        if r["gain"] < 0.5:
            continue
        steps.append(r)
        covered += r["gain"]
    return {"expected": round(expected), "grade": round((expected + 10) / 10, 1), "missing": round(missing),
            "target": target, "tried": tried, "rough": tried < MIN_TRIED, "steps": steps[:6],
            "reachable": covered >= missing}


def week(owner: str, subject: str, target: float, reviews: list, lang: str = "ro", days: int = 7) -> list:
    """The next `days` days: [{"day", "chapters": [name], "reviews": n}], the road spread over them
    (the chapter with most lost points comes back most often) and the mistakes due that day."""
    r = road(owner, subject, target, lang)
    steps = r["steps"] or []
    # each chapter comes back in proportion to the points it can still bring
    slots = []
    for s in steps:
        slots += [s["name"]] * max(1, round(s["gain"] / 3))
    today = datetime.date.today()
    out = []
    for d in range(days):
        day = today + datetime.timedelta(days=d)
        names = []
        if slots:
            for k in range(2):         # two chapters a day at most: one main, one short
                n = slots[(d * 2 + k) % len(slots)]
                if n not in names:
                    names.append(n)
        due = sum(1 for x in reviews if datetime.date.fromtimestamp(x.get("due", 0)) <= day
                  and (d == 0 or datetime.date.fromtimestamp(x.get("due", 0)) == day))
        out.append({"day": day.isoformat(), "chapters": names, "reviews": due})
    return out
