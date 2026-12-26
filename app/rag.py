"""Retrieval-augmented answers and quiz generation, grounded in official Baccalaureate documents."""
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from app import embeddings, llm
from app.search import fuse, load_index, load_vectors, vector_search
from app.text_utils import strip_diacritics

INDEX = load_index()
_PAGES_FILE = Path(__file__).resolve().parent.parent / "index" / "exam_pages.json"
EXAM_PAGES = json.loads(_PAGES_FILE.read_text(encoding="utf-8")) if _PAGES_FILE.exists() else []
# None -> keyword search only (no vectors, or vectors built with a different embedding model)
VECTORS = load_vectors(len(INDEX.chunks)) if embeddings.vectors_match() else None
if VECTORS is None and embeddings.enabled():
    print(f"[semantic search off: index/vectors.npy is missing or not built with "
          f"{embeddings.describe()} -> run: python -m app.ingest]")
TOP_K = 6
MIN_SCORE = 1.0  # below this, sources are too weak to answer from

NOT_FOUND = {
    "ro": "Nu am găsit informația asta în materialele oficiale de Bacalaureat pe care le am "
          "(programe, subiecte și bareme la Matematică M_mate-info și Informatică, 2024–2026). "
          "Încearcă să reformulezi întrebarea sau să alegi altă materie/an.",
    "en": "I couldn't find this in the official Baccalaureate materials I have "
          "(curricula, exam papers and grading schemes for Math M_mate-info and Computer Science, "
          "2024–2026). Try rephrasing or choosing another subject/year.",
}

SIM_BLOCKED = {
    "ro": "Ai o simulare de examen în desfășurare: până o predai, aici nu răspund (ca la examen, fără ajutor). Mult succes!",
    "en": "You have an exam simulation running: until you hand it in, I don't answer here (like the real exam, no help). Good luck!",
}

# The Ask tab answers general questions only: exercises are solved in Quiz (with the hint and the
# barem opening only after real attempts), else the official solution is one question away.
SOLVE_BLOCKED = {
    "ro": "Aici răspund doar la întrebări generale: teorie, metode, ce e în programă și cum se "
          "punctează examenul. Exercițiile le rezolvi în tabul 🎯 Quiz: încerci singur, primești un "
          "indiciu după prima greșeală, iar baremul oficial se deschide după ce rezolvi sau după 2 încercări.",
    "en": "Here I answer general questions only: theory, methods, what the syllabus contains and how "
          "the exam is graded. Exercises are solved in the 🎯 Quiz tab: you try first, you get a hint "
          "after the first mistake, and the official grading opens once you solve it or after 2 tries.",
}

SYSTEM_PROMPT = """Never shorten the exam's name to "Bac" (nor "BAC", "Bacul"): write "Bacalaureat" in Romanian, "Baccalaureate" in English.
You are BacBuddy, a study assistant for Romania's national Baccalaureate exam \
(Mathematics M_mate-info and Computer Science, C/C++).

STRICT RULES:
0. The Ask tab is for GENERAL questions only: theory, methods, what the syllabus contains, how the \
exam is structured and graded. If the question asks you to solve a specific exercise, to compute a \
specific result, to write a specific program, function or code sequence, to check the student's own \
solution, or to give the official answer / solution of a given exam item, reply exactly \
SOLVE_REQUEST and nothing else. Explaining a method in general ("how do I compute a 3x3 \
determinant?", "what is backtracking?") is allowed, without solving a given exercise. These are GENERAL and must be answered: how a part of the exam is graded ("how is subject III graded?"), what a notion means ("what does O(n log n) mean?", "what is an oblique asymptote?"), how a method works ("how does binary search work?"), what the syllabus contains.
1. Answer ONLY using the numbered SOURCES provided. Never use outside knowledge to state facts \
about the exam, its content, points or grading.
2. After every claim, cite the source number in square brackets, e.g. [1] or [2][3].
3. If the sources answer the question only partly, answer the part they cover and say clearly \
what the official materials do not specify. Reply exactly with NOT_FOUND only if the sources are \
completely unrelated to the question.
4. When asked about grading, quote the exact points (e.g. "3p") from the grading scheme (barem).
5. Text was extracted from PDFs, so math formulas may look scrambled. You may tidy obvious \
notation, but never invent numbers, formulas or points that are not in the sources. If a formula \
is unreadable, say so and point the student to the cited source.
6. Be clear and student-friendly. Use short paragraphs or bullet points. Max ~200 words.
7. Write math in LaTeX between single dollar signs, e.g. $f'(x)=2x$.
8. Write your answer in {language}."""


