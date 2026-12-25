"""The waiting room for new exam material: nothing reaches the site before the owner approves it.

A package is a folder /opt/bacbuddy/staging/<id>/ uploaded by deploy/stage.ps1:
    bacbuddy-deploy.tar, index files, crops.tar   what a normal deploy would install
    attachments/*.pdf                              the new official PDFs, for the owner to check
    report.md                                      what the agent found, built and checked
    meta.json                                      {"id", "created", "commit", "token_sha256", ...}

    python -m app.review nothing "<text>"   e-mails the owner that a run found nothing new (the text says what
                                       was checked); every run ends with a mail, so silence means a broken run
    python -m app.review send <id>     e-mails the owner (REVIEW_EMAIL in .env) with the PDFs and two
                                       links: Approve / Reject (each opens a page with a confirm button,
                                       so mail scanners that open links cannot decide anything)

Approving only writes DECISION=approved; the root service deploy/approvals/apply.sh (started by a
systemd path unit) installs it exactly like deploy.ps1 does. The web app never gets more rights."""
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from app import mailer

load_dotenv()

STAGING = Path(os.environ.get("STAGING_DIR", Path(__file__).resolve().parent.parent / "staging"))
SITE = os.environ.get("SITE_URL", "https://bacbuddy.app")
VALID_DAYS = 30
_ID = re.compile(r"^[a-z0-9-]{6,40}$")


def _dir(pid: str):
    return STAGING / pid if _ID.match(pid or "") and (STAGING / pid / "meta.json").is_file() else None


def meta(pid: str):
    d = _dir(pid)
    return json.loads((d / "meta.json").read_text(encoding="utf-8")) if d else None


def decision(pid: str) -> str:
    d = _dir(pid)
    f = d / "DECISION" if d else None
    return f.read_text().strip() if f and f.is_file() else ""


def token_ok(pid: str, token: str) -> bool:
    m = meta(pid)
    if not m or not token or time.time() - m.get("created", 0) > VALID_DAYS * 86400:
        return False
    return hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(), m.get("token_sha256", ""))


def decide(pid: str, token: str, choice: str) -> str:
    """'approved' / 'rejected' once; later calls return the decision already taken."""
    if not token_ok(pid, token) or choice not in ("approved", "rejected"):
        return "invalid"
    done = decision(pid)
    if done:
        return done
    (_dir(pid) / "DECISION").write_text(choice)
    (STAGING / ".trigger").write_text(pid)      # wakes the root installer (systemd path unit)
    return choice


