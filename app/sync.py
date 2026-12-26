"""Linked devices (static/sync.js): the same student on the phone and the laptop.

Pairing: the old device asks for a code (6 letters, 10 minutes, one use) and the new one gives it
back; the new device then gets the browser's secret key, so both are the same owner (history, mock
exams, plan). The key only passes through memory here, never the database.

The points and the letters live in the browser, so the server also keeps a copy per owner that
every device merges into: points are ADDED (each device sends what it earned since it last synced,
so nothing is lost when both are used), the letters are joined by id (read on one = read on all),
the small records are joined, and the Baccalaureate date follows the latest change.
"""
import secrets
import threading
import time

from app import db

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # no 0/O, 1/I: easy to type from a phone
CODE_TTL = 600
INBOX_MAX = 40
_codes = {}
_lock = threading.Lock()


def make_code(token: str) -> dict:
    if not db.owner_of(token):
        return {"error": "token"}
    now = time.time()
    code = "".join(secrets.choice(ALPHABET) for _ in range(6))
    with _lock:
        for k in [k for k, (tok, exp) in _codes.items() if exp < now or tok == token]:
            del _codes[k]                                   # old codes, and this browser's previous one
        _codes[code] = (token, now + CODE_TTL)
    return {"code": code, "ttl": CODE_TTL}


def claim(code: str) -> dict:
    code = "".join(ch for ch in str(code).upper() if ch in ALPHABET)[:6]
    with _lock:
        entry = _codes.pop(code, None)
    if not entry or entry[1] < time.time():
        return {"error": "code"}
    return {"token": entry[0]}


def _union(a, b, limit=400):
    out = list(a or [])
    out += [x for x in (b or []) if x not in out]
    return out[-limit:]


def merge(token: str, body: dict) -> dict:
    owner = db.owner_of(token)
    if not owner:
        return {"error": "token"}
    s = db.state_get(owner) or {"points": 0, "weeks": {}, "inbox": [], "meta": {}, "bac": "", "bac_ts": 0}
    try:
        d = max(-100, min(1000, int(body.get("d") or 0)))   # what this device earned since its last sync
    except (TypeError, ValueError):
        d = 0
    week = str(body.get("week") or "")[:10]
    s["points"] = max(0, s["points"] + d)
    if week:
        s["weeks"][week] = max(0, s["weeks"].get(week, 0) + d)
        s["weeks"] = dict(sorted(s["weeks"].items())[-6:])
    # the letters: joined by id, read on any device = read
    mine = {x["id"]: x for x in s["inbox"] if isinstance(x, dict) and x.get("id")}
    for x in body.get("inbox") or []:
        if not isinstance(x, dict) or not x.get("id") or len(str(x)) > 6000:
            continue
        if x["id"] in mine:
            mine[x["id"]]["read"] = bool(mine[x["id"]].get("read") or x.get("read"))
        elif not (x.get("key") and any(y.get("key") == x["key"] for y in mine.values())):
            mine[x["id"]] = x
    # the same letter twice (same key, or the same title and text): the oldest stays, read if any copy was
    one = {}
    for x in sorted(mine.values(), key=lambda x: float(x.get("ts") or 0)):
        ks = [k for k in (x.get("key"), f'{x.get("kind")}|{x.get("title")}|{x.get("body")}') if k]
        k = next((k for k in ks if k in one), None)
        if k:
            one[k]["read"] = bool(one[k].get("read") or x.get("read"))
        else:
            for k in ks:
                one[k] = x
    s["inbox"] = sorted({id(x): x for x in one.values()}.values(), key=lambda x: -float(x.get("ts") or 0))[:INBOX_MAX]
    # the inbox's own memory: lists are joined, the repetition stages take the furthest, times the latest
    m, n = s["meta"], body.get("meta") if isinstance(body.get("meta"), dict) else {}
    for k in ("records", "days", "bacSent", "sessions"):
        if isinstance(n.get(k), list):
            m[k] = _union(m.get(k), [str(x)[:80] for x in n[k]], 60 if k == "days" else 400)
    if isinstance(n.get("rev"), dict):
        rev = m.get("rev") or {}
        for item, r in list(n["rev"].items())[:300]:
            if isinstance(r, dict) and (item not in rev or r.get("stage", 0) > rev[item].get("stage", 0)):
                rev[str(item)[:30]] = {"stage": int(r.get("stage", 0)), "at": float(r.get("at", 0))}
        m["rev"] = rev
    if isinstance(n.get("profAt"), (int, float)) and n["profAt"] > m.get("profAt", 0):
        m["profAt"] = n["profAt"]
    for k in ("revDay", "weekSent"):                    # a day / an ISO week: later = larger as text
        if n.get(k) and str(n[k])[:20] > str(m.get(k, "")):
            m[k] = str(n[k])[:20]
    try:
        bac_ts = float(body.get("bac_ts") or 0)
    except (TypeError, ValueError):
        bac_ts = 0
    if bac_ts > s.get("bac_ts", 0):
        s["bac"], s["bac_ts"] = str(body.get("bac") or "")[:10], bac_ts
    db.state_put(owner, s)
    return s
