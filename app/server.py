"""BacBuddy web server.

Run locally:   uvicorn app.server:app --reload
Then open:     http://127.0.0.1:8000
"""
import threading
from urllib.parse import parse_qs
import time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import quote

import io
import json

import segno
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse, PlainTextResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from app import attempts, chapters, daily, db, letters, mission, parents, photos, pro, sync, quiz as quizzes, rag, review, simulare, tutor
from app.llm import LLMError

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"
DATA_DIR = ROOT / "data"
CROPS_DIR = ROOT / "index" / "crops"

SUBJECTS = {"matematica", "informatica"}
MAX_QUESTION_CHARS = 500
RATE_WINDOW = 60         # seconds
LIMIT_PER_CLIENT = 12    # AI requests per minute for one browser
LIMIT_PER_IP = 60        # higher, because a whole school can share one IP
_hits = defaultdict(deque)


def _daily_cleanup():
    """Once a day: forget the score history of students inactive for 12 months."""
    while True:
        try:
            n = db.cleanup_history()
            if n:
                print(f"[history] deleted {n} rows older than 12 months")
        except Exception as exc:          # never let the cleanup take the site down
            print("[history] cleanup failed:", exc)
        time.sleep(24 * 3600)


threading.Thread(target=_daily_cleanup, daemon=True, name="history-cleanup").start()


def _parent_reports():
    from app import parent_report         # the parents' weekly report, Sunday evening (app/parent_report.py)
    parent_report.loop()


threading.Thread(target=_parent_reports, daemon=True, name="parent-reports").start()


