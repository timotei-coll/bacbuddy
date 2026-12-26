"""Tiny SQLite store for anonymous usage stats, feedback and score history (no personal data)."""
import hashlib
import json
import re
import sqlite3
import threading
import time
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent.parent / "index" / "bacbuddy.db"
_lock = threading.Lock()


def _connect():
    DB_FILE.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts REAL, kind TEXT, client TEXT, country TEXT, lang TEXT, subject TEXT, found INTEGER)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts REAL, client TEXT, helpful INTEGER, kind TEXT)""")
    # Score history: one row per problem a student tried. Only scores, never the solution text
    # or the photo. "owner" is a SHA-256 of the secret token kept in the student's browser.
    conn.execute("""CREATE TABLE IF NOT EXISTS history (
        owner TEXT, quiz_id TEXT, ts_first REAL, ts_last REAL, label TEXT, subject TEXT,
        kind TEXT, score INTEGER, max INTEGER, steps TEXT, attempts INTEGER,
        PRIMARY KEY (owner, quiz_id))""")
    conn.execute("CREATE INDEX IF NOT EXISTS history_last ON history (owner, ts_last)")
    # exam simulations: one row per paper handed in (the exercises go to history as usual)
    conn.execute("""CREATE TABLE IF NOT EXISTS sims (
        owner TEXT, sim_id TEXT, ts REAL, subject TEXT, part TEXT, points INTEGER, max INTEGER, nota REAL,
        PRIMARY KEY (owner, sim_id))""")
    # the AI tutor: messages per day (limit) and the student's study plan
    conn.execute("CREATE TABLE IF NOT EXISTS tutor_use (key TEXT, day TEXT, n INTEGER, PRIMARY KEY (key, day))")
    conn.execute("CREATE TABLE IF NOT EXISTS tutor_plan (owner TEXT PRIMARY KEY, ts REAL, plan TEXT)")
    # the AI letters of the inbox: dollars spent per month (budget in app/letters.py)
    conn.execute("CREATE TABLE IF NOT EXISTS letter_spend (month TEXT PRIMARY KEY, usd REAL)")
    # the problem of the day: one for everyone (owner "") and the personal ones (Profesor mode)
    conn.execute("CREATE TABLE IF NOT EXISTS daily (day TEXT, subject TEXT, lang TEXT, owner TEXT, data TEXT, "
                 "PRIMARY KEY (day, subject, lang, owner))")
    # the student's points and letters, shared by their linked devices (static/sync.js)
    conn.execute("CREATE TABLE IF NOT EXISTS state (owner TEXT PRIMARY KEY, ts REAL, data TEXT)")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(history)")}
    if "chapter" not in cols:          # added for the progress panel (older rows have none)
        conn.execute("ALTER TABLE history ADD COLUMN chapter TEXT DEFAULT ''")
        conn.execute("ALTER TABLE history ADD COLUMN hint INTEGER DEFAULT 0")
    if "item" not in cols:             # the official item, so the history can open it again
        conn.execute("ALTER TABLE history ADD COLUMN item TEXT DEFAULT ''")
    return conn


_conn = _connect()
HISTORY_KEEP = 365 * 24 * 3600          # deleted 12 months after the student's last use
HISTORY_SHOWN = 100


def owner_of(token) -> str:
    """The history key: a hash of the browser's secret token (the token itself is never stored)."""
    token = str(token or "")
    if not re.fullmatch(r"[0-9a-f]{64}", token):
        return ""
    return hashlib.sha256(token.encode()).hexdigest()


def save_score(owner, quiz_id, label, subject, kind, score, max_points, steps, attempts, chapter="", hint=False, item=""):
    if not owner:
        return
    now = time.time()
    with _lock:
        _conn.execute(
            """INSERT INTO history (owner, quiz_id, ts_first, ts_last, label, subject, kind, score, max, steps, attempts, chapter, hint, item)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(owner, quiz_id) DO UPDATE SET ts_last=excluded.ts_last,
                   score=MAX(history.score, excluded.score),
                   steps=CASE WHEN excluded.score >= history.score THEN excluded.steps ELSE history.steps END,
                   attempts=excluded.attempts, hint=MAX(history.hint, excluded.hint)""",
            (owner, quiz_id[:64], now, now, label[:120], subject[:20], kind[:12], int(score),
             int(max_points), json.dumps(steps)[:400], int(attempts), str(chapter)[:24], int(bool(hint)), str(item)[:24]))
        _conn.commit()


def history(owner) -> list:
    if not owner:
        return []
    with _lock:
        rows = _conn.execute(
            "SELECT ts_last, label, subject, kind, score, max, steps, attempts, chapter, item FROM history "
            "WHERE owner=? ORDER BY ts_last DESC LIMIT ?", (owner, HISTORY_SHOWN)).fetchall()
    return [{"ts": r[0], "label": r[1], "subject": r[2], "kind": r[3], "score": r[4], "max": r[5],
             "steps": json.loads(r[6] or "[]"), "attempts": r[7], "chapter": r[8] or "", "item": r[9] or ""} for r in rows]


