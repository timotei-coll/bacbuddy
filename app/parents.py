"""The parent of a Pro student: their e-mail, the double opt-in and the stop.

1. The student (Pro) writes the parent's address in the Profesor mode (and, optionally, the first name
   the report should use).
2. The parent gets ONE mail asking to confirm. Nothing else is sent until they press the button on
   the page the link opens (a POST: mail scanners that open links can't confirm by themselves).
3. OWNER'S RULE (26 Dec 2026): the address is REQUIRED for every Pro student, whatever their age, and
   asked once per student (linked browsers share it). After it is given the student can neither change
   nor stop it; only the parent can stop the report (link in every mail). If the parent never confirms,
   the address is forgotten after 14 days and the Pro mode asks again.
4. "Delete my data" removes the address.

The student never sees the signals of the report (app/signals.py): they only see that a report is on,
and the screen where they enter the address says what it contains."""
import hashlib
import hmac
import html
import os
import re
import secrets
import time
from pathlib import Path

from app import db, mailer

SITE = os.environ.get("SITE_URL", "https://bacbuddy.app")
SETS_PER_DAY = 3           # addresses a student may enter in a day (each one sends a confirmation mail)
MAILS_PER_DAY = 90         # all parent mails (invitations, stops, weekly reports) in a day: under Resend's
                           # free plan (100 a day). GUESS of the plan: raise it if the account is paid.
PENDING_DAYS = 14          # an unconfirmed address is forgotten after this
EMAIL = re.compile(r"[^@\s<>\"']{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}")

_ready_done = False


def _ready():
    global _ready_done
    if _ready_done:
        return
    with db._lock:
        db._conn.execute("""CREATE TABLE IF NOT EXISTS parents (
            owner TEXT PRIMARY KEY, email TEXT, name TEXT, lang TEXT, status TEXT, token TEXT,
            ts REAL, confirmed REAL, stopped REAL, stopped_by TEXT, last_report REAL)""")
        db._conn.execute("CREATE TABLE IF NOT EXISTS parent_mails (day TEXT, key TEXT, n INTEGER, PRIMARY KEY (day, key))")
        db._conn.commit()
    _ready_done = True


def _hash(token: str) -> str:
    return hashlib.sha256(str(token).encode()).hexdigest()


def _secret() -> bytes:
    """A random key kept on the server (db state), made once: the links are derived from it, so the
    weekly report can put the same stop link in every mail while the database keeps only a hash."""
    s = db.state_get("parents-secret")
    if not s or not s.get("k"):
        s = {"k": secrets.token_hex(32)}
        db.state_put("parents-secret", s)
    return bytes.fromhex(s["k"])


def _token(owner: str, ts: float) -> str:
    return hmac.new(_secret(), f"{owner}:{ts!r}".encode(), hashlib.sha256).hexdigest()[:40]


def _today() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


def _count(key: str, limit: int) -> bool:
    """Counts one more for today; False if the limit is already reached."""
    with db._lock:
        row = db._conn.execute("SELECT n FROM parent_mails WHERE day=? AND key=?", (_today(), key)).fetchone()
        if row and row[0] >= limit:
            return False
        db._conn.execute("INSERT INTO parent_mails VALUES (?,?,1) ON CONFLICT(day, key) DO UPDATE SET n=n+1", (_today(), key))
        db._conn.commit()
    return True


def _row(owner: str):
    _ready()
    with db._lock:
        r = db._conn.execute("SELECT email, name, lang, status, ts, confirmed, stopped, stopped_by, last_report "
                             "FROM parents WHERE owner=?", (owner,)).fetchone()
    if not r:
        return None
    keys = ("email", "name", "lang", "status", "ts", "confirmed", "stopped", "stopped_by", "last_report")
    d = dict(zip(keys, r))
    if d["status"] == "pending" and time.time() - d["ts"] > PENDING_DAYS * 86400:
        return None
    return d


def _mask(email: str) -> str:
    """m***@gmail.com: what the student's screen shows."""
    user, _, host = email.partition("@")
    return (user[:1] + "***@" + host) if host else ""