def _client_ip(request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _over_limit(key: str, limit: int, now: float) -> bool:
    q = _hits[key]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    return False


def _rate_limited(request, body: dict, cheap: bool = False) -> bool:
    """cheap: a database look (progress, history) with its own, larger budget, so moving around the
    Profesor mode never eats the budget of the AI requests."""
    now = time.time()
    tag = "d" if cheap else "c"
    client = tag + ":" + str(body.get("client") or "anon")[:64]
    ip = "ip" + tag + ":" + _client_ip(request)
    if cheap:
        return _over_limit(ip, LIMIT_PER_IP * 3, now) or _over_limit(client, LIMIT_PER_CLIENT * 5, now)
    # a Pro student in an agent session makes several AI requests per exercise (check, the agent's
    # decision, tips, barem): twice the budget, still capped per browser and per IP
    per_client = LIMIT_PER_CLIENT * (2 if pro.valid(body.get("pro")) else 1)
    return _over_limit(ip, LIMIT_PER_IP, now) or _over_limit(client, per_client, now)


def _clean(body: dict):
    subject = body.get("subject") if body.get("subject") in SUBJECTS else None
    try:
        year = int(body["year"]) if body.get("year") else None
    except (TypeError, ValueError):
        year = None
    lang = "en" if body.get("lang") == "en" else "ro"
    client = str(body.get("client") or "anon")
    country = str(body.get("country") or "")
    return subject, year, lang, client, country


async def _json_body(request) -> dict:
    try:
        body = await request.json()
        return body if isinstance(body, dict) else {}
    except Exception:
        return {}


def _too_many():
    return JSONResponse({"error": "Prea multe cereri. Încearcă din nou peste un minut. / "
                                  "Too many requests, try again in a minute."}, status_code=429)


def _ai_error(exc):
    print("[AI error]", exc)
    return JSONResponse({"error": "Serviciul AI nu răspunde momentan. Încearcă din nou. / "
                                  "The AI service is not responding, please try again."},
                        status_code=502)


async def ask(request):
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    question = str(body.get("question", "")).strip()[:MAX_QUESTION_CHARS]
    if len(question) < 3:
        return JSONResponse({"error": "Scrie o întrebare. / Please type a question."}, status_code=400)
    subject, year, lang, client, country = _clean(body)
    if simulare.active_for_client(client):         # no help during an exam simulation
        return JSONResponse({"answer": rag.SIM_BLOCKED[lang], "sources": [], "found": False, "blocked": True})
    if quizzes.looks_like_exercise(question):     # a pasted exam exercise: solved in Quiz, not here
        db.log_event("ask_blocked", client, country, lang, subject, False)
        return JSONResponse({"answer": rag.SOLVE_BLOCKED[lang], "sources": [], "found": False, "blocked": True})
    if body.get("stream"):                   # the answer piece by piece, as it is written
        db.log_event("ask", client, country, lang, subject, True)
        def gen():
            try:
                yield from rag.ask_stream(question, subject, year, lang)
            except LLMError as exc:
                print("[ask stream]", exc)
                yield json.dumps({"done": True, "error": "ai"}) + "\n"
        return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
    try:
        result = await run_in_threadpool(rag.ask, question, subject, year, lang)
    except LLMError as exc:
        return _ai_error(exc)
    db.log_event("ask", client, country, lang, subject, result["found"])
    return JSONResponse(result)


async def quiz(request):
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    subject, _, lang, client, country = _clean(body)
    try:
        seen = [str(x)[:16] for x in body.get("seen", [])][:300] if isinstance(body.get("seen"), list) else []
        chapter = str(body.get("chapter", ""))[:20]
        chapter = chapter if chapter in chapters.NAMES else ""
        item_id = str(body.get("item_id", ""))[:24]   # "Reia" in the history: an official item (unknown ids are ignored)
        result = await run_in_threadpool(quizzes.new_quiz, subject, lang, seen, item_id, chapter)
    except LLMError as exc:
        return _ai_error(exc)
    db.log_event("quiz", client, country, lang, subject, "error" not in result)
    return JSONResponse(result)


async def quiz_solution(request):
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    ref = body.get("quiz_ref") if isinstance(body.get("quiz_ref"), dict) else {}
    _, _, lang, _, _ = _clean(body)
    try:
        quiz_id = str(body.get("quiz_id") or "")[:64]
        result = await run_in_threadpool(quizzes.solution, ref, lang, quiz_id)
        if "error" not in result:     # the barem image opens together with the official solution
            result["barem_img"] = quizzes.barem_image(quiz_id, lang)
        return JSONResponse(result)
    except LLMError as exc:
        return _ai_error(exc)


async def quiz_hint(request):
    """An AI hint for an open problem (after the first wrong attempt; it lowers the points)."""
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    return JSONResponse(await run_in_threadpool(quizzes.hint, str(body.get("quiz_id", ""))[:64]))


async def quiz_check(request):
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    _, _, lang, client, country = _clean(body)
    quiz_id = str(body.get("quiz_id", ""))[:64]
    try:
        result = await run_in_threadpool(quizzes.check_answer, quiz_id, body.get("answer", ""))
    except LLMError as exc:
        return _ai_error(exc)
    etype = result.pop("_etype", "")     # for the parents' report only: never sent to the page
    if "error" not in result and not result.get("practice"):
        db.log_event("quiz_answer", client, country, lang, None, result["correct"])
        if "points" in result:          # checked item by item (II.1.b, II.2): the barem points out of 6
            _save_history(body, quiz_id, result["points"], result.get("max", 6), [], etype, result["correct"])
        else:
            _save_history(body, quiz_id, 1 if result["correct"] else 0, 1, [], etype, result["correct"])
    return JSONResponse(result)


async def quiz_grade(request):
    """Grade a full written solution step by step against the official barem (an estimate)."""
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    _, _, lang, client, country = _clean(body)
    quiz_id = str(body.get("quiz_id", ""))[:64]
    try:
        result = await run_in_threadpool(quizzes.grade_solution, quiz_id, str(body.get("solution", "")))
    except LLMError as exc:
        return _ai_error(exc)
    etype = result.pop("_etype", "")
    log = result.pop("_log", None) or ({"score": result["score"], "max": result["max"], "ok": result["score"] == result["max"],
                                         "steps": [[s["awarded"], s["points"]] for s in result["steps"]]} if "error" not in result else None)
    if log and not result.get("practice"):
        db.log_event("quiz_grade", client, country, lang, "matematica", log["ok"])
        _save_history(body, quiz_id, log["score"], log["max"], log["steps"], etype, bool(result.get("good")))
    return JSONResponse(result)


async def quiz_run(request):
    """Compile and run a C/C++ program on the tests of a 'write the program' item (in the judge)."""
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    _, _, lang, client, country = _clean(body)
    quiz_id = str(body.get("quiz_id", ""))[:64]
    result = await run_in_threadpool(quizzes.run_program, quiz_id, str(body.get("source", "")))
    log = result.pop("_log", None)
    if log is None and "error" not in result and result.get("stage") != "compile":
        r = result.get("rubric")         # the estimated barem points, else the tests passed
        log = {"score": r["score"] if r else result["passed"], "max": r["max"] if r else result["total"],
               "ok": result["passed"] == result["total"], "steps": []}
    if log and not result.get("practice"):
        db.log_event("quiz_run", client, country, lang, "informatica", log["ok"])
        _save_history(body, quiz_id, log["score"], log["max"], log["steps"], "", log["ok"])
    return JSONResponse(result)


def _save_history(body, quiz_id, score, max_points, steps, etype="", ok=None):
    """Scores only (never the solution or the photo), under the hash of the browser's secret token.
    Every try also goes to app/attempts.py (time, mistake type) for the parents' weekly report."""
    owner = db.owner_of(body.get("token"))
    info = quizzes.history_info(quiz_id) if owner else None
    if info:
        db.save_score(owner, quiz_id, info["label"], info["subject"], info["kind"],
                      score, max_points, steps, info["attempts"], info["chapter"], info["hint"], info["item"])
        try:
            attempts.record(owner, quiz_id, score >= max_points if ok is None else ok, score, max_points, etype)
        except Exception as exc:        # never lose a grade over the report's log
            print("[attempts]", exc)


async def history(request):
    """The student's own score history (needs the secret token from their browser)."""
    body = await _json_body(request)
    if _rate_limited(request, body, cheap=True):
        return _too_many()
    return JSONResponse({"items": db.history(db.owner_of(body.get("token")))})


PRO_ONLY = {"error": "pro"}          # the page asks for the Pro code again


def _pro(body: dict) -> bool:
    return pro.valid(body.get("pro"))


def _daily_chat(quiz_id: str) -> bool:
    """The small chat of the general problem of the day is free (the rest of the Profesor is Pro)."""
    with quizzes._store_lock:
        quiz = quizzes._store.get(quiz_id) if quiz_id else None
        return bool(quiz and quiz.get("problem_id") == "gen:daily")


async def pro_api(request):
    """POST /api/pro/unlock {code} -> {pro: pass} | {error: wrong / too_many}; /api/pro/check {pro}."""
    body = await _json_body(request)
    if request.path_params["action"] == "check":
        return JSONResponse({"ok": _pro(body)})
    result = pro.unlock(str(body.get("code") or "")[:40], _client_ip(request))
    db.log_event("pro_unlock", str(body.get("client") or "anon"), str(body.get("country") or ""), "", "", "pro" in result)
    return JSONResponse(result)


async def letter(request):
    """An AI letter from the Profesor for the inbox (1 a day per student, 5 $ a month in all)."""
    body = await _json_body(request)
    if not _pro(body):
        return JSONResponse(PRO_ONLY)
    if _rate_limited(request, body):
        return _too_many()
    _, _, lang, client, _ = _clean(body)
    try:
        return JSONResponse(await run_in_threadpool(letters.write, db.owner_of(body.get("token")), client,
                                                    lang, str(body.get("reason", ""))[:12]))
    except LLMError as exc:
        print("[letter]", exc)
        return JSONResponse({"error": "ai"})


async def daily_api(request):
    """The problem of the day: {open: false} = what the card shows (and start making it), true = the quiz."""
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    subject, _, lang, _, _ = _clean(body)
    owner = db.owner_of(body.get("token"))
    personal = bool(body.get("personal"))
    if personal and not _pro(body):
        return JSONResponse(PRO_ONLY)
    try:
        if body.get("open"):
            return JSONResponse(await run_in_threadpool(daily.open_quiz, subject, lang, owner, personal))
        return JSONResponse(await run_in_threadpool(daily.peek, subject, lang, owner, personal))
    except LLMError as exc:
        return _ai_error(exc)


async def sync_api(request):
    """Linked devices: code (make a pairing code), claim (use one), state (merge points and letters)."""
    body = await _json_body(request)
    action = request.path_params["action"]
    if action != "state" and _rate_limited(request, body):
        return _too_many()
    if action == "code":
        return JSONResponse(sync.make_code(str(body.get("token") or "")))
    if action == "claim":
        return JSONResponse(sync.claim(str(body.get("code") or "")))
    if action == "state":                    # cheap and frequent (the page throttles it); size-capped
        if int(request.headers.get("content-length") or 0) > 120_000:
            return JSONResponse({"error": "too_big"}, status_code=413)
        return JSONResponse(await run_in_threadpool(sync.merge, str(body.get("token") or ""), body))
    return JSONResponse({"error": "action"}, status_code=404)


async def sync_qr(request):
    """The pairing code as a QR (an SVG of the link that opens the site with the code)."""
    code = "".join(ch for ch in request.query_params.get("c", "").upper() if ch in sync.ALPHABET)[:6]
    url = f"https://{request.url.hostname}/#sync={code}"
    buf = io.BytesIO()                 # a whole SVG file (with its xmlns), so it works as an <img>
    segno.make(url, error="m").save(buf, kind="svg", scale=8, border=2, dark="#0b2219", light="#fdf9f0", xmldecl=False)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


async def sessions(request):
    """The exam sessions the site has problems from (the inbox writes when a new one appears)."""
    return JSONResponse({"sessions": quizzes.session_labels()})


async def sim_start(request):
    body = await _json_body(request)
    if not _pro(body):
        return JSONResponse(PRO_ONLY)
    if _rate_limited(request, body):
        return _too_many()
    _, _, lang, client, country = _clean(body)
    seen = [str(x)[:16] for x in body.get("seen", [])][:400] if isinstance(body.get("seen"), list) else []
    result = await run_in_threadpool(simulare.start, str(body.get("subject", "")), str(body.get("part", "all")),
                                     lang, seen, db.owner_of(body.get("token")), client)
    if "error" not in result:
        db.log_event("sim_start", client, country, lang, result["subject"], True)
    return JSONResponse(result)


async def sim_action(request):
    """save / submit / photo / finish / result / status of a running simulation."""
    body = await _json_body(request)
    action = request.path_params["action"]
    # autosave and polling are frequent: they do not use the per-minute budget of AI requests
    if action not in ("save", "result", "status") and _rate_limited(request, body):
        return _too_many()
    sim_id = str(body.get("sim_id", ""))[:64]
    if action == "save":
        return JSONResponse(simulare.save(sim_id, body.get("answers")))
    if action == "submit":
        return JSONResponse(simulare.submit(sim_id, body.get("answers")))
    if action == "photo":
        return JSONResponse(simulare.photo_text(sim_id, str(body.get("slot", ""))[:10], body.get("text", "")))
    if action == "finish":
        return JSONResponse(simulare.finish(sim_id))
    if action == "status":
        return JSONResponse(simulare.status(sim_id))
    if action == "result":
        r = simulare.result(sim_id)
        s = simulare.summary(sim_id) if r.get("status") == "done" else None
        if s and s["owner"]:               # saved once: the paper and each exercise (for the chapters)
            db.save_sim(s["owner"], sim_id, s["subject"], s["part"], s["points"], s["max"], s["nota"])
            for qid, label, subject, kind, score, mx, chapter in simulare.history_rows(sim_id):
                db.save_score(s["owner"], qid, label, subject, kind, score, mx, [], 1, chapter, False)
                attempts.record(s["owner"], qid, score >= mx, score, mx, "", mode="sim")
        return JSONResponse(r)
    return JSONResponse({"error": "action"}, status_code=404)


async def tutor_api(request):
    """The AI tutor: chat (also the greeting), plan, similar exercise, nudge."""
    body = await _json_body(request)
    action = request.path_params["action"]
    _, _, lang, client, country = _clean(body)
    owner = db.owner_of(body.get("token"))
    if action == "nudge":                     # a cheap database look, polled by the page
        try:
            since = float(body.get("since") or 0)
        except (TypeError, ValueError):
            since = 0
        return JSONResponse(tutor.nudge(owner, since))
    if action == "plan" and body.get("get"):
        return JSONResponse(db.plan_get(owner) or {})
    if not _pro(body) and not (action in ("stream", "chat") and _daily_chat(str(body.get("quiz_id", ""))[:64])):
        return JSONResponse(PRO_ONLY)
    if _rate_limited(request, body):
        return _too_many()
    if action == "stream":                    # the chat, sent piece by piece as the AI writes it
        msgs = body.get("messages") if isinstance(body.get("messages"), list) else []
        db.log_event("tutor_chat", client, country, lang, "", True)
        return StreamingResponse(tutor.chat_stream(owner, client, lang, msgs, str(body.get("quiz_id", ""))[:64]),
                                 media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})   # event-stream: Caddy passes it on at once
    try:
        if action == "chat":
            msgs = body.get("messages") if isinstance(body.get("messages"), list) else []
            result = await run_in_threadpool(tutor.chat, owner, client, lang, msgs,
                                             str(body.get("quiz_id", ""))[:64], bool(body.get("greeting")))
        elif action == "plan":
            result = await run_in_threadpool(tutor.plan, owner, client, lang)
        elif action == "tips":
            result = await run_in_threadpool(tutor.tips, str(body.get("quiz_id", ""))[:64], lang)
        elif action == "similar":
            chapter = str(body.get("chapter", ""))[:20]
            result = await run_in_threadpool(tutor.similar, owner, client, lang, str(body.get("subject", "")),
                                             chapter if chapter in chapters.NAMES else "")
        else:
            return JSONResponse({"error": "action"}, status_code=404)
    except LLMError as exc:
        return _ai_error(exc)
    db.log_event("tutor_" + action, client, country, lang, "", "error" not in result)
    return JSONResponse(result)


