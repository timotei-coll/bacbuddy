"""The site's smoke detector: run every 5 minutes on the server by a systemd timer (deploy/monitor/install.sh).

It e-mails the owner (ALERT_EMAIL, else REVIEW_EMAIL) when something is wrong:
- the site does not answer, or answers slowly (from the server itself and from the internet);
- new errors in the server's log (Python errors, pages that failed with 5xx);
- tomorrow's problem of the day is still missing at 22:00 Romanian time;
- e-mails (parents, approvals) were refused by Resend;
- the disk is almost full;
- less than MONEY_LOW dollars are left for the AI (OpenRouter account or key limit, whichever ends first).
The same problem is mailed at most once an hour; when it is gone, one "solved" mail follows.
Only the standard library and app/mailer.py: it never touches the site's database for writing.

    python -m app.monitor            # one check (what the timer runs)
    python -m app.monitor --test     # sends one test alert
"""
import datetime
import html
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
STATE = Path(os.environ.get("MONITOR_STATE", "/var/lib/bacbuddy-monitor/state.json"))
LOCAL = os.environ.get("MONITOR_LOCAL_URL", "http://127.0.0.1:8000")
PUBLIC = os.environ.get("SITE_URL", "https://bacbuddy.app")
SLOW_SECS = 6            # GUESS: slower than this counts as "slow"
REPEAT_SECS = 3600       # the same problem is mailed again at most once an hour
DISK_FULL = 0.90
DAILY_BY_HOUR = 22       # tomorrow's problem of the day must exist by 22:00 Romanian time
MONEY_LOW = 2.0          # dollars left for the AI (OpenRouter) below which the owner is warned
ERROR_LINES = re.compile(r"Traceback|\bERROR\b|Exception:|\" 5\d\d ")
MAIL_FAILED = re.compile(r"Resend refused|mail failed|\[parents?\].*fail", re.I)


def _env():
    try:
        from dotenv import load_dotenv
        load_dotenv(APP / ".env")
    except ImportError:
        pass


def _ro_offset(ts: float) -> int:
    """Hours ahead of UTC in Romania: 3 in summer time (last Sunday of March to last Sunday of October), else 2.
    The same rule as app/attempts.py, copied so the monitor never opens the site's database."""
    u = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)

    def switch(month):
        last = datetime.date(u.year, month, 31)
        day = last - datetime.timedelta(days=(last.weekday() + 1) % 7)
        return datetime.datetime(day.year, day.month, day.day, 1, tzinfo=datetime.timezone.utc)
    return 3 if switch(3) <= u < switch(10) else 2


def _ro_hour(ts: float) -> int:
    return (datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).hour + _ro_offset(ts)) % 24


def _get(url: str, timeout: int = 15):
    t = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "bacbuddy-monitor/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            r.read(2000)
            return r.status, time.time() - t
    except urllib.error.HTTPError as exc:
        return exc.code, time.time() - t
    except Exception as exc:              # no answer at all
        return str(exc)[:120], time.time() - t


