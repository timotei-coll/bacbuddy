"""The problem of the day (static/daily.js), for Math and for Computer Science.

Both are written by the AI from the Baccalaureate SYLLABUS (a chapter and one of its topics, below), not
taken from past papers, and a second AI solves them again: a problem is given only when the two
final answers agree.
- For everyone: one a day per subject and language, the same for every student, with a short final
  answer. The chapter comes by rotation (the frequent ones more often), then a topic of it.
- Personal (Profesor mode, the future Pro): one a day per student and subject, from their weakest
  chapter, solved IN FULL like at the exam, with its own barem (steps and points, also written by
  the AI); the student's solution is graded on it step by step, as at the Baccalaureate (grader.grade_steps).
  At most PERSONAL_BUDGET_USD a month for the whole site.
Made at the first request of the day, in the background (the page waits); the next day's is made
ahead after 20:00. Kept in the `daily` table for 3 days.
"""
import datetime
import hashlib
import os
import random
import re
import threading
import time

from app import chapters, db, llm, tutor
from app import quiz as Q

PERSONAL_BUDGET_USD = float(os.getenv("DAILY_PERSONAL_BUDGET_USD", "5"))
SUBJECTS = ("matematica", "informatica")
TRIES = 5                          # tries on a problem of the day; the answer opens only after 5 misses
RETRY_AFTER = 600                  # a day whose problem could not be made is tried again after 10 min

# the syllabus: chapters of the Baccalaureate (M_mate-info; Informatică C/C++) and the topics in each
TOPICS = {
    "m_numere": ["puteri și radicali", "logaritmi și proprietățile lor", "partea întreagă și partea fracționară", "modulul unui număr real", "media aritmetică și geometrică"],
    "m_complexe": ["forma algebrică, conjugatul și modulul", "ecuații în mulțimea numerelor complexe", "puteri ale lui i", "forma trigonometrică"],
    "m_progresii": ["progresii aritmetice: termen general și sumă", "progresii geometrice: termen general și sumă", "termeni în progresie, condiții"],
    "m_functii": ["funcția de gradul al II-lea: vârf, semn, intersecții", "monotonie și injectivitate", "compunerea funcțiilor", "funcții inversabile", "imaginea unei funcții"],
    "m_ecuatii": ["ecuații exponențiale", "ecuații logaritmice", "ecuații iraționale", "inecuații exponențiale și logaritmice"],
    "m_combinatorica": ["permutări, aranjamente, combinări", "binomul lui Newton", "probabilitatea unui eveniment", "numărarea submulțimilor cu o proprietate"],
    "m_vectori": ["vectori: coliniaritate și produs scalar", "ecuația dreptei", "distanța dintre două puncte și aria triunghiului", "paralelism și perpendicularitate"],
    "m_trigonometrie": ["valori ale funcțiilor trigonometrice", "teorema sinusurilor și a cosinusului", "aria triunghiului cu sinus", "formule trigonometrice"],
    "m_matrice": ["operații cu matrice", "determinanți de ordin 2 și 3", "matrice inversabile", "sisteme liniare (Cramer)", "puteri ale unei matrice"],
    "m_legi": ["proprietăți ale unei legi de compoziție", "elementul neutru și elementele simetrizabile", "ecuații cu o lege de compoziție", "legi de forma x*y = axy+bx+by+c"],
    "m_polinoame": ["împărțirea cu rest a polinoamelor", "relațiile lui Viète", "rădăcini și divizibilitate", "polinoame cu coeficienți în Z_n"],
    "m_derivate": ["limite de funcții", "derivata și tangenta la grafic", "monotonie și puncte de extrem", "asimptote", "convexitate"],
    "m_integrale": ["primitive", "integrala definită și formula Leibniz-Newton", "integrarea prin părți", "aria unei suprafețe plane", "volumul unui corp de rotație"],
    "i_expresii": ["valoarea unei expresii C/C++ cu operatori aritmetici și logici", "operatorii / și % pe numere întregi", "expresii care testează o condiție"],
    "i_algoritmi": ["urmărirea unui algoritm în pseudocod: ce se afișează", "valori de intrare pentru care se obține un rezultat dat", "structuri repetitive cu cifrele unui număr"],
    "i_subprograme": ["ce returnează un subprogram recursiv", "apeluri și parametri transmiși prin valoare și prin referință", "numărul de apeluri ale unei funcții recursive"],
    "i_backtracking": ["generarea submulțimilor, aranjamentelor și combinărilor", "a câta soluție generată", "numărul de soluții"],
    "i_grafuri": ["grade, lanțuri și cicluri în grafuri neorientate", "componente conexe", "grafuri orientate: grad interior și exterior", "numărul de muchii pentru o proprietate"],
    "i_arbori": ["vectorul de tați", "rădăcina, frunzele și nivelurile unui arbore", "lanțuri între noduri în arbore"],
    "i_structuri": ["accesarea câmpurilor unei structuri", "tablouri de structuri"],
    "i_matrice": ["parcurgerea matricelor pe linii și coloane", "diagonalele unei matrice pătratice", "elementele unei matrice construite după o regulă"],
    "i_siruri": ["funcții pentru șiruri de caractere (strlen, strcpy, strcat, strchr)", "transformarea literelor și cifrelor", "ce afișează o secvență cu șiruri"],
    "i_eficienta": ["numărul de pași ai unui algoritm", "căutarea binară", "frecvențe de apariție ale valorilor"],
}

