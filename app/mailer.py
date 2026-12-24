"""Sends an e-mail from noreply@bacbuddy.app through Resend (resend.com), with attachments.

Needs RESEND_API_KEY in the server's .env (the owner puts it there; it is never in the code).
Without a key, the message is written as an .eml file next to the package instead ("dry run"),
so everything can be tested before the account exists."""
import base64
import json
import os
import urllib.error
import urllib.request
from email.message import EmailMessage
from pathlib import Path

SENDER = os.environ.get("MAIL_FROM", "BacBuddy <noreply@bacbuddy.app>")


def send(to: str, subject: str, html: str, attachments=(), dry_run_dir: Path = None) -> str:
    """attachments: list of Paths. Returns "sent", or the path of the .eml written in dry-run mode."""
    key = os.environ.get("RESEND_API_KEY", "").strip()
    files = [Path(a) for a in attachments]
    if not key:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = SENDER, to, subject
        msg.set_content("HTML message")
        msg.add_alternative(html, subtype="html")
        for f in files:
            msg.add_attachment(f.read_bytes(), maintype="application", subtype="pdf", filename=f.name)
        out = Path(dry_run_dir or ".") / "mail.eml"
        out.write_bytes(bytes(msg))
        return str(out)
    body = {"from": SENDER, "to": [to], "subject": subject, "html": html,
            "attachments": [{"filename": f.name, "content": base64.b64encode(f.read_bytes()).decode()} for f in files]}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "bacbuddy-mailer/1.0"})  # Cloudflare blocks "Python-urllib"
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            r.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Resend refused the e-mail: {exc.code} {exc.read()[:300]!r}") from None
    return "sent"