def _journal(since: float) -> list:
    try:
        out = subprocess.run(["journalctl", "-u", "bacbuddy", "--since", f"@{int(since)}", "-o", "cat", "--no-pager"],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return out.splitlines()


def _money():
    """Dollars left for the AI: the smaller of the account's credit and the key's limit. None if unknown."""
    base = (os.getenv("AI_BASE_URL") or os.getenv("INFERENCE_BASE_URL") or "https://openrouter.ai/api/v1").rstrip("/")
    key = (os.getenv("AI_API_KEY") or os.getenv("INFERENCE_API_KEY") or "").strip()
    if not key or "openrouter.ai" not in base:
        return None
    left = []
    for path, pick in (("/credits", lambda d: d["total_credits"] - d["total_usage"]),
                       ("/key", lambda d: d["limit_remaining"])):
        try:
            req = urllib.request.Request(base + path, headers={"Authorization": f"Bearer {key}",
                                                              "User-Agent": "bacbuddy-monitor/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                v = pick(json.load(r)["data"])
            if v is not None:
                left.append(float(v))
        except Exception:                 # unknown is not an alert: the other checks still run
            pass
    return min(left) if left else None


def checks(now: float, since: float, journal=_journal, get=_get, money=_money) -> dict:
    """{problem key: text} of everything wrong right now ({} = all good)."""
    bad = {}
    code, secs = get(LOCAL + "/health")
    if code != 200:
        bad["down"] = f"Serverul nu răspunde la /health ({code})."
    elif secs > SLOW_SECS:
        bad["slow"] = f"Serverul răspunde greu: {secs:.1f} secunde la /health."
    code, secs = get(PUBLIC + "/")
    if code != 200 and "down" not in bad:
        bad["public"] = f"bacbuddy.app nu se deschide de pe internet ({code}), deși serverul merge."
    lines = journal(since)
    errors = [l for l in lines if ERROR_LINES.search(l)]
    if errors:
        bad["errors"] = f"{len(errors)} erori noi în jurnalul serverului. Ultimele:\n" + "\n".join(e[-300:] for e in errors[-5:])
    mails = [l for l in lines if MAIL_FAILED.search(l)]
    if mails:
        bad["mail"] = f"{len(mails)} mailuri n-au plecat. Ultimul:\n{mails[-1][-300:]}"
    if _ro_hour(now) >= DAILY_BY_HOUR:
        tomorrow = (datetime.datetime.fromtimestamp(now + _ro_offset(now) * 3600, datetime.timezone.utc)
                    + datetime.timedelta(days=1)).date().isoformat()
        missing = _daily_missing(tomorrow)
        if missing:
            bad["daily"] = f"Problema zilei de mâine ({tomorrow}) nu e făcută încă la: {', '.join(missing)}."
    du = shutil.disk_usage("/")
    if du.used / du.total > DISK_FULL:
        bad["disk"] = f"Discul serverului e plin în proporție de {du.used / du.total:.0%}."
    left = money()
    if left is not None and left < MONEY_LOW:
        bad["money"] = (f"Mai sunt doar ${left:.2f} pentru AI pe OpenRouter. Când se termină, Profesorul, corectarea "
                        f"și problema zilei se opresc. Adaugă credit pe openrouter.ai.")
    return bad


def _daily_missing(day: str) -> list:
    db = APP / "index" / "bacbuddy.db"
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        have = {r[0] for r in c.execute("SELECT subject FROM daily WHERE day=? AND lang='ro' AND owner=''", (day,))}
        c.close()
    except sqlite3.Error as exc:
        return [f"baza de date nu se poate citi ({exc})"]
    return [s for s in ("matematica", "informatica") if s not in have]


TITLES = {"down": "site-ul nu merge", "slow": "site-ul merge greu", "public": "bacbuddy.app nu se deschide",
          "errors": "erori noi pe server", "mail": "mailuri care n-au plecat", "daily": "lipsește problema zilei",
          "disk": "discul e aproape plin", "money": "se termină banii pentru AI", "test": "alertă de probă"}


def _mail(subject: str, items: list, solved: bool = False) -> str:
    from app import mailer
    to = (os.environ.get("ALERT_EMAIL") or os.environ.get("REVIEW_EMAIL") or "").strip()
    if not to:
        return "no address"
    colour = "#1f6b4f" if solved else "#b3412e"
    body = "".join(f'<div style="border-left:3px solid {colour};background:#fbf7ea;padding:10px 14px;margin:0 0 10px;'
                   f'border-radius:0 10px 10px 0"><b>{html.escape(TITLES.get(k, k))}</b><div style="white-space:pre-wrap;'
                   f'font-family:Consolas,monospace;font-size:13px;margin-top:4px">{html.escape(t)}</div></div>'
                   for k, t in items)
    page = (f'<div style="background:#f6f1e4;padding:24px 12px;font-family:Georgia,serif;color:#2b2a26">'
            f'<div style="max-width:560px;margin:0 auto;background:#fffdf6;border-radius:16px;padding:22px 24px">'
            f'<div style="font-family:Arial,sans-serif;font-size:12px;letter-spacing:3px;color:#1f6b4f;font-weight:bold">BACBUDDY · '
            f'{"REZOLVAT" if solved else "ALERTĂ"}</div><h1 style="font-size:21px;font-weight:normal;margin:10px 0 14px">'
            f'{html.escape(subject)}</h1>{body}<p style="font-family:Arial,sans-serif;font-size:12px;color:#7a705a">'
            f'Verificatorul rulează la 5 minute pe server (app/monitor.py). Aceeași problemă vine cel mult o dată pe oră. '
            f'{time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}</p></div></div>')
    try:
        return mailer.send(to, "BacBuddy · " + subject, page, dry_run_dir=Path(os.environ.get("MONITOR_MAIL_DIR", "/tmp")))
    except Exception as exc:              # the alert itself failed: at least the log has it
        print("[monitor] alert mail failed:", exc)
        return "failed"


def run(now: float = None, journal=_journal, get=_get, money=_money) -> dict:
    now = now or time.time()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    since = state.get("last", now - 300)
    left = money()                           # asked once: "unknown" must not count as "solved"
    bad = checks(now, since, journal, get, lambda: left)
    open_ = state.get("open", {})            # key -> time of the last mail about it
    due = [(k, t) for k, t in bad.items() if now - open_.get(k, 0) >= REPEAT_SECS]
    gone = [k for k in open_ if k not in bad and k not in ("errors", "mail") and not (k == "money" and left is None)]
    # errors and refused mails are events, not states: they are "solved" after an hour without new ones
    gone += [k for k in ("errors", "mail") if k in open_ and k not in bad and now - open_[k] >= REPEAT_SECS]
    sent = {}
    if due:
        sent["alert"] = _mail(", ".join(TITLES.get(k, k) for k, _ in due), due)
        for k, _ in due:
            open_[k] = now
    if gone:
        sent["solved_mail"] = _mail("rezolvat: " + ", ".join(TITLES.get(k, k) for k in gone),
                               [(k, "Nu se mai vede la ultima verificare.") for k in gone], solved=True)
        for k in gone:
            open_.pop(k, None)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"last": now, "open": open_, "bad": sorted(bad)}))
    out = {"bad": sorted(bad), "mailed": [k for k, _ in due], "solved": gone, **sent}
    if bad or gone:
        print("[monitor]", out)
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(APP))
    _env()
    if "--test" in sys.argv:
        print(_mail("alertă de probă", [("test", "Dacă citești asta, alertele ajung la tine. Nu e nimic stricat.")]))
    else:
        run()