async def mission_api(request):
    """The Profesor as an agent (app/mission.py): run a request, decide after an attempt, confirm a goal."""
    body = await _json_body(request)
    action = request.path_params["action"]
    _, _, lang, client, country = _clean(body)
    owner = db.owner_of(body.get("token"))
    if action == "state":
        return JSONResponse(mission.public_state(owner, client, lang))
    if not _pro(body):
        return JSONResponse(PRO_ONLY)
    # owner's rule: no Pro agent before the parent's address is given (app/parents.py)
    if action in ("run", "daily", "sim") and (not owner or parents.status(owner).get("required")):
        return JSONResponse({"error": "parent"})
    if _rate_limited(request, body, cheap=action in ("bind", "confirm")):    # these two use no AI
        return _too_many()
    quiz_id = str(body.get("quiz_id", ""))[:64]
    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    if action == "run":
        seen = body.get("seen") if isinstance(body.get("seen"), list) else []
        try:
            minutes = max(0, min(240, int(body.get("minutes") or 0)))
        except (TypeError, ValueError):
            minutes = 0
        db.log_event("mission_run", client, country, lang, "", True)
        return StreamingResponse(_threaded(mission.run, owner, client, lang, str(body.get("text", "")), seen, minutes),
                                 media_type="text/event-stream", headers=headers)
    if action == "next":
        db.log_event("mission_next", client, country, lang, "", True)
        return StreamingResponse(_threaded(mission.next_step, owner, client, lang, quiz_id, str(body.get("method", ""))[:20]),
                                 media_type="text/event-stream", headers=headers)
    if action == "sim":
        return StreamingResponse(_threaded(mission.sim_repair, owner, client, lang, str(body.get("sim_id", ""))[:64]),
                                 media_type="text/event-stream", headers=headers)
    if action == "daily":
        db.log_event("mission_daily", client, country, lang, "", True)
        return StreamingResponse(_threaded(mission.start_daily, owner, client, lang),
                                 media_type="text/event-stream", headers=headers)
    if action == "bind":
        return JSONResponse(mission.bind(owner, client, quiz_id))
    if action == "confirm":
        data = body.get("data") if isinstance(body.get("data"), dict) else {}
        return JSONResponse(mission.confirm(owner, client, lang, str(body.get("kind", ""))[:10], data))
    return JSONResponse({"error": "action"}, status_code=404)


