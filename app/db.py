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


def save_score(owner, quiz_id, label, subject, kind, score, max_points, steps, attempts):
    if not owner:
        return
    now = time.time()
    with _lock:
        _conn.execute(
            """INSERT INTO history (owner, quiz_id, ts_first, ts_last, label, subject, kind, score, max, steps, attempts)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(owner, quiz_id) DO UPDATE SET ts_last=excluded.ts_last,
                   score=MAX(history.score, excluded.score),
                   steps=CASE WHEN excluded.score >= history.score THEN excluded.steps ELSE history.steps END,
                   attempts=excluded.attempts""",
            (owner, quiz_id[:64], now, now, label[:120], subject[:20], kind[:12], int(score),
             int(max_points), json.dumps(steps)[:400], int(attempts)))
        _conn.commit()


def history(owner) -> list:
    if not owner:
        return []
    with _lock:
        rows = _conn.execute(
            "SELECT ts_last, label, subject, kind, score, max, steps, attempts FROM history "
            "WHERE owner=? ORDER BY ts_last DESC LIMIT ?", (owner, HISTORY_SHOWN)).fetchall()
    return [{"ts": r[0], "label": r[1], "subject": r[2], "kind": r[3], "score": r[4], "max": r[5],
             "steps": json.loads(r[6] or "[]"), "attempts": r[7]} for r in rows]


def delete_data(owner, client) -> dict:
    """'Delete my data': the score history of this browser and its anonymous statistics."""
    client = str(client or "")[:64]
    with _lock:
        h = _conn.execute("DELETE FROM history WHERE owner=?", (owner,)).rowcount if owner else 0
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