def new_token(pid: str) -> str:
    """A fresh one-time secret for the e-mail links (only its hash is kept)."""
    m = meta(pid)
    token = secrets.token_urlsafe(32)
    m["token_sha256"] = hashlib.sha256(token.encode()).hexdigest()
    m["created"] = time.time()
    (_dir(pid) / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return token


def _report_html(pid: str) -> str:
    f = _dir(pid) / "report.md"
    text = f.read_text(encoding="utf-8") if f.is_file() else "(fără raport)"
    return "<pre style='white-space:pre-wrap;font:14px/1.5 system-ui'>" + html.escape(text[:20000]) + "</pre>"


def send(pid: str) -> str:
    to = os.environ.get("REVIEW_EMAIL", "").strip()
    if not to:
        raise SystemExit("REVIEW_EMAIL is not set in .env")
    token = new_token(pid)
    link = f"{SITE}/review/{pid}?t={token}"
    m = meta(pid)
    body = f"""<div style="font:15px/1.5 system-ui;max-width:640px">
<h2>BacBuddy: material nou de verificat</h2>
<p>Agentul a găsit {html.escape(str(m.get('summary', 'subiecte noi')))}. PDF-urile oficiale sunt atașate,
iar raportul e mai jos. <b>Nimic nu e pe site până nu aprobi.</b></p>
<p><a href="{link}&d=approved" style="background:#3ccf8e;color:#062a1a;padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:700">✅ Aprob</a>
&nbsp; <a href="{link}&d=rejected" style="background:#ff6b6b;color:#2a0606;padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:700">❌ Respinge</a></p>
<p style="color:#666;font-size:13px">Linkurile merg {VALID_DAYS} de zile, o singură decizie. Pagina care se deschide cere încă o confirmare.</p>
{_report_html(pid)}</div>"""
    files = sorted((_dir(pid) / "attachments").glob("*.pdf"))
    return mailer.send(to, f"BacBuddy · verifică materialul nou ({pid})", body, files, dry_run_dir=_dir(pid))


def nothing(text: str, subject: str = "BacBuddy · agentul de subiecte: nimic nou") -> str:
    """The mail of a run that found no new official material (so the owner knows the agent did run)."""
    to = os.environ.get("REVIEW_EMAIL", "").strip()
    if not to:
        raise SystemExit("REVIEW_EMAIL is not set in .env")
    body = f"""<div style="font:15px/1.5 system-ui;max-width:640px">
<h2>BacBuddy: nu am găsit subiecte noi</h2>
<p>Agentul a verificat site-urile oficiale (subiecte.edu.ro) la Matematică M_mate-info și Informatică C/C++.
<b>Nu e nimic nou de pus pe site</b>, deci nu ai nimic de aprobat.</p>
<pre style='white-space:pre-wrap;font:13px/1.5 system-ui;background:#f4f4f4;padding:12px;border-radius:8px'>{html.escape(text[:8000])}</pre>
<p style="color:#666;font-size:13px">Următoarea rulare: 15 ianuarie / aprilie / iulie / octombrie.</p></div>"""
    out = STAGING / "_runs"
    out.mkdir(parents=True, exist_ok=True)
    return mailer.send(to, subject, body, (), dry_run_dir=out)


PAGE = """<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>BacBuddy · verificare material nou</title>
<style>body{{font:16px/1.5 system-ui;background:#0b1020;color:#e8ecf8;margin:0;padding:24px}}main{{max-width:680px;margin:auto}}
button{{font:inherit;font-weight:700;border:0;border-radius:10px;padding:12px 20px;cursor:pointer}}
.ok{{background:#3ccf8e;color:#062a1a}}.no{{background:#ff6b6b;color:#2a0606}}pre{{background:#121a33;padding:14px;border-radius:10px}}</style></head>
<body><main><h1>Material nou: {pid}</h1>{body}</main></body></html>"""


def page(pid: str, token: str, wanted: str, posted: bool) -> tuple:
    """(html, status) for GET (confirm form) and POST (records the decision)."""
    if not token_ok(pid, token):
        return PAGE.format(pid=html.escape(pid), body="<p>Link invalid sau expirat.</p>"), 403
    if posted:
        got = decide(pid, token, wanted)
        msg = {"approved": "✅ Aprobat. Pachetul se publică pe site în câteva minute; primești un mail când e gata.",
               "rejected": "❌ Respins. Nimic nu ajunge pe site."}.get(got, "Decizie invalidă.")
        return PAGE.format(pid=html.escape(pid), body=f"<p>{msg}</p>"), 200
    done = decision(pid)
    if done:
        return PAGE.format(pid=html.escape(pid), body=f"<p>Decizia a fost deja luată: <b>{done}</b>.</p>"), 200
    label, cls = ("Confirm: publică pe site", "ok") if wanted == "approved" else ("Confirm: respinge", "no")
    form = (f'<form method="post"><input type="hidden" name="t" value="{html.escape(token)}">'
            f'<input type="hidden" name="d" value="{html.escape(wanted)}"><button class="{cls}">{label}</button></form>')
    return PAGE.format(pid=html.escape(pid), body=form + _report_html(pid)), 200


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "send":
        print(send(sys.argv[2]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "nothing":
        print(nothing(sys.argv[2], *(sys.argv[3:4])))
    else:
        print(__doc__)
