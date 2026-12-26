"""Quiz me: practice problems from official Baccalaureate papers, answer checking against the official
grading scheme (barem), and the official solution.

Flow:
1. problems come ONLY from a verified bank (app/quiz_bank.json): every statement was transcribed
   by hand from the official PDF (formulas in LaTeX, code in code blocks) and every expected
   answer was taken from the official barem and re-checked (computed or simulated). Raw PDF text
   scrambles matrices, systems and fractions, so problems are never generated from it on the fly.
2. the expected answer stays on the server; the student's answer is checked in layers:
   multiple-choice letter (or the text of an option), exact match after normalization, then an
   AI equivalence check (1/2 == 0.5, {3,1} == {1,3})
"""
import hashlib
import json
import random
import re
import threading
import time
import uuid
from pathlib import Path

from app import chapters, grader, info_ii, judge, llm, program_check
from app.pseudo_en import problem_text as _en_pseudocode
from app.rag import EXAM_PAGES, INDEX, NOT_FOUND, SYSTEM_PROMPT, _format_sources, _public_source, cite_pages
from app.text_utils import strip_diacritics

# ---------------------------------------------------------------- exercise selection

_EXERCISE_START = re.compile(r"\n(?=\s*(?:\d{1,2}\s*p\s*)?\d{1,2}\.\s)")
# verbs that ask for a result we can check (diacritics removed, lowercase)
_ASKS_FOR_ANSWER = re.compile(
    r"\b(calcula|determina|rezolva|afla|gasi|indica|care (este|sunt)|cate |cati |"
    r"scrieti (valoarea|valorile|numarul|cel |cea |ce se afiseaza|sirul|toate))")


def split_exercises(text: str) -> list:
    """Cut an exam page into separate numbered exercises."""
    text = re.sub(r"(?im)^\s*SUBIECTUL.*$", "", text)   # drop section headers
    parts = [p.strip() for p in _EXERCISE_START.split("\n" + text) if p.strip()]
    return [p for p in parts if 60 <= len(p) <= 1500
            and re.match(r"(?:\d{1,2}\s*p\s*)?\d{1,2}\.\s", p)]


# tasks that ask the student to WRITE code / an algorithm have no single final answer
_WRITE_CODE = re.compile(
    r"(scrieti (definitia|un program|programul|un subprogram|subprogramul|algoritmul|pseudocodul|"
    r"un algoritm)|subprogramul \w+ are|proiectati|descrieti in limbaj|fisierul \w+\.(txt|in|out))")


# explicit "give a result" requests; if present, the AI can pick that sub-question even when
# another sub-question of the same exercise asks for a program
_CLEAR_RESULT = re.compile(
    r"\b(calculati|determinati|rezolvati|indicati|scrieti (valoarea|valorile|numarul|ce se afiseaza))")


def answerable(exercise: str) -> bool:
    t = strip_diacritics(exercise.lower())
    if _CLEAR_RESULT.search(t):
        return True
    return bool(_ASKS_FOR_ANSWER.search(t)) and not _WRITE_CODE.search(t)


# ---------------------------------------------------------------- quiz generation

QUIZ_PROMPT = """You are BacBuddy. Below is ONE exercise from an official Romanian Baccalaureate \
exam paper ({label}) and excerpts from the OFFICIAL GRADING SCHEME (barem) of the same exam.

Your job:
1. Choose ONE sub-question that asks the student to compute, determine, solve or choose something \
with a short FINAL ANSWER (a number, an expression, a set of values, or a multiple-choice letter). \
Do NOT choose "Arătați că" / "Demonstrați" sub-questions or "write a program" tasks.
2. Present it as a single practice problem: keep the shared statement + only that sub-question. \
Keep multiple-choice options (a. b. c. d.) intact. Copy faithfully; only tidy formatting. Rewrite \
scrambled formulas in clear LaTeX between $...$ only when the meaning is unambiguous.
3. Give one short hint (without solving it).
4. Read the expected FINAL ANSWER for that sub-question from the grading scheme. If the grading \
scheme excerpts don't clearly contain it, write NONE. Never compute it yourself.

Output format exactly:
PROBLEM: <the problem>
HINT: <one short hint>
ANSWER: <final answer only, e.g. x=3 or {{1,2}} or b or NONE>

Write PROBLEM and HINT in {language}.

EXERCISE:
{exercise}

GRADING SCHEME EXCERPTS:
{barem}"""

_store = {}                 # quiz_id -> data (expected answer never leaves the server)
_store_lock = threading.Lock()
STORE_TTL = 6 * 3600          # an exam simulation lasts up to 3 h + the photos
STORE_MAX = 5000


def _remember(data: dict) -> str:
    quiz_id = uuid.uuid4().hex
    now = time.time()
    with _store_lock:
        if len(_store) > STORE_MAX:
            for key in [k for k, v in _store.items() if now - v["created"] > STORE_TTL]:
                _store.pop(key, None)
        _store[quiz_id] = {**data, "created": now, "answered": False}
    return quiz_id


def _parse(raw: str) -> dict:
    raw = raw.replace("**", "")
    out = {}
    for key, nxt in (("PROBLEM", "HINT"), ("HINT", "ANSWER"), ("ANSWER", None)):
        pattern = rf"{key}:\s*(.*?)\s*(?={nxt}:|$)" if nxt else rf"{key}:\s*(.*)"
        m = re.search(pattern, raw, flags=re.DOTALL | re.IGNORECASE)
        out[key.lower()] = m.group(1).strip() if m else ""
    answer = out["answer"].splitlines()[0].strip() if out["answer"] else ""
    out["answer"] = "" if answer.upper().startswith("NONE") else answer.strip(" .$")
    return out


def exercise_key(exercise: str) -> str:
    """Stable id of an exercise text (the same exercise in two papers gets the same id)."""
    norm = re.sub(r"\s+", " ", strip_diacritics(exercise.lower())).strip()
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------- verified problem bank

BANK_FILE = Path(__file__).with_name("quiz_bank.json")


