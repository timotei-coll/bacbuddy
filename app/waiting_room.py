"""The waiting room for problems the AI could not settle: the owner (REVIEW_EMAIL) is the last resort.

Everything is checked by rules or by two AI agents first (app/tutor.py makes exercises, app/quiz.py
grades). A case comes here only when the two agents disagree, cannot reach a result, or would need a
method outside the Baccalaureate syllabus. It is kept (state "waiting-room", newest last) and e-mailed; the student
is never stopped by it (the agent gives an official exercise instead, or the grading waits for a person).
At most MAIL_PER_DAY mails a day: past that the cases are only kept, and the next mail says how many."""
import datetime
import html
import os
import threading
import time
import uuid

from app import db, mailer

SECOND_MODEL = os.getenv("TUTOR_GEN_MODEL", "google/gemini-3.8-flash")   # the second agent (another model)
KEEP, MAIL_PER_DAY = 300, 15
_lock = threading.Lock()
KEY = "waiting-room"

REASONS = {
    "disagree": "Cei doi agenți AI au ajuns la rezultate diferite.",
    "unknown": "Agenții AI nu au știut să o rezolve sau nu au ajuns la un rezultat.",
    "off_syllabus": "Rezolvarea cere metode care nu sunt în programa de Bacalaureat.",
}


def add(kind: str, reason: str, subject: str, problem: str, details: dict, dedupe: str = "") -> bool:
    """Keep a case and e-mail it (within the daily cap). `dedupe`: one case per key (e.g. a quiz id)."""
    now = time.time()
    day = datetime.date.today().isoformat()
    with _lock:
        room = db.state_get(KEY) or {"cases": [], "mails": {}}
        if dedupe and any(c.get("dedupe") == dedupe for c in room["cases"][-60:]):
            return False
        case = {"id": uuid.uuid4().hex[:10], "ts": now, "kind": kind, "reason": reason, "subject": subject,
                "problem": str(problem)[:4000], "details": {k: str(v)[:2500] for k, v in details.items()},
                "dedupe": dedupe, "status": "waiting"}
        room["cases"] = (room["cases"] + [case])[-KEEP:]
        sent = room["mails"].get(day, 0)
        mail = sent < MAIL_PER_DAY
        room["mails"] = {day: sent + (1 if mail else 0)}
        waiting = sum(1 for c in room["cases"] if c["status"] == "waiting")
        db.state_put(KEY, room)
    print(f"[waiting-room] {kind}/{reason} {subject} · {waiting} waiting")
    if mail:
        _mail(case, waiting)
    return True


def _mail(case: dict, waiting: int):
    to = os.environ.get("REVIEW_EMAIL", "").strip()
    if not to:
        print("[waiting-room] REVIEW_EMAIL not set; the case is only kept")
        return
    e = html.escape
    what = {"exercise": "Exercițiu nou făcut de AI", "answer": "Corectarea unui răspuns",
            "solution": "Corectarea unei rezolvări pe barem"}.get(case["kind"], case["kind"])
    rows = "".join(f"<p><b>{e(k)}:</b></p><pre style='white-space:pre-wrap;background:#f4f1ea;padding:8px'>{e(v)}</pre>"
                   for k, v in case["details"].items())
    body = f"""<div style="font:15px/1.5 system-ui;max-width:700px">
<h2>BacBuddy · sala de așteptare</h2>
<p><b>{e(what)}</b> · {e(case['subject'])}<br><b>De ce:</b> {e(REASONS.get(case['reason'], case['reason']))}</p>
<p><b>Problema:</b></p><pre style="white-space:pre-wrap;background:#eef4ef;padding:10px">{e(case['problem'])}</pre>
{rows}
<p style="color:#777">Caz {e(case['id'])} · {waiting} în așteptare · elevul nu a fost oprit (agentul a mers mai departe).</p></div>"""
    try:
        short = {"disagree": "agenții nu s-au înțeles", "unknown": "agenții n-au știut",
                 "off_syllabus": "în afara programei"}.get(case["reason"], case["reason"])
        mailer.send(to, f"BacBuddy · problemă în așteptare ({short})", body)
    except Exception as exc:                     # a mail failure never breaks the student's page
        print("[waiting-room] mail failed:", exc)
