"""The signals of the parents' weekly report: how the student works, read from their tries
(app/attempts.py) with plain rules, no AI. Like a car's fatigue alert: a signal is a sign, never a
diagnosis, and it is given only when there is enough data for it. The student never sees them.

detect(owner) -> [{"key", "strength", "facts"}]: the strongest first. The report (later) turns at
most 2 of them into pre-written advice for the parent.

Every threshold below is a first guess (marked GUESS), to be tuned on real students."""
import time

from app import attempts, chapters

DAY = 86400
WEEK = 7 * DAY

# ---- thresholds (GUESS: first values, not measured yet)
SESSION_GAP = 20 * 60        # a pause longer than this starts a new study session
TIRED_MINUTES = 45           # after this long in one session the student may be tired
LATE_FROM, LATE_TO = 23, 5   # 23:00-04:59 Romanian time counts as late
MIN_TIRED_SLIPS = 3          # calculation slips in tired moments before we say "fatigue"
FAST_SECS = {"short": 25, "full": 90}   # a wrong answer sent faster than this was rushed
MIN_RUSHED = 3
MIN_MISREAD = 2
GAP_MIN_TRIES, GAP_MAX_OK = 4, 0.4      # a chapter really missing: at least 4 tries, under 40% right
CRAM_MAX_DAYS, CRAM_SHARE, CRAM_MIN_TRIES = 2, 0.7, 12
SIM_MIN_ITEMS, SIM_MIN_TRIES, SIM_DROP = 5, 10, 0.25
QUIT_MIN, QUIT_SHARE = 3, 0.5
PROGRESS_MIN, PROGRESS_UP = 3, 0.25
MIN_WEEK_EXERCISES = 8       # fewer exercises in the week: no signal about how they work (too little data)


def _full(a) -> bool:
    return a["max"] > 1               # graded by barem steps / points, not a one-line answer


def _sessions(rows: list) -> list:
    """Group the tries into study sessions; each try gets its minute inside the session."""
    out, start, last = [], None, None
    for a in rows:
        if last is None or a["ts"] - last > SESSION_GAP:
            start = a["ts"] - a["secs"]
            out.append([])
        a["minute"] = (a["ts"] - start) / 60
        out[-1].append(a)
        last = a["ts"]
    return out


def _exercises(rows) -> list:
    """One row per exercise: solved if any try on it was right."""
    by = {}
    for a in rows:
        by[a["quiz_id"]] = by.get(a["quiz_id"], 0) or a["ok"]
    return [{"ok": v} for v in by.values()]


def _late(hour: int) -> bool:
    return hour >= LATE_FROM or hour < LATE_TO


def _rate(rows) -> float:
    return sum(r["ok"] for r in rows) / len(rows) if rows else 0.0