def _load_bank() -> list:
    try:
        bank = json.loads(BANK_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    ok = []
    for item in bank:
        # a problem is shown only if it is complete and its expected answer is known
        if not (item.get("id") and item.get("answer") and item.get("problem", {}).get("ro")
                and item.get("problem", {}).get("en")):
            continue
        if item.get("options") and item["answer"] not in item["options"]:
            continue
        ok.append(item)
    return ok


def _proof_items() -> list:
    """'Arătați că' items: no short final answer, graded only from a full written solution."""
    have = {b["id"] for b in BANK}
    out = []
    for pid, p in grader.PROBLEMS.items():
        d = p.get("problem_data")
        if pid in have or not d or not (d.get("problem", {}).get("ro") and d.get("problem", {}).get("en")):
            continue
        out.append({"id": pid, "ref": p["ref"], "subject": d["subject"], "file": d["file"], "page": d["page"],
                    "item": d["item"], "problem": d["problem"], "hint": d["hint"], "answer": ""})
    return out


PROGRAMS_FILE = Path(__file__).with_name("programs.json")


def _program_items() -> list:
    """'Write the C/C++ program' items (app/programs.json): checked by compiling and running tests."""
    try:
        items = json.loads(PROGRAMS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [dict(it, answer="") for it in items if it.get("tests") and it.get("problem", {}).get("en")]


BANK = _load_bank()
BANK += _proof_items()
BANK += _program_items()
BANK += info_ii.bank_items()       # II.1.b, II.2, II.3 with a final answer: checked by running / comparing
BANK += info_ii.pseudo_items()     # II.1.d: written in pseudocode, run on tests here
PROGRAMS = {b["id"]: b for b in BANK if b.get("kind") == "program"}
_PAGES = {(p["file"], p["page"]): p for p in EXAM_PAGES}
CROPS_DIR = Path(__file__).resolve().parent.parent / "index" / "crops"
MAX_ATTEMPTS = 2            # full-solution attempts per problem: after the first miss a hint, after the second the answer
GOOD_ENOUGH = 0.7           # a solution with the right final result and at least 70% of the points counts as solved
MAX_RUNS = 2                # program runs per problem (a run that does not compile is not counted)
HINT_AFTER = 1              # the (AI) hint can be asked for after the first wrong attempt
SOLUTION_AFTER = 2          # the official barem opens after 2 wrong attempts, or once it is solved
ANSWER_TRIES = {"grila": 2, "raspuns": 2}   # tries for a multiple-choice / final-answer item


def in_simulation(quiz: dict) -> bool:
    """True for an exercise of an exam simulation that is still running: it is graded only at the end."""
    return bool(quiz.get("sim")) and not quiz.get("sim_done")


def _progress(quiz: dict) -> dict:
    """What the student may open now, the same for every kind of item: the hint after the first
    miss, the official barem after two misses (or no tries left) or once it is solved."""
    left = quiz.get("limit", MAX_ATTEMPTS) - quiz["attempts"]
    solved = bool(quiz.get("solved"))
    return {"attempt": quiz["attempts"], "attempts_left": max(0, left), "misses": quiz["misses"],
            "solved": solved, "hint_unlocked": quiz["misses"] >= HINT_AFTER and not quiz.get("solution_seen"),
            "hint_used": bool(quiz.get("hint_used")),
            "solution_unlocked": (solved or quiz["misses"] >= quiz.get("unlock_after", SOLUTION_AFTER) or left <= 0
                                  or bool(quiz.get("sim_done")))
                                 and not in_simulation(quiz),
            # after the official solution was opened, answers are still checked but give no points
            "practice": bool(quiz.get("solution_seen"))}


def _originals(problem_id: str, lang: str = "ro") -> dict:
    """URLs of the images cut from the official PDFs (exact formulas), if they exist; in English
    the same cut of the English copy (<item>_barem.en.png), else the Romanian original."""
    p = grader.PROBLEMS.get(problem_id)
    if not p:
        return {}
    _, session, item = p["ref"].split("/")
    group = ".".join(item.split(".")[:2])
    names = {"subiect": f"{item}_subiect.png", "barem": f"{item}_barem.png"}
    if item.count(".") == 2:
        names["enunt"] = f"{group}_enunt.png"
    out = {}
    for k, n in names.items():
        en = n.replace(".png", ".en.png")
        if lang == "en" and (CROPS_DIR / session / en).exists():
            out[k] = f"/crops/{session}/{en}"
        elif (CROPS_DIR / session / n).exists():
            out[k] = f"/crops/{session}/{n}"
    return out


def _page_for(item: dict) -> dict:
    page = _PAGES.get((item["file"], item["page"]))
    if page:
        return page
    m = re.match(r"(?:\d+_)?(\d{4})_(.+)_subiect\.pdf$", item["file"].split("/")[-1])
    year, session = (int(m.group(1)), m.group(2)) if m else (None, "")
    name = "Matematică" if item["subject"] == "matematica" else "Informatică"
    return {"file": item["file"], "page": item["page"], "subject": item["subject"], "year": year,
            "session": session, "doc_type": "subiect", "text": "",
            "label": f"Subiect {name}, {year}, {session.replace('_', ' ')}"}


_SESSIONS = None


def session_labels() -> list:
    """Every exam session with problems on the site, as its label ("Subiect Matematică, 2024, august")."""
    global _SESSIONS
    if _SESSIONS is None:
        _SESSIONS = sorted({_page_for(b)["label"] for b in BANK})
    return _SESSIONS


def chapter_of(item: dict) -> str:
    return chapters.of(item["subject"], item.get("item", ""), item["problem"]["ro"])


def new_quiz(subject=None, lang: str = "ro", seen=None, item_id: str = "", chapter: str = "") -> dict:
    """Opens one exercise: a random one not seen yet, or item_id (used by the exam simulation),
    optionally from one chapter of the syllabus (asked for by the AI tutor)."""
    lang = "en" if lang == "en" else "ro"
    pool = [b for b in BANK if not subject or b["subject"] == subject]
    if chapter:
        pool = [b for b in pool if chapter_of(b) == chapter] or pool
    if not pool:
        return {"error": "no_subjects"}
    seen = set(seen or [])
    fresh = [b for b in pool if b["id"] not in seen]
    item = next((b for b in BANK if b["id"] == item_id), None) or random.choice(fresh or pool)
    page = _page_for(item)
    if item.get("kind") == "program":
        return _new_program(item, page, lang, fresh)
    ref = {"subject": page["subject"], "year": page["year"], "session": page["session"],
           "item": item.get("item", ""), "problem": item["problem"]["ro"][:600]}
    # items with official barem steps (and no multiple-choice options) are answered with a full
    # written solution, graded step by step; their hint opens only after a few tries
    graded = grader.has_steps(item["id"]) and not item.get("options")
    quiz_id = _remember({"expected": item.get("answer_en", item["answer"]) if lang == "en" else item["answer"],
                         "check": item.get("check", ""), "options": item.get("options") or {},
                         "ordered": bool(item.get("ordered")), "problem": item["problem"][lang],
                         "problem_ro": item["problem"]["ro"], "hint": item["hint"][lang],
                         "problem_id": item["id"], "graded": graded, "attempts": 0, "misses": 0,
                         "best": 0, "ref": ref, "lang": lang,
                         # for the student's score history (shown as e.g. "Matematică, 2024, august · II.2.c")
                         "label": f"{page['label'].replace('Subiect ', '')} · {item.get('item', '')}".strip(" ·"),
                         "chapter": chapters.of(item["subject"], item.get("item", ""), item["problem"]["ro"]),
                         "subject": item["subject"], "limit": MAX_ATTEMPTS if graded else ANSWER_TRIES["grila" if item.get("options") else "raspuns"],
                         "kind": "grila" if item.get("options") else ("redactare" if graded else "raspuns")})
    return {
        "quiz_id": quiz_id,
        "exercise_key": item["id"],
        "remaining": max(0, len(fresh) - 1),
        "problem": _shown(item, lang),
        "hint": "",                       # asked for after the first wrong attempt (POST /api/quiz/hint)
        "checkable": bool(item["answer"]) and not graded,
        "graded": graded,
        # grila = pick an option; raspuns = final answer only; redactare = full solution, graded on steps
        "kind": "grila" if item.get("options") else ("redactare" if graded else "raspuns"),
        "hint_after": HINT_AFTER,
        "max_points": grader.PROBLEMS[item["id"]]["points"] if graded else None,
        "originals": _originals(item["id"], lang) if graded else {},
        "source": _public_source(1, page),
        "quiz_ref": ref,
    }


def _shown(item: dict, lang: str) -> str:
    """The statement as shown: in English, the pseudocode is in English too (read, while, if...)."""
    text = item["problem"][lang]
    return _en_pseudocode(text) if lang == "en" and item["subject"] == "informatica" else text


def _new_program(item: dict, page: dict, lang: str, fresh: list) -> dict:
    ref = {"subject": page["subject"], "year": page["year"], "session": page["session"],
           "problem": item["problem"]["ro"][:600], "item": item.get("item", "")}
    # the tests stay in PROGRAMS (a big generated one is ~0.5 MB): the open problem keeps only the id
    quiz_id = _remember({"expected": "", "options": {}, "problem": _shown(item, lang), "problem_ro": item["problem"]["ro"],
                         "hint": item["hint"][lang], "problem_id": item["id"], "graded": False, "program": True,
                         "attempts": 0, "misses": 0, "best": 0, "best_score": 0, "ref": ref, "lang": lang, "limit": MAX_RUNS,
                         "label": f"{page['label'].replace('Subiect ', '')} · {item.get('item', '')}".strip(" ·"),
                         "chapter": chapters.of(item["subject"], item.get("item", ""), item["problem"]["ro"]),
                         "subject": item["subject"], "kind": "program"})
    return {
        "quiz_id": quiz_id, "exercise_key": item["id"], "remaining": max(0, len(fresh) - 1),
        "problem": _shown(item, lang), "hint": "", "checkable": False, "graded": False, "kind": "program",
        "hint_after": HINT_AFTER, "max_points": sum(r[2] for r in item.get("rubric", [])) or None, "originals": {},
        "tests": len(item["tests"]), "max_runs": MAX_RUNS, "judge": judge.available(), "source": _public_source(1, page),
        "quiz_ref": ref,
        # how the answer is written: a whole program, or only the subprogram (we add the main);
        # with a file, the tests are put in / read from it
        "mode": item.get("mode", "program"), "func": item.get("func", ""), "infile": item.get("infile", ""),
        "outfile": item.get("outfile", ""), "item": item.get("item", ""),
        "starter": (item.get("starter") or {}).get(lang, ""), "judge": judge.available() or item.get("mode") == "pseudo",
    }


def run_program(quiz_id: str, source: str) -> dict:
    """Compile and run the student's program on the item's tests (in the judge, never in the app),
    then estimate its barem points."""
    with _store_lock:
        quiz = _store.get(quiz_id)
        if quiz is None:
            return {"error": "expired"}
        if not quiz.get("program"):
            return {"error": "not_program"}
        if in_simulation(quiz):
            return {"error": "in_simulation"}
        if quiz["attempts"] >= MAX_RUNS:
            return {"error": "too_many_attempts"}
        quiz["attempts"] += 1
    item = PROGRAMS[quiz["problem_id"]]
    if item.get("mode") == "pseudo":
        result = info_ii.run_pseudo(item, str(source or "")[:20000]) if str(source or "").strip() else {"error": "empty"}
    else:
        result = None
    try:
        result = result or judge.run_tests(program_check.source_for(item, str(source or "")), item["tests"], item.get("time", 1.0),
                                 item.get("infile", ""), item.get("outfile", ""), item.get("compare", "tokens"))
    except judge.JudgeError:
        result = {"error": "judge_failed"}
    with _store_lock:
        if "error" in result:
            quiz["attempts"] -= 1         # not the student's fault: the run doesn't count
            return result
        if not result.get("compiled"):
            quiz["attempts"] -= 1         # a compile error is shown, but it doesn't use up a try
            quiz["last"] = str(source)[:3000]
            result.update(_progress(quiz), stage="compile", full=False, first_full=False)
            return result
        if item.get("rubric") and not result.get("pseudo"):
            result["rubric"] = program_check.rubric(item, str(source), result)
            if item.get("mode") == "function" and not result["compiled"]:
                result["missing_func"] = "" if re.search(r"\b" + re.escape(item["func"]) + r"\s*\(", str(source)) else item["func"]
        rb = result.get("rubric")
        # solved = full barem points when the item has a barem (all tests passing is not enough:
        # e.g. the given algorithm copied unchanged, or a solution that breaks a requirement)
        full = bool(result["compiled"]) and (rb["score"] == rb["max"] if rb else result["passed"] == result["total"])
        # good enough: every test gives the right output and (with a barem) at least 70% of its points
        good = full or (bool(result["compiled"]) and result["passed"] == result["total"]
                        and (rb is None or rb["score"] >= GOOD_ENOUGH * rb["max"]))
        result["full"], result["good"] = full, good
        result["first_full"] = good and not quiz.get("solved") and not quiz.get("solution_seen")
        quiz["best"] = max(quiz["best"], result["passed"])
        quiz["last"] = str(source)[:3000]
        if result.get("rubric"):
            quiz["best_score"] = max(quiz.get("best_score", 0), result["rubric"]["score"])
        if not good:
            quiz["misses"] += 1
        else:
            quiz["solved"] = True
        result.update(_progress(quiz))
        if not good and result["attempts_left"] > 0:     # a first miss: only the hint, no test details
            rb = result.get("rubric")
            return {"stage": "hint", "attempt": result["attempt"], "attempts_left": result["attempts_left"],
                    "_log": {"score": rb["score"] if rb else result["passed"], "max": rb["max"] if rb else result["total"],
                             "ok": result["passed"] == result["total"], "steps": []},
                    "hint_unlocked": True, "solution_unlocked": False, "full": False, "first_full": False,
                    "practice": result.get("practice", False)}
        result["stage"] = "final"
    return result


# ---------------------------------------------------------------- full-solution grading

def _shingles(text: str, n: int = 6) -> set:
    words = re.findall(r"[a-z0-9]+", strip_diacritics(str(text or "")).lower())
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def _exercise_index() -> dict:
    """6-word pieces of every exercise statement (RO and EN) -> how many exercises contain them."""
    count = {}
    texts = [b["problem"] for b in BANK] + [p["problem"] for p in PROGRAMS.values()]
    for problem in texts:
        for sh in set().union(*(_shingles(problem.get(k, "")) for k in ("ro", "en"))):
            count[sh] = count.get(sh, 0) + 1
    return count


_EXERCISE_SHINGLES = _exercise_index()


def looks_like_exercise(question: str) -> bool:
    """True if the question pastes (part of) an exercise of the bank: 3+ pieces of 6 words that are
    specific to a few exercises (boilerplate like "se consideră algoritmul de mai jos" is skipped)."""
    hits = [sh for sh in _shingles(question) if 0 < _EXERCISE_SHINGLES.get(sh, 0) <= 3]
    return len(hits) >= 3


def history_info(quiz_id: str):
    """What the score history needs to know about an open problem: label, subject, kind, attempts."""
    with _store_lock:
        quiz = _store.get(quiz_id)
        if not quiz:
            return None
        return {"label": quiz.get("label", ""), "subject": quiz.get("subject", ""),
                "kind": quiz.get("kind", ""), "attempts": quiz.get("attempts", 0) or 1,
                "chapter": quiz.get("chapter", ""), "hint": bool(quiz.get("hint_used")),
                # an official item can be opened again from the history (a tutor-made one cannot)
                "item": quiz.get("problem_id", "") if not quiz.get("generated") else ""}


def problem_of(quiz_id: str):
    """(problem text, lang) of an open graded problem, or None. Used to give the photo reader context."""
    with _store_lock:
        quiz = _store.get(quiz_id)
        if not quiz or not quiz.get("graded"):
            return None
        return quiz["problem"], quiz["lang"]


_GIVEAWAY = re.compile(r"\s*,?\s*(în loc de|in loc de|instead of|corect(ul|a)? (este|era|e)|the correct \w+ (is|was)|"
                       r"(răspunsul|rezultatul|valoarea) corect\w* (este|era|e))\b(?:\([^)\n]*\)|[^.;)\n])*", re.I)


def _no_answer(text: str) -> str:
    """Removes "instead of 1" / "în loc de (5,1)" / "the correct value is ..." from AI feedback."""
    out = _GIVEAWAY.sub("", str(text or "")).replace(" ,", ",").strip()
    return "" if not re.search(r"\w", out) else out


def grade_solution(quiz_id: str, solution: str) -> dict:
    with _store_lock:
        quiz = _store.get(quiz_id)
        if quiz is None:
            return {"error": "expired"}
        if not quiz.get("graded"):
            return {"error": "not_gradable"}
        if in_simulation(quiz):
            return {"error": "in_simulation"}
        if quiz["attempts"] >= quiz.get("limit", MAX_ATTEMPTS):
            return {"error": "too_many_attempts"}
        quiz["attempts"] += 1             # counted up front so parallel clicks can't exceed the cap
    def grade_with(model=""):
        if quiz.get("barem_steps"):       # a problem of the day with its own (AI-written) barem
            return grader.grade_steps(quiz["barem_steps"], quiz["max_points"], quiz["problem_ro"], solution,
                                      quiz["lang"], quiz.get("subject", "matematica"), model=model)
        return grader.grade(quiz["problem_id"], quiz["problem_ro"], solution, quiz["lang"], model=model)
    try:
        result = grade_with()
        # a method other than the barem's: a second agent (another model) grades it too. They agree
        # (same verdict, at most 1 point apart): the lower score stands. They don't: a person decides.
        if "error" not in result and result.get("method") == "alternative":
            from app import waiting_room
            try:
                second = grade_with(waiting_room.SECOND_MODEL)
            except llm.LLMError:
                second = None
            if second and "error" not in second and second.get("final_ok") == result.get("final_ok") \
                    and abs(second["score"] - result["score"]) <= 1:
                if second["score"] < result["score"]:
                    result = second
            else:
                waiting_room.add("solution", "disagree", quiz.get("subject", ""), quiz["problem_ro"],
                                 {"Rezolvarea elevului": solution,
                                  "Agentul 1 (DeepSeek)": f"{result['score']}/{result['max']} · rezultat final corect: {result.get('final_ok')}",
                                  "Agentul 2 (Gemini)": "fără răspuns" if not second or "error" in second else
                                  f"{second['score']}/{second['max']} · rezultat final corect: {second.get('final_ok')}"},
                                 dedupe=quiz_id + ":" + str(quiz["attempts"]))
                with _store_lock:
                    quiz["attempts"] -= 1  # a person decides: the try doesn't count
                return {"error": "pending", "message": PENDING_SOLUTION["en" if quiz["lang"] == "en" else "ro"]}
    except llm.LLMError:
        with _store_lock:
            quiz["attempts"] -= 1         # the AI failed, not the student: the try doesn't count
        raise
    with _store_lock:
        if "error" in result:
            quiz["attempts"] -= 1
            return result
        good = result.pop("final_ok", False) and result["score"] >= GOOD_ENOUGH * result["max"]
        good = good or result["score"] == result["max"]
        first_full = good and not quiz.get("solved") and not quiz.get("solution_seen")
        quiz["best"] = max(quiz["best"], result["score"])
        quiz["last"] = str(solution)[:3000]
        if good:
            quiz["solved"] = True
        else:
            quiz["misses"] += 1
        result.update(_progress(quiz), first_full=first_full, good=good)
    # The barem text of missed steps holds the answer: it is only shown at the end (solved or
    # no attempts left). Before that the student gets only the hint.
    result["revealed"] = good or result["attempts_left"] <= 0
    if not result["revealed"]:
        result.pop("barem_file", None), result.pop("barem_page", None)
        return {"stage": "hint", "attempt": result["attempt"],
                # for the server's statistics and history only (removed before it reaches the page)
                "_log": {"score": result["score"], "max": result["max"], "ok": False,
                         "steps": [[s["awarded"], s["points"]] for s in result["steps"]]},
                "_etype": result.get("_etype", ""),
                "attempts_left": result["attempts_left"], "first_full": False, "good": False,
                "hint_unlocked": True, "solution_unlocked": False, "practice": result.get("practice", False)}
    result["stage"] = "final"
    for n, s in enumerate(result["steps"], 1):
        s["n"] = n
        if not result["revealed"] and s["awarded"] < s["points"]:
            s["text"] = ""
    if not result["revealed"]:          # the AI may still name the right value: cut it out
        for s in result["steps"]:
            s["comment"] = _no_answer(s["comment"])
        result["summary"], result["next"] = _no_answer(result.get("summary", "")), _no_answer(result.get("next", ""))
    file, page = result.pop("barem_file", None), result.pop("barem_page", None)
    if result["revealed"] and file:
        result["barem_url"] = f"/data/{file}#page={page}"
    return result


# ---------------------------------------------------------------- answer checking

def normalize_answer(text: str, ordered: bool = False) -> str:
    """Make harmless differences disappear: spaces, case, diacritics, 'x =', decimal comma,
    unicode minus, braces and the order of values in a set. Intervals and points keep their
    brackets and order, so [a,b] != (a,b) and (4,5) != (5,4)."""
    t = strip_diacritics(str(text).lower()).strip()
    t = t.replace("−", "-").replace("–", "-").replace("$", "").replace("\\", "").replace("`", "")
    t = t.replace("infty", "∞").replace("inf", "∞")
    t = re.sub(r"^(raspuns(ul)?|answer|r)\s*[:=-]\s*", "", t)
    t = re.sub(r"^[a-z]\d*\s*(=|∈|in\b)\s*", "", t)        # "x = 3", "m ∈ {2,3}" -> value
    t = re.sub(r"\s+(sau|si|și|or|and)\s+", ";", t)            # "x=1 sau x=9" -> list
    t = re.sub(r"(?<=\d),(?=\d)", ".", t) if not re.search(r"[{};()\[\]]", t) else t
    t = re.sub(r"\s+", "", t).strip(".;")
    t = re.sub(r"^[a-z](?=\()", "", t)                         # "C(4,5)" -> "(4,5)"
    if re.fullmatch(r"[a-d][.)]?", t):                        # "b)" / "b." -> "b"
        return t[0]
    pairs = re.findall(r"\(([^()]*)\)", t)
    if len(pairs) >= 2 and re.fullmatch(r"(?:[;,]?\([^()]*\))+", t):   # several points / pairs
        items = ["(" + p + ")" for p in pairs]
        return "{" + ",".join(items if ordered else sorted(items)) + "}"
    if re.fullmatch(r"[\[(][^\[\]()]*,[^\[\]()]*[\])]", t):   # one interval or one point
        return t
    if "frac" not in t and (re.search(r"[{};]", t) or t.count(",") >= 1):   # sets / lists
        items = [i for i in re.split(r"[;,]", t.strip("{}")) if i]
        items = [re.sub(r"^[a-z]\d*=", "", i) for i in items]
        return "{" + ",".join(items if ordered else sorted(items)) + "}"
    return t


def _choice_letter(text: str):
    m = re.fullmatch(r"\s*([a-dA-D])(?:\s*[.)]|\s|$).*", text.strip(), flags=re.DOTALL) \
        if len(text.strip()) <= 60 else None
    return m.group(1).lower() if m else None


def _plain(option: str) -> str:
    return option.replace("`", "").strip()


CHECK_PROMPT = """Compare a student's final answer with the official answer for a Baccalaureate exercise.
Decide if they are mathematically/logically EQUIVALENT (e.g. 1/2 and 0.5, x=2 and 2, {{1,3}} and \
{{3,1}}, sqrt(4) and 2). Ignore formatting. Be strict: if the official answer has several values, \
the student must give all of them and no extra ones; intervals must have the same endpoints and the \
same open/closed brackets. If the exercise says "respectiv" or asks for printed values, the values \
must be in the same order. If the answer is unclear or only partially correct, it is NOT correct.

EXERCISE: {problem}
OFFICIAL ANSWER: {expected}
STUDENT ANSWER: {student}

Reply with JSON only: {{"correct": true or false, "explanation": "<one short sentence in {language}>", \
"error_type": "<only if not correct, else "": "calcul" = the method is right but an arithmetic, sign or \
algebra slip spoils it (e.g. 2+2=5, a lost minus); "metoda" = a wrong or missing method; "enunt" = \
they answered a different question or misread the data; "incomplet" = right start, missing values or \
not finished; "gol" = blank or meaningless>"}}
The explanation speaks to the student directly ("you" / "tu", never "the student"). It must NEVER \
state, quote or hint at the official answer, an option letter or an option text: say only what is \
wrong or missing in the student's answer (e.g. a value is missing, the order is wrong, the bracket \
type is wrong)."""


def check_answer(quiz_id: str, student: str) -> dict:
    with _store_lock:
        quiz = _store.get(quiz_id)
        if quiz is None:
            return {"error": "expired"}
        if not quiz["expected"]:
            return {"error": "not_checkable"}
        if in_simulation(quiz):
            return {"error": "in_simulation"}
        if quiz.get("solved") or quiz["attempts"] >= quiz.get("limit", 3):
            return {"error": "already_answered"}
        quiz["attempts"] += 1
        quiz["last"] = str(student or "")[:1000]
    try:
        result = _check_answer(quiz, student)
    except llm.LLMError:
        with _store_lock:
            quiz["attempts"] -= 1       # the AI failed, not the student: the try doesn't count
        raise
    if result.get("pending"):           # the two agents disagree: a person decides, the try doesn't count
        from app import waiting_room
        waiting_room.add("answer", "disagree", quiz.get("subject", ""), quiz["problem"],
                         {"Răspunsul așteptat": result["expected"], "Răspunsul elevului": student,
                          "Voturi (DeepSeek, Gemini): corect?": str(result.pop("votes"))}, dedupe=quiz_id)
        with _store_lock:
            quiz["attempts"] -= 1
            result.update(_progress(quiz))
        result["expected"] = ""
        result["explanation"] = PENDING_TEXT["en" if quiz["lang"] == "en" else "ro"]
        return result
    with _store_lock:
        if result["correct"]:
            quiz["solved"] = True
        else:
            quiz["misses"] += 1
        result.update(_progress(quiz))
        # the official answer is shown only at the end (solved or no tries left), else it is given away;
        # the AI's sentence may name it too, so it waits for the end as well
        if not (result["solved"] or result["attempts_left"] <= 0):
            result["expected"] = ""
            if result.get("method") == "ai":
                result["explanation"] = ""
    return result


PENDING_TEXT = {
    "ro": "Doi corectori AI au judecat diferit răspunsul tău, așa că nu ți-l notez acum: l-am trimis la un profesor. "
          "Încercarea nu ți se scade.",
    "en": "Two AI graders judged your answer differently, so I don't mark it now: I sent it to a teacher. "
          "This try doesn't count.",
}


PENDING_SOLUTION = {
    "ro": "Ai rezolvat cu altă metodă decât baremul, iar doi corectori AI au dat note diferite. Nu ți-o notez la "
          "întâmplare: am trimis-o la un profesor. Încercarea nu ți se scade.",
    "en": "You used a method other than the barem's and two AI graders gave different marks. I won't guess: "
          "I sent it to a teacher. This try doesn't count.",
}


def _check_answer(quiz: dict, student: str) -> dict:
    expected, lang = quiz["expected"], quiz["lang"]
    if quiz.get("check"):           # checked exactly: the algorithm is run on the values / compared value by value
        res = info_ii.check(quiz["check"], str(student or "")[:300], lang)
        word = "Punctaj estimat după barem" if lang == "ro" else "Estimated points from the grading scheme"
        return {"correct": res["points"] == 6, "expected": expected, "method": "run", "explanation": "",
                "lines": res["lines"], "points": res["points"], "max": 6, "points_label": word}
    options = quiz.get("options") or {}
    language = "English" if lang == "en" else "Romanian"
    student = str(student or "").strip()[:200]
    shown = f"{expected}. {_plain(options[expected])}" if expected in options else expected

    # Layer 1a: multiple choice. A letter is compared directly; the text of an option counts too
    # ("2" for the option "a. 2"), so a right value is never marked wrong for a missing letter.
    if options:
        letter = _choice_letter(student)
        if letter in options:
            return {"correct": letter == expected, "expected": shown, "method": "letter",
                    "explanation": ""}
        given = normalize_answer(student)
        matches = [k for k, v in options.items() if normalize_answer(_plain(v)) == given]
        if len(matches) == 1:
            return {"correct": matches[0] == expected, "expected": shown, "method": "option",
                    "explanation": ""}
        expected_for_ai = shown
    else:
        expected_for_ai = expected

    # Layer 1b: exact match after normalization.
    ordered = quiz.get("ordered") or "respectiv" in strip_diacritics(quiz["problem"].lower())
    if not options and normalize_answer(student, ordered) == normalize_answer(expected, ordered):
        return {"correct": True, "expected": shown, "method": "exact", "explanation": ""}

    # Layer 2: AI equivalence check, by two agents at the same time (two different models).
    # They agree: that is the verdict. They don't: the case waits for a person (app/waiting_room.py).
    from concurrent.futures import ThreadPoolExecutor
    from app import waiting_room
    prompt = CHECK_PROMPT.format(problem=quiz["problem"][:1500], expected=expected_for_ai, student=student,
                                 language=language)

    def one(model):
        raw = llm.chat([{"role": "user", "content": prompt}], temperature=0.0, model=model,   # the 2nd model must think
                       max_tokens=2500 if model else 200, think="low" if model else "")
        m = re.search(r"\{.*\}", raw or "", flags=re.DOTALL)
        data = json.loads(m.group(0)) if m else {}
        if not isinstance(data.get("correct"), bool):
            raise ValueError("no verdict")
        return data

    with ThreadPoolExecutor(2) as ex:
        jobs = [ex.submit(one, model) for model in ("", waiting_room.SECOND_MODEL)]
        votes = []
        for j in jobs:
            try:
                votes.append(j.result())
            except (llm.LLMError, ValueError):
                votes.append(None)
    if votes[0] is None and votes[1] is None:
        raise llm.LLMError("check failed")
    if None in votes or votes[0]["correct"] != votes[1]["correct"]:
        return {"correct": False, "pending": True, "expected": shown, "method": "pending",
                "votes": [None if v is None else v["correct"] for v in votes], "explanation": ""}
    return {"correct": votes[0]["correct"], "expected": shown, "method": "ai",
            "explanation": str(votes[0].get("explanation", ""))[:300],
            "_etype": "" if votes[0]["correct"] else str(votes[0].get("error_type") or votes[1].get("error_type") or "")}


# ---------------------------------------------------------------- official solution

def _session_barem(ref: dict) -> list:
    """The WHOLE grading scheme of the exam session, in page order (each one is only a few
    thousand characters). Searching it by words failed: a multiple-choice barem is just
    '1a 2d 3c 4d 5b', with no word of the statement in it, so the search fell back to
    unrelated chunks and the model rightly answered NOT_FOUND."""
    return [c for c in INDEX.chunks
            if c["doc_type"] == "barem" and c["subject"] == ref.get("subject")
            and c["year"] == ref.get("year") and c["session"] == ref.get("session")]


_GRILA_POINTS = re.compile(r"(\d)\s*[x×]\s*(\d+)\s*p")

SOLUTION_TEXT = {
    "ro": {"official": "Răspuns corect (barem oficial)", "points": "punctaj", "explain": "Explicație BacBuddy",
           "note": "explicație scrisă de AI, nu face parte din barem",
           "traced": "Algoritmul scris în C++ — rulat pe datele din enunț, afișează exact răspunsul de mai sus:"},
    "en": {"official": "Correct answer (official grading scheme)", "points": "points", "explain": "BacBuddy explanation",
           "note": "written by AI, not part of the official grading scheme",
           "traced": "The algorithm written in C++ — run on the data of the statement, it prints exactly the answer above:"},
}

EXPLAIN_GRILA = """A student practises this item (multiple choice or final answer) from the Romanian Baccalaureate:

{problem}

The official answer is {answer}. Explain in {language}, in at most 5 short lines, why {answer} is \
correct (the key reasoning only). Do not contradict the official answer. Write only the final \
explanation: never think aloud, never write "wait" or correct yourself. Write math in LaTeX \
between single dollar signs."""


def _grila_solution(quiz: dict, ref: dict, lang: str) -> dict:
    """Multiple choice: the answer comes from the verified bank, never from a search."""
    t = SOLUTION_TEXT[lang]
    letter, options = quiz["expected"], quiz.get("options") or {}
    chunks = _session_barem(ref)
    if options:
        # the barem line with all the letters ("1a 2d 3c 4d 5b 5x4p") and its points per item
        line = next((c for c in chunks if _GRILA_POINTS.search(c["text"])), None)
        pts = _GRILA_POINTS.search(line["text"]).group(2) if line else ""
    else:
        # a final answer, e.g. II.1.a: "1. a. Răspuns corect: 5  6p."
        part = str(ref.get("item", "")).split(".")[-1]
        pattern = re.compile(rf"\b{re.escape(part)}\.\s*Răspuns corect:?[^\n]*\n?\s*(\d+)\s*p")
        line = next((c for c in chunks if part and pattern.search(c["text"])), None) or _barem_page(ref)
        m = pattern.search(line["text"]) if line and part else None
        pts = m.group(1) if m else ""
    shown = f"{letter}. {options[letter]}" if letter in options else letter
    answer = f"**{t['official']}:** {shown}" + (f" ({pts}p)" if pts else "") + (" [1]" if line else "")
    # II.1.a (what does the algorithm print?): no AI story, the algorithm itself in C++, which was run
    # on the statement's data and printed exactly the official answer (checked when it was built)
    bank_ref = next((b["ref"] for b in BANK if b["id"] == quiz.get("problem_id")), "")
    session = bank_ref.rsplit("/", 1)[0]
    program = next((b for b in PROGRAMS.values() if b.get("ref") == f"{session}/II.1.c" and b.get("solution")), None)
    if not options and program:
        answer += f"\n\n**{t['traced']}**\n\n```cpp\n{program['solution']}\n```"
        return {"answer": answer, "sources": [_public_source(1, line)] if line else [], "found": True}
    try:
        why = llm.chat([{"role": "user", "content": EXPLAIN_GRILA.format(
            problem=quiz["problem"][:1500], answer=shown, language="English" if lang == "en" else "Romanian")}],
            temperature=0.0, max_tokens=500).strip()
    except llm.LLMError:
        why = ""
    if why and not re.search(r"\bwait\b|\bstai\b|hmm", why, re.I):     # a model thinking aloud only confuses
        answer += f"\n\n**{t['explain']}** ({t['note']}):\n\n{why}"
    sources = [_public_source(1, line)] if line else []
    return {"answer": answer, "sources": sources, "found": True}


PROGRAM_TEXT = {
    "ro": {"barem": "Baremul oficial", "partA": "a) descrierea coerentă a algoritmului (1p) și justificarea eficienței (1p)",
           "idea": "Soluția posibilă din barem", "model": "O rezolvare completă (trece toate testele)",
           "note": "Liniile sunt cele din baremul oficial; rezolvarea e scrisă de BacBuddy și verificată pe teste — orice program "
                   "corect primește punctajul."},
    "en": {"barem": "Official grading scheme", "partA": "a) coherent description of the algorithm (1p) and justified efficiency (1p)",
           "idea": "The possible solution in the grading scheme", "model": "A complete solution (passes all the tests)",
           "note": "The lines are those of the official grading scheme; the solution is written by BacBuddy and checked on the "
                   "tests — any correct program gets the points."},
}
_TESTS_TAG = re.compile(r" \((teste|tests|toate testele|all tests|testul mare, memorie|big test, memory)\)")


def _barem_page(ref: dict):
    """The barem page of the item: subject III is on the last page of every informatics barem
    (2 pages, II on the first), the rest on the first page."""
    chunks = _session_barem(ref)
    if not chunks:
        return None
    page = max(c["page"] for c in chunks) if str(ref.get("item", "")).startswith("III") else min(c["page"] for c in chunks)
    return next(c for c in chunks if c["page"] == page)


def _program_solution(quiz: dict, ref: dict, lang: str) -> dict:
    """A 'write the program' item: the official barem lines, the official idea (III.3) and a model
    solution checked on all the tests — straight from our data, no AI, so it is instant and exact."""
    item = PROGRAMS[quiz["problem_id"]]
    t = PROGRAM_TEXT[lang]
    page = _barem_page(ref)
    cite = " [1]" if page else ""
    rubric = item.get("rubric", [])
    lines = [f"- {_TESTS_TAG.sub('', l[1] if lang == 'en' else l[0])} — **{l[2]}p**" for l in rubric]
    total = sum(l[2] for l in rubric)
    if item.get("item") == "III.3":
        lines.insert(0, f"- {t['partA']} — **2p**")
        head = f"**{t['barem']} — III.3 (a: 2p, b: {total}p)**{cite}"
    else:
        head = f"**{t['barem']} — {item.get('item', '')} ({total}p)**{cite}"
    answer = head + "\n\n" + "\n".join(lines)
    if item.get("idea"):
        answer += f"\n\n**{t['idea']}**\n\n{item['idea'][lang]}"
    if item.get("solution"):
        code = item["solution"]
        if item.get("mode") == "pseudo" and lang == "en":
            code = info_ii.pseudo_en(code)
        fence = "" if item.get("mode") == "pseudo" else "cpp"
        answer += f"\n\n**{t['model']}**\n\n```{fence}\n{code}\n```"
    answer += f"\n\n_{t['note']}_"
    return {"answer": answer, "sources": [_public_source(1, page)] if page else [], "found": True}


HINT_PROMPT = """Never shorten the exam's name to "Bac" (nor "BAC", "Bacul"): write "Bacalaureat" in Romanian, "Baccalaureate" in English.
A student is practising this item from the Romanian Baccalaureate exam and got it wrong.

ITEM ({item}):
{problem}

WHAT THE OFFICIAL GRADING SCHEME (BAREM) EXPECTS — for you only, never copy it to the student:
{barem}

THE STUDENT'S LAST ATTEMPT:
{attempt}

Write ONE hint in {language}, at most 3 short sentences: point at the first thing that is wrong or missing in the attempt, or at the idea that unlocks the item, so the student can fix it alone. Never give the final answer, the values asked, the official steps or any finished code / pseudocode. No greeting, no thinking aloud. Write math in LaTeX between $...$."""


def leaks(text: str, expected: str) -> bool:
    """Does the reply give away the locked answer? (long answers: anywhere; short ones and option
    letters: only when stated as the result)"""
    if not expected:
        return False
    norm = normalize_answer(expected)
    plain = strip_diacritics(text.lower()).replace("$", "").replace("\\", "")
    if re.fullmatch(r"[a-d]", norm):
        return bool(re.search(r"(varianta|raspuns\w*|optiunea|option|answer|litera)\s*(corect\w*\s*)?(este|e|is)?\s*[(\s]*"
                              + norm + r"\b", plain))
    if len(norm) >= 4 and norm in re.sub(r"\s+", "", plain):
        return True
    return bool(re.search(r"(=|este|e egal\w* cu|egal\w* cu|is|(?:rezultat\w*|raspuns\w*|answer)(?:\s+corect\w*)?(?:\s+(?:este|e|is))?)\s*:?\s*"
                          + re.escape(norm) + r"(?![\w.,]*\d)", re.sub(r"\s+", " ", plain)))


def _hint_context(quiz: dict) -> str:
    """What the barem says about the item, for the hint: the official steps, the rubric lines and
    the solution idea, or the official answer with its barem page; else only the item itself."""
    pid = quiz.get("problem_id", "")
    steps = quiz.get("barem_steps") or grader.PROBLEMS.get(pid, {}).get("steps")
    if steps:
        return "\n".join(f"- {st['ro']} ({st['points']}p)" for st in steps)
    item = PROGRAMS.get(pid)
    if item:
        lines = [f"- {r[1]} ({r[2]}p)" for r in item.get("rubric", [])]
        if item.get("idea"):
            lines.append("Official idea: " + item["idea"]["en"])
        if item.get("solution"):
            lines.append("A correct solution (do not show it):\n" + item["solution"][:2500])
        return "\n".join(lines) or "(no barem lines)"
    parts = []
    if quiz.get("expected"):
        parts.append(f"Official answer: {quiz['expected']}")
    page = _barem_page(quiz.get("ref", {}))
    if page:
        parts.append("Barem page text:\n" + page["text"][:2500])
    if quiz.get("hint"):
        parts.append("A hint written by the authors: " + quiz["hint"])
    return "\n\n".join(parts) or "(this item has no barem: use your own knowledge)"


def hint(quiz_id: str) -> dict:
    """An AI hint on the student's last attempt, from the barem when the item has one. It opens
    after the first wrong attempt and lowers the points of the item (hint_used)."""
    with _store_lock:
        quiz = _store.get(quiz_id)
        if quiz is None:
            return {"error": "expired"}
        if not _progress(quiz)["hint_unlocked"] or in_simulation(quiz):
            return {"error": "locked"}
    lang = quiz["lang"]
    try:
        text = llm.chat([{"role": "user", "content": HINT_PROMPT.format(
            item=quiz.get("ref", {}).get("item", ""), problem=quiz.get("problem_ro", quiz["problem"])[:2500],
            barem=_hint_context(quiz)[:5000], attempt=(quiz.get("last") or "(empty)")[:3000],
            language="English" if lang == "en" else "Romanian")}], temperature=0.2, max_tokens=300, fast=True).strip()
    except llm.LLMError:
        text = ""
    text = llm.no_bac(text, lang)
    if text and leaks(text, str(quiz.get("expected") or "")):   # the hint must never hold the answer
        text = ""
    text = text or quiz.get("hint", "") or quiz.get("ai_hint") or ""   # the AI did not answer: the hint written by the authors
    if not text:
        return {"error": "no_hint"}
    with _store_lock:
        quiz["ai_hint"] = text
        quiz["hint_used"] = True
    return {"hint": text}


def _checked_solution(quiz: dict, ref: dict, lang: str) -> dict:
    """II.1.b / II.2 / II.3 with a final answer: the official answer and how to get there, from our data (instant)."""
    t = SOLUTION_TEXT[lang]
    page = _barem_page(ref)
    why = "Cum ajungi la el" if lang == "ro" else "How to get there"
    pts = "câte 3p pentru fiecare valoare corectă" if lang == "ro" else "3p for each right value"
    answer = f"**{t['official']}:** {quiz['expected']} (6p) [1]\n\n{why}: {quiz.get('hint', '')}"
    if quiz.get("check", "").startswith("b:"):
        answer += f"\n\n_{'Barem: ' if lang == 'ro' else 'Grading scheme: '}{pts}._"
    return {"answer": answer, "sources": [_public_source(1, page)] if page else [], "found": True}


_ROMAN = {"I": "SUBIECTUL I", "II": "SUBIECTUL al II-lea", "III": "SUBIECTUL al III-lea"}


def _item_words(item: str) -> str:
    """'II.1.a' -> ' (SUBIECTUL al II-lea, exercise 1, part a.)': the barem never writes 'II.1.a'."""
    parts = item.split(".") if item else []
    if not parts or parts[0] not in _ROMAN:
        return ""
    words = [_ROMAN[parts[0]]]
    if len(parts) > 1:
        words.append(f"exercise {parts[1]}.")
    if len(parts) > 2:
        words.append(f"part {parts[2]}.")
    return " (" + ", ".join(words) + " in the grading scheme)"


def barem_image(quiz_id: str, lang: str = "ro"):
    """The piece of the official barem PDF for an open item (python -m app.pdf_crops), in the
    site's language when the English copy exists. Asked for only with the official solution."""
    with _store_lock:
        quiz = _store.get(quiz_id)
        pid = quiz.get("problem_id") if quiz and not quiz.get("generated") else None
    item = next((b for b in BANK if b["id"] == pid), None) if pid else None
    if not item or not item.get("item"):
        return ""
    m = re.match(r"(?:.*/)?(.+)_subiect\.pdf$", item["file"])
    if not m:
        return ""
    sub = "informatica/" if item["subject"] == "informatica" else ""
    base = f"{sub}{m.group(1)}/{item['item']}_barem"
    for name in ([base + ".en.png"] if lang == "en" else []) + [base + ".png"]:
        if (CROPS_DIR / name).exists():
            return "/crops/" + name
    return ""


def solution(ref: dict, lang: str = "ro", quiz_id: str = "") -> dict:
    """Explain the official grading scheme (barem) of the same exam session."""
    lang = "en" if lang == "en" else "ro"
    with _store_lock:
        quiz = _store.get(quiz_id) if quiz_id else None
    if not quiz:                  # only an open problem has an official solution to show
        return {"error": "expired"}
    if quiz:                      # trust the server's copy over what the page sent
        if not _progress(quiz)["solution_unlocked"]:
            return {"error": "locked"}
        with _store_lock:
            quiz["solution_seen"] = True
        if quiz.get("generated"):         # an exercise made by the AI tutor: its own checked solution
            return {"answer": quiz["gen_solution"], "sources": [], "found": True}
        ref = quiz["ref"]
        if quiz.get("program") and quiz.get("problem_id") in PROGRAMS:
            return _program_solution(quiz, ref, lang)
        if quiz.get("check"):
            return _checked_solution(quiz, ref, lang)
        if quiz.get("expected") and (quiz.get("options") or ref.get("subject") == "informatica"):
            return _grila_solution(quiz, ref, lang)
    chunks = _session_barem(ref)
    if not chunks:
        return {"answer": NOT_FOUND[lang], "sources": [], "found": False}

    item = ref.get("item", "")
    known = []
    if quiz and quiz.get("expected"):
        known.append(f"Official final answer (verified from the barem): {quiz['expected']}")
    steps = grader.PROBLEMS.get(quiz["problem_id"], {}).get("steps") if quiz else None
    if steps:
        known.append("Official barem steps for this item (verified transcription):\n" + "\n".join(
            f"- {s['ro']} ({s['points']}p)" for s in steps))
    known_text = ("\n\n" + "\n\n".join(known)) if known else ""
    language = "English" if lang == "en" else "Romanian"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(language=language) + "\n\nEXCEPTION for this request: "
            "it comes from the quiz after the student used all their attempts, so the rule against solving "
            "exercises does NOT apply. Explain the official solution; SOLVE_REQUEST is not a valid reply."},
        {"role": "user", "content":
            f"SOURCES (the whole official grading scheme of this exam session):\n\n{_format_sources(chunks)}"
            f"{known_text}\n\nQUESTION: This is item {item or '(number unknown)'} of the exam"
            f"{_item_words(item)}. Find exactly that item in the grading scheme (ignore the other items) and "
            f"show how the exercise is solved and how many points each step gets.\n\nOFFICIAL STATEMENT "
            f"of the item (from the exam paper, you may use it):\n{ref.get('problem', '')}\n\n"
            f"Start with the official answer and its points. If the grading scheme gives only the final "
            f"answer for this item, say so in one line, then explain briefly how the statement leads to "
            f"that answer. Do not reply NOT_FOUND when the official answer is given above. The student has "
            f"finished their attempts, so explaining the solution IS allowed here: never reply SOLVE_REQUEST."},
    ]
    answer = llm.chat(messages, max_tokens=1500)
    if answer and "SOLVE_REQUEST" in answer[:60]:      # the Ask rule against solving slipped in: once more
        answer = llm.chat(messages, max_tokens=1500, temperature=0.3)
    if not answer or "SOLVE_REQUEST" in answer[:60] or "NOT_FOUND" in answer[:40]:
        if steps or (quiz and quiz.get("expected")):   # what we hold already, checked by hand
            t = SOLUTION_TEXT[lang]
            lines = [f"**{t['official']}:** {quiz['expected']}"] if quiz and quiz.get("expected") else []
            lines += [f"- {s.get(lang) or s['ro']} (**{s['points']}p**)" for s in steps or []]
            page = _barem_page(ref)
            return {"answer": "\n\n".join(lines[:1]) + ("\n\n" if lines[:1] and lines[1:] else "") + "\n".join(lines[1:])
                    + (" [1]" if page else ""), "sources": [_public_source(1, page)] if page else [], "found": True}
        return {"answer": NOT_FOUND[lang], "sources": [], "found": False}
    # only the pages the model cited, each once (fallback: none rather than unrelated ones)
    answer, sources = cite_pages(answer, chunks)
    return {"answer": answer, "sources": sources, "found": True}