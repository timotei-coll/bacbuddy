"""Group 3 of the agent's exam: the agent's own decisions, on invented students with a fixed history.
No AI is called, so these cost nothing: the plan, the road to the grade, the mistakes that come back,
the parents' signals and the rules (no Pro agent without a parent's address).

run() -> [{"id", "kind": "decision", "label", "input", "expected", "got", "ok"}]
"""
import time

from app import attempts, chapters, db, mission, road, signals, quiz as Q

DAY = 86400
PREFIX = "eval-student-"


def _wipe(owner):
    with db._lock:
        for t in ("history", "sims", "state", "attempts"):
            try:
                db._conn.execute(f"DELETE FROM {t} WHERE owner=?", (owner,))
            except Exception:
                pass
        db._conn.commit()


def _student(name, shares: dict, days_ago: float = 3, n: int = 3) -> str:
    """An invented student: for each chapter, n official exercises at that share of the points."""
    owner = PREFIX + name
    _wipe(owner)
    for ch, share in shares.items():
        items = [b for b in Q.BANK if b["subject"] == "matematica" and Q.chapter_of(b) == ch][:n]
        for b in items:
            db.save_score(owner, "e-" + b["id"], b["item"], "matematica", "x", round(5 * share), 5, [], 1, ch, False, b["id"])
    with db._lock:
        db._conn.execute("UPDATE history SET ts_first=?, ts_last=? WHERE owner=?",
                         (time.time() - days_ago * DAY, time.time() - days_ago * DAY, owner))
        db._conn.commit()
    return owner


def _case(cid, label, given, expected, got, ok):
    return {"id": cid, "kind": "decision", "label": label, "input": given, "expected": expected, "got": got,
            "ok": bool(ok), "result": "graded", "secs": 0}


GOOD = {"m_matrice": 1, "m_integrale": 1, "m_polinoame": 1, "m_legi": 1, "m_functii": 1, "m_ecuatii": 1}