async def _threaded(fn, *args):
    """Run a blocking generator (AI calls) in a thread, sending each line as soon as it is ready."""
    import asyncio
    loop, q, end = asyncio.get_running_loop(), asyncio.Queue(), object()

    def work():
        try:
            for line in fn(*args):
                loop.call_soon_threadsafe(q.put_nowait, line)
        except Exception as exc:              # never a broken stream: the page gets an error line
            print("[stream]", fn.__name__, exc)
            loop.call_soon_threadsafe(q.put_nowait, json.dumps({"done": True, "error": "ai"}) + "\n")
        finally:
            loop.call_soon_threadsafe(q.put_nowait, end)

    loop.run_in_executor(None, work)
    while True:
        line = await q.get()
        if line is end:
            break
        yield line


WEAK_BELOW, WEAK_MIN = 0.6, 2       # a chapter is weak under 60% of the points, from 2+ exercises


async def progress(request):
    """The progress panel: overall summary + chapters from weakest to strongest, per subject."""
    body = await _json_body(request)
    if _rate_limited(request, body, cheap=True):
        return _too_many()
    _, _, lang, _, _ = _clean(body)
    rows = db.progress(db.owner_of(body.get("token")))
    n = sum(r["n"] for r in rows)
    out = {"total": n, "avg": round(sum(r["avg"] * r["n"] for r in rows) / n, 3) if n else 0,
           "solved": sum(r["solved"] for r in rows), "hint": sum(r["hint"] for r in rows),
           "weak_below": WEAK_BELOW, "weak_min": WEAK_MIN, "subjects": {},
           "sims": db.sims(db.owner_of(body.get("token"))),
           "names": {k: list(v) for k, v in chapters.NAMES.items()}}   # for letters that switch language
    for r in rows:
        if not r["chapter"]:
            continue                    # tried before chapters were recorded: in the totals only
        r["name"] = chapters.name(r["chapter"], lang)
        r["weak"] = r["avg"] < WEAK_BELOW and r["n"] >= WEAK_MIN
        out["subjects"].setdefault(r["subject"], []).append(r)
    for lst in out["subjects"].values():
        lst.sort(key=lambda r: (r["avg"], -r["n"]))
    ranked = [r for lst in out["subjects"].values() for r in lst if r["n"] >= WEAK_MIN]
    if ranked:
        out["weakest"] = min(ranked, key=lambda r: r["avg"])["name"]
        out["weakest_key"] = min(ranked, key=lambda r: r["avg"])["chapter"]
        out["strongest"] = max(ranked, key=lambda r: r["avg"])["name"]
    return JSONResponse(out)


