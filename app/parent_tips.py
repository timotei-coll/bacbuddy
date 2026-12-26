"""The advice for parents in the weekly report: one pre-written text per signal (app/signals.py),
checked by a person before use. No AI writes or changes them: code only fills in the numbers.
Wording rules: gender-neutral Romanian (no "obosit", "îl", "Lăudați-l": the student may be a girl), say "pare" / "seems", never a diagnosis, nothing medical or alarming, one concrete
thing the parent can do, and never "Bac" (always "Bacalaureat" / "Baccalaureate")."""

MAX_TIPS = 2

TIPS = {
    "fatigue": {
        "icon": "😴",
        "ro": {"title": "Semne de oboseală, nu de nepregătire",
               "late": "Săptămâna aceasta, {slips} greșeli de calcul simplu au apărut după ora {hour}, la capitole pe care altfel "
                       "le rezolvă corect. Asta pare oboseală, nu lipsă de cunoștințe.",
               "long": "Săptămâna aceasta, {slips} greșeli de calcul simplu au apărut după aproximativ {after_min} de minute de "
                       "lucru fără pauză, la capitole pe care altfel le rezolvă corect. Asta pare oboseală, nu lipsă de cunoștințe.",
               "tip": "Ajută mai mult o pauză de 10 minute la fiecare 40 de minute, și învățatul înainte de ora 22, decât încă o oră "
                      "seara târziu."},
        "en": {"title": "Seems tired, not unprepared",
               "late": "This week, {slips} simple calculation slips came after {hour}:00, on chapters they otherwise solve "
                       "correctly. This looks like tiredness, not a lack of knowledge.",
               "long": "This week, {slips} simple calculation slips came after about {after_min} minutes of work without a break, "
                       "on chapters they otherwise solve correctly. This looks like tiredness, not a lack of knowledge.",
               "tip": "A 10-minute break every 40 minutes, and studying before 10 pm, help more than one more hour late at night."},
    },
    "rushing": {
        "icon": "⚡",
        "ro": {"title": "Știe, dar se grăbește",
               "text": "De {times} ori a trimis un răspuns greșit în câteva secunde, apoi l-a rezolvat corect imediat după. "
                       "Știe materia, dar se grăbește.",
               "tip": "Încurajați-vă copilul să citească enunțul de două ori și să verifice rezultatul înainte să-l trimită. La examen, "
                      "graba costă puncte pe care le știe."},
        "en": {"title": "Knows it, but rushes",
               "text": "{times} times they sent a wrong answer within seconds, then solved it right straight after. They know "
                       "the material but rush.",
               "tip": "Encourage them to read the statement twice and check the result before sending it. In the exam, rushing "
                      "costs points they know."},
    },
    "misreading": {
        "icon": "📖",
        "ro": {"title": "Citește enunțul prea repede",
               "text": "De {times} ori a răspuns corect, dar la altă întrebare decât cea pusă, sau a folosit alte date decât "
                       "cele din enunț.",
               "tip": "Un obicei simplu ajută: să sublinieze ce i se cere înainte să înceapă să rezolve."},
        "en": {"title": "Reads the statement too fast",
               "text": "{times} times they answered correctly, but a different question from the one asked, or used other data "
                       "than the statement's.",
               "tip": "One simple habit helps: underline what is asked before starting to solve."},
    },
    "gap": {
        "icon": "🧱",
        "ro": {"title": "Un capitol de învățat: {name}",
               "text": "La {name} a rezolvat {solved_pct}% din {exercises} exerciții, iar greșelile sunt de metodă, la orice oră. "
                       "Aici nu e oboseală: e ceva de învățat.",
               "tip": "Nu e nevoie să predați dumneavoastră materia: Profesorul din BacBuddy i-a pus deja capitolul în plan. "
                      "Ajută să-i cereți copilului dumneavoastră, la sfârșitul săptămânii, să vă spună ce a înțeles nou la {name}."},
        "en": {"title": "A chapter to learn: {name}",
               "text": "In {name} they solved {solved_pct}% of {exercises} exercises, and the mistakes are about the method, "
                       "at any hour. This is not tiredness: it is something to learn.",
               "tip": "You don't need to teach it yourself: the BacBuddy tutor has already put the chapter in their plan. "
                      "It helps to ask them at the end of the week what they understood about {name}."},
    },
    "cramming": {
        "icon": "📦",
        "ro": {"title": "Învață totul într-o singură zi",
               "text": "Aproape tot ce a lucrat săptămâna aceasta ({tries_text}) a fost {days_text}.",
               "tip": "20 de minute în fiecare zi rețin mai mult decât 3 ore odată. Ajută o oră fixă, aceeași în fiecare zi."},
        "en": {"title": "Studies everything in one day",
               "text": "Almost all their work this week ({tries_text}) happened on {days_text}.",
               "tip": "20 minutes every day stick better than 3 hours at once. A fixed time, the same every day, helps."},
    },
    "nerves": {
        "icon": "😰",
        "ro": {"title": "Știe materia, dar emoțiile îi încurcă rezultatul",
               "text": "La exerciții obține {practice_pct}% din puncte, iar la simulare, pe aceleași capitole, {sim_pct}%. "
                      "Diferența pare să vină din emoții, nu din ce știe.",
               "tip": "Ajută simulările scurte și dese, câte un singur Subiect, fără presiune pe notă. Lăudați munca depusă, "
                      "nu doar nota."},
        "en": {"title": "Knows the material, but nerves get in the way",
               "text": "In practice they earn {practice_pct}% of the points, and in the mock exam, on the same chapters, "
                       "{sim_pct}%. The gap seems to come from nerves, not from what they know.",
               "tip": "Short, frequent mock exams help, one Part at a time, with no pressure on the grade. Praise the work, "
                      "not only the grade."},
    },
    "quitting": {
        "icon": "🏳️",
        "ro": {"title": "Renunță după prima greșeală",
               "text": "La {times} din {of} exerciții greșite din prima a renunțat, deși mai avea o încercare.",
               "tip": "Lăudați încercarea, nu doar rezultatul. A doua încercare, după un indiciu, e chiar momentul în care se învață."},
        "en": {"title": "Gives up after the first mistake",
               "text": "On {times} of {of} exercises they missed at first, they gave up although a try was left.",
               "tip": "Praise the effort, not only the result. The second try, after a hint, is exactly when learning happens."},
    },
    "progress": {
        "icon": "🌱",
        "ro": {"title": "Progres de văzut",
               "chapter": "La {name} a crescut de la {from_pct}% la {to_pct}% exerciții rezolvate față de săptămânile trecute.",
               "streak": "A lucrat {streak} zile la rând.",
               "tip": "Spuneți-i copilului că ați observat. Recunoașterea unui progres concret motivează mai mult decât orice reproș."},
        "en": {"title": "Progress worth noticing",
               "chapter": "In {name} they went from {from_pct}% to {to_pct}% of exercises solved compared to previous weeks.",
               "streak": "They have studied {streak} days in a row.",
               "tip": "Tell them you noticed. Recognising real progress motivates more than any reproach."},
    },
}


def _days_text(n: int, lang: str) -> str:
    if lang == "en":
        return "a single day" if n == 1 else "two days"
    return "într-o singură zi" if n == 1 else "în două zile"


def render(signal: dict, lang: str = "ro") -> dict:
    """One signal -> {"icon", "title", "text", "tip"} with its numbers."""
    lang = "en" if lang == "en" else "ro"
    key, f = signal["key"], dict(signal.get("facts") or {})
    t = TIPS[key][lang]
    if key == "cramming":
        f["days_text"] = _days_text(f.get("days", 1), lang)
        n = f.get("tries", 0)            # Romanian: "22 de încercări" from 20 on
        f["tries_text"] = f"{n} {'de ' if lang == 'ro' and (n % 100 == 0 or n % 100 >= 20) else ''}{'încercări' if lang == 'ro' else 'tries'}"
    if key == "fatigue":
        text = (t["late"] if f.get("late") else t["long"]).format(**f)
    elif key == "progress":
        parts = [t["chapter"].format(**f)] if f.get("name") else []
        if f.get("streak", 0) >= 3:
            parts.append(t["streak"].format(**f))
        text = " ".join(parts)
    else:
        text = t["text"].format(**f)
    return {"key": key, "icon": TIPS[key]["icon"], "title": t["title"].format(**f), "text": text, "tip": t["tip"].format(**f)}


def choose(signals: list, lang: str = "ro") -> list:
    """At most MAX_TIPS for one mail: the strongest first; a progress note always gets a place if there is
    one (the parent should also read what goes well), and a 'gap' is preferred over 'quitting' on the
    same chapter (same cause)."""
    sig = list(signals)
    keys = [s["key"] for s in sig]
    if "gap" in keys and "quitting" in keys:
        sig = [s for s in sig if s["key"] != "quitting"]
    ordered = sorted(sig, key=lambda s: -s["strength"])
    pick = [s for s in ordered if s["key"] != "progress"][:MAX_TIPS]
    prog = next((s for s in ordered if s["key"] == "progress"), None)
    if prog:
        pick = pick[:MAX_TIPS - 1] + [prog]
    return [render(s, lang) for s in pick]