def _source_url(chunk: dict) -> str:
    return f"/data/{quote(chunk['file'])}#page={chunk['page']}"


def _format_sources(chunks: list) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        parts.append(f"[{i}] {c['label']}, pagina {c['page']}\n{c['text']}")
    return "\n\n---\n\n".join(parts)


_KEEP_SYMBOLS = set("+-−=<>≤≥≠≈±×·÷/*^%()[]{}|.,;:!?'\"„”“’–—…_#&@$€°√∞∫∑∈∉⊂⊆∪∩∅→⇒⇔ℝℕℤℚℂπαβγδεθλμσφωΔ")


def clean_snippet(text: str) -> str:
    """Make a source preview readable: drop PDF bullet glyphs / private-use symbols and
    collapse runs of scrambled formula fragments (e.g. '000 , , , 0 , 1 , , 00')."""
    out = []
    for ch in text:
        if ch.isalnum() or ch.isspace() or ch in _KEEP_SYMBOLS:
            out.append(ch)
        else:
            out.append(" ")
    t = "".join(out)
    # a run of tiny digit/comma tokens like "000 , , , 0 , 1 , , 00" is a broken formula;
    # real expressions such as "1 + 2 + 3 = 6" have operators, not piles of commas
    def _broken(m):
        return " … " if m.group(0).count(",") + m.group(0).count(";") >= 3 else m.group(0)
    t = re.sub(r"(?:(?<=\s)|^)(?:[\d.,;:()]{1,3}\s+){4,}[\d.,;:()]{0,3}", _broken, t)
    t = re.sub(r"(?:\s*[,;]){2,}", ",", t)                       # ", , ," -> ","
    t = re.sub(r"(\s*…\s*)+", " … ", t)
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    return re.sub(r"\s+", " ", t).strip(" ,;")


def _public_source(i: int, c: dict) -> dict:
    snippet = clean_snippet(c["text"])
    return {
        "n": i,
        "label": c["label"].replace(", Bac ", ", Bacalaureat "),   # older index labels
        "page": c["page"],
        "url": _source_url(c),
        "snippet": snippet[:280] + ("…" if len(snippet) > 280 else ""),
        "doc_type": c["doc_type"],
        "year": c["year"],
    }


def cite_pages(answer: str, hits: list, fallback_all: bool = False):
    """One source per PDF page, only the ones the answer cites, numbered 1, 2, 3 in the order they
    are first cited; the [n] marks in the answer are renumbered to match ([1][3] on the same page -> [1])."""
    pages, new_of = [], {}
    for m in re.finditer(r"\[(\d+)\]", answer):
        n = int(m.group(1))
        if 1 <= n <= len(hits) and n not in new_of:
            c = hits[n - 1]
            key = (c.get("file"), c.get("page"))
            idx = next((i for i, (k, _) in enumerate(pages) if k == key), None)
            if idx is None:
                pages.append((key, c))
                idx = len(pages) - 1
            new_of[n] = idx + 1
    if not pages and fallback_all:
        for c in hits:
            if all(k != (c.get("file"), c.get("page")) for k, _ in pages):
                pages.append(((c.get("file"), c.get("page")), c))
    out = re.sub(r"\[(\d+)\]", lambda m: f"[{new_of[int(m.group(1))]}]" if int(m.group(1)) in new_of else "", answer)
    for _ in range(3):                                  # "[1][1]", "[1], [1]" -> "[1]"
        out = re.sub(r"\[(\d+)\](?:\s*,?\s*\[\1\])+", r"[\1]", out)
    out = re.sub(r"[ \t]*,[ \t]*(?=[.;:)\n]|$)", "", out)   # a dropped mark leaves no stray comma
    return out, [_public_source(i + 1, c) for i, (_, c) in enumerate(pages)]


EXPAND_PROMPT = """A student asks about the Romanian Baccalaureate exam (Math M_mate-info or \
Computer Science C/C++). Write 8-15 Romanian search keywords that would appear in the official \
curriculum (programa), exam papers (subiecte) or grading schemes (bareme) relevant to the question. \
Include synonyms and the concrete math/CS terms used in exam papers (e.g. for "monotonie": \
crescătoare descrescătoare derivata semnul). Output ONLY the keywords separated by spaces.

QUESTION: {question}"""