def save_sim(owner, sim_id, subject, part, points, max_points, nota):
    if not owner:
        return
    with _lock:
        _conn.execute("INSERT OR IGNORE INTO sims VALUES (?,?,?,?,?,?,?,?)",
                      (owner, sim_id[:64], time.time(), subject[:20], part[:4], int(points), int(max_points), nota))
        _conn.commit()


def sims(owner) -> list:
    if not owner:
        return []
    with _lock:
        rows = _conn.execute("SELECT ts, subject, part, points, max, nota FROM sims WHERE owner=? ORDER BY ts DESC LIMIT 20",
                             (owner,)).fetchall()
    return [{"ts": r[0], "subject": r[1], "part": r[2], "points": r[3], "max": r[4], "nota": r[5]} for r in rows]


def recent(owner, limit: int = 30, since: float = 0) -> list:
    """The last exercises tried (newest first): what the tutor reads about the student."""
    if not owner:
        return []
    with _lock:
        rows = _conn.execute("SELECT ts_last, label, subject, kind, score, max, chapter, hint, steps, attempts "
                             "FROM history WHERE owner=? AND ts_last > ? ORDER BY ts_last DESC LIMIT ?",
                             (owner, since, limit)).fetchall()
    return [{"ts": r[0], "label": r[1], "subject": r[2], "kind": r[3], "score": r[4], "max": r[5],
             "chapter": r[6] or "", "hint": bool(r[7]), "steps": r[8] or "", "attempts": r[9]} for r in rows]


def tutor_use(key: str, day: str, add: int = 0) -> int:
    """Messages to the tutor today for this student (add=1 counts one more)."""
    with _lock:
        if add:
            _conn.execute("INSERT INTO tutor_use VALUES (?,?,?) ON CONFLICT(key, day) DO UPDATE SET n = n + ?",
                          (key, day, add, add))
            _conn.execute("DELETE FROM tutor_use WHERE day < ?", (day,))
            _conn.commit()
        row = _conn.execute("SELECT n FROM tutor_use WHERE key=? AND day=?", (key, day)).fetchone()
    return row[0] if row else 0


def plan_get(owner):
    if not owner:
        return None
    with _lock:
        row = _conn.execute("SELECT ts, plan FROM tutor_plan WHERE owner=?", (owner,)).fetchone()
    return {"ts": row[0], "plan": row[1]} if row else None


def plan_set(owner, plan: str):
    if not owner:
        return
    with _lock:
        _conn.execute("INSERT OR REPLACE INTO tutor_plan VALUES (?,?,?)", (owner, time.time(), plan[:8000]))
        _conn.commit()


def progress(owner) -> list:
    """Per (subject, chapter): exercises tried, average share of the points (best try of each),
    solved fully, with the hint. Rows saved before chapters existed come with chapter ''."""
    if not owner:
        return []
    with _lock:
        rows = _conn.execute(
            "SELECT subject, chapter, COUNT(*), AVG(CAST(score AS REAL) / max), SUM(score >= max), SUM(hint) "
            "FROM history WHERE owner=? AND max > 0 GROUP BY subject, chapter", (owner,)).fetchall()
    return [{"subject": r[0], "chapter": r[1] or "", "n": r[2], "avg": round(r[3] or 0, 3),
             "solved": r[4] or 0, "hint": r[5] or 0} for r in rows]


def delete_data(owner, client) -> dict:
    """'Delete my data': the score history of this browser and its anonymous statistics."""
    client = str(client or "")[:64]
    with _lock:
        h = _conn.execute("DELETE FROM history WHERE owner=?", (owner,)).rowcount if owner else 0
        if owner:
            h += _conn.execute("DELETE FROM sims WHERE owner=?", (owner,)).rowcount
            h += _conn.execute("DELETE FROM tutor_plan WHERE owner=?", (owner,)).rowcount
            h += _conn.execute("DELETE FROM state WHERE owner=?", (owner,)).rowcount
            h += _conn.execute("DELETE FROM daily WHERE owner=?", (owner,)).rowcount
            try:                          # the tries of the parents' report (app/attempts.py)
                h += _conn.execute("DELETE FROM attempts WHERE owner=?", (owner,)).rowcount
            except sqlite3.OperationalError:
                pass
        e = f = 0
        if len(client) >= 8:            # never a blank/"anon" code that many browsers share
            e = _conn.execute("DELETE FROM events WHERE client=?", (client,)).rowcount
            f = _conn.execute("DELETE FROM feedback WHERE client=?", (client,)).rowcount
        _conn.commit()
    return {"history": h, "events": e, "feedback": f}