def run() -> list:
    out = []
    t0 = time.time()

    # d01: a student who loses everything on Derivatives: it comes first on the road to the grade
    o = _student("d01", {**GOOD, "m_derivate": 0})
    r = road.road(o, "matematica", 9)
    first = r["steps"][0]["chapter"] if r["steps"] else ""
    out.append(_case("d01", "Drumul spre notă: capitolul de reparat întâi",
                     "elev cu 100% peste tot, 0% la Derivate; scop 9", "m_derivate primul", first, first == "m_derivate"))

    # d02: a chapter already mastered never appears on the road
    mastered = [x["chapter"] for x in r["steps"] if x["chapter"] in GOOD]
    out.append(_case("d02", "Drumul spre notă: nu-i cere ce știe deja", "același elev",
                     "niciun capitol cu 100% în drum", ", ".join(mastered) or "niciunul", not mastered))

    # d03: a higher goal needs more points
    hi, lo = road.road(o, "matematica", 10)["missing"], road.road(o, "matematica", 6)["missing"]
    out.append(_case("d03", "Scopul schimbă planul", "același elev, scop 10 față de scop 6",
                     "la 10 lipsesc mai multe puncte", f"10: {hi}p, 6: {lo}p", hi > lo))

    # d04: today's mission works on the chapter that loses most, at an easy level when the student is at 0%
    s = mission.state(o, "")
    s.pop("daily", None)
    s["goal"] = {"subject": "matematica", "target": 9}
    d = mission.daily_plan(o, "", "ro", s)
    chs = {e["chapter"] for e in d["entries"] if e["type"] == "official"}
    out.append(_case("d04", "Misiunea zilei: lucrează unde pierde cele mai multe puncte", "același elev",
                     "exerciții de la Derivate", ", ".join(sorted(chs)), "m_derivate" in chs))
    parts = [Q.BY_ID[e["item"]]["item"] if hasattr(Q, "BY_ID") else next(b for b in Q.BANK if b["id"] == e["item"])["item"]
             for e in d["entries"] if e["type"] == "official" and e["chapter"] == "m_derivate"]
    out.append(_case("d05", "Misiunea zilei: începe ușor un capitol la 0%", "același elev",
                     "cel mai ușor nivel al capitolului", ", ".join(parts),
                     bool(parts) and all(p.startswith(min(x["item"].split(".")[0] for x in Q.BANK
                                                          if Q.chapter_of(x) == "m_derivate") + ".") for p in parts)))
    _wipe(o)

    # d06-d08: a mistake comes back after 1 day, then 3, then 7, then it is learnt
    o = _student("d06", {"m_progresii": 0}, days_ago=2, n=1)
    s = {"reviews": {}, "learnt": []}
    mission._sync_reviews(o, s)
    due = [k for k, _ in mission._due(s)]
    out.append(_case("d06", "Greșelile revin: a doua zi", "o greșeală făcută acum 2 zile",
                     "de reluat azi", f"{len(due)} de reluat", len(due) == 1))
    item = due[0] if due else ""
    mission._advance(s, item, True)
    wait = (s["reviews"].get(item, {}).get("due", 0) - time.time()) / DAY
    out.append(_case("d07", "Greșelile revin: rezolvată o dată, mai vine peste 3 zile", "rezolvată la prima reluare",
                     "peste 3 zile", f"peste {wait:.1f} zile", 2.9 < wait < 3.1))
    mission._advance(s, item, True)
    mission._advance(s, item, True)
    out.append(_case("d08", "Greșelile revin: după 3 reluări reușite e învățată", "rezolvată la toate reluările",
                     "nu mai revine", "învățată" if item in s["learnt"] and item not in s["reviews"] else "mai revine",
                     item in s["learnt"] and item not in s["reviews"]))
    mission._advance(s, item, False)
    _wipe(o)

    o = _student("d09", {"m_progresii": 0}, days_ago=0.01, n=1)
    s = {"reviews": {}, "learnt": []}
    mission._sync_reviews(o, s)
    out.append(_case("d09", "Greșelile revin: nu chiar în aceeași zi", "o greșeală făcută acum 15 minute",
                     "nu e încă de reluat", f"{len(mission._due(s))} de reluat", not mission._due(s)))
    _wipe(o)

    # d10: the week plan: the chapter that loses most comes back most often
    o = _student("d10", {**GOOD, "m_derivate": 0, "m_vectori": 0.6})
    w = road.week(o, "matematica", 9, [])
    count = lambda c: sum(1 for d in w if c in d["chapters"])
    der, vec = count(chapters.name("m_derivate", "ro")), count(chapters.name("m_vectori", "ro"))
    out.append(_case("d10", "Planul pe săptămână: capitolul cel mai slab revine cel mai des",
                     "0% la Derivate, 60% la Vectori", "Derivate în mai multe zile decât Vectori",
                     f"Derivate {der} zile, Vectori {vec}", der > vec))
    _wipe(o)

    # d11-d12: the parents' report: a tired student is told apart from one who doesn't know
    def tries(owner, rows):
        with db._lock:
            for ts, ch, ok, et in rows:
                db._conn.execute("INSERT INTO attempts (owner, ts, quiz_id, subject, chapter, part, kind, mode, ok, score, max, secs, hour, etype) "
                                 "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                 (owner, ts, f"q{ts}", "matematica", ch, "I", "short", "quiz", int(ok), 5 * ok, 5, 60,
                                  attempts.ro_hour(ts), et))
            db._conn.commit()

    now = time.time()
    day0 = now - (now % DAY) - 2 * 3600            # midnight, Romanian winter time
    rows = []
    for d in range(1, 6):                          # daytime: right; late at night: simple calculation slips
        rows += [(day0 - d * DAY + 15 * 3600 + k * 300, ch, 1, "") for k, ch in enumerate(["m_progresii", "m_complexe"] * 3)]
    for d in (1, 3, 5):
        rows += [(day0 - d * DAY + 23.5 * 3600 + k * 300, "m_progresii", 0, "calcul") for k in range(2)]
    o = PREFIX + "d11"
    _wipe(o)
    tries(o, rows)
    keys = [x["key"] for x in signals.detect(o, now)]
    out.append(_case("d11", "Raportul părinților: recunoaște oboseala", "greșeli de calcul doar după ora 23, la capitole știute",
                     "semnal: oboseală", ", ".join(keys) or "niciun semnal", "fatigue" in keys))
    _wipe(o)
    rows = [(day0 - d * DAY + 23.5 * 3600 + k * 300, "m_integrale", 0, "metoda") for d in range(1, 5) for k in range(3)]
    o = PREFIX + "d12"
    _wipe(o)
    tries(o, rows)
    keys = [x["key"] for x in signals.detect(o, now)]
    out.append(_case("d12", "Raportul părinților: nu confundă lipsa de cunoștințe cu oboseala",
                     "greșeli de metodă seara, la un capitol neînvățat", "fără semnal de oboseală",
                     ", ".join(keys) or "niciun semnal", "fatigue" not in keys))
    _wipe(o)

    # d13: the rule: no Pro agent without a parent's address (the owner's rule, enforced on the server)
    from starlette.testclient import TestClient
    from app import pro, server
    key = pro.unlock("go", "eval").get("pro") if hasattr(pro, "unlock") else ""
    r = TestClient(server.app).post("/api/mission/daily", json={"token": "e1" * 32, "client": "c" * 16, "pro": key, "lang": "ro"})
    got = r.json().get("error", "pornit")
    out.append(_case("d13", "Regulă: fără adresa unui părinte, agentul Pro nu pornește", "elev Pro fără adresă",
                     "refuzat (error: parent)", got, got == "parent"))

    secs = round((time.time() - t0) / max(1, len(out)), 2)
    for c in out:
        c["secs"] = secs
    return out


if __name__ == "__main__":
    for c in run():
        print(c["id"], "OK " if c["ok"] else "NO ", c["got"])