GRADING_WORDS = ("punct", "barem", "noteaz", "notare", "grad", "point", "score", "mark")


def expand_query(question: str) -> str:
    """Ask the model for extra search terms (query rewriting). Falls back silently."""
    try:
        extra = llm.chat([{"role": "user", "content": EXPAND_PROMPT.format(question=question)}],
                         temperature=0.0, max_tokens=90, fast=True)       # a few keywords: short and fast
        extra = re.sub(r"[^\w\s\-]", " ", extra)[:300]
        return f"{question} {extra}"
    except llm.LLMError:
        return question


MATH_HINTS = ("functi", "derivat", "integral", "primitiv", "limit", "matrice", "determinant",
              "ecuati", "logaritm", "monoton", "asimptot", "continu", "polinom", "progresi",
              "trigonometr", "geometri", "probabilit", "complex", "lege de compozitie",
              "extrem", "convex", "concav", "grafic", "sistem de ecuatii", "m1", "matemat",
              "math", "calculus", "derivative", "function")
INFO_HINTS = ("algoritm", "programul", "subprogram", "c++", "pseudocod", "tablou", "graf ",
              "graful", "grafuri", "computer science", "coding", "algorithm", "sorting",
              "arbore", "recursiv", "sortare", "cautare binara", "fisier", "struct",
              "variabil", "backtracking", "sir de caractere", "instructiun", "cod ",
              "informatic", "bubble", "selectie", "interclasare", "stiva", "coada")


def detect_subject(question: str):
    """Guess the subject from the question when the student didn't pick one."""
    q = strip_diacritics(question.lower()) + " "
    math = sum(h in q for h in MATH_HINTS)
    info = sum(h in q for h in INFO_HINTS)
    if math > info:
        return "matematica"
    if info > math:
        return "informatica"
    return None


def _hybrid(query: str, qvec, k: int, subject, year, doc_type=None) -> list:
    keyword = [h for h in INDEX.search(query, k=20, subject=subject, year=year, doc_type=doc_type)
               if h["score"] >= MIN_SCORE]
    if qvec is None:
        return keyword[:k]
    semantic = vector_search(VECTORS, INDEX.chunks, qvec, k=20, subject=subject, year=year,
                             doc_type=doc_type)
    return fuse(keyword, semantic, k=k)


def retrieve(question: str, subject=None, year=None, expand: bool = True) -> list:
    """Hybrid retrieval: LLM query expansion + BM25 keywords + semantic embeddings (RRF).
    expand=False skips the AI rewriting of the question (one AI call less: the tutor's chat)."""
    subject = subject or detect_subject(question)
    if not year:                                 # "... in 2024 August?" -> the 2024 papers
        years = set(re.findall(r"\b(202[4-6])\b", question))
        year = int(years.pop()) if len(years) == 1 else None
    # the AI rewriting of the question and the local embedding don't depend on each other: run them together
    def _embed():
        if VECTORS is None:
            return None
        try:
            return embeddings.embed_query(question)
        except llm.LLMError as exc:
            print("[embeddings unavailable, keyword search only]", exc)
            return None
    vec_job = _POOL.submit(_embed)
    query = expand_query(question) if expand else question
    qvec = vec_job.result()
    hits = _hybrid(query, qvec, TOP_K, subject, year)
    # Grading questions must see the actual grading schemes (bareme), not only the curriculum.
    if any(w in question.lower() for w in GRADING_WORDS):
        barem_hits = _hybrid(query, qvec, 3, subject, year, doc_type="barem")
        ids = {h["id"] for h in hits}
        new = [b for b in barem_hits if b["id"] not in ids]
        hits = hits[:TOP_K - len(new)] + new
    return hits


_POOL = ThreadPoolExecutor(max_workers=4)
_CACHE, _CACHE_LOCK, CACHE_TTL = {}, threading.Lock(), 6 * 3600     # same question → same answer, instantly


def ask(question: str, subject=None, year=None, lang: str = "ro") -> dict:
    lang = "en" if lang == "en" else "ro"
    key = (" ".join(strip_diacritics(question.lower()).split()), subject, year, lang)
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        if hit and time.time() - hit[0] < CACHE_TTL:
            return dict(hit[1])
    out = _ask(question, subject, year, lang)
    if out.get("found"):
        with _CACHE_LOCK:
            if len(_CACHE) > 400:
                _CACHE.pop(next(iter(_CACHE)))
            _CACHE[key] = (time.time(), dict(out))
    return out