GEN_PROMPT = """Never shorten the exam's name to "Bac" (nor "BAC", "Bacul"): write "Bacalaureat" in Romanian, "Baccalaureate" in English.
You write ORIGINAL practice exercises for the Romanian Baccalaureate ({subject_name}), \
from the official syllabus. Do NOT copy or adapt an exercise from a past paper: invent a new one.
Chapter: {chapter}. Topic: {topic}.
Write ONE exercise in {language}, at the level of the Baccalaureate ({level}). {kind_rule}
Math in LaTeX ($...$); code or pseudocode in a ``` block. Then solve it yourself carefully.
Reply with JSON only:
{{"problem": "...", "options": {{}}, "answer": "<the short exact final answer>", \
"hint": "<one sentence that points to the method, no answer>", \
"solution": "<the worked solution, short steps, Markdown + LaTeX>"{barem_field}}}"""

ANSWER_RULE = ("It must have ONE short, exact final answer (a number, an expression, a set, or the exact values "
               "printed). Leave \"options\" empty.")
CHOICE_RULE = ("Make it multiple choice: 4 options a, b, c, d in \"options\", exactly one right, and the "
               "letter as the answer.")
FULL_RULE = ("ONE question only (no a), b), c) sub-points). "
             "It is solved IN FULL, with a written solution (like Subiectul al III-lea), and still "
             "ends with ONE short, exact final result for \"answer\". Leave \"options\" empty. Also write its "
             "barem as at the Baccalaureate: 3 to 5 steps whose points add up to {points}, each step the milestone a "
             "student must reach (the formula or result of that step).")
BAREM_FIELD = ', "barem": [{{"points": <whole number>, "ro": "<the step, in Romanian>", "en": "<the same step, in English>"}}]'

_busy = set()
_failed = {}
_lock = threading.Lock()


def _today(offset: int = 0) -> str:
    return (datetime.date.today() + datetime.timedelta(days=offset)).isoformat()


def _rotation(subject: str) -> list:
    """The chapters in turn: each as many times as it has official items (+3, so that every
    chapter of the syllabus comes), spread by a fixed shuffle, never twice in a row."""
    counts = {k: 3 for k in TOPICS if k[0] == subject[0]}
    for b in tutor._base_items(subject, ""):
        ch = Q.chapter_of(b)
        if ch in counts:
            counts[ch] += 1
    turns = sorted(((ch, i) for ch, n in sorted(counts.items()) for i in range(n)),
                   key=lambda t: hashlib.md5(f"{t[0]}#{t[1]}".encode()).hexdigest())
    turns = [ch for ch, _ in turns]
    out = []
    while turns:
        k = next((i for i, ch in enumerate(turns) if not out or ch != out[-1]), 0)
        out.append(turns.pop(k))
    return out


_ROT = {}


def chapter_for(day: str, subject: str) -> str:
    rot = _ROT.get(subject) or _ROT.setdefault(subject, _rotation(subject))
    return rot[datetime.date.fromisoformat(day).toordinal() % len(rot)] if rot else ""


