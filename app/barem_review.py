"""Check app/barem_steps.json and build a review page to verify it against the official PDFs.

Usage:
    python -m app.barem_review            # checks + writes review/barem_review.html
    python -m app.barem_review verify ID  # mark one problem as verified by hand

Automatic checks (code, not AI): every id exists in the quiz bank or carries its own
problem_data ("Arătați că" items the old quiz could not check), refs match, the steps
add up exactly to the problem's points, whole points only, PDFs exist.
"""
import hashlib
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS_FILE = ROOT / "app" / "barem_steps.json"
BANK_FILE = ROOT / "app" / "quiz_bank.json"
OUT = ROOT / "review" / "barem_review.html"


def load():
    steps = json.loads(STEPS_FILE.read_text(encoding="utf-8"))
    bank = {p["id"]: p for p in json.loads(BANK_FILE.read_text(encoding="utf-8"))}
    return steps, bank


def problem_of(pid: str, p: dict, bank: dict):
    """The problem text: from the quiz bank, or embedded for items not in the quiz yet."""
    if pid in bank:
        return bank[pid]
    if "problem_data" in p:
        return {"ref": p["ref"], "answer": "", **p["problem_data"]}
    return None


def check(steps: dict, bank: dict) -> list:
    errors = []
    for pid, p in steps["problems"].items():
        q = problem_of(pid, p, bank)
        if not q:
            errors.append(f"{pid}: nu există în quiz_bank.json și nu are problem_data")
            continue
        if pid in bank and q["ref"] != p["ref"]:
            errors.append(f"{pid}: ref diferit ({p['ref']} vs {q['ref']})")
        if pid not in bank:
            if hashlib.sha1(p["ref"].encode()).hexdigest()[:12] != pid:
                errors.append(f"{p['ref']}: id-ul nu corespunde ref-ului")
            if not (ROOT / "data" / q["file"]).exists():
                errors.append(f"{p['ref']}: lipsește PDF-ul subiectului {q['file']}")
            if not (q.get("problem", {}).get("ro") and q.get("problem", {}).get("en")):
                errors.append(f"{p['ref']}: lipsește enunțul ro/en")
        pts = [s["points"] for s in p["steps"]]
        if any(not isinstance(x, int) or x <= 0 for x in pts):
            errors.append(f"{p['ref']}: punctaje care nu sunt întregi pozitive {pts}")
        if sum(pts) != p["points"]:
            errors.append(f"{p['ref']}: pașii dau {sum(pts)}p, problema are {p['points']}p")
        if not (ROOT / "data" / p["barem"]["file"]).exists():
            errors.append(f"{p['ref']}: lipsește PDF-ul {p['barem']['file']}")
        if any(not s.get("ro") or not s.get("en") for s in p["steps"]):
            errors.append(f"{p['ref']}: un pas nu are text ro/en")
    return errors


def build_page(steps: dict, bank: dict) -> str:
    rows = []
    for pid, p in steps["problems"].items():
        q = problem_of(pid, p, bank)
        pdf = f"../data/{p['barem']['file']}#page={p['barem']['page']}"
        status = "✅ verificat" if p.get("verified") else "⏳ de verificat"
        if p.get("kind") == "proof":
            status += " · „Arătați că” (nou, nu era în quiz)"
            subj = f"../data/{q['file']}#page={q['page']}"
            answer = (f"Enunț nou, de verificat și el: <a href=\"{subj}\" target=\"_blank\">"
                      f"deschide subiectul, pagina {q['page']}</a>")
        else:
            answer = f"Răspuns oficial: {html.escape(q['answer'])}"
        session, item = p["ref"].split("/")[1], p["ref"].split("/")[2]
        crops = f"../index/crops/{session}"
        group = ".".join(item.split(".")[:2])
        stem = (f"<img src='{crops}/{group}_enunt.png' alt=''>" if item.count(".") == 2 else "")
        originals = (f"<div class='orig'><div><b>Original subiect</b>{stem}"
                     f"<img src='{crops}/{item}_subiect.png' alt='lipsește imaginea'></div>"
                     f"<div><b>Original barem</b><img src='{crops}/{item}_barem.png' alt='lipsește imaginea'></div></div>")
        step_html = "".join(
            f"<tr><td class='pts'>{s['points']}p</td><td>{html.escape(s['ro'])}</td>"
            f"<td class='en'>{html.escape(s['en'])}</td></tr>" for s in p["steps"])
        rows.append(f"""
<section>
  <h2>{html.escape(p['ref'])} · {p['points']}p · <span>{status}</span></h2>
  <p class="problem">{html.escape(q['problem']['ro'])}</p>
  <p class="problem en">{html.escape(q['problem']['en'])}</p>
  <p class="ans">{answer} ·
     <a href="{pdf}" target="_blank">deschide baremul, pagina {p['barem']['page']}</a> · id <code>{pid}</code></p>
  <table><tr><th>Puncte</th><th>Barem (RO)</th><th>Traducere (EN)</th></tr>{step_html}</table>
  {originals}
</section>""")
    return f"""<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8"><title>Verificare barem · BacBuddy</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
  onload="renderMathInElement(document.body,{{delimiters:[{{left:'$',right:'$',display:false}}]}})"></script>
<style>
 body{{font-family:system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1b1b1b}}
 section{{border:1px solid #ddd;border-radius:10px;padding:12px 16px;margin:16px 0}}
 h2{{font-size:18px;margin:4px 0}} h2 span{{font-weight:normal;font-size:14px}}
 .problem{{background:#f6f6f6;padding:8px;border-radius:6px}} .ans{{font-size:14px;color:#555}}
 table{{width:100%;border-collapse:collapse}} td,th{{border-top:1px solid #eee;padding:6px;vertical-align:top;text-align:left}}
 .pts{{font-weight:bold;white-space:nowrap}} .en{{color:#555}}
 .orig{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px;font-size:13px}}
 .orig img{{display:block;width:100%;border:1px solid #eee;margin-top:4px}}
</style></head><body>
<h1>Verificare pași din barem</h1>
<p>Compară fiecare rând cu PDF-ul oficial (linkul deschide pagina exactă). Verifică: textul, punctajul fiecărui pas,
ordinea. Spune-mi ce e greșit sau ce id-uri sunt corecte, ca să le marchez „verificat”.</p>
{''.join(rows)}
</body></html>"""


def main():
    steps, bank = load()
    if len(sys.argv) == 3 and sys.argv[1] == "verify":
        steps["problems"][sys.argv[2]]["verified"] = True
        STEPS_FILE.write_text(json.dumps(steps, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"✅ {steps['problems'][sys.argv[2]]['ref']} marcat ca verificat")
        return
    errors = check(steps, bank)
    total = len(steps["problems"])
    done = sum(1 for p in steps["problems"].values() if p.get("verified"))
    print(f"Probleme cu pași din barem: {total} (verificate de mână: {done})")
    if errors:
        print("❌ Erori:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("✅ Verificări automate: toate trec (id-uri, sume de puncte, PDF-uri)")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build_page(steps, bank), encoding="utf-8")
    print(f"📄 Pagina de verificare: {OUT}")


if __name__ == "__main__":
    main()