def cleanup_history() -> int:
    """Forget students who have not used the site for 12 months (all their rows)."""
    cutoff = time.time() - HISTORY_KEEP
    with _lock:
        n = _conn.execute("DELETE FROM history WHERE owner IN (SELECT owner FROM history "
                          "GROUP BY owner HAVING MAX(ts_last) < ?)", (cutoff,)).rowcount
        _conn.execute("DELETE FROM sims WHERE ts < ? AND owner NOT IN (SELECT owner FROM history)", (cutoff,))
        _conn.execute("DELETE FROM state WHERE ts < ?", (cutoff,))
        _conn.execute("DELETE FROM tutor_plan WHERE ts < ?", (cutoff,))
        try:                              # the tries for the parents' report: 12 months like the history
            _conn.execute("DELETE FROM attempts WHERE ts < ?", (cutoff,))
        except sqlite3.OperationalError:
            pass
        # the problems of the day are needed for their day only: keep a week, then forget them
        week = time.strftime("%Y-%m-%d", time.localtime(time.time() - 7 * 24 * 3600))
        _conn.execute("DELETE FROM daily WHERE day < ?", (week,))
        _conn.commit()
    return n


def log_event(kind, client, country, lang, subject, found):
    with _lock:
        _conn.execute(
            "INSERT INTO events (ts, kind, client, country, lang, subject, found) VALUES (?,?,?,?,?,?,?)",
            (time.time(), kind, client[:64], (country or "")[:40], lang, subject or "", int(bool(found))))
        _conn.commit()


def log_feedback(client, helpful, kind):
    with _lock:
        _conn.execute("INSERT INTO feedback (ts, client, helpful, kind) VALUES (?,?,?,?)",
                      (time.time(), client[:64], int(bool(helpful)), kind[:20]))
        _conn.commit()


def stats() -> dict:
    with _lock:
        cur = _conn.cursor()
        questions = cur.execute("SELECT COUNT(*) FROM events WHERE kind='ask'").fetchone()[0]
        quizzes = cur.execute("SELECT COUNT(*) FROM events WHERE kind='quiz'").fetchone()[0]
        users = cur.execute("SELECT COUNT(DISTINCT client) FROM events "
                            "WHERE kind IN ('ask','quiz','quiz_answer')").fetchone()[0]
        countries = cur.execute(
            "SELECT country, COUNT(DISTINCT client) FROM events WHERE country != '' "
            "GROUP BY country ORDER BY 2 DESC").fetchall()
        fb = cur.execute("SELECT COUNT(*), COALESCE(SUM(helpful),0) FROM feedback").fetchone()
        answers = cur.execute("SELECT COUNT(*), COALESCE(SUM(found),0) FROM events "
                              "WHERE kind='quiz_answer'").fetchone()
        shares = cur.execute("SELECT COUNT(*) FROM events WHERE kind='share_card'").fetchone()[0]
        level_ups = cur.execute("SELECT COUNT(*) FROM events WHERE kind='level_up'").fetchone()[0]
    return {
        "questions": questions,
        "quizzes": quizzes,
        "users": users,
        "countries": [{"country": c, "users": n} for c, n in countries],
        "feedback_total": fb[0],
        "helpful_percent": round(100 * fb[1] / fb[0]) if fb[0] else None,
        "quiz_answers": answers[0],
        "quiz_correct_percent": round(100 * answers[1] / answers[0]) if answers[0] else None,
        "cards_shared": shares,
        "level_ups": level_ups,
    }


def letter_spend(month: str, add: float = 0.0) -> float:
    """Dollars spent on AI letters this month (add > 0 counts a new letter)."""
    with _lock:
        if add:
            _conn.execute("INSERT INTO letter_spend VALUES (?,?) ON CONFLICT(month) DO UPDATE SET usd = usd + ?",
                          (month, add, add))
            _conn.commit()
        row = _conn.execute("SELECT usd FROM letter_spend WHERE month=?", (month,)).fetchone()
    return row[0] if row else 0.0


def daily_get(day: str, subject: str, lang: str, owner: str = ""):
    with _lock:
        row = _conn.execute("SELECT data FROM daily WHERE day=? AND subject=? AND lang=? AND owner=?",
                            (day, subject, lang, owner)).fetchone()
    return json.loads(row[0]) if row else None


def daily_put(day: str, subject: str, lang: str, owner: str, data: dict):
    with _lock:
        _conn.execute("INSERT OR REPLACE INTO daily VALUES (?,?,?,?,?)", (day, subject, lang, owner, json.dumps(data)))
        _conn.execute("DELETE FROM daily WHERE day < date(?, '-3 days')", (day,))
        _conn.commit()


def state_get(owner: str):
    with _lock:
        row = _conn.execute("SELECT data FROM state WHERE owner=?", (owner,)).fetchone()
    return json.loads(row[0]) if row else None


def state_put(owner: str, data: dict):
    with _lock:
        _conn.execute("INSERT OR REPLACE INTO state VALUES (?,?,?)", (owner, time.time(), json.dumps(data)))
        _conn.commit()