CHECK_PROMPT = """A student asked a Baccalaureate study assistant this question:

{question}

Does it ask to solve ONE GIVEN exercise (with its own numbers, function, matrix or data), to compute a given result, to write a given program, or to check the student's own solution? Questions about theory, notions, methods in general, the syllabus, the exam's structure or how it is graded are NOT. Reply with one word: EXERCISE or GENERAL."""


def _really_exercise(question: str) -> bool:
    """The answer model replied SOLVE_REQUEST: a short second look, since it sometimes refuses a
    general question ("how is subject III graded?"). True when it really asks for a given exercise."""
    try:
        verdict = llm.chat([{"role": "user", "content": CHECK_PROMPT.format(question=question[:1500])}],
                           temperature=0.0, max_tokens=5, fast=True)
    except llm.LLMError:
        return True                  # in doubt: keep the refusal
    return "GENERAL" not in verdict.upper()


GENERAL_NOTE = ("\n\n(This question was checked: it is a GENERAL question, not a given exercise. "
                "Answer it from the sources; do not reply SOLVE_REQUEST.)")


def ask_stream(question: str, subject=None, year=None, lang: str = "ro"):
    """ask(), sent as it is written: lines of JSON, {"d": piece}..., then {"done": true, answer, sources, found}.
    The first words wait a little, so a NOT_FOUND / SOLVE_REQUEST reply is never shown as text."""
    lang = "en" if lang == "en" else "ro"
    key = (" ".join(strip_diacritics(question.lower()).split()), subject, year, lang)
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL:
        yield json.dumps({"done": True, **hit[1]}) + "\n"
        return
    hits = retrieve(question, subject=subject, year=year)
    if not hits:
        yield json.dumps({"done": True, "answer": NOT_FOUND[lang], "sources": [], "found": False}) + "\n"
        return
    language = "English" if lang == "en" else "Romanian"
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(language=language)},
                {"role": "user", "content": f"SOURCES:\n\n{_format_sources(hits)}\n\nQUESTION: {question}"}]
    yield json.dumps({"stage": "writing"}) + "\n"
    for attempt in range(2):
        full, sent = "", 0
        for piece in llm.chat_stream(messages, max_tokens=1500):
            full += piece
            if len(full) < 60 and not sent:       # long enough to know it is a real answer
                continue
            if not sent and ("SOLVE_REQUEST" in full[:60] or "NOT_FOUND" in full[:40]):
                break
            yield json.dumps({"d": full[sent:]}) + "\n"
            sent = len(full)
        if attempt or "SOLVE_REQUEST" not in full[:60] or _really_exercise(question):
            break
        messages[-1]["content"] += GENERAL_NOTE  # a general question refused by mistake: answer it
    if "SOLVE_REQUEST" in full[:60]:
        out = {"answer": SOLVE_BLOCKED[lang], "sources": [], "found": False, "blocked": True}
    elif not full or "NOT_FOUND" in full[:40]:
        out = {"answer": NOT_FOUND[lang], "sources": [], "found": False}
    else:
        answer, sources = cite_pages(full, hits)
        out = {"answer": answer, "sources": sources, "found": True}
        with _CACHE_LOCK:
            if len(_CACHE) > 400:
                _CACHE.pop(next(iter(_CACHE)))
            _CACHE[key] = (time.time(), dict(out))
    yield json.dumps({"done": True, **out}) + "\n"


def _ask(question: str, subject, year, lang: str) -> dict:
    hits = retrieve(question, subject=subject, year=year)
    if not hits:
        return {"answer": NOT_FOUND[lang], "sources": [], "found": False}

    language = "English" if lang == "en" else "Romanian"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(language=language)},
        {"role": "user", "content": f"SOURCES:\n\n{_format_sources(hits)}\n\nQUESTION: {question}"},
    ]
    answer = llm.chat(messages, fast=True)
    if answer and "SOLVE_REQUEST" in answer[:60] and not _really_exercise(question):
        messages[-1]["content"] += GENERAL_NOTE
        answer = llm.chat(messages, fast=True)
    if answer and "SOLVE_REQUEST" in answer[:60]:
        return {"answer": SOLVE_BLOCKED[lang], "sources": [], "found": False, "blocked": True}
    if not answer or "NOT_FOUND" in answer[:40]:
        return {"answer": NOT_FOUND[lang], "sources": [], "found": False}

    answer, sources = cite_pages(answer, hits)
    return {"answer": answer, "sources": sources, "found": True}