def detect(owner: str, now: float = None, lang: str = "ro") -> list:
    now = now or time.time()
    month = attempts.since(owner, now - 35 * DAY)
    week = [a for a in month if a["ts"] >= now - WEEK]
    practice = [a for a in week if a["mode"] == "quiz"]
    if not practice and not [a for a in week if a["mode"] == "sim"]:
        return []
    _sessions(practice)
    found = []
    enough = len({a["quiz_id"] for a in practice}) >= MIN_WEEK_EXERCISES

    # 1. fatigue: calculation slips when tired (late, or long into a session) on chapters they know
    known = {}
    for a in [x for x in month if x["mode"] == "quiz"]:
        known.setdefault(a["chapter"], []).append(a["ok"])
    tired = [a for a in practice if _late(a["hour"]) or a["minute"] >= TIRED_MINUTES]
    rested = [a for a in practice if a not in tired]
    slips = [a for a in tired if not a["ok"] and a["etype"] == "calcul"
             and _rate([{"ok": o} for o in known.get(a["chapter"], [])]) >= 0.5]
    # compared on the same chapters: a student who slips at any hour is not tired, just careless there
    chs = {a["chapter"] for a in slips}
    tired_same = [a for a in tired if a["chapter"] in chs]
    rested_same = [a for a in rested if a["chapter"] in chs]
    tired_rate = len(slips) / max(1, len(tired_same))
    rested_rate = sum(1 for a in rested_same if not a["ok"] and a["etype"] == "calcul") / max(1, len(rested_same))
    if enough and len(slips) >= MIN_TIRED_SLIPS and tired_rate >= 2 * rested_rate and tired_rate - rested_rate >= 0.15:
        late = sum(1 for a in slips if _late(a["hour"]))
        found.append({"key": "fatigue", "strength": 3, "facts": {
            "slips": len(slips), "late": late, "long": len(slips) - late,
            "hour": max(a["hour"] for a in slips) if late else None,
            "after_min": round(min(a["minute"] for a in slips)) if len(slips) > late else None}})

    # 2. rushing: wrong and very fast, then right on the next try of the same exercise
    by_q = {}
    for a in practice:
        by_q.setdefault(a["quiz_id"], []).append(a)
    rushed = 0
    for tries in by_q.values():
        for first, second in zip(tries, tries[1:]):
            if not first["ok"] and second["ok"] and first["secs"] < FAST_SECS["full" if _full(first) else "short"]:
                rushed += 1
    if enough and rushed >= MIN_RUSHED:
        found.append({"key": "rushing", "strength": 2, "facts": {"times": rushed}})

    # 3. misreading the statement
    misread = sum(1 for a in practice if a["etype"] == "enunt")
    if enough and misread >= MIN_MISREAD:
        found.append({"key": "misreading", "strength": 2, "facts": {"times": misread}})

    # 4. a chapter really missing: wrong at any hour, not by slips
    gaps = []
    for ch in {a["chapter"] for a in practice if a["chapter"]}:
        rows = [a for a in month if a["mode"] == "quiz" and a["chapter"] == ch]
        wrong = [a for a in rows if not a["ok"]]
        exercises = _exercises(rows)          # per exercise (solved in the end or not), not per try
        if len(exercises) >= GAP_MIN_TRIES and _rate(exercises) < GAP_MAX_OK and wrong:
            method = sum(1 for a in wrong if a["etype"] in ("metoda", "gol", "incomplet", "necunoscut"))
            rested_wrong = sum(1 for a in wrong if not _late(a["hour"]))
            if method / len(wrong) >= 0.6 and rested_wrong / len(wrong) >= 0.5:
                gaps.append((ch, len(exercises), _rate(exercises)))
    if enough and gaps:
        ch, n, r = min(gaps, key=lambda g: g[2])
        found.append({"key": "gap", "strength": 3, "facts": {
            "chapter": ch, "name": chapters.name(ch, lang), "exercises": n, "solved_pct": round(r * 100),
            "others": [chapters.name(g[0], lang) for g in gaps if g[0] != ch][:2]}})

    # 5. cramming: (almost) everything on one or two days
    days = {}
    for a in practice:
        d = time.strftime("%Y-%m-%d", time.gmtime(a["ts"] + 2 * 3600))
        days[d] = days.get(d, 0) + 1
    if len(practice) >= CRAM_MIN_TRIES and len(days) <= CRAM_MAX_DAYS and max(days.values()) / len(practice) >= CRAM_SHARE:
        found.append({"key": "cramming", "strength": 2, "facts": {"days": len(days), "tries": len(practice)}})

    # 6. exam nerves: much worse in mock exams than in practice on the same chapters
    sims = [a for a in month if a["mode"] == "sim"]
    if len(sims) >= SIM_MIN_ITEMS:
        chs = {a["chapter"] for a in sims}
        same = [a for a in month if a["mode"] == "quiz" and a["chapter"] in chs]
        if len(same) >= SIM_MIN_TRIES:
            p_quiz = sum(a["score"] for a in same) / max(1, sum(a["max"] for a in same))
            p_sim = sum(a["score"] for a in sims) / max(1, sum(a["max"] for a in sims))
            if p_quiz >= 0.6 and p_quiz - p_sim >= SIM_DROP:
                found.append({"key": "nerves", "strength": 2, "facts": {
                    "practice_pct": round(p_quiz * 100), "sim_pct": round(p_sim * 100)}})

    # 7. giving up: one wrong try, a try still left, and never again on that exercise
    firsts = [tries for tries in by_q.values() if not tries[0]["ok"] and tries[0]["left"] > 0]
    quit_ = [t for t in firsts if len(t) == 1 and now - t[0]["ts"] > 3600]
    if enough and len(quit_) >= QUIT_MIN and len(quit_) / len(firsts) >= QUIT_SHARE:
        found.append({"key": "quitting", "strength": 2, "facts": {"times": len(quit_), "of": len(firsts)}})

    # 8. progress: a chapter clearly better this week than before (or a long streak)
    older = [a for a in month if a["mode"] == "quiz" and a["ts"] < now - WEEK]
    best = None
    for ch in {a["chapter"] for a in practice if a["chapter"]}:
        new = _exercises([a for a in practice if a["chapter"] == ch])
        old = _exercises([a for a in older if a["chapter"] == ch])
        if len(new) >= PROGRESS_MIN and len(old) >= PROGRESS_MIN and _rate(new) - _rate(old) >= PROGRESS_UP:
            gain = _rate(new) - _rate(old)
            if not best or gain > best[1]:
                best = (ch, gain, _rate(old), _rate(new))
    from app import mission
    st = (mission.state(owner, "").get("streak") or {}) if owner else {}
    alive = st.get("last", "") >= time.strftime("%Y-%m-%d", time.gmtime(now - DAY + 2 * 3600))
    streak = st.get("n", 0) if alive else 0
    if best:
        found.append({"key": "progress", "strength": 1, "facts": {
            "chapter": best[0], "name": chapters.name(best[0], lang),
            "from_pct": round(best[2] * 100), "to_pct": round(best[3] * 100), "streak": streak}})
    elif streak >= 5:
        found.append({"key": "progress", "strength": 1, "facts": {"streak": streak}})

    return sorted(found, key=lambda s: -s["strength"])
