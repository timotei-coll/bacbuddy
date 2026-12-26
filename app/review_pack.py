"""The facts the approval e-mail shows, collected on the PC before staging (deploy/stage.ps1).

    python -m app.review_pack <out.json> data/matematica/11_2027_model_subiect.pdf ...

From the new PDFs it finds the new sessions, then writes:
    subjects   per subject: session, quiz items, items with barem steps, a few sample items
    checks     every automatic check (app.verify_all) with ok / not ok and the problems
The server only reads this file (app/review.py), so it never has to import the quiz code."""
import io
import json
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES = {"matematica": "Matematică M_mate-info", "informatica": "Informatică C/C++"}
_SESSION = re.compile(r"(matematica|informatica)[/\\](\d\d_[a-z0-9_]+?)_(subiect|barem)\.pdf$", re.I)


def sessions_of(pdfs) -> list:
    out = []
    for p in pdfs:
        m = _SESSION.search(str(p).replace("\\", "/"))
        if m and (m.group(1), m.group(2)) not in out:
            out.append((m.group(1), m.group(2)))
    return out


def _plain(text: str) -> str:
    """Problem text readable in an e-mail (no LaTeX renderer there)."""
    t = re.sub(r"\\sqrt\{([^}]*)\}", r"√(\1)", text or "")
    t = re.sub(r"\\(cdot|times)", "·", t)
    t = re.sub(r"\\(left|right|displaystyle|,)", "", t)
    t = re.sub(r"\\([{}])", r"\1", t)
    t = t.replace("$", "").replace("`", "")
    return re.sub(r"[ \t]+", " ", t).strip()


def _checks() -> list:
    from app import verify_all
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = verify_all.main()
    lines = buf.getvalue().splitlines()
    counts = next((ln.split(":", 1)[1].strip() for ln in lines if ln.startswith("checked:")), "")
    problems = [ln.strip()[2:] for ln in lines if ln.strip().startswith("- ")]
    checks = []
    for part in [c.strip() for c in counts.split(",") if c.strip()]:
        name, _, n = part.rpartition(" ")
        label = {"grila": "grilele = baremul", "II.1.a": "II.1.a = baremul", "exact": "verificări exacte RO + EN",
                 "II.1.d": "pseudocod II.1.d"}.get(name, name)
        bad = [p for p in problems if p.lower().startswith(name.lower())]
        checks.append({"name": f"{label} ({n})", "ok": not bad, "detail": bad[:5]})
    steps_bad = [p for p in problems if p.startswith("barem")]
    checks.append({"name": "pașii din barem adună punctajul", "ok": not steps_bad, "detail": steps_bad[:5]})
    checks.append({"name": "verify_all, total", "ok": code == 0, "detail": [f"{len(problems)} probleme"] if problems else []})
    return checks


def build(pdfs) -> dict:
    from app import quiz          # BANK = what the Quiz serves: short answers, proofs, programs
    bank = quiz.BANK
    steps = json.loads((ROOT / "app" / "barem_steps.json").read_text(encoding="utf-8"))["problems"]
    subjects = []
    for subject, session in sessions_of(pdfs):
        prefix = f"{subject}/{session}/"
        items = [b for b in bank if b["ref"].startswith(prefix)]
        with_steps = sorted({p.get("ref", "") for p in steps.values() if p.get("ref", "").startswith(prefix)})
        en = all((ROOT / "data" / "en" / subject / f"{session}_{k}.pdf").is_file() for k in ("subiect", "barem"))
        # samples: short statements first, so the e-mail stays readable
        short = [b for b in items if b.get("answer") and b.get("kind") != "program"]
        samples = sorted(short, key=lambda b: len(b["problem"]["ro"]))[:2]
        subjects.append({
            "subject": subject, "name": NAMES.get(subject, subject), "session": session,
            "quiz": len(items), "programs": sum(1 for b in items if b.get("kind") == "program"), "steps": len(with_steps), "english": en,
            "items": len({*(b["ref"] for b in items), *with_steps}),
            "samples": [{"item": b["item"], "problem": _plain(b["problem"]["ro"])[:400],
                         "answer": _plain(f"{b['answer']}. {b['options'][b['answer']]}" if b.get("options")
                                          and b["answer"] in b["options"] else str(b["answer"]))}
                        for b in samples],
        })
    return {"subjects": subjects, "checks": _checks()}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    data = build(sys.argv[2:])
    Path(sys.argv[1]).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [c["name"] for c in data["checks"] if not c["ok"]]
    print(f"{len(data['subjects'])} materii, verificări căzute: {len(bad)}")
