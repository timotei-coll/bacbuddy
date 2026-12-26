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


# --- how the e-mails and the confirm page look: the site's colours (cream paper, jade green) ---------
C = {"bg": "#f3ebdf", "card": "#fffdf8", "soft": "#f7f0e4", "line": "#e2d6c2", "ink": "#1f3a2e",
     "muted": "#6a776d", "jade": "#2f6b55", "good": "#2e8b57", "bad": "#c0392b", "accent": "#c8642c"}
# no quotes in the font lists: they sit inside style='...' attributes
SANS = "Nunito,Segoe UI,Helvetica,Arial,sans-serif"
SERIF = "Playfair Display,Georgia,Times New Roman,serif"
E = html.escape


def _md(text: str) -> str:
    """The agent's report (short markdown: #, -, **bold**, `code`) as e-mail-safe HTML."""
    out, in_list = [], False

    def inline(s):
        s = E(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        code = (f"<code style='background:{C['soft']};padding:1px 5px;border-radius:4px;"
                "font:13px Consolas,monospace'>")
        return re.sub(r"`([^`]+)`", lambda m: code + m.group(1) + "</code>", s)

    for line in text.splitlines():
        s = line.rstrip()
        if s.lstrip().startswith(("- ", "* ")):
            if not in_list:
                out.append("<ul style='margin:6px 0 10px;padding-left:20px'>")
                in_list = True
            out.append(f"<li style='margin:3px 0'>{inline(s.lstrip()[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            size = 17 if level <= 2 else 15
            out.append(f"<p style='margin:16px 0 4px;font:700 {size}px {SANS};color:{C['ink']}'>{inline(s.lstrip('# '))}</p>")
        elif s:
            out.append(f"<p style='margin:6px 0'>{inline(s)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def _summary(pid: str) -> dict:
    f = _dir(pid) / "summary.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"subjects": [], "checks": []}


def _session_name(session: str) -> str:
    """11_2027_model -> modelul 2027, 12_2026_simulare -> simularea 2026, 01_2026_iunie -> sesiunea iunie 2026"""
    parts = session.split("_")[1:]
    year, rest = (parts[0], " ".join(parts[1:])) if parts else ("", session)
    return {"model": f"modelul {year}", "simulare": f"simularea {year}"}.get(rest, f"sesiunea {rest} {year}".strip())


def _button(href: str, label: str, primary: bool) -> str:
    bg, fg, border = (C["jade"], "#ffffff", C["jade"]) if primary else (C["card"], C["bad"], C["bad"])
    return (f"<td style='padding:6px'><table role='presentation' cellspacing='0' cellpadding='0'><tr>"
            f"<td style='background:{bg};border:2px solid {border};border-radius:12px'>"
            f"<a href='{E(href)}' style='display:inline-block;padding:16px 34px;font:800 18px {SANS};"
            f"color:{fg};text-decoration:none;border-radius:12px'>{label}</a></td></tr></table></td>")


def _shell(title: str, preheader: str, inner: str) -> str:
    """The frame of every BacBuddy e-mail: tables and inline styles, so Gmail / Outlook show it the same."""
    return f"""<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light">
<title>{E(title)}</title></head>
<body style="margin:0;padding:0;background:{C['bg']}">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{E(preheader)}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:{C['bg']}"><tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:620px">
<tr><td style="padding:0 6px 14px;font:700 20px {SERIF};color:{C['ink']}">
<span style="display:inline-block;width:30px;height:30px;line-height:30px;text-align:center;border-radius:9px;background:{C['jade']};color:#fff;font:800 16px {SANS};vertical-align:middle">B</span>
<span style="vertical-align:middle">&nbsp;BacBuddy</span></td></tr>
<tr><td style="background:{C['card']};border:1px solid {C['line']};border-radius:18px;padding:30px 28px;font:16px/1.55 {SANS};color:{C['ink']}">
{inner}
</td></tr>
<tr><td style="padding:16px 8px;font:12px/1.5 {SANS};color:{C['muted']};text-align:center">
Mail trimis automat de agentul de subiecte BacBuddy · <a href="{SITE}" style="color:{C['jade']}">bacbuddy.app</a></td></tr>
</table></td></tr></table></body></html>"""


def _approval_html(pid: str, m: dict, link: str, files: list) -> str:
    s = _summary(pid)
    subjects, checks = s.get("subjects", []), s.get("checks", [])
    n_items = sum(x.get("items", 0) for x in subjects)
    n_ok = sum(1 for c in checks if c.get("ok"))
    all_ok = bool(checks) and n_ok == len(checks)

    cards = "".join(
        f"<td width='{100 // max(len(subjects), 1)}%' style='padding:5px;vertical-align:top'>"
        f"<div style='background:{C['soft']};border:1px solid {C['line']};border-radius:14px;padding:14px 16px'>"
        f"<div style='font:700 13px {SANS};color:{C['muted']};text-transform:uppercase;letter-spacing:.04em'>{E(x['name'])}</div>"
        f"<div style='font:800 30px {SANS};color:{C['jade']};margin:4px 0 2px'>{x.get('items', 0)}</div>"
        f"<div style='font:14px/1.45 {SANS};color:{C['ink']}'>cerințe din <b>{E(_session_name(x['session']))}</b><br>"
        f"{x.get('quiz', 0)} în Quiz" + (f" · {x['programs']} programe C++" if x.get('programs') else "")
        + (f" · {x['steps']} cu pași din barem" if x.get('steps') else "") + "<br>"
        f"engleză: {'da' if x.get('english') else '<b style=\"color:' + C['bad'] + '\">lipsește</b>'}</div></div></td>"
        for x in subjects)
    check_rows = "".join(
        f"<tr><td style='padding:5px 0;font:15px {SANS};color:{C['ink']}'>"
        f"<span style='display:inline-block;width:22px;height:22px;line-height:22px;text-align:center;border-radius:50%;"
        f"background:{C['good'] if c.get('ok') else C['bad']};color:#fff;font:800 13px {SANS}'>{'✓' if c.get('ok') else '✗'}</span>"
        f"&nbsp; {E(c['name'])}"
        + ("".join(f"<div style='margin:2px 0 0 30px;font:13px {SANS};color:{C['bad']}'>{E(d)}</div>" for d in c.get('detail', [])))
        + "</td></tr>" for c in checks)
    samples = "".join(
        f"<div style='border-left:4px solid {C['jade']};background:{C['soft']};border-radius:0 12px 12px 0;padding:12px 14px;margin:0 0 10px'>"
        f"<div style='font:700 12px {SANS};color:{C['muted']};text-transform:uppercase;letter-spacing:.04em'>{E(x['name'].split()[0])} · {E(it['item'])}</div>"
        f"<div style='font:15px/1.5 {SANS};color:{C['ink']};margin:4px 0;white-space:pre-line'>{E(it['problem'])}</div>"
        f"<div style='font:14px {SANS};color:{C['jade']}'>Răspuns din barem: <b>{E(it['answer'])}</b></div></div>"
        for x in subjects for it in x.get("samples", []))
    verdict = (f"<span style='color:{C['good']}'>toate cele {len(checks)} verificări au trecut</span>" if all_ok else
               f"<span style='color:{C['bad']}'>{len(checks) - n_ok} din {len(checks)} verificări au căzut: citește înainte să aprobi</span>")
    report = _dir(pid) / "report.md"
    report_html = _md(report.read_text(encoding="utf-8")[:20000]) if report.is_file() else ""
    inner = f"""
<div style="font:700 13px {SANS};color:{C['accent']};text-transform:uppercase;letter-spacing:.06em">De aprobat · pachetul {E(pid)}</div>
<h1 style="margin:6px 0 10px;font:700 28px/1.2 {SERIF};color:{C['ink']}">Material nou pentru BacBuddy: {E(str(m.get('summary', 'subiecte noi')))}</h1>
<p style="margin:0 0 18px">Agentul a pregătit <b>{n_items} cerințe</b> noi, {verdict}.
<b>Nimic nu apare pe site până nu apeși Aprobă.</b></p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin:0 -5px 18px"><tr>{cards}</tr></table>
<table role="presentation" cellspacing="0" cellpadding="0" align="center" style="margin:4px auto 6px"><tr>
{_button(link + '&d=approved', '✓&nbsp; Aprobă', True)}{_button(link + '&d=rejected', '✗&nbsp; Respinge', False)}
</tr></table>
<p style="margin:0 0 24px;text-align:center;font:13px {SANS};color:{C['muted']}">Butonul deschide o pagină unde mai confirmi o dată. Linkurile merg {VALID_DAYS} de zile, o singură decizie.</p>
<h2 style="margin:0 0 4px;font:700 19px {SERIF};color:{C['ink']}">Verificări automate</h2>
<p style="margin:0 0 8px;font:13px {SANS};color:{C['muted']}">Pe toate exercițiile site-ului, cu cele noi incluse.</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin:0 0 22px">{check_rows or '<tr><td>(lipsesc)</td></tr>'}</table>
<h2 style="margin:0 0 10px;font:700 19px {SERIF};color:{C['ink']}">Câteva exerciții, cum vor apărea în Quiz</h2>
{samples or '<p>(fără exemple)</p>'}
<p style="margin:14px 0 0;font:14px {SANS};color:{C['muted']}">Atașate: {len(files)} PDF-uri oficiale ({E(', '.join(f.name for f in files))}).</p>
<div style="margin:24px 0 0;padding:16px 18px;border:1px solid {C['line']};border-radius:14px;font:14px/1.55 {SANS};color:{C['ink']}">
<div style="font:700 13px {SANS};color:{C['muted']};text-transform:uppercase;letter-spacing:.04em">Raportul complet al agentului</div>
{report_html}</div>"""
    return _shell(f"BacBuddy · aprobă {pid}", f"{n_items} cerințe noi, {n_ok}/{len(checks)} verificări trecute. Aprobi?", inner)


def send(pid: str, preview: str = "") -> str:
    """E-mails the package to the owner; preview=<file> only writes the HTML there (dummy links, no token change)."""
    to = os.environ.get("REVIEW_EMAIL", "").strip()
    if not to and not preview:
        raise SystemExit("REVIEW_EMAIL is not set in .env")
    token = "PREVIZUALIZARE" if preview else new_token(pid)
    link = f"{SITE}/review/{pid}?t={token}"
    m = meta(pid)
    files = sorted((_dir(pid) / "attachments").glob("*.pdf"))
    body = _approval_html(pid, m, link, files)
    if preview:
        Path(preview).write_text(body, encoding="utf-8")
        return preview
    subject = f"BacBuddy · aprobă materialul nou: {m.get('summary', pid)}"
    return mailer.send(to, subject, body, files, dry_run_dir=_dir(pid))


def done(pid: str, result: str, ok: bool) -> str:
    """The mail after the root installer finished (deploy/approvals/apply.sh)."""
    to = os.environ.get("REVIEW_EMAIL", "").strip()
    if not to:
        return "no REVIEW_EMAIL"
    m = meta(pid) or {}
    s = _summary(pid)
    n_items = sum(x.get("items", 0) for x in s.get("subjects", []))
    color = C["good"] if ok else C["bad"]
    title = "E pe site!" if ok else "Instalarea nu a mers"
    text = (f"Cele <b>{n_items} cerințe</b> din {E(str(m.get('summary', pid)))} sunt acum în Quiz și în tabul Întreabă."
            if ok else f"{E(result)}. Site-ul a rămas la versiunea de dinainte; detaliile sunt în "
                       f"<code>/opt/bacbuddy/staging/{E(pid)}/apply.log</code>.")
    inner = f"""<div style="font:700 13px {SANS};color:{color};text-transform:uppercase;letter-spacing:.06em">Pachetul {E(pid)}</div>
<h1 style="margin:6px 0 12px;font:700 28px/1.2 {SERIF};color:{C['ink']}">{title}</h1><p style="margin:0 0 22px">{text}</p>
<table role="presentation" cellspacing="0" cellpadding="0"><tr>{_button(SITE, 'Deschide BacBuddy', True)}</tr></table>"""
    return mailer.send(to, f"BacBuddy · {m.get('summary', pid)}: {result}", _shell(title, result, inner),
                       dry_run_dir=_dir(pid))


def nothing(text: str, subject: str = "BacBuddy · agentul de subiecte: nimic nou") -> str:
    """The mail of a run that found no new official material (so the owner knows the agent did run)."""
    to = os.environ.get("REVIEW_EMAIL", "").strip()
    if not to:
        raise SystemExit("REVIEW_EMAIL is not set in .env")
    error = "eroare" in subject.lower()
    inner = f"""<div style="font:700 13px {SANS};color:{C['bad'] if error else C['jade']};text-transform:uppercase;letter-spacing:.06em">Agentul de subiecte</div>
<h1 style="margin:6px 0 12px;font:700 26px/1.2 {SERIF};color:{C['ink']}">{'Rularea s-a oprit cu o eroare' if error else 'Nimic nou de aprobat'}</h1>
<p style="margin:0 0 16px">Agentul a verificat site-urile oficiale (subiecte.edu.ro) la Matematică M_mate-info și Informatică C/C++.
{'' if error else '<b>Nu e nimic nou de pus pe site</b>, deci nu ai nimic de făcut.'}</p>
<div style="background:{C['soft']};border:1px solid {C['line']};border-radius:12px;padding:12px 14px;font:14px/1.5 {SANS};white-space:pre-wrap">{E(text[:8000])}</div>
<p style="margin:16px 0 0;font:13px {SANS};color:{C['muted']}">Următoarea rulare: 15 ianuarie / aprilie / iulie / octombrie.</p>"""
    out = STAGING / "_runs"
    out.mkdir(parents=True, exist_ok=True)
    return mailer.send(to, subject, _shell(subject, text[:90], inner), (), dry_run_dir=out)


PAGE = """<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>BacBuddy · material nou</title>
<style>body{{font:17px/1.55 'Nunito','Segoe UI',system-ui,sans-serif;background:#f3ebdf;color:#1f3a2e;margin:0;padding:28px 14px}}
main{{max-width:680px;margin:auto;background:#fffdf8;border:1px solid #e2d6c2;border-radius:18px;padding:30px 28px}}
h1{{font:700 28px/1.2 'Playfair Display',Georgia,serif;margin:4px 0 14px}}.k{{font-weight:700;font-size:13px;color:#c8642c;text-transform:uppercase;letter-spacing:.06em}}
button{{font-weight:800;font-size:18px;font-family:inherit;border-radius:12px;padding:16px 34px;cursor:pointer;margin:6px 0 18px}}
.ok{{background:#2f6b55;color:#fff;border:2px solid #2f6b55}}.no{{background:#fffdf8;color:#c0392b;border:2px solid #c0392b}}
.r{{border:1px solid #e2d6c2;border-radius:14px;padding:6px 18px;font-size:15px}}code{{background:#f7f0e4;padding:1px 5px;border-radius:4px}}</style></head>
<body><main><div class="k">BacBuddy · pachetul {pid}</div>{body}</main></body></html>"""


def page(pid: str, token: str, wanted: str, posted: bool) -> tuple:
    """(html, status) for GET (confirm form) and POST (records the decision)."""
    if not token_ok(pid, token):
        return PAGE.format(pid=E(pid), body="<h1>Link invalid sau expirat</h1>"), 403
    if posted:
        got = decide(pid, token, wanted)
        msg = {"approved": ("Aprobat ✓", "Pachetul se publică pe site în câteva minute. Primești un mail când e gata."),
               "rejected": ("Respins", "Nimic nu ajunge pe site.")}.get(got, ("Decizie invalidă", ""))
        return PAGE.format(pid=E(pid), body=f"<h1>{msg[0]}</h1><p>{msg[1]}</p>"), 200
    done_ = decision(pid)
    if done_:
        word = {"approved": "aprobat", "rejected": "respins"}.get(done_, done_)
        return PAGE.format(pid=E(pid), body=f"<h1>Decizia e deja luată</h1><p>Pachetul a fost <b>{word}</b>.</p>"), 200
    m = meta(pid) or {}
    title, label, cls = (("Publici materialul pe site?", "✓ Da, publică pe site", "ok") if wanted == "approved"
                         else ("Respingi materialul?", "✗ Da, respinge", "no"))
    form = (f'<h1>{title}</h1><p>{E(str(m.get("summary", "")))}</p><form method="post"><input type="hidden" name="t" value="{E(token)}">'
            f'<input type="hidden" name="d" value="{E(wanted)}"><button class="{cls}">{label}</button></form>')
    f = _dir(pid) / "report.md"
    report = _md(f.read_text(encoding="utf-8")[:20000]) if f.is_file() else ""
    return PAGE.format(pid=E(pid), body=form + f'<div class="r">{report}</div>'), 200


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "send":
        print(send(sys.argv[2], *(sys.argv[3:4])))
    elif len(sys.argv) == 5 and sys.argv[1] == "done":
        print(done(sys.argv[2], sys.argv[3], sys.argv[4] == "ok"))
    elif len(sys.argv) >= 3 and sys.argv[1] == "nothing":
        print(nothing(sys.argv[2], *(sys.argv[3:4])))
    else:
        print(__doc__)