def generate(subject: str, chapter: str, lang: str, full: bool, seed: str):
    """An original exercise on one topic of the chapter, checked by a second AI (3 tries, 5 for a hard one)."""
    topics = TOPICS.get(chapter) or [chapters.name(chapter, "ro")]
    rnd = random.Random(seed)
    language = "English" if lang == "en" else "Romanian"
    for _ in range(5 if full else 3):        # a hard problem is more often wrong: the checker throws it away
        topic = rnd.choice(topics)
        choice = False                       # the general one: always a short written answer, no options
        points = rnd.choice([10, 15]) if full else 0
        try:
          raw = llm.chat([{"role": "user", "content": GEN_PROMPT.format(
            subject_name="Mathematics M_mate-info" if subject == "matematica" else "Computer Science C/C++",
            chapter=chapters.name(chapter, "ro"), topic=topic, language=language,
            level=("Subiectul al III-lea, a harder problem that needs at least 3 linked steps of reasoning "
                   "(not a one-formula exercise)") if full else
                  "Subiectul I, a short item solved in 2-3 minutes, with a short answer",
            kind_rule=FULL_RULE.format(points=points) if full else (CHOICE_RULE if choice else ANSWER_RULE),
            barem_field=BAREM_FIELD if full else "")}],
            temperature=0.8, max_tokens=6000, model=tutor.GEN_MODEL, think="low", fast=True)
        except llm.LLMError as exc:          # one slow or failed try: the next one
            print("[daily gen]", exc)
            continue
        ex = tutor._json(raw)
        problem, answer = str(ex.get("problem", "")).strip(), str(ex.get("answer", "")).strip()
        options = ex.get("options") if isinstance(ex.get("options"), dict) else {}
        options = {str(k).strip(" .)").lower()[:1]: str(v) for k, v in options.items() if str(k).strip()} if choice else {}
        if not problem or not answer or (choice and len(options) < 3):
            continue
        barem = []
        if full:
            try:
                barem = [{"points": int(s["points"]), "ro": str(s["ro"])[:400], "en": str(s.get("en") or s["ro"])[:400]}
                         for s in ex.get("barem") or []]
            except (KeyError, TypeError, ValueError):
                barem = []
            if not (2 <= len(barem) <= 5) or sum(s["points"] for s in barem) != points or min(s["points"] for s in barem) < 1:
                continue
        their = ""
        try:
            solved = llm.chat([{"role": "user", "content": tutor.SOLVE_PROMPT.format(   # found by the evals (g01)
                subject_name="Mathematics M_mate-info" if subject == "matematica" else "Computer Science C/C++",
                problem=problem[:3000], options="\n".join(f"{k}. {v}" for k, v in options.items()),
                letter=": the letter of the right option" if options else "")}], temperature=0.0, max_tokens=6000,
                fast=True, think="low")
            found = re.findall(r'"answer"\s*:\s*"((?:[^"\\]|\\.)*)"', solved or "")
            their = found[-1].replace("\\\\", "\\") if found else ""
            same = bool(their) and tutor._same(problem, answer, their, options, lang)
        except llm.LLMError as exc:
            print("[daily check]", exc)
            same = False
        if not same:
            print("[daily] rejected: %r vs %r" % (answer[:60], their[:60]))
            continue
        return {"subject": subject, "chapter": chapter, "topic": topic, "problem": problem, "answer": answer,
                "options": options, "hint": str(ex.get("hint", "")), "solution": str(ex.get("solution", "")),
                "barem": barem, "points": points}
    return None


def _make(day: str, subject: str, lang: str, owner: str = "", chapter: str = ""):
    key = (day, subject, lang, owner)
    try:
        chapter = chapter or chapter_for(day, subject)
        before = llm.spent()
        ex = None
        try:
            ex = generate(subject, chapter, lang, bool(owner), f"{day}{subject}{lang}{owner}")
            if not ex and owner:     # no hard problem passed the check: a short one on the same weak chapter
                ex = generate(subject, chapter, lang, False, f"{day}{subject}{lang}{owner}short")
        except llm.LLMError as exc:
            print("[daily]", exc)
        db.letter_spend(("personal-" if owner else "daily-") + time.strftime("%Y-%m"), llm.spent() - before)
        if ex:
            db.daily_put(day, subject, lang, owner, ex)
        else:
            _failed[key] = time.time()
    finally:
        with _lock:
            _busy.discard(key)


def _start(day, subject, lang, owner="", chapter="") -> str:
    """'busy' (being made now), 'later' (failed a moment ago) or 'started'."""
    key = (day, subject, lang, owner)
    with _lock:
        if key in _busy:
            return "busy"
        if time.time() - _failed.get(key, 0) < RETRY_AFTER:
            return "later"
        _busy.add(key)
    threading.Thread(target=_make, args=(day, subject, lang, owner, chapter), daemon=True, name="daily").start()
    return "started"


def _get(day, subject, lang, owner=""):
    """The stored problem; one made the old way (before the syllabus topics) counts as missing."""
    data = db.daily_get(day, subject, lang, owner)
    return data if data and data.get("topic") else None


