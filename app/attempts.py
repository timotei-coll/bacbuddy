"""Every try at an exercise, for the parents' weekly report (app/signals.py): when (Romanian hour),
how long the student thought, right or wrong, and what kind of mistake the grader saw. The student
never sees these rows; the history table keeps only the best score per exercise, which is not enough
to tell a tired evening from a missing method."""
import datetime
import time

from app import db

# the kinds of mistake the graders name (CHECK_PROMPT in quiz.py, GRADE_PROMPT in grader.py)
ERROR_TYPES = ("calcul", "metoda", "enunt", "incomplet", "gol", "necunoscut")

_db_ready = False


def _ready():
    global _db_ready
    if _db_ready:
        return
    with db._lock:
        db._conn.execute("""CREATE TABLE IF NOT EXISTS attempts (
            owner TEXT, ts REAL, quiz_id TEXT, subject TEXT, chapter TEXT, part TEXT, kind TEXT,
            mode TEXT, ok INTEGER, score INTEGER, max INTEGER, secs INTEGER, hour INTEGER, etype TEXT,
            left INTEGER DEFAULT 0)""")
        db._conn.execute("CREATE INDEX IF NOT EXISTS attempts_owner ON attempts (owner, ts)")
        if "left" not in {r[1] for r in db._conn.execute("PRAGMA table_info(attempts)")}:
            db._conn.execute("ALTER TABLE attempts ADD COLUMN left INTEGER DEFAULT 0")
        db._conn.commit()
    _db_ready = True


def clean_type(value) -> str:
    v = str(value or "").strip().lower()
    v = {"calc": "calcul", "calculation": "calcul", "method": "metoda", "metodă": "metoda", "statement": "enunt",
         "enunț": "enunt", "incomplete": "incomplet", "blank": "gol", "empty": "gol", "none": "", "ok": ""}.get(v, v)
    return v if v in ERROR_TYPES or v == "" else "necunoscut"


def ro_hour(ts: float) -> int:
    """The hour in Romania: UTC+2, UTC+3 in summer time (from 01:00 UTC on the last Sunday of March to
    01:00 UTC on the last Sunday of October). Computed here: Windows has no tzdata."""
    u = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)

    def switch(month):
        last = datetime.date(u.year, month, 31)
        day = last - datetime.timedelta(days=(last.weekday() + 1) % 7)
        return datetime.datetime(day.year, day.month, day.day, 1, tzinfo=datetime.timezone.utc)
    summer = switch(3) <= u < switch(10)
    return (u.hour + (3 if summer else 2)) % 24


def record(owner: str, quiz_id: str, ok: bool, score: int, max_points: int, etype: str = "", mode: str = "quiz"):
    """One try. Seconds = since the exercise opened or since the previous try on it."""
    if not owner:
        return
    from app import quiz as Q
    now = time.time()
    with Q._store_lock:
        q = Q._store.get(quiz_id) or {}
        since = q.get("t_prev") or q.get("created") or now
        if q:
            q["t_prev"] = now
        left = max(0, q.get("limit", 3) - q.get("attempts", 0)) if q and not q.get("solved") else 0
        info = {"subject": q.get("subject", ""), "chapter": q.get("chapter", ""), "kind": q.get("kind", ""),
                "part": str(q.get("item") or q.get("label", "")).split("·")[-1].strip().split(".")[0][:4]}
    _ready()
    with db._lock:
        if mode == "sim" and db._conn.execute("SELECT 1 FROM attempts WHERE owner=? AND quiz_id=? AND mode='sim'",
                                              (owner, quiz_id[:64])).fetchone():
            return                       # the result page asks again: a mock exam counts once
        db._conn.execute("INSERT INTO attempts (owner, ts, quiz_id, subject, chapter, part, kind, mode, ok, score, "
                         "max, secs, hour, etype, left) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (owner, now, quiz_id[:64], info["subject"][:20], str(info["chapter"])[:24], info["part"],
                          info["kind"][:12], mode, int(bool(ok)), int(score), int(max_points),
                          int(min(7200, max(0, now - since))), ro_hour(now), "" if ok else clean_type(etype) or "necunoscut",
                          left if mode == "quiz" else 0))
        db._conn.commit()


def since(owner: str, ts: float) -> list:
    if not owner:
        return []
    _ready()
    with db._lock:
        rows = db._conn.execute("SELECT ts, quiz_id, subject, chapter, part, kind, mode, ok, score, max, secs, hour, etype, left "
                                "FROM attempts WHERE owner=? AND ts>=? ORDER BY ts", (owner, ts)).fetchall()
    keys = ("ts", "quiz_id", "subject", "chapter", "part", "kind", "mode", "ok", "score", "max", "secs", "hour", "etype", "left")
    return [dict(zip(keys, r)) for r in rows]


def forget(owner: str):
    """'Delete my data' removes these too."""
    if not owner:
        return
    _ready()
    with db._lock:
        db._conn.execute("DELETE FROM attempts WHERE owner=?", (owner,))
        db._conn.commit()
