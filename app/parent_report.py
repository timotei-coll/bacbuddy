"""The weekly report for a parent (Sunday evening): progress only, in plain words, plus at most two
pre-written tips (app/parent_tips.py) chosen by the signals (app/signals.py). No answers, no mistakes
one by one, no chats with the Profesor. Nothing is sent for a week with no work and no mock exam.

build(owner, now) -> {"subject", "html", "facts"} or None. Sending (later) goes through app/parents.py."""
import html
import time

from app import attempts, db, parent_tips, parents, road, signals

DAY = 86400
WEEK = 7 * DAY

T = {
    "ro": {
        "subject": "{who}: săptămâna la BacBuddy ({dates})",
        "who": "Copilul dumneavoastră",
        "hello": "{who} · săptămâna la BacBuddy",
        "dates": "{a} – {b}",
        "days": "zile cu lucru", "minutes": "minute", "exercises": "exerciții",
        "vs": {"up": "mai mult decât săptămâna trecută", "down": "mai puțin decât săptămâna trecută",
               "same": "cam la fel ca săptămâna trecută", "first": "prima săptămână"},
        "streak": "🔥 {n} zile la rând",
        "goal": "Scopul ales: nota {target} la {subject}, iar examenul e peste {days} zile.",
        "goal_nodays": "Scopul ales: nota {target} la {subject}.",
        "grade": "Nota estimată acum: <b>~{grade}</b>{delta}.",
        "delta_up": " (+{d} față de săptămâna trecută)", "delta_down": " ({d} față de săptămâna trecută)",
        "missing": "Până la nota {target} mai lipsesc aproximativ {missing} puncte din 90, cele mai multe la: {chapters}.",
        "rough": "Estimarea e încă aproximativă: a lucrat puține exerciții până acum.",
        "sim": "Ultima simulare ({part}, {when}): nota <b>{nota}</b>.",
        "sim_pts": "Ultima simulare ({part}, {when}): <b>{points}/{max}</b> puncte.",
        "part": {"all": "lucrare întreagă", "I": "Subiectul I", "II": "Subiectul II", "III": "Subiectul III", "diag": "test de nivel"},
        "tips": "Sfaturi pentru dumneavoastră",
        "next": "Săptămâna viitoare, Profesorul din BacBuddy a planificat: {chapters}.",
        "subjects": {"matematica": "Matematică", "informatica": "Informatică"},
        "foot": ("Primiți acest mail pentru că ați confirmat raportul săptămânal BacBuddy. Cifrele vin din exercițiile "
                 "lucrate pe site; sfaturile sunt semne, nu diagnostice."),
        "stop": "Nu mai vreau raportul",
        "today": "azi", "yesterday": "ieri", "ago": "acum {n} zile",
    },
    "en": {
        "subject": "{who}: the week on BacBuddy ({dates})",
        "who": "Your child",
        "hello": "{who} · the week on BacBuddy",
        "dates": "{a} – {b}",
        "days": "days studied", "minutes": "minutes", "exercises": "exercises",
        "vs": {"up": "more than last week", "down": "less than last week", "same": "about the same as last week",
               "first": "the first week"},
        "streak": "🔥 {n} days in a row",
        "goal": "Their goal: {target} in {subject}, the exam is in {days} days.",
        "goal_nodays": "Their goal: {target} in {subject}.",
        "grade": "Estimated grade now: <b>~{grade}</b>{delta}.",
        "delta_up": " (+{d} on last week)", "delta_down": " ({d} on last week)",
        "missing": "About {missing} points out of 90 are still missing for {target}, mostly in: {chapters}.",
        "rough": "The estimate is still rough: few exercises so far.",
        "sim": "Last mock exam ({part}, {when}): grade <b>{nota}</b>.",
        "sim_pts": "Last mock exam ({part}, {when}): <b>{points}/{max}</b> points.",
        "part": {"all": "full paper", "I": "Part I", "II": "Part II", "III": "Part III", "diag": "level test"},
        "tips": "Tips for you",
        "next": "Next week the BacBuddy tutor has planned: {chapters}.",
        "subjects": {"matematica": "Mathematics", "informatica": "Computer Science"},
        "foot": ("You get this mail because you confirmed the BacBuddy weekly report. The numbers come from the "
                 "exercises done on the site; the tips are signs, not diagnoses."),
        "stop": "Stop the report",
        "today": "today", "yesterday": "yesterday", "ago": "{n} days ago",
    },
}
MONTHS = {"ro": ["ian", "feb", "mar", "apr", "mai", "iun", "iul", "aug", "sep", "oct", "nov", "dec"],
          "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]}


def _date(ts: float, lang: str) -> str:
    t = time.gmtime(ts + 2 * 3600)
    return f"{t.tm_mday} {MONTHS[lang][t.tm_mon - 1]}"


def _work(rows: list) -> dict:
    """Days, minutes (study sessions, pauses of 20+ min cut them) and exercises."""
    practice = [a for a in rows if a["mode"] == "quiz"]
    days = {time.strftime("%Y-%m-%d", time.gmtime(a["ts"] + 2 * 3600)) for a in practice}
    minutes, start, last = 0.0, None, None
    for a in practice:
        if last is None or a["ts"] - last > signals.SESSION_GAP:
            if last is not None:
                minutes += (last - start) / 60
            start = a["ts"] - min(a["secs"], 900)
        last = a["ts"]
    if last is not None:
        minutes += (last - start) / 60
    return {"days": len(days), "minutes": int(round(minutes)), "exercises": len({a["quiz_id"] for a in practice})}


def build(owner: str, now: float = None, lang: str = None, name: str = None) -> dict:
    from app import mission
    now = now or time.time()
    p = parents._row(owner)
    lang = lang or (p and p["lang"]) or "ro"
    lang = "en" if lang == "en" else "ro"
    name = name if name is not None else (p and p["name"]) or ""
    t = T[lang]
    rows = attempts.since(owner, now - 2 * WEEK)
    this = [a for a in rows if a["ts"] >= now - WEEK]
    prev = [a for a in rows if a["ts"] < now - WEEK]
    sims = [s for s in db.sims(owner) if s["ts"] >= now - WEEK]
    w, w0 = _work(this), _work(prev)
    if not w["exercises"] and not sims:
        return None                           # an empty report is never sent
    who = html.escape(name) if name else t["who"]
    st = mission.state(owner, "")
    g = st.get("goal") or {}
    subject = g.get("subject") or (max(("matematica", "informatica"), key=lambda s: sum(1 for a in this if a["subject"] == s)))
    target = g.get("target", 8)
    r = road.road(owner, subject, target, lang)
    memo = db.state_get("parent-report:" + owner) or {}
    delta = round(r["grade"] - memo["grade"], 1) if memo.get("grade") is not None and not r["rough"] else 0

    # ---- the numbers at the top
    vs = "first" if not w0["exercises"] else "up" if w["minutes"] > w0["minutes"] * 1.15 else \
         "down" if w["minutes"] < w0["minutes"] * 0.85 else "same"
    streak = (st.get("streak") or {}).get("n", 0)
    tile = lambda big, small: (f'<td style="padding:10px 6px;text-align:center;width:33%"><div style="font-size:28px;'
                               f'color:#1f6b4f;font-weight:bold">{big}</div><div style="font-family:Arial,sans-serif;'
                               f'font-size:12px;color:#7a705a">{small}</div></td>')
    tiles = (f'<table role="presentation" style="width:100%;border-collapse:collapse;background:#f6f1e4;border-radius:12px;'
             f'margin:14px 0 6px"><tr>{tile(w["days"], t["days"])}{tile(w["minutes"], t["minutes"])}'
             f'{tile(w["exercises"], t["exercises"])}</tr></table>'
             f'<p style="margin:0 0 16px;font-family:Arial,sans-serif;font-size:13px;color:#7a705a;text-align:center">'
             f'{t["vs"][vs]}{" · " + t["streak"].format(n=streak) if streak >= 3 else ""}</p>')

    # ---- where it stands
    lines = []
    subj = t["subjects"][subject]
    if g:
        days = None
        try:
            ex = time.mktime(time.strptime(g.get("exam_date", ""), "%Y-%m-%d"))
            days = max(0, int((ex - now) // DAY))
        except (ValueError, TypeError, OverflowError):
            pass
        lines.append((t["goal"] if days is not None else t["goal_nodays"]).format(target=target, subject=subj, days=days))
    d = (t["delta_up"].format(d=delta) if delta > 0 else t["delta_down"].format(d=delta) if delta < 0 else "")
    lines.append(t["grade"].format(grade=r["grade"], delta=d))
    if r["missing"] > 0 and r["steps"]:
        lines.append(t["missing"].format(target=target, missing=r["missing"],
                                         chapters=", ".join(html.escape(x["name"]) for x in r["steps"][:2])))
    if r["rough"]:
        lines.append(t["rough"])
    if sims:
        s = sims[0]
        ago = int((now - s["ts"]) // DAY)
        when = t["today"] if ago == 0 else t["yesterday"] if ago == 1 else t["ago"].format(n=ago)
        part = t["part"].get(s["part"], s["part"])
        lines.append(t["sim"].format(part=part, when=when, nota=f"{s['nota']:.2f}") if s.get("nota") and s["part"] == "all"
                     else t["sim_pts"].format(part=part, when=when, points=s["points"], max=s["max"]))
    where = "".join(f'<p style="margin:0 0 8px">{x}</p>' for x in lines)

    # ---- at most two tips
    tips = parent_tips.choose(signals.detect(owner, now, lang), lang)
    tips_html = ""
    if tips:
        tips_html = (f'<div style="font-family:Arial,sans-serif;font-size:12px;letter-spacing:2px;color:#1f6b4f;'
                     f'font-weight:bold;margin:22px 0 10px;text-transform:uppercase">{t["tips"]}</div>')
        for x in tips:
            tips_html += (f'<div style="border-left:3px solid #ecce80;background:#fbf7ea;border-radius:0 10px 10px 0;'
                          f'padding:12px 14px;margin:0 0 10px"><div style="font-weight:bold;margin-bottom:4px">'
                          f'{x["icon"]} {html.escape(x["title"])}</div><div style="font-size:15px">{html.escape(x["text"])}</div>'
                          f'<div style="font-size:15px;margin-top:6px;color:#1f6b4f">👉 {html.escape(x["tip"])}</div></div>')

    # ---- next week
    plan = road.week(owner, subject, target, list((st.get("reviews") or {}).values()), lang)
    nxt = list(dict.fromkeys(c for day in plan for c in day["chapters"]))[:3]
    next_html = (f'<p style="margin:16px 0 0;font-size:15px">{t["next"].format(chapters=", ".join(html.escape(c) for c in nxt))}</p>'
                 if nxt else "")

    dates = t["dates"].format(a=_date(now - WEEK + DAY, lang), b=_date(now, lang))
    stop = parents.stop_link(owner) if p else "#"
    inner = (f'<h1 style="font-size:23px;margin:14px 0 2px;font-weight:normal">{t["hello"].format(who=who)}</h1>'
             f'<div style="font-family:Arial,sans-serif;font-size:13px;color:#7a705a">{dates}</div>'
             f'{tiles}{where}{tips_html}{next_html}')
    foot = f'{t["foot"]}<br><a href="{stop}" style="color:#7a705a">{t["stop"]}</a>'
    return {"subject": t["subject"].format(who=name or t["who"], dates=dates), "html": parents.frame(inner, foot),
            "facts": {"work": w, "prev": w0, "grade": r["grade"], "tips": [x["key"] for x in tips]}}


def remember(owner: str, facts: dict):
    """After a report is sent: its grade, for next week's '+0.3'."""
    db.state_put("parent-report:" + owner, {"grade": facts.get("grade"), "ts": time.time()})


# ---------------------------------------------------------------- sending, every Sunday evening

SEND_FROM_HOUR = 19          # Sunday 19:00 Romanian time ...
CATCH_UP_HOURS = 17          # ... until Monday 12:00 (a server restart on Sunday evening still sends)


def _week_key(now: float):
    """The Sunday whose window is open now (as 'YYYY-MM-DD'), or None outside the window."""
    hour = attempts.ro_hour(now)
    local = now + (hour - time.gmtime(now).tm_hour) % 24 * 3600     # the Romanian wall clock, as a timestamp
    t = time.gmtime(local)
    start_of_day = local - (t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec)
    if t.tm_wday == 6 and t.tm_hour >= SEND_FROM_HOUR:
        sunday = start_of_day
    elif t.tm_wday == 0 and t.tm_hour < SEND_FROM_HOUR + CATCH_UP_HOURS - 24:
        sunday = start_of_day - DAY
    else:
        return None
    return time.strftime("%Y-%m-%d", time.gmtime(sunday))


def send_due(now: float = None) -> dict:
    """Sends this week's report to every confirmed parent who hasn't had it yet. Each parent is marked in
    the database BEFORE the mail goes (an atomic update), so a report is never sent twice, even if the
    server restarts in the middle."""
    now = now or time.time()
    week = _week_key(now)
    if not week:
        return {"window": False}
    parents._ready()
    with db._lock:
        due = [r[0] for r in db._conn.execute(
            "SELECT owner FROM parents WHERE status='active' AND (last_report IS NULL OR last_report < ?)",
            (now - 3 * DAY,)).fetchall()]
    sent = empty = failed = 0
    for owner in due:
        with db._lock:
            took = db._conn.execute("UPDATE parents SET last_report=? WHERE owner=? AND status='active' AND "
                                    "(last_report IS NULL OR last_report < ?)", (now, owner, now - 3 * DAY)).rowcount
            db._conn.commit()
        if not took:
            continue
        try:
            rep = build(owner, now)
        except Exception as exc:
            print("[parent report] build failed:", str(exc)[:200])
            failed += 1
            continue
        if not rep:
            empty += 1                    # nothing done this week: no mail
            continue
        p = parents._row(owner)
        res = parents._send(p["email"], rep["subject"], rep["html"])
        if res in ("sent",) or res.endswith(".eml"):
            remember(owner, rep["facts"])
            sent += 1
        else:
            failed += 1
            if res == "limit":            # the day's mail limit: the rest go tomorrow (still in the window)
                with db._lock:
                    db._conn.execute("UPDATE parents SET last_report=NULL WHERE owner=?", (owner,))
                    db._conn.commit()
                break
    out = {"window": True, "week": week, "due": len(due), "sent": sent, "empty": empty, "failed": failed}
    if due:
        print("[parent report]", out)
    return out


def loop():
    """The server's background thread: looks every 15 minutes."""
    while True:
        try:
            send_due()
        except Exception as exc:          # never take the site down
            print("[parent report] failed:", exc)
        time.sleep(15 * 60)