def _card(data, subject: str, lang: str, personal: bool, chapter: str = "") -> dict:
    ch = (data or {}).get("chapter") or chapter
    return {"ready": bool(data), "subject": subject, "chapter": chapters.name(ch, lang) if ch else "",
            "personal": personal, "points": (data or {}).get("points") or None}


def peek(subject: str, lang: str, owner: str = "", personal: bool = False) -> dict:
    """What the cards show; starts making the problem when it is not there yet."""
    if subject not in SUBJECTS:
        return {"error": "subject"}
    day = _today()
    if not personal:
        data = _get(day, subject, lang)
        out = _card(data, subject, lang, False, chapter_for(day, subject))
        if not data and _start(day, subject, lang) == "later":
            out["later"] = True                       # it failed a moment ago: tried again in a few minutes
        if time.localtime().tm_hour >= 20 and not _get(_today(1), subject, lang):
            _start(_today(1), subject, lang)
        return out
    if not owner:
        return {"error": "no_owner", "personal": True}
    data = _get(day, subject, lang, owner)
    if data:
        return _card(data, subject, lang, True)
    prof = tutor.profile(owner, lang)
    weak = [c for c in prof["chapters"] if c["subject"] == subject and c["n"] >= 2 and c["avg"] < 0.9]
    if not weak:
        return {"error": "no_data", "personal": True, "subject": subject}
    chapter = weak[0]["key"]
    if db.letter_spend("personal-" + time.strftime("%Y-%m")) >= PERSONAL_BUDGET_USD:
        return {"error": "budget", "personal": True, "subject": subject}
    out = _card(None, subject, lang, True, chapter)
    if _start(day, subject, lang, owner, chapter) == "later":
        out["later"] = True
    return out


def open_quiz(subject: str, lang: str, owner: str = "", personal: bool = False) -> dict:
    """The problem as a fresh quiz, shown in the problem-of-the-day screen."""
    if subject not in SUBJECTS or (personal and not owner):
        return {"error": "subject"}
    data = _get(_today(), subject, lang, owner if personal else "")
    if not data:
        return {"error": "not_ready"}
    label = ("Problema ta" if lang == "ro" else "Your problem") if personal else ("Problema zilei" if lang == "ro" else "Problem of the day")
    label += " · " + chapters.name(data["chapter"], lang)
    if personal and data.get("barem"):
        out = _open_full(data, lang, label)
    else:
        out = tutor.open_exercise({**data, "base": "daily", "base_item": ""}, lang, label, TRIES)
    out["daily"] = "personal" if personal else "all"
    out["topic"] = data.get("topic", "")
    return out


def _open_full(data: dict, lang: str, label: str) -> dict:
    """A personal problem solved in full and graded on its own barem, like at the Baccalaureate."""
    note = ("\n\n_Problemă creată de Profesor (AI) din programa de Bacalaureat și verificată de un al doilea AI. "
            "Baremul e scris tot de AI, după regulile de la Bacalaureat._" if lang == "ro" else
            "\n\n_Problem made by the Tutor (AI) from the Baccalaureate syllabus and checked by a second AI. "
            "The grading scheme is written by the AI too, following the Baccalaureate rules._")
    steps_txt = "\n".join(f"- {s[lang]} (**{s['points']}p**)" for s in data["barem"])
    sol = (f"**{'Barem' if lang == 'ro' else 'Grading scheme'} ({data['points']}p):**\n{steps_txt}\n\n"
           f"**{'Rezolvare' if lang == 'ro' else 'Solution'}:**\n{data.get('solution', '')}" + note)
    quiz_id = Q._remember({
        "expected": data["answer"], "check": "", "options": {}, "ordered": False, "problem": data["problem"],
        "problem_ro": data["problem"], "hint": data.get("hint", ""), "ai_hint": None,
        "problem_id": "daily:" + data["chapter"], "graded": True, "barem_steps": data["barem"],
        "max_points": data["points"], "attempts": 0, "misses": 0, "best": 0,
        "ref": {"subject": data["subject"], "item": ""}, "lang": lang, "label": label, "chapter": data["chapter"],
        "subject": data["subject"], "generated": True, "gen_solution": sol, "limit": TRIES, "unlock_after": TRIES,
        "kind": "redactare"})
    return {"quiz_id": quiz_id, "exercise_key": "", "problem": data["problem"] + note, "hint": "", "checkable": False,
            "graded": True, "kind": "redactare", "hint_after": Q.HINT_AFTER, "max_points": data["points"], "originals": {},
            "source": None, "quiz_ref": {}, "generated": True, "chapter": chapters.name(data["chapter"], lang), "label": label}