async def review_page(request):
    """Approve / reject a package of new exam material (link from the owner's e-mail)."""
    pid = request.path_params["pid"]
    if request.method == "POST":
        if _rate_limited(request, {}):
            return _too_many()
        raw = await _read_capped(request, 4096) or b""     # a tiny url-encoded form (t, d)
        form = {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace")).items()}
        token, wanted = form.get("t", ""), form.get("d", "")
    else:
        token, wanted = request.query_params.get("t", ""), request.query_params.get("d", "")
    body, status = review.page(pid, token[:100], wanted, request.method == "POST")
    return HTMLResponse(body, status_code=status, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


async def parents_api(request):
    """The parent's report, the student's side: see it, enter the address once (Pro; required)."""
    body = await _json_body(request)
    action = request.path_params["action"]
    if _rate_limited(request, body, cheap=action == "status"):
        return _too_many()
    owner = db.owner_of(body.get("token"))
    if not owner:
        return JSONResponse({"error": "token"})
    if action == "status":
        return JSONResponse(parents.status(owner))
    if action == "set":                    # once per student; then only the parent can stop it
        if not _pro(body):
            return JSONResponse({"error": "pro"})
        _, _, lang, _, _ = _clean(body)
        return JSONResponse(await run_in_threadpool(parents.set_parent, owner, body.get("email", ""),
                                                    body.get("name", ""), lang))
    return JSONResponse({"error": "action"}, status_code=404)


async def parent_page(request):
    """The link in the parent's mails: GET shows a button, POST confirms / stops."""
    token = request.path_params["token"][:100]
    if request.method == "POST":
        if _rate_limited(request, {}):
            return _too_many()
        raw = await _read_capped(request, 1024) or b""
        action = {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace")).items()}.get("a", "")
    else:
        action = request.query_params.get("a", "")
    action = "yes" if action == "yes" else "stop"
    body, status = await run_in_threadpool(parents.page, token, action, request.method == "POST")
    return HTMLResponse(body, status_code=status, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


async def delete_my_data(request):
    """'Delete my data': score history + anonymous statistics of this browser."""
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    owner = db.owner_of(body.get("token"))
    parents.forget(owner)                 # the parent's address too (app/parents.py)
    return JSONResponse({"deleted": db.delete_data(owner, body.get("client"))})


async def _read_capped(request, cap: int):
    """The raw request body, or None if it is bigger than cap (checked while reading)."""
    try:
        if int(request.headers.get("content-length") or 0) > cap:
            return None
    except ValueError:
        return None
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > cap:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


PHOTO_ERRORS = {"too_big": 413, "not_image": 415, "not_solution": 422}


def _photo_error(code: str):
    return JSONResponse({"error": code}, status_code=PHOTO_ERRORS.get(code, 400))


async def photo_read(request):
    """Photo sent from the laptop: body = the image bytes, ?quiz_id=…&client=…"""
    qp = request.query_params
    if _rate_limited(request, {"client": qp.get("client")}):
        return _too_many()
    info = quizzes.problem_of(str(qp.get("quiz_id", ""))[:64])
    if info is None:
        return JSONResponse({"error": "expired"}, status_code=404)
    data = await _read_capped(request, photos.MAX_PHOTO_BYTES)
    if data is None:
        return _photo_error("too_big")
    try:
        result = await run_in_threadpool(photos.read_photo, data, info[0])
    except LLMError as exc:
        return _ai_error(exc)
    db.log_event("photo", str(qp.get("client") or "anon"), str(qp.get("country") or ""), info[1],
                 "matematica", "text" in result)
    return JSONResponse(result) if "text" in result else _photo_error(result["error"])


async def photo_session(request):
    """The laptop asks for a one-time QR code so the photo can come from a phone."""
    body = await _json_body(request)
    if _rate_limited(request, body):
        return _too_many()
    info = quizzes.problem_of(str(body.get("quiz_id", ""))[:64])
    if info is None:
        return JSONResponse({"error": "expired"}, status_code=404)
    try:
        code = photos.new_session(info[0], info[1])
    except RuntimeError:
        return _too_many()
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    url = f"{proto}://{request.headers.get('host', request.url.netloc)}/p/{code}"
    return JSONResponse({"code": code, "url": url, "qr_svg": photos.qr_svg(url),
                         "expires_in": photos.SESSION_TTL})


async def photo_phone_page(request):
    return FileResponse(STATIC_DIR / "phone.html", headers={"Cache-Control": "no-store"})


async def photo_phone_info(request):
    return JSONResponse(photos.phone_info(request.path_params["code"][:32]))


async def photo_upload(request):
    """The phone sends the photo for its code; the text waits for the laptop to pick it up."""
    if _rate_limited(request, {}):
        return _too_many()
    code = request.path_params["code"][:32]
    session = photos.claim(code)
    if session is None:
        return JSONResponse({"error": "expired"}, status_code=404)
    data = await _read_capped(request, photos.MAX_PHOTO_BYTES)
    if data is None:
        photos.release(code)
        return _photo_error("too_big")
    try:
        result = await run_in_threadpool(photos.read_photo, data, session["problem"])
    except LLMError as exc:
        photos.release(code)
        return _ai_error(exc)
    db.log_event("photo_qr", "phone", "", session["lang"], "matematica", "text" in result)
    if "error" in result:
        photos.release(code)                    # blurry / not a solution: the phone may retake it
        return _photo_error(result["error"])
    photos.finish(code, result)
    return JSONResponse({"ok": True})


async def photo_status(request):
    return JSONResponse(photos.status(request.path_params["code"][:32]),
                        headers={"Cache-Control": "no-store"})


EVENT_KINDS = {"share_card", "level_up"}


async def event(request):
    """Small anonymous events from the UI (e.g. an achievement card was shared)."""
    body = await _json_body(request)
    kind = str(body.get("kind", ""))
    if kind not in EVENT_KINDS:
        return JSONResponse({"error": "unknown event"}, status_code=400)
    _, _, lang, client, country = _clean(body)
    db.log_event(kind, client, country, lang, None, True)
    return JSONResponse({"ok": True})


async def feedback(request):
    body = await _json_body(request)
    _, _, _, client, _ = _clean(body)
    db.log_feedback(client, bool(body.get("helpful")), str(body.get("kind", "ask")))
    return JSONResponse({"ok": True})


async def health(request):
    return JSONResponse({"status": "ok", "chunks": len(rag.INDEX.chunks)})


async def homepage(request):
    return FileResponse(STATIC_DIR / "index.html")


EN_DIR = DATA_DIR / "en"


async def doc_en(request):
    """English copy of an official PDF (same pages); falls back to the Romanian original."""
    rel = request.path_params["path"]
    target = (EN_DIR / rel).resolve()
    if rel.endswith(".pdf") and target.is_relative_to(EN_DIR.resolve()) and target.is_file():
        return FileResponse(target, media_type="application/pdf")
    return RedirectResponse("/data/" + quote(rel), status_code=302)


async def privacy_page(request):
    return FileResponse(STATIC_DIR / "privacy.html")


EVALS_DIR = Path(__file__).resolve().parent.parent / "evals"
HIDDEN = {"X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}


async def jury_page(request):
    """The jury's private page (evals/jury.py): the agent's exam (evals/run.py), reached only by a secret link."""
    from evals import jury
    if not jury.ok(request.path_params["token"]):
        return PlainTextResponse("Not found", status_code=404)
    if request.path_params.get("file") == "data.json":
        return FileResponse(EVALS_DIR / "results.json", media_type="application/json", headers=HIDDEN)
    if request.path_params.get("file"):
        return PlainTextResponse("Not found", status_code=404)
    return FileResponse(EVALS_DIR / "page.html", headers=HIDDEN)


app = Starlette(routes=[
    Route("/", homepage),
    Route("/privacy", privacy_page),
    Route("/juriu/{token}", jury_page),
    Route("/juriu/{token}/{file}", jury_page),
    Route("/review/{pid}", review_page, methods=["GET", "POST"]),
    Route("/api/parents/{action}", parents_api, methods=["POST"]),
    Route("/parinti/{token}", parent_page, methods=["GET", "POST"]),
    Route("/doc/en/{path:path}", doc_en),
    Route("/api/ask", ask, methods=["POST"]),
    Route("/api/quiz", quiz, methods=["POST"]),
    Route("/api/quiz/solution", quiz_solution, methods=["POST"]),
    Route("/api/quiz/check", quiz_check, methods=["POST"]),
    Route("/api/quiz/grade", quiz_grade, methods=["POST"]),
    Route("/api/quiz/run", quiz_run, methods=["POST"]),
    Route("/api/quiz/hint", quiz_hint, methods=["POST"]),
    Route("/api/progress", progress, methods=["POST"]),
    Route("/api/sim/start", sim_start, methods=["POST"]),
    Route("/api/tutor/{action}", tutor_api, methods=["POST"]),
    Route("/api/mission/{action}", mission_api, methods=["POST"]),
    Route("/api/sim/{action}", sim_action, methods=["POST"]),
    Route("/api/photo/read", photo_read, methods=["POST"]),
    Route("/api/photo/session", photo_session, methods=["POST"]),
    Route("/api/photo/upload/{code}", photo_upload, methods=["POST"]),
    Route("/api/photo/status/{code}", photo_status),
    Route("/api/photo/phone/{code}", photo_phone_info),
    Route("/p/{code}", photo_phone_page),
    Route("/api/history", history, methods=["POST"]),
    Route("/api/letter", letter, methods=["POST"]),
    Route("/api/pro/{action}", pro_api, methods=["POST"]),
    Route("/api/daily", daily_api, methods=["POST"]),
    Route("/api/sync/qr", sync_qr),
    Route("/api/sync/{action}", sync_api, methods=["POST"]),
    Route("/api/sessions", sessions),
    Route("/api/delete", delete_my_data, methods=["POST"]),
    Route("/api/event", event, methods=["POST"]),
    Route("/api/feedback", feedback, methods=["POST"]),
    Route("/health", health),
    Mount("/data", app=StaticFiles(directory=DATA_DIR), name="data"),
    # images of each exam item cut from the official PDFs (python -m app.pdf_crops)
    Mount("/crops", app=StaticFiles(directory=CROPS_DIR, check_dir=False), name="crops"),
    Mount("/static", app=StaticFiles(directory=STATIC_DIR), name="static"),
])