def status(owner: str) -> dict:
    """What the student's screen shows (never the full address back, never the signals).
    required = the Pro mode must ask for the address now."""
    r = _row(owner) if owner else None
    if not r:
        return {"status": "none", "required": True}
    return {"status": r["status"], "email": _mask(r["email"]), "name": r["name"] or "",
            "stopped_by": r["stopped_by"] or "", "since": r["confirmed"] or r["ts"], "required": False}


# ---------------------------------------------------------------- the mails

STYLE = ("font-family:Georgia,'Times New Roman',serif;background:#f6f1e4;color:#1f2a24;padding:28px 12px")
CARD = ("max-width:560px;margin:0 auto;background:#fffdf6;border:1px solid #e6dcc3;border-radius:16px;"
        "padding:28px 28px 22px;line-height:1.55;font-size:16px")
BTN = ("display:inline-block;background:#1f6b4f;color:#fffdf6;text-decoration:none;padding:13px 26px;"
       "border-radius:999px;font-weight:bold;font-family:Arial,sans-serif;font-size:15px")


def frame(inner: str, foot: str = "") -> str:
    return (f'<div style="{STYLE}"><div style="{CARD}">'
            f'<div style="font-family:Arial,sans-serif;font-size:13px;letter-spacing:3px;color:#1f6b4f;font-weight:bold">'
            f'BACBUDDY</div>{inner}</div>'
            f'<div style="max-width:560px;margin:14px auto 0;font-family:Arial,sans-serif;font-size:12px;color:#7a705a;'
            f'text-align:center;line-height:1.5">{foot}</div></div>')


TEXT = {
    "ro": {
        "c_subject": "Confirmați raportul săptămânal BacBuddy",
        "c_title": "Copilul dumneavoastră vrea să vă arate cum învață",
        "c_body": ("{who} folosește <b>BacBuddy</b>, un profesor AI pentru pregătirea la Bacalaureat (Matematică și "
                   "Informatică), și v-a trimis această invitație.<br><br>Dacă acceptați, primiți <b>duminică seara, o dată "
                   "pe săptămână</b>, un mail scurt cu: câte zile și cât a lucrat, nota estimată și cât mai are până la "
                   "scopul ales, rezultatul ultimei simulări și <b>cel mult două sfaturi pentru părinți</b>, bazate pe felul "
                   "în care lucrează (de exemplu, dacă greșelile par de oboseală). Nu primiți răspunsurile lui/ei, nici "
                   "conversațiile cu Profesorul."),
        "c_btn": "Da, vreau raportul",
        "c_foot": ("Nu știți despre ce e vorba? Ignorați acest mail: nu veți mai primi nimic de la noi. "
                   "Adresa dumneavoastră se șterge singură în 14 zile dacă nu confirmați."),
        "who_named": "{name}", "who": "Copilul dumneavoastră",
        "s_subject": "Raportul săptămânal BacBuddy a fost oprit",
        "s_title": "Raportul a fost oprit",
        "s_body_student": ("{who} a oprit raportul săptămânal de pe BacBuddy, așa că nu mai primiți mailurile de duminică. "
                           "Dacă vreți să-l porniți din nou, poate trimite o nouă invitație din contul său."),
        "s_body_new": ("{who} a ales să trimită raportul săptămânal de pe BacBuddy la o altă adresă, așa că nu le mai "
                       "primiți pe aceasta."),
        "s_foot": "Acesta este ultimul mail de la BacBuddy pentru această adresă.",
    },
    "en": {
        "c_subject": "Confirm the BacBuddy weekly report",
        "c_title": "Your child would like to show you how they study",
        "c_body": ("{who} uses <b>BacBuddy</b>, an AI tutor for the Romanian Baccalaureate (Mathematics and Computer "
                   "Science), and sent you this invitation.<br><br>If you accept, you get a short mail <b>once a week, on "
                   "Sunday evening</b>, with: how many days and how much they studied, the estimated grade and how far it "
                   "is from their goal, the last mock exam, and <b>at most two tips for parents</b> based on how they work "
                   "(for example, if mistakes seem to come from tiredness). You never get their answers or their chats "
                   "with the tutor."),
        "c_btn": "Yes, send me the report",
        "c_foot": ("Don't know what this is? Ignore this mail: you won't hear from us again. "
                   "Your address is deleted by itself in 14 days if you don't confirm."),
        "who_named": "{name}", "who": "Your child",
        "s_subject": "The BacBuddy weekly report was stopped",
        "s_title": "The report was stopped",
        "s_body_student": ("{who} stopped the weekly BacBuddy report, so you won't get the Sunday mails any more. "
                           "To start it again, they can send a new invitation from their account."),
        "s_body_new": "{who} chose to send the weekly BacBuddy report to another address, so this one won't get it any more.",
        "s_foot": "This is the last mail from BacBuddy to this address.",
    },
}


def _who(t: dict, name: str) -> str:
    return html.escape(name) if name else t["who"]


def confirm_mail(name: str, lang: str, token: str) -> tuple:
    t = TEXT[lang]
    link = f"{SITE}/parinti/{token}?a=yes"
    inner = (f'<h1 style="font-size:24px;margin:14px 0 12px;font-weight:normal">{t["c_title"]}</h1>'
             f'<p style="margin:0 0 22px">{t["c_body"].format(who=_who(t, name))}</p>'
             f'<p style="margin:0 0 8px"><a href="{link}" style="{BTN}">{t["c_btn"]}</a></p>')
    return t["c_subject"], frame(inner, t["c_foot"])


def stopped_mail(name: str, lang: str, why: str) -> tuple:
    t = TEXT[lang]
    body = t["s_body_new" if why == "new" else "s_body_student"].format(who=_who(t, name))
    inner = (f'<h1 style="font-size:22px;margin:14px 0 12px;font-weight:normal">{t["s_title"]}</h1>'
             f'<p style="margin:0">{body}</p>')
    return t["s_subject"], frame(inner, t["s_foot"])


def _send(to: str, subject: str, body: str) -> str:
    if not _count("all", MAILS_PER_DAY):
        print("[parents] daily mail limit reached")
        return "limit"
    try:
        return mailer.send(to, subject, body, dry_run_dir=Path(os.environ.get("PARENT_MAIL_DIR", "data")))
    except Exception as exc:              # a failed mail never breaks the student's page
        print("[parents] mail failed:", str(exc)[:200])
        return "failed"


# ---------------------------------------------------------------- the student's side

def set_parent(owner: str, email: str, name: str, lang: str) -> dict:
    """The student enters (or changes) the address: a confirmation mail goes out."""
    if not owner:
        return {"error": "token"}
    email = str(email or "").strip()[:254]
    if not EMAIL.fullmatch(email):
        return {"error": "email"}
    name = re.sub(r"[<>\"&{}\[\]]", "", str(name or "")).strip()[:30]
    lang = "en" if lang == "en" else "ro"
    if _row(owner):                        # given once: the student can't change it (only an unconfirmed
        return {"error": "locked", **status(owner)}   # address expires, after 14 days)
    if not _count("set:" + owner, SETS_PER_DAY):
        return {"error": "limit"}
    now = time.time()
    token = _token(owner, now)
    with db._lock:
        db._conn.execute("INSERT OR REPLACE INTO parents VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (owner, email, name, lang, "pending", _hash(token), now, None, None, None, None))
        db._conn.commit()
    sent = _send(email, *confirm_mail(name, lang, token))
    return {"ok": True, "sent": sent, **status(owner)}


def stop_by_student(owner: str) -> dict:
    """Not reachable from the site any more (owner's rule: the student can't stop the report); kept for
    a support request handled by the owner."""
    return _stop_by_student(owner)


def _stop_by_student(owner: str) -> dict:
    r = _row(owner) if owner else None
    if not r or r["status"] not in ("pending", "active"):
        return status(owner)
    with db._lock:
        db._conn.execute("UPDATE parents SET status='stopped', stopped=?, stopped_by='student' WHERE owner=?",
                         (time.time(), owner))
        db._conn.commit()
    if r["status"] == "active":            # a confirmed parent always learns it was stopped
        _send(r["email"], *stopped_mail(r["name"], r["lang"], "student"))
    return status(owner)


def forget(owner: str):
    """'Delete my data'."""
    if not owner:
        return
    _ready()
    with db._lock:
        db._conn.execute("DELETE FROM parents WHERE owner=?", (owner,))
        db._conn.commit()


# ---------------------------------------------------------------- the parent's side (the link in the mail)

def by_token(token: str):
    _ready()
    with db._lock:
        r = db._conn.execute("SELECT owner, status, lang, name FROM parents WHERE token=?", (_hash(token),)).fetchone()
    return r


PAGE_TEXT = {
    "ro": {"title": "Raportul săptămânal BacBuddy", "yes_q": "Confirmați că vreți să primiți raportul săptămânal?",
           "yes_btn": "Confirm", "yes_done": "✅ Gata. Primul raport vine duminică seara.",
           "stop_q": "Vreți să nu mai primiți raportul săptămânal?", "stop_btn": "Opresc raportul",
           "stop_done": "Raportul a fost oprit. Nu mai primiți mailuri de la BacBuddy pe această adresă.",
           "bad": "Linkul nu mai este valabil.", "already_on": "Raportul este deja pornit.",
           "already_off": "Raportul este deja oprit.", "stop_link": "Nu mai vreau raportul"},
    "en": {"title": "BacBuddy weekly report", "yes_q": "Do you confirm you want the weekly report?",
           "yes_btn": "Confirm", "yes_done": "✅ Done. The first report comes on Sunday evening.",
           "stop_q": "Do you want to stop the weekly report?", "stop_btn": "Stop the report",
           "stop_done": "The report was stopped. You won't get mails from BacBuddy at this address any more.",
           "bad": "This link is no longer valid.", "already_on": "The report is already on.",
           "already_off": "The report is already stopped.", "stop_link": "Stop the report"},
}


def _page(lang: str, body: str) -> str:
    t = PAGE_TEXT[lang]
    btn = BTN.replace("display:inline-block;", "display:inline-block;border:0;cursor:pointer;")
    return ("<!DOCTYPE html><html lang=\"%s\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" "
            "content=\"width=device-width,initial-scale=1\"><meta name=\"robots\" content=\"noindex\">"
            "<title>%s</title></head><body style=\"margin:0\">%s</body></html>"
            % (lang, t["title"], frame(f'<h1 style="font-size:22px;margin:14px 0 14px;font-weight:normal">{t["title"]}</h1>'
                                       + body.replace("{BTN}", btn))))


def page(token: str, action: str, posted: bool) -> tuple:
    """(html, status) for the link in the mails: GET shows a button, POST does it."""
    r = by_token(str(token or "")[:100])
    lang = (r[2] if r else "ro") or "ro"
    t = PAGE_TEXT[lang]
    if not r:
        return _page(lang, f"<p>{t['bad']}</p>"), 404
    owner, st = r[0], r[1]
    if action == "yes":
        if st == "active":
            return _page(lang, f"<p>{t['already_on']}</p>"), 200
        if st != "pending" or not _row(owner):
            return _page(lang, f"<p>{t['bad']}</p>"), 410
        if posted:
            with db._lock:
                db._conn.execute("UPDATE parents SET status='active', confirmed=? WHERE owner=?", (time.time(), owner))
                db._conn.commit()
            return _page(lang, f"<p>{t['yes_done']}</p>"), 200
        return _page(lang, f'<p>{t["yes_q"]}</p><form method="post"><input type="hidden" name="a" value="yes">'
                           f'<button style="{{BTN}}">{t["yes_btn"]}</button></form>'), 200
    # stop
    if st == "stopped":
        return _page(lang, f"<p>{t['already_off']}</p>"), 200
    if posted:
        with db._lock:
            db._conn.execute("UPDATE parents SET status='stopped', stopped=?, stopped_by='parent' WHERE owner=?",
                             (time.time(), owner))
            db._conn.commit()
        return _page(lang, f"<p>{t['stop_done']}</p>"), 200
    return _page(lang, f'<p>{t["stop_q"]}</p><form method="post"><input type="hidden" name="a" value="stop">'
                       f'<button style="{{BTN}}">{t["stop_btn"]}</button></form>'), 200


def stop_link(owner: str) -> str:
    """For the weekly report: the same stop link in every mail (derived again, never stored)."""
    r = _row(owner)
    return f"{SITE}/parinti/{_token(owner, r['ts'])}?a=stop" if r else ""
