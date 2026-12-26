"""Letters from the Profesor for the student's inbox (static/inbox.js).

The AI writes them from the student's own history (the same profile the tutor uses): after a
mock exam, or a short piece of advice every few days. Limits, so it never costs more than agreed:
  - at most one AI letter a day per student, and it counts as one of the tutor's 30 daily messages;
  - at most BUDGET_USD a month for the whole site (dollars measured from each call's token usage).
Past a limit the answer says so and the page writes the letter from its own templates instead.
"""
import json
import os
import re
import time

from app import chapters, db, llm, tutor

BUDGET_USD = float(os.getenv("LETTER_BUDGET_USD", "5"))
# price of the site's model on OpenRouter (deepseek-v4.1-flash-1017, read on 26 Dec 2026), used when
# the API does not report the cost of a call itself
PRICE_IN = float(os.getenv("LETTER_PRICE_IN", "0.00000004"))
PRICE_OUT = float(os.getenv("LETTER_PRICE_OUT", "0.0000003"))
REASONS = ("sim", "advice")

PROMPT = """Never shorten the exam's name to "Bac" (nor "BAC", "Bacul"): write "Bacalaureat" in Romanian, "Baccalaureate" in English.
You are "Profesorul", the warm, direct AI teacher of BacBuddy (Romanian Baccalaureate: Math \
M_mate-info and Computer Science C/C++). Write a short personal LETTER to your student, in Romanian, and the same letter in English.
Reason for the letter: {reason}
Rules: 70-130 words; NO greeting and NO signature (the page writes "Dragă elevule," above and signs \
below); be concrete: name the chapter, the score or the mock exam from the data; end with ONE \
clear next step on the site (a chapter to practise in Quiz, a mock exam part...). No markdown \
headings, no lists longer than 3 items, math in LaTeX between $...$. Name chapters by their NAMES \
(e.g. "Algoritmi" / "Algorithms"), never the [key ...] codes such as i_algoritmi or m_matrice.
Answer as JSON: {{"title_ro": "a 3-7 word subject line", "body_ro": "the letter", "title_en": "the same subject line in English", "body_en": "the same letter in English"}}

What you know about the student:
{profile}"""

WHY = {
    "sim": "they just handed in a mock exam: comment on that result (the newest mock exam in the data), "
           "what went well, what cost points, what to do next.",
    "advice": "a short check-in every few days: pick the weakest chapter, or one not practised lately, "
              "and say exactly what to do this week.",
}


def _month() -> str:
    return time.strftime("%Y-%m")


def _cost(usage: dict) -> float:
    if isinstance(usage.get("cost"), (int, float)):
        return float(usage["cost"])
    return usage.get("prompt_tokens", 0) * PRICE_IN + usage.get("completion_tokens", 0) * PRICE_OUT


def write(owner: str, client: str, lang: str, reason: str) -> dict:
    lang = "en" if lang == "en" else "ro"
    if reason not in REASONS:
        return {"error": "reason"}
    if not owner:
        return {"error": "no_owner"}
    if db.letter_spend(_month()) >= BUDGET_USD:
        return {"error": "budget"}
    day = time.strftime("%Y-%m-%d")
    if db.tutor_use("letter:" + owner, day) >= 1:
        return {"error": "today"}
    p = tutor.profile(owner, lang)
    if not p["total"] and reason == "advice":
        return {"error": "no_data"}
    if not tutor._spend(owner, client):            # one of the tutor's daily messages
        return {"error": "limit"}
    db.tutor_use("letter:" + owner, day, 1)
    raw = llm.chat([{"role": "user", "content": PROMPT.format(
        reason=WHY[reason], profile=tutor._profile_text(p))}], temperature=0.6, max_tokens=1400)
    db.letter_spend(_month(), _cost(llm.last_usage()))
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        data = json.loads(m.group(0)) if m else {}
    except ValueError:
        data = {}
    for k, (ro, en) in chapters.NAMES.items():     # a code that slipped through anyway: its name
        for key in ("body_ro", "body_en", "title_ro", "title_en"):
            if isinstance(data.get(key), str):
                data[key] = re.sub(rf"\b{k}\b", en if key.endswith("en") else ro, data[key])
    both = {}
    for L, default in (("ro", "Scrisoare de la Profesor"), ("en", "A letter from the Profesor")):
        body = str(data.get("body_" + L) or "").strip()[:2000]
        if body:
            both[L] = {"title": str(data.get("title_" + L) or default)[:80], "body": body}
    if not both:                      # not JSON: the raw text, in the page's language only
        both[lang] = {"title": "Scrisoare de la Profesor" if lang == "ro" else "A letter from the Profesor",
                      "body": raw.strip()[:2000]}
    one = both.get(lang) or next(iter(both.values()))
    return {**one, "i18n": both}
