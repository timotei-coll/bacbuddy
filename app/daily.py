"""The problem of the day (static/daily.js), for Math and for Computer Science.

- For everyone: one a day per subject and language, the same for every student. The chapter comes
  by rotation over the Bac chapters, the frequent ones more often (as many turns as official items).
  The AI writes it and a second AI solves it again (tutor.make_exercise); when they do not agree,
  the day gets an official item of that chapter instead. It is made at the first request of the day
  (in the background; the page waits) and the next day's is made ahead after 20:00.
- Personal (Profesor mode): one a day per student and subject, from their weakest chapter. At most
  PERSONAL_BUDGET_USD a month for the whole site; past it, an official item of that chapter.
Everything stays in the `daily` table for 3 days.
"""
import datetime
import hashlib
import os
import threading
import time

from app import chapters, db, llm, tutor
from app import quiz as Q

PERSONAL_BUDGET_USD = float(os.getenv("DAILY_PERSONAL_BUDGET_USD", "5"))
SUBJECTS = ("matematica", "informatica")
_busy = set()
_lock = threading.Lock()


def _today(offset: int = 0) -> str:
    return (datetime.date.today() + datetime.timedelta(days=offset)).isoformat()


def _rotation(subject: str) -> list:
    """The chapters in turn: each as many times as it has official items, spread out by a fixed shuffle."""
    counts = {}
    for b in tutor._base_items(subject, ""):
        ch = Q.chapter_of(b)
        if ch:
            counts[ch] = counts.get(ch, 0) + 1
    turns = sorted(((ch, i) for ch, n in sorted(counts.items()) for i in range(n)),
                   key=lambda t: hashlib.md5(f"{t[0]}#{t[1]}".encode()).hexdigest())
    turns = [ch for ch, _ in turns]
    out = []                                      # never the same chapter two days in a row
    while turns:
        k = next((i for i, ch in enumerate(turns) if not out or ch != out[-1]), 0)
        out.append(turns.pop(k))
    return out


_ROT = {}


def chapter_for(day: str, subject: str) -> str:
    rot = _ROT.get(subject) or _ROT.setdefault(subject, _rotation(subject))
    n = datetime.date.fromisoformat(day).toordinal()
    return rot[n % len(rot)] if rot else ""


def _official(subject: str, chapter: str, seed: str) -> dict:
    pool = tutor._base_items(subject, chapter) or tutor._base_items(subject, "")    # with a short answer to check
    pool.sort(key=lambda b: b["id"])
    pick = pool[int(hashlib.md5(seed.encode()).hexdigest(), 16) % len(pool)]
    return {"official": pick["id"], "chapter": chapter}


def _make(day: str, subject: str, lang: str, owner: str = "", chapter: str = ""):
    key = (day, subject, lang, owner)
    with _lock:
        if key in _busy:
            return
        _busy.add(key)
    try:
        chapter = chapter or chapter_for(day, subject)
        pool = tutor._base_items(subject, chapter) or tutor._base_items(subject, "")
        before = llm.spent()
        ex = None
        try:
            ex = tutor.make_exercise(subject, pool, lang) if pool else None
        except llm.LLMError as exc:
            print("[daily]", exc)
        cost = llm.spent() - before
        db.letter_spend(("personal-" if owner else "daily-") + time.strftime("%Y-%m"), cost)
        data = ex if ex else _official(subject, chapter, f"{day}{subject}{owner}")
        data["chapter"] = ex["chapter"] if ex else chapter
        db.daily_put(day, subject, lang, owner, data)
    finally:
        with _lock:
            _busy.discard(key)


def _start(*args):
    threading.Thread(target=_make, args=args, daemon=True, name="daily").start()


def _card(data, subject: str, lang: str, personal: bool) -> dict:
    ch = data.get("chapter", "") if data else ""
    return {"ready": bool(data), "subject": subject, "chapter": chapters.name(ch, lang) if ch else "",
            "made": bool(data and not data.get("official")), "personal": personal}


def peek(subject: str, lang: str, owner: str = "", personal: bool = False) -> dict:
    """What the cards show; starts making the problem when it is not there yet."""
    if subject not in SUBJECTS:
        return {"error": "subject"}
    day = _today()
    if not personal:
        data = db.daily_get(day, subject, lang)
        if not data:
            _start(day, subject, lang)
        if time.localtime().tm_hour >= 20 and not db.daily_get(_today(1), subject, lang):
            _start(_today(1), subject, lang)
        out = _card(data, subject, lang, False)
        if not data:
            out["chapter"] = chapters.name(chapter_for(day, subject), lang)
        return out
    if not owner:
        return {"error": "no_owner", "personal": True}
    data = db.daily_get(day, subject, lang, owner)
    if data:
        return _card(data, subject, lang, True)
    prof = tutor.profile(owner, lang)
    weak = [c for c in prof["chapters"] if c["subject"] == subject and c["n"] >= 2 and c["avg"] < 0.9]
    if not weak:
        return {"error": "no_data", "personal": True, "subject": subject}
    chapter = weak[0]["key"]
    if db.letter_spend("personal-" + time.strftime("%Y-%m")) >= PERSONAL_BUDGET_USD:
        db.daily_put(day, subject, lang, owner, _official(subject, chapter, f"{day}{owner}"))
        return _card(db.daily_get(day, subject, lang, owner), subject, lang, True)
    _start(day, subject, lang, owner, chapter)
    return {"ready": False, "subject": subject, "chapter": chapters.name(chapter, lang), "personal": True}


def open_quiz(subject: str, lang: str, owner: str = "", personal: bool = False) -> dict:
    """The problem as a fresh quiz (the page shows it like any other)."""
    if subject not in SUBJECTS or (personal and not owner):
        return {"error": "subject"}
    data = db.daily_get(_today(), subject, lang, owner if personal else "")
    if not data:
        return {"error": "not_ready"}
    if personal:
        label = ("Problema ta" if lang == "ro" else "Your problem")
    else:
        label = ("Problema zilei" if lang == "ro" else "Problem of the day")
    label += " · " + chapters.name(data.get("chapter", ""), lang)
    if data.get("official"):
        out = Q.new_quiz(subject, lang, [], data["official"])
        if "error" not in out:
            out["daily_label"] = label
    else:
        out = tutor.open_exercise(data, lang, label)
    out["daily"] = "personal" if personal else "all"
    return out
