"""Informatics subject II beyond II.1.a and II.1.c, every item checked exactly, with no AI:

* II.1.b  "write values for which the algorithm prints X": we run the official algorithm (app/pseudo.py)
          on each value the student wrote, and give the barem points per value;
* II.1.d  "write an equivalent algorithm with another loop": a program item in pseudocode, run on tests
          next to the official algorithm, plus a look at which loops it uses;
* II.2 and the II.3 that have a final answer: compared with the official answer, value by value
          (two answers that are open sets — an Eulerian subgraph, a new root of a tree — are checked
          by their property).

The II.3 items that ask for C/C++ code are program items in app/programs_ii.py (they need the judge).
"""
import hashlib
import json
import random
import re
from functools import lru_cache
from pathlib import Path

from . import pseudo
from .pseudo_en import pseudocode as pseudo_en

ROOT = Path(__file__).resolve().parent
S = "informatica/"


@lru_cache(maxsize=1)
def _ii1a() -> dict:
    """The official algorithm of each session, from its II.1.a item: {session: (ro text, en text)}."""
    bank = json.loads((ROOT / "quiz_bank.json").read_text(encoding="utf-8"))
    return {a["ref"].rsplit("/", 1)[0]: (a["problem"]["ro"], a["problem"]["en"])
            for a in bank if a.get("subject") == "informatica" and a.get("item") == "II.1.a"}


def algorithm(session: str) -> str:
    session = session if session.startswith(S) else S + session
    return _ii1a()[session][0].split("```")[1].strip("\n")


@lru_cache(maxsize=None)
def official(session: str) -> pseudo.Program:
    return pseudo.Program(algorithm(session))


def _statement(session: str, lang: str, question: str) -> str:
    head = _ii1a()[session if session.startswith(S) else S + session][0 if lang == "ro" else 1].split("```")[0]
    notes = re.findall(r"(S-a notat cu .*?`c`\.|`a%b` is .*?`c`\.)", head)
    intro = "Se consideră algoritmul de mai jos, reprezentat în pseudocod." if lang == "ro" else \
        "Consider the algorithm below, written in pseudocode."
    return " ".join([intro] + notes + [question]) + "\n\n```\n" + algorithm(session) + "\n```"


def _id(ref: str) -> str:
    return hashlib.sha1(ref.encode()).hexdigest()[:12]


def _nat(text: str) -> list:
    return [int(x) for x in re.findall(r"-?\d+", str(text))]


def _out(session: str, data: str):
    try:
        return " ".join(official(session).run(data).split())
    except (pseudo.PseudoError, pseudo.StepLimit):
        return None


# ---------------------------------------------------------------- II.1.b

# fill: the whole input, {v} = the student's value (or {0} {1}... for a whole set);
# ok: the printed text is right; valid: the value respects the statement (natural, m≤n ...);
# lo/hi: the interval asked; partial: points for a value that works but is outside the interval.
B = {
    "01_2026_iunie": dict(page=2, set=3, fill="3 {0} {1} {2}", ok=lambda o: o == "0", valid=lambda v: v >= 1,
        q=("Dacă pentru n se citește numărul 3, scrieți un set de date care pot fi citite în continuare, astfel încât, "
           "în urma executării algoritmului, să se afișeze 0.",
           "If the number 3 is read for n, write a set of data that can be read next so that, after the algorithm runs, "
           "0 is printed."),
        ex="5, 5, 3", hint=("Ce trebuie să se întâmple cu suma ca să ajungă la 0? Încearcă un număr care apare de două ori la rând.",
                            "What must happen to the sum so that it ends at 0? Try a number that appears twice in a row.")),
    "02_2026_iunie_rezerva": dict(page=1, fill="2026 {v} 6", lo=1000, hi=10000, ok=lambda o: o == "2", valid=lambda v: v >= 2026,
        q=("Dacă pentru m se citește numărul 2026, iar pentru k se citește numărul 6, scrieți două numere din intervalul "
           "[10³,10⁴] care pot fi citite pentru n, astfel încât, pentru fiecare dintre acestea, în urma executării "
           "algoritmului, să se afişeze valoarea 2.",
           "If 2026 is read for m and 6 is read for k, write two numbers from the interval [10³,10⁴] that can be read for n "
           "so that, for each of them, the algorithm prints the value 2."),
        ex="2036, 2040 (orice număr din [2036,2045])", ex_en="2036, 2040 (any number in [2036,2045])",
        hint=("Algoritmul numără de câte ori apare cifra k în numerele de la m la n.",
              "The algorithm counts how many times the digit k appears in the numbers from m to n.")),
    "03_2026_august": dict(page=2, fill="{v}", ok=lambda o: o == "31", valid=lambda v: v >= 1,
        q=("Scrieți două valori care pot fi citite astfel încât, în urma executării algoritmului, pentru fiecare dintre "
           "acestea, numărul afișat să fie 31.",
           "Write two values that can be read so that, for each of them, the algorithm prints the number 31."),
        ex="16, 31 (orice număr din [16,31])", ex_en="16, 31 (any number in [16,31])",
        hint=("Se adună numerele cu un singur bit 1 (puterile lui 2): 1+2+4+8+16 = 31.",
              "It adds the numbers with a single bit 1 (powers of 2): 1+2+4+8+16 = 31.")),
    "04_2026_speciala": dict(page=2, fill="{v}", lo=10, hi=99, ok=lambda o: o == "1", valid=lambda v: v >= 1,
        q=("Scrieţi două numere din intervalul [10,99] care pot fi citite, astfel încât, pentru fiecare dintre acestea, "
           "în urma executării algoritmului să se afişeze 1.",
           "Write two numbers from the interval [10,99] that can be read so that, for each of them, the algorithm prints 1."),
        ex="16, 25 (puteri ale unui număr prim)", ex_en="16, 25 (powers of a prime number)",
        hint=("Algoritmul numără factorii primi distincți ai lui n.", "The algorithm counts the distinct prime factors of n.")),
    "05_2025_iunie": dict(page=1, fill="{v} 25", ok=lambda o: o == "25", valid=lambda v: 1 <= v <= 25,
        q=("Dacă pentru variabila n se citește valoarea 25, scrieți două numere distincte care pot fi citite pentru "
           "variabila m, astfel încât, în urma executării algoritmului, pentru fiecare dintre acestea, să se afișeze "
           "valoarea 25.",
           "If the value 25 is read for n, write two distinct numbers that can be read for m so that, for each of them, "
           "the algorithm prints the value 25."),
        ex="17, 25 (orice număr din [17,25])", ex_en="17, 25 (any number in [17,25])",
        hint=("Algoritmul caută primul pătrat perfect de la m la n.", "The algorithm looks for the first perfect square from m to n.")),
    "06_2025_iunie_rezerva": dict(page=2, fill="{v}", lo=10, hi=100, partial=2, valid=lambda v: v >= 2,
        ok=lambda o: len(o.split()) == 2 and o.split()[0] == o.split()[1],
        q=("Scrieți două numere distincte din intervalul [10,10²] care pot fi citite, astfel încât, în urma executării "
           "algoritmului, pentru fiecare dintre acestea, să se afișeze două valori egale.",
           "Write two distinct numbers from the interval [10,10²] that can be read so that, for each of them, the "
           "algorithm prints two equal values."),
        ex="11, 13 (orice număr care are un singur factor prim)", ex_en="11, 13 (any number with a single prime factor)",
        hint=("x e cel mai mare factor prim, y e produsul factorilor primi distincți.",
              "x is the largest prime factor, y is the product of the distinct prime factors.")),
    "07_2025_august": dict(page=1, fill="2025 {v}", lo=10, hi=99, partial=2, valid=lambda v: v >= 0 and v != 2025,
        ok=lambda o: len(o.split()) == 2 and o.split()[0] == "DA",
        q=("Dacă primul număr citit este 2025, scrieţi două valori distincte din intervalul [10,99] care pot fi citite "
           "pentru y astfel încât, pentru fiecare dintre acestea, în urma executării algoritmului, mesajul afişat să fie "
           "DA, urmat de o valoare numerică.",
           "If the first number read is 2025, write two distinct values from the interval [10,99] that can be read for y "
           "so that, for each of them, the algorithm prints DA followed by a number."),
        ex="18, 27 (cifrele au suma 9 sau 18)", ex_en="18, 27 (the digits add up to 9 or 18)",
        hint=("Algoritmul adună cifrele până rămâne o singură cifră; pentru 2025 rămâne 9.",
              "The algorithm adds the digits until one digit is left; for 2025 it is 9.")),
    "08_2025_speciala": dict(page=2, fill="2025 {v}", ok=lambda o: len(o.split()) == 1, valid=lambda v: v >= 2025,
        q=("Dacă pentru variabila m se citește valoarea 2025, scrieți două numere distincte care pot fi citite pentru "
           "variabila n, astfel încât, pentru fiecare dintre acestea, în urma executării algoritmului, să se afișeze o "
           "singură valoare.",
           "If the value 2025 is read for m, write two distinct numbers that can be read for n so that, for each of them, "
           "the algorithm prints a single value."),
        ex="2222, 3000 (orice număr din [2222,3332])", ex_en="2222, 3000 (any number in [2222,3332])",
        hint=("Se afișează numerele de la n la m care au toate cifrele egale.",
              "It prints the numbers from n down to m whose digits are all equal.")),
    "09_2024_iulie": dict(page=2, set=2, fill="2 {0} {1}", lo=0, hi=1000, ok=lambda o: o == "4", valid=lambda v: v >= 0,
        each_fill="1 {v}", each_ok=lambda o: o == "2",
        q=("Dacă pentru n se citește valoarea 2, scrieți un set de numere distincte din intervalul [0,10³] care pot fi "
           "citite în continuare, astfel încât, în urma executării algoritmului, să se afișeze valoarea 4.",
           "If the value 2 is read for n, write a set of distinct numbers from the interval [0,10³] that can be read next "
           "so that the algorithm prints the value 4."),
        ex="6, 18", hint=("Fiecare număr trebuie să ajungă la 2 după împărțirile la 3.",
                          "Each number must end at 2 after the divisions by 3.")),
    "10_2024_august": dict(page=1, fill="{v}", lo=1, hi=11110, partial=2, ok=lambda o: o == "11111", valid=lambda v: v >= 1,
        q=("Scrieți două numere din intervalul [1,11110] care pot fi citite pentru variabila n, astfel încât, pentru "
           "fiecare dintre acestea, în urma executării algoritmului, să se afişeze valoarea 11111.",
           "Write two numbers from the interval [1,11110] that can be read for n so that, for each of them, the algorithm "
           "prints the value 11111."),
        ex="111, 1111 (sau 11011)", ex_en="111, 1111 (or 11011)",
        hint=("Încearcă numere scrise doar cu cifra 1.", "Try numbers written only with the digit 1.")),
    "11_2027_model": dict(page=2, fill="3 {v}", lo=1, hi=10, ok=lambda o: o.isdigit() and 27 <= int(o) <= 127,
        valid=lambda v: v >= 0,
        q=("Dacă primul număr citit este 3, scrieți două numere din intervalul [1,10] care pot fi citite pentru variabila y "
           "astfel încât, în urma executării algoritmului, pentru fiecare dintre acestea, numărul afișat să fie din intervalul "
           "[27,127].",
           "If the first number read is 3, write two numbers from the interval [1,10] that can be read for the variable y so "
           "that, for each of them, the number printed by the algorithm is in the interval [27,127]."),
        ex="3, 4 (oricare două dintre 3, 4, 5)", ex_en="3, 4 (any two of 3, 4, 5)",
        hint=("Rulează algoritmul pentru x=3: ce calculează el, de fapt, din x și y?",
              "Run the algorithm for x=3: what does it actually compute from x and y?")),
}

B_TEXT = {
    "ro": {"ok": "se afișează {out} ✓", "no": "se afișează {out} ✗", "none": "algoritmul nu se termină pe acest număr ✗",
           "out": "nu e în intervalul cerut", "bad": "nu respectă enunțul (de ex. trebuie să fie număr natural potrivit) ✗",
           "dup": "e scris de două ori ✗", "count": "Trebuie {n} numere.", "points": "Punctaj estimat după barem: {p}/6p.",
           "set": "Setul {vals}: {res}", "part": " (doar {p}p: dă rezultatul, dar nu e în intervalul cerut)"},
    "en": {"ok": "prints {out} ✓", "no": "prints {out} ✗", "none": "the algorithm does not stop on this number ✗",
           "out": "is not in the interval asked", "bad": "does not respect the statement (e.g. it must be a suitable natural number) ✗",
           "dup": "is written twice ✗", "count": "You need {n} numbers.", "points": "Estimated points from the grading scheme: {p}/6p.",
           "set": "The set {vals}: {res}", "part": " (only {p}p: it gives the result but is not in the interval asked)"},
}


def check_b(session: str, answer: str, lang: str) -> dict:
    spec, t = B[session], B_TEXT[lang]
    vals = _nat(answer)
    lines, pts = [], 0
    inside = lambda v: ("lo" not in spec) or spec["lo"] <= v <= spec["hi"]
    if spec.get("set"):
        n = spec["set"]
        if len(vals) != n:
            return {"points": 0, "lines": [t["count"].format(n=n)]}
        out = _out(session, spec["fill"].format(*vals)) if all(spec["valid"](v) for v in vals) else None
        distinct = n == 3 or len(set(vals)) == len(vals)
        good = out is not None and spec["ok"](out) and all(inside(v) for v in vals) and distinct
        if "each_fill" in spec:              # 09: 2p for writing 2 values, 2p for each value that is right
            right = [v for v in set(vals) if inside(v) and spec["valid"](v) and spec["each_ok"](_out(session, spec["each_fill"].format(v=v)) or "")]
            pts = 2 + 2 * len(right)
        else:
            pts = 6 if good else 2           # the barem gives 2p for 3 numbers that don't work
        res = t["none"] if out is None else (t["ok"] if good else t["no"]).format(out=out or "nimic")
        lines.append(t["set"].format(vals=", ".join(map(str, vals)), res=res))
        return {"points": pts, "lines": lines}
    if len(vals) < 2:
        return {"points": 0, "lines": [t["count"].format(n=2)]}
    seen = set()
    for v in vals[:2]:
        if v in seen:
            lines.append(f"{v}: {t['dup']}")
            continue
        seen.add(v)
        if not spec["valid"](v):
            lines.append(f"{v}: {t['bad']}")
            continue
        out = _out(session, spec["fill"].format(v=v))
        if out is None:
            lines.append(f"{v}: {t['none']}")
        elif not spec["ok"](out):
            lines.append(f"{v}: {t['no'].format(out=out or '—')}")
        elif not inside(v):
            p = spec.get("partial", 0)
            pts += p
            lines.append(f"{v}: {t['ok'].format(out=out)}, {t['out']}" + (t["part"].format(p=p) if p else " ✗"))
        else:
            pts += 3
            lines.append(f"{v}: {t['ok'].format(out=out)}")
    return {"points": pts, "lines": lines}


# ---------------------------------------------------------------- II.1.d (a program item, in pseudocode)

D = {
    "01_2026_iunie": dict(replace=(0, "for"), hint="for",
        q=("Scrieți în pseudocod un algoritm, echivalent cu cel dat, înlocuind structura repetitivă cu o structură de tip "
           "pentru...execută.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the repetitive structure with a "
           "for...do structure."),
        tests=["1 5", "2 4 4", "3 5 5 3", "4 1 2 3 4", "5 9 9 9 9 9"], gen=lambda r: [n := r.randint(1, 7)] + [r.randint(1, 6) for _ in range(n)],
        model="""citește n (număr natural nenul)
s ← 0; x ← 0
pentru p ← 1,n execută
   citește y (număr natural nenul)
   dacă y > x atunci
      s ← s + y; x ← y
   altfel
      dacă x = y atunci s ← s - y
scrie s"""),
    "02_2026_iunie_rezerva": dict(replace=(0, "while"), hint="while",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind adecvat structura pentru...execută cu o "
           "structură de tip cât timp...execută.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the for...do structure appropriately "
           "with a while...do structure."),
        tests=["5 5 5", "10 10 0", "1 9 0", "100 130 1", "2026 2045 6"], gen=lambda r: [m := r.randint(1, 400), m + r.randint(0, 150), r.randint(0, 9)],
        model="""citește m,n,k
   (numere naturale nenule, m≤n, 0≤k≤9)
nr ← 0
i ← m
cât timp i ≤ n execută
   x ← i
   repetă
      dacă x%10 = k atunci
         nr ← nr+1
      x ← [x/10]
   până când x = 0
   i ← i+1
scrie nr"""),
    "03_2026_august": dict(replace=(1, "post"), hint="post",
        q=("Scrieți în pseudocod un algoritm, echivalent cu cel dat, înlocuind a doua structură cât timp...execută cu o "
           "structură repetitivă cu test final.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the second while...do structure with "
           "a post-test loop (repeat...until)."),
        tests=["1", "2", "10", "31", "32", "100"], gen=lambda r: [r.randint(1, 3000)],
        model="""citește n (număr natural nenul)
s ← 0; i ← 1
cât timp s < n execută
   j ← i; nr ← 0
   repetă
      nr ← nr + j%2; j ← [j/2]
   până când j = 0
   dacă nr = 1 atunci
      s ← s + i
   i ← i + 1
scrie s"""),
    "04_2026_speciala": dict(replace=(1, "post"), hint="post",
        q=("Scrieți în pseudocod un algoritm, echivalent cu cel dat, înlocuind a doua structură cât timp...execută cu o "
           "structură repetitivă cu test final.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the second while...do structure with "
           "a post-test loop (repeat...until)."),
        tests=["1", "2", "4", "9", "97", "1024", "2310", "2600"], gen=lambda r: [r.randint(1, 20000)],
        model="""citește n (număr natural nenul)
nr ← 0; d ← 2
cât timp d*d ≤ n execută
   p ← 0
   dacă n%d = 0 atunci
      repetă
         p ← 1; n ← [n/d]
      până când n%d ≠ 0
   nr ← nr + p; d ← d + 1
dacă n ≠ 1 atunci
   nr ← nr + 1
scrie nr"""),
    "05_2025_iunie": dict(replace=(1, "post"), hint="post",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind structura cât timp...execută cu o structură "
           "repetitivă cu test final.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the while...do structure with a "
           "post-test loop (repeat...until)."),
        tests=["1 1", "2 3", "4 4", "5 8", "7 17", "17 25", "26 35"], gen=lambda r: [m := r.randint(1, 400), m + r.randint(0, 60)],
        model="""citește m,n (numere naturale nenule, m≤n)
nr ← 0; i ← m
repetă
   x ← 1
   dacă x*x < i atunci
      repetă
         x ← x + 1
      până când x*x ≥ i
   dacă x*x = i atunci nr ← i
   altfel i ← i + 1
până când i > n sau nr ≠ 0
scrie nr"""),
    "06_2025_iunie_rezerva": dict(replace=(1, "post"), hint="post",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind a doua structură cât timp...execută cu o "
           "structură repetitivă cu test final.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the second while...do structure with "
           "a post-test loop (repeat...until)."),
        tests=["2", "3", "9", "97", "252", "1024", "30"], gen=lambda r: [r.randint(2, 5000)],
        model="""citește n (număr natural, n≥2)
d ← 2; x ← 1; y ← 1
cât timp n > 1 execută
   dacă n%d = 0 atunci
      x ← d; y ← y*d
      repetă
         n ← [n/d]
      până când n%d ≠ 0
   d ← d + 1
scrie x,' ',y"""),
    "07_2025_august": dict(replace=(0, "post"), hint="post",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind prima structură cât timp...execută cu o "
           "structură repetitivă cu test final.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the first while...do structure with a "
           "post-test loop (repeat...until)."),
        tests=["3 7", "5 0", "9767 8204", "99 12", "2025 18", "10 1"], gen=lambda r: [x := r.randint(0, 99999), r.choice([y for y in (r.randint(0, 99999), r.randint(0, 9)) if y != x] or [x + 1])],
        model="""citește x,y (numere naturale distincte)
cx ← 0; cy ← 0
dacă x ≥ 10 sau y ≥ 10 atunci
   repetă
      cât timp x+y ≠ 0 execută
         cx ← cx + x%10; x ← [x/10]
         cy ← cy + y%10; y ← [y/10]
      x ← cx; cx ← 0; y ← cy; cy ← 0
   până când x < 10 și y < 10
dacă x = y atunci scrie "DA ",x
altfel scrie "NU ",x," ",y"""),
    "08_2025_speciala": dict(replace=(0, "while"), hint="while",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind structura pentru...execută cu o structură "
           "repetitivă de tip cât timp...execută.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the for...do structure with a "
           "while...do structure."),
        tests=["1 9", "11 11", "100 122", "2025 2230", "70 99"], gen=lambda r: [m := r.randint(1, 5000), m + r.randint(0, 40)],
        model="""citește m,n (numere naturale nenule, m≤n)
i ← n
cât timp i ≥ m execută
   x ← i
   c ← x%10
   repetă
      x ← [x/10]
   până când x%10 ≠ c
   dacă x = 0 atunci
      scrie i,' '
   i ← i - 1"""),
    "09_2024_iulie": dict(replace=(0, "while"), hint="while",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind adecvat structura pentru...execută cu o "
           "structură repetitivă de tip cât timp...execută.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the for...do structure appropriately "
           "with a while...do structure."),
        tests=["1 0", "1 3", "1 4", "2 9 10", "5 15 27 10 1 17"], gen=lambda r: [n := r.randint(1, 6)] + [r.randint(0, 1000) for _ in range(n)],
        model="""citește n (număr natural nenul)
p ← 1
i ← 1
cât timp i ≤ n execută
   citește x (număr natural)
   repetă
      x ← [x/3]
   până când x ≤ 3
   dacă x ≠ 0 atunci
      p ← p*x
   i ← i + 1
scrie p"""),
    "10_2024_august": dict(replace=(0, "post"), hint="post",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind adecvat structura cât timp...execută cu o "
           "structură repetitivă cu test final.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the while...do structure appropriately "
           "with a post-test loop (repeat...until)."),
        tests=["5", "12", "99", "100", "412531", "111"], gen=lambda r: [r.randint(1, 10 ** 7)],
        model="""citește n (număr natural nenul)
x ← -1; y ← -1
dacă n > 9 atunci
   repetă
      dacă x = -1 atunci x ← n%100
      altfel y ← n%100
      n ← [n/10]
   până când n ≤ 9
dacă x < y atunci n ← (n*100+x)*100+y
altfel n ← (n*100+y)*100+x
scrie n"""),
    "11_2027_model": dict(replace=(0, "post"), hint="post",
        q=("Scrieți în pseudocod un algoritm echivalent cu cel dat, înlocuind adecvat prima structură cât timp...execută cu "
           "o structură repetitivă cu test final.",
           "Write in pseudocode an algorithm equivalent to the given one, replacing the first while...do structure "
           "appropriately with a post-test loop (repeat...until)."),
        tests=["11 2", "0 5", "1 7", "3 3", "10 3", "5 0", "6 1", "2 9"],
        gen=lambda r: [r.randint(0, 25), r.randint(0, 9)],
        model="""citește x,y
   (numere naturale)
n ← 1
dacă x>0 atunci
   repetă
      ok ← 1
      cât timp ok=1 execută
         dacă x%2=0 atunci
            y ← y*y; x ← [x/2]
         altfel
            x ← x-1; ok ← 0
      n ← n*y
   până când x≤0
scrie n"""),
}

D_HINT = {
    "for": ("Repetă-ul rulează o dată pentru fiecare valoare a lui p, de la 1 la n: un pentru face exact asta.",
            "The repeat runs once for each value of p, from 1 to n: a for loop does exactly that."),
    "while": ("Inițializezi contorul înainte de cât timp, condiția e cea de continuare, iar contorul îl actualizezi la "
              "sfârșitul corpului.", "Set the counter before the while, the condition is the one to go on, and update the "
              "counter at the end of the body."),
    "post": ("O structură cu test final rulează corpul măcar o dată: pune-o sub un dacă cu aceeași condiție (cazul în care "
             "cât timp nu rula deloc), apoi repetă … până când condiția inversă.",
             "A post-test loop runs its body at least once: put it under an if with the same condition (the case where the "
             "while did not run at all), then repeat … until the opposite condition."),
}

D_RUBRIC = [
    ["structură repetitivă de tipul cerut, în locul celei indicate", "a repetitive structure of the type asked, instead of the one indicated", 2, "structure"],
    ["aspecte specifice ale secvenței obținute prin înlocuire (teste)", "the specific aspects of the replaced part (tests)", 3, "tests"],
    ["algoritm complet, corectitudine globală", "complete algorithm, overall correctness", 1, "all"],
]


def expected_loops(session: str) -> list:
    """The loops of the official algorithm, in the order written, with the one to replace changed:
    every other loop must stay as it is, and inside the same loops."""
    idx, to = D[session]["replace"]
    loops = [list(x) for x in official(session).loops]
    loops[idx][0] = to
    return loops


def _structure_ok(loops: list, expected: list) -> bool:
    return [list(x) for x in loops] == [list(x) for x in expected]


def _d_tests(session: str) -> list:
    spec = D[session]
    rnd = random.Random(session)
    inputs = list(spec["tests"])
    while len(inputs) < 12:
        x = " ".join(map(str, spec["gen"](rnd)))
        if x not in inputs:
            inputs.append(x)
    return [{"in": x, "out": _out(session, x)} for x in inputs]


def run_pseudo(item: dict, source: str) -> dict:
    """Like judge.run_tests + the rubric, for an answer written in pseudocode (run here: it is not code)."""
    try:
        prog = pseudo.Program(source)
    except pseudo.PseudoError as exc:
        return {"compiled": False, "compile_error": str(exc), "passed": 0, "total": len(item["tests"]), "tests": [],
                "pseudo": True, "rubric": {"lines": [], "score": 0, "max": 6}}
    out = []
    for t in item["tests"]:
        try:
            got, status = " ".join(prog.run(t["in"]).split()), "ok"
        except pseudo.StepLimit:
            got, status = "", "time"
        except pseudo.PseudoError as exc:
            got, status = str(exc), "runtime"
        out.append({"ok": status == "ok" and got == t["out"], "status": status, "in": t["in"], "expected": t["out"], "got": got})
    passed = sum(x["ok"] for x in out)
    total = len(out)
    lines = []
    # the barem gives the 3p only for "the sequence obtained by replacing" the loop: the algorithm
    # copied unchanged runs right on every test, but earns only the global-correctness point
    replaced = _structure_ok(prog.loops, item["loops"])
    for ro, en, pts, check in item["rubric"]:
        got = (pts if replaced else 0) if check == "structure" else \
            ((pts * passed // total if replaced else 0) if check == "tests" else (pts if passed == total else 0))
        lines.append({"ro": ro, "en": en, "got": got, "max": pts})
    return {"compiled": True, "compile_error": "", "passed": passed, "total": total, "tests": out, "pseudo": True,
            "rubric": {"lines": lines, "score": sum(x["got"] for x in lines), "max": sum(x["max"] for x in lines)}}


# ---------------------------------------------------------------- II.2 and II.3 with a final answer

def _words(text: str) -> list:
    t = pseudo._plain(str(text))
    t = re.sub(r"\bf\s*\([^()]*\)\s*=?", " ", t)           # "f(3,9)=3" -> "3"
    return re.findall(r"[a-z]+|\d+", t)


EXACT = {
    "01_2026_iunie/II.2": dict(page=2, groups=[(["brosura", "revista"], ["brochure", "magazine"]), (["ghid"], ["guide"])], each=3,
        q=("Utilizând metoda backtracking se generează toate seturile de câte cel mult trei materiale de promovare turistică "
           "din mulţimea ordonată {broșură, ghid, pliant, revistă}, astfel încât din același set să nu facă parte simultan "
           "un pliant și o revistă. Două seturi sunt distincte dacă diferă prin cel puțin un material. Primele cinci soluții "
           "generate sunt, în această ordine, (broșură), (broșură, ghid), (broșură, ghid, pliant), (broșură, ghid, revistă), "
           "(broșură, pliant). Scrieți a șasea și a șaptea soluție generată.",
           "Using the backtracking method, all the sets of at most three tourist promotion materials from the ordered set "
           "{brochure, guide, leaflet, magazine} are generated, so that a leaflet and a magazine are never in the same set. "
           "Two sets are distinct if they differ by at least one material. The first five solutions generated are, in this "
           "order, (brochure), (brochure, guide), (brochure, guide, leaflet), (brochure, guide, magazine), (brochure, "
           "leaflet). Write the sixth and the seventh solution generated."),
        ans=("(broșură, revistă) (ghid)", "(brochure, magazine) (guide)"),
        hint=("După (broșură, pliant) nu se poate adăuga revista; urmează alt al doilea element.",
              "After (brochure, leaflet) the magazine cannot be added; the second element changes next.")),
    "02_2026_iunie_rezerva/II.2": dict(page=2, groups=[(["16785"],), (["16903"],)], each=3,
        q=("Lacătul unei biciclete are un cifru format din 5 cifre distincte, astfel încât oricare două cifre alăturate au "
           "parități diferite. Pentru că a uitat cifrul, Andrei încearcă toate soluțiile posibile, pe care le generează în "
           "ordine lexicografică, utilizând metoda backtracking. Două cifruri diferă prin cel puțin o cifră sau prin ordinea "
           "acestora, primele șase fiind, în ordinea generării: 01234, 01236, 01238, 01254, 01256, 01258. Scrieți două "
           "soluții, una generată imediat înainte, iar cealaltă generată imediat după 16789.",
           "A bike lock has a code of 5 distinct digits, such that any two neighbouring digits have different parities. "
           "Having forgotten the code, Andrei tries all the possible solutions, generated in lexicographic order with the "
           "backtracking method. Two codes differ by at least one digit or by their order; the first six, in the order "
           "generated, are: 01234, 01236, 01238, 01254, 01256, 01258. Write two solutions: the one generated right before "
           "and the one generated right after 16789."),
        ans=("16785 16903", "16785 16903"),
        hint=("Înainte de 16789 schimbi ultima cifră cu cea mai mare impară mai mică; după, crește a treia cifră.",
              "Before 16789, the last digit becomes the largest smaller odd digit; after it, the third digit grows.")),
    "03_2026_august/II.2": dict(page=2, groups=[(["20"],), (["44"],)], each=3, numbers=True,
        q=("Un graf neorientat are 8 noduri și 10 muchii. Scrieți numărul de valori nenule și numărul de valori nule din "
           "matricea de adiacență corespunzătoare grafului.",
           "An undirected graph has 8 nodes and 10 edges. Write the number of nonzero values and the number of zero values "
           "in the adjacency matrix of the graph."),
        ans=("20 de valori nenule, 44 de valori nule", "20 nonzero values, 44 zero values"),
        hint=("Fiecare muchie apare de două ori în matrice; matricea are 8·8 elemente.",
              "Each edge appears twice in the matrix; the matrix has 8·8 elements.")),
    "04_2026_speciala/II.2": dict(page=2, groups=[(["10"],), (["da"],), (["da"],)], each=2,
        q=("Variabilele s și t permit memorarea câte unui șir de maximum 20 de caractere. Scrieți valorile afișate în urma "
           "executării secvenței C/C++ de mai jos.\n\n```\nstrcpy(s,\"anatoliana\"); strcpy(t,\"ana\");\ncout<<strlen(s)<<' ';\n"
           "if(strstr(s,t)==s) cout<<\"DA \";\nelse cout<<\"NU \";\nif(strcmp(strstr(s+1,t),t)==0) cout<<\"DA\";\n"
           "else cout<<\"NU\";\n```",
           "The variables s and t can each store a string of at most 20 characters. Write the values printed by the C/C++ "
           "code below.\n\n```\nstrcpy(s,\"anatoliana\"); strcpy(t,\"ana\");\ncout<<strlen(s)<<' ';\n"
           "if(strstr(s,t)==s) cout<<\"DA \";\nelse cout<<\"NU \";\nif(strcmp(strstr(s+1,t),t)==0) cout<<\"DA\";\n"
           "else cout<<\"NU\";\n```"),
        ans=("10 DA DA", "10 DA DA"),
        hint=("strstr dă adresa primei apariții; s+1 începe de la al doilea caracter.",
              "strstr gives the address of the first occurrence; s+1 starts at the second character.")),
    "05_2025_iunie/II.2": dict(page=2, check="euler",
        q=("Un graf neorientat cu 6 noduri, numerotate de la 1 la 6, este reprezentat prin listele de adiacență de mai jos. "
           "Scrieți mulțimea nodurilor și mulțimea muchiilor unui subgraf al acestuia, fără noduri izolate, care să fie graf "
           "eulerian.\n\n```\n1: 2, 3, 4, 6\n2: 1, 3, 5\n3: 1, 2, 5\n4: 1, 5, 6\n5: 2, 3, 4, 6\n6: 1, 4, 5\n```",
           "An undirected graph with 6 nodes, numbered from 1 to 6, is given by the adjacency lists below. Write the set of "
           "nodes and the set of edges of a subgraph of it, with no isolated nodes, which is an Eulerian graph.\n\n```\n"
           "1: 2, 3, 4, 6\n2: 1, 3, 5\n3: 1, 2, 5\n4: 1, 5, 6\n5: 2, 3, 4, 6\n6: 1, 4, 5\n```"),
        ans=("de exemplu nodurile {1,2,3}, muchiile {[1,2],[2,3],[1,3]}", "for example the nodes {1,2,3}, the edges {[1,2],[2,3],[1,3]}"),
        hint=("Un ciclu e graf eulerian: caută trei noduri legate între ele.", "A cycle is an Eulerian graph: look for three nodes all joined to each other.")),
    "06_2025_iunie_rezerva/II.3": dict(page=2, groups=[(["parea"],), (["5"],)], each=3,
        q=("Variabilele s1 și s2 permit accesarea câte unui șir de cel mult 50 de caractere, iar variabila n este de tip "
           "întreg. Scrieți șirul accesat prin variabila s1, precum și valoarea lui n, în urma executării secvenței de mai "
           "jos.\n\n```\nstrcpy(s1,\"parcarea\");\nstrcpy(s2,strstr(s1,\"car\"));\nn=strlen(s2);\nstrcpy(s1+n-2, s2+n-2);\n```",
           "The variables s1 and s2 each give access to a string of at most 50 characters, and n is an integer. Write the "
           "string accessed through s1 and the value of n after the code below runs.\n\n```\nstrcpy(s1,\"parcarea\");\n"
           "strcpy(s2,strstr(s1,\"car\"));\nn=strlen(s2);\nstrcpy(s1+n-2, s2+n-2);\n```"),
        ans=("parea 5", "parea 5"),
        hint=("s2 devine „carea”; scrie pe hârtie pozițiile literelor din s1.", "s2 becomes \"carea\"; write down the positions of the letters of s1.")),
    "07_2025_august/II.2": dict(page=2, groups=[(["3"],), (["25"],)], each=3, numbers=True,
        q=("Subprogramul `f` este definit mai jos. Scrieți valorile `f(3,9)` și `f(1,1000)`.\n\n```\nint f(int x,int y)\n"
           "{ if(x*5>y/5) return x;\n  return f(x*5,y/5);\n}\n```",
           "The subprogram `f` is defined below. Write the values of `f(3,9)` and `f(1,1000)`.\n\n```\nint f(int x,int y)\n"
           "{ if(x*5>y/5) return x;\n  return f(x*5,y/5);\n}\n```"),
        ans=("f(3,9)=3, f(1,1000)=25", "f(3,9)=3, f(1,1000)=25"),
        hint=("y/5 e împărțire întreagă. Scrie apelurile unul sub altul.", "y/5 is integer division. Write the calls one under the other.")),
    "08_2025_speciala/II.2": dict(page=2, check="roots",
        q=("Un arbore cu 8 noduri, numerotate de la 1 la 8, este reprezentat prin vectorul de „tați” (3, 0, 2, 5, 2, 5, 1, 5). "
           "Enumerați două noduri ale arborelui care pot fi alese drept rădăcină (cu excepția rădăcinii curente), astfel încât "
           "nodul 4 să aibă aceiași „frați” ca în reprezentarea dată.",
           "A tree with 8 nodes, numbered from 1 to 8, is given by the parent array (3, 0, 2, 5, 2, 5, 1, 5). List two nodes "
           "of the tree that can be chosen as the root (other than the current root) so that node 4 has the same siblings "
           "as in the given representation."),
        ans=("oricare două dintre 1, 3, 7", "any two of 1, 3, 7"),
        hint=("Frații lui 4 sunt fiii lui 5. Tatăl lui 4 trebuie să rămână 5, iar 6 și 8 tot fii ai lui 5.",
              "The siblings of 4 are the children of 5. The parent of 4 must stay 5, and 6 and 8 too.")),
    "09_2024_iulie/II.2": dict(page=2, groups=[(["2", "3", "1", "7"],)], each=6, numbers=True,
        q=("Un arbore cu 8 noduri, numerotate de la 1 la 8, este reprezentat prin vectorul de „tați”: (3,0,2,5,2,5,1,5). "
           "Enumerați, în ordinea parcurgerii lor, nodurile celui mai lung lanț elementar care are extremitatea inițială în "
           "rădăcină.",
           "A tree with 8 nodes, numbered from 1 to 8, is given by the parent array (3,0,2,5,2,5,1,5). List, in the order "
           "they are visited, the nodes of the longest elementary chain that starts at the root."),
        ans=("2, 3, 1, 7", "2, 3, 1, 7"),
        hint=("Rădăcina e nodul cu tatăl 0. Desenează arborele.", "The root is the node whose parent is 0. Draw the tree.")),
    "10_2024_august/II.2": dict(page=2, groups=[(["crin", "gerbera", "iris"], ["lily", "gerbera", "iris"]),
                                                 (["crin", "iris", "orhidee"], ["lily", "iris", "orchid"])], each=3,
        q=("Utilizând metoda backtracking, se generează toate buchetele formate din câte trei flori distincte din mulțimea "
           "ordonată astfel: {trandafir, crin, gerbera, iris, eustoma, orhidee, zambilă}; în același buchet crinul nu poate fi "
           "împreună cu eustoma sau cu zambila. Două buchete diferă prin cel puțin o floare. Primele cinci soluții sunt, în "
           "ordinea generării: (trandafir, crin, gerbera), (trandafir, crin, iris), (trandafir, crin, orhidee), (trandafir, "
           "gerbera, iris), (trandafir, gerbera, eustoma). Scrieți două soluții, una generată imediat înainte, iar cealaltă "
           "generată imediat după (crin, gerbera, orhidee).",
           "Using the backtracking method, all the bouquets of three distinct flowers from the ordered set {rose, lily, "
           "gerbera, iris, eustoma, orchid, hyacinth} are generated; in the same bouquet the lily cannot be together with the "
           "eustoma or the hyacinth. Two bouquets differ by at least one flower. The first five solutions are, in the order "
           "generated: (rose, lily, gerbera), (rose, lily, iris), (rose, lily, orchid), (rose, gerbera, iris), (rose, "
           "gerbera, eustoma). Write two solutions: the one generated right before and the one generated right after "
           "(lily, gerbera, orchid)."),
        ans=("(crin, gerbera, iris) (crin, iris, orhidee)", "(lily, gerbera, iris) (lily, iris, orchid)"),
        hint=("Cu crinul nu merg eustoma și zambila, deci după gerbera vin iris și orhidee.",
              "The lily can't go with eustoma or hyacinth, so after gerbera come iris and orchid.")),
    "11_2027_model/II.2": dict(page=2, check="digraph",
        q=("Un graf orientat are 5 vârfuri, numerotate de la 1 la 5, și arcele (4,5), (2,1), (3,1), (1,4), (1,2), (5,3). "
           "Scrieți un drum cu lungimea minimum 3 și un circuit care nu este elementar.",
           "A directed graph has 5 vertices, numbered from 1 to 5, and the arcs (4,5), (2,1), (3,1), (1,4), (1,2), (5,3). "
           "Write a path of length at least 3 and a circuit that is not elementary."),
        ans=("de exemplu drumul 2, 1, 4, 5 și circuitul 1, 2, 1, 4, 5, 3, 1",
             "for example the path 2, 1, 4, 5 and the circuit 1, 2, 1, 4, 5, 3, 1"),
        hint=("Lungimea unui drum = numărul de arce. Un circuit neelementar trece de două ori printr-un vârf: lipește două "
              "circuite care au un vârf comun.",
              "The length of a path = its number of arcs. A circuit that is not elementary goes twice through a vertex: join two "
              "circuits that share a vertex.")),
}

EDGES = {(1, 2), (1, 3), (1, 4), (1, 6), (2, 3), (2, 5), (3, 5), (4, 5), (4, 6), (5, 6)}
ARCS_2027 = {(4, 5), (2, 1), (3, 1), (1, 4), (1, 2), (5, 3)}
CHECK_TEXT = {
    "ro": {"points": "Punctaj estimat după barem: {p}/6p.", "found": "{v} ✓", "missing": "valoarea {k} lipsește sau e greșită ✗",
           "nodes": "mulțimea nodurilor, fără noduri izolate", "edges": "muchiile există în graf și au capetele printre noduri",
           "euler": "graful e eulerian (conex, toate gradele pare)", "root": "rădăcina {v}: nodul 4 are aceiași frați ✓",
           "noroot": "rădăcina {v}: frații lui 4 se schimbă ✗",
           "path": "drum de lungime {n} ✓", "short": "drum corect, dar de lungime {n} (trebuie minimum 3)",
           "nopath": "primul șir nu e un drum în graf ✗", "circ": "circuit neelementar ✓",
           "elem": "circuit corect, dar elementar (trebuie să treacă de două ori printr-un vârf)",
           "nocirc": "al doilea șir nu e un circuit în graf (arce distincte, se întoarce în primul vârf) ✗",
           "two": "Scrie două șiruri de vârfuri: întâi drumul, apoi circuitul."},
    "en": {"points": "Estimated points from the grading scheme: {p}/6p.", "found": "{v} ✓", "missing": "value {k} is missing or wrong ✗",
           "nodes": "the set of nodes, with no isolated node", "edges": "the edges exist in the graph and their ends are among the nodes",
           "euler": "the graph is Eulerian (connected, all degrees even)", "root": "root {v}: node 4 has the same siblings ✓",
           "noroot": "root {v}: the siblings of 4 change ✗",
           "path": "a path of length {n} ✓", "short": "a right path, but of length {n} (it must be at least 3)",
           "nopath": "the first sequence is not a path in the graph ✗", "circ": "a circuit that is not elementary ✓",
           "elem": "a right circuit, but elementary (it must go twice through a vertex)",
           "nocirc": "the second sequence is not a circuit in the graph (distinct arcs, back to the first vertex) ✗",
           "two": "Write two sequences of vertices: first the path, then the circuit."},
}


def _siblings(root: int) -> set:
    par = [None, 3, 0, 2, 5, 2, 5, 1, 5]
    adj = {i: set() for i in range(1, 9)}
    for v in range(1, 9):
        if par[v]:
            adj[v].add(par[v])
            adj[par[v]].add(v)
    up, stack = {root: 0}, [root]
    while stack:
        u = stack.pop()
        for w in adj[u]:
            if w not in up:
                up[w] = u
                stack.append(w)
    return {v for v in up if v != 4 and up[4] and up[v] == up[4]}


def _digraph(answer: str, t: dict) -> dict:
    """2027 model II.2: a path of length ≥3 (3p; 2p if shorter) and a circuit that is not elementary (3p; 2p if elementary)."""
    seqs = [list(map(int, g)) for g in (re.findall(r"\d", part) for part in re.split(r"[;\n]|\bsi\b|\band\b|și|circuit",
                                                                                   str(answer).lower())) if len(g) >= 2]
    if len(seqs) < 2:
        return {"points": 0, "lines": [t["two"]]}
    path, circ = seqs[0], seqs[1]
    arcs = lambda v: list(zip(v, v[1:]))
    pts, lines = 0, []
    if all(a in ARCS_2027 for a in arcs(path)):
        n = len(path) - 1
        pts += 3 if n >= 3 else 2
        lines.append(t["path" if n >= 3 else "short"].format(n=n))
    else:
        lines.append(t["nopath"])
    ca = arcs(circ)
    if len(circ) >= 3 and circ[0] == circ[-1] and all(a in ARCS_2027 for a in ca) and len(set(ca)) == len(ca):
        elementary = len(set(circ[:-1])) == len(circ) - 1
        pts += 2 if elementary else 3
        lines.append(t["elem" if elementary else "circ"])
    else:
        lines.append(t["nocirc"])
    return {"points": pts, "lines": lines}


def check_exact(key: str, answer: str, lang: str) -> dict:
    spec, t = EXACT[key], CHECK_TEXT[lang]
    if spec.get("check") == "digraph":
        return _digraph(answer, t)
    if spec.get("check") == "euler":
        text = str(answer)
        pairs = re.findall(r"[\[(]\s*(\d)\s*[,; ]\s*(\d)\s*[\])]", text) + re.findall(r"\b(\d)\s*-\s*(\d)\b", text)
        edges = {tuple(sorted((int(a), int(b)))) for a, b in pairs if a != b}
        given = re.search(r"\{\s*(\d(?:\s*,\s*\d)*)\s*\}", text)       # {1,2,3}: the set of nodes
        nodes = set(map(int, re.findall(r"\d", given.group(1)))) if given else {v for e in edges for v in e}
        deg = {v: sum(v in e for e in edges) for v in nodes}
        ok_nodes = bool(nodes) and all(deg[v] > 0 for v in nodes)
        ok_edges = bool(edges) and edges <= EDGES and all(a in nodes and b in nodes for a, b in edges)
        seen, stack = set(), [min(nodes)] if nodes else []
        while stack:
            u = stack.pop()
            if u not in seen:
                seen.add(u)
                stack += [b if a == u else a for a, b in edges if u in (a, b)]
        ok_euler = ok_nodes and ok_edges and seen == nodes and all(d % 2 == 0 for d in deg.values())
        lines = [("✓ " if ok else "✗ ") + t[name] for name, ok in (("nodes", ok_nodes), ("edges", ok_edges), ("euler", ok_euler))]
        return {"points": 2 * (ok_nodes + ok_edges + ok_euler), "lines": lines}
    if spec.get("check") == "roots":
        vals, lines, pts = [], [], 0
        for v in _nat(answer):
            if v not in vals:
                vals.append(v)
        for v in vals[:2]:
            good = 1 <= v <= 8 and v != 2 and _siblings(v) == {6, 8}
            pts += 3 * good
            lines.append(t["root" if good else "noroot"].format(v=v))
        return {"points": pts, "lines": lines}
    words = _words(answer)
    if spec.get("numbers"):
        words = [w for w in words if w.isdigit()]
    pos, pts, lines = 0, 0, []
    for k, alts in enumerate(spec["groups"], 1):
        found = None
        for alt in alts:
            for i in range(pos, len(words) - len(alt) + 1):
                if words[i:i + len(alt)] == alt:
                    found = i + len(alt)
                    break
            if found:
                break
        shown = " ".join(alts[1] if lang == "en" and len(alts) > 1 else alts[0])
        if found:
            pos, pts = found, pts + spec["each"]
            lines.append(t["found"].format(v=shown))
        else:
            lines.append(t["missing"].format(k=k))      # never the right value: that would give it away
    expected_numbers = sum(len(a[0]) for a in spec["groups"]) if spec.get("numbers") else None
    if expected_numbers and len(words) > expected_numbers:      # a list of guesses gets no points
        pts = 0
    return {"points": min(pts, 6), "lines": lines}


# ---------------------------------------------------------------- the items

def bank_items() -> list:
    """II.1.b and the final-answer II.2/II.3 items, in the format of quiz_bank.json (+ "check")."""
    items = []
    for session, spec in B.items():
        ref = f"{S}{session}/II.1.b"
        items.append({"id": _id(ref), "ref": ref, "subject": "informatica", "file": f"{S}{session}_subiect.pdf",
                      "page": spec["page"], "item": "II.1.b",
                      "problem": {"ro": _statement(S + session, "ro", spec["q"][0]), "en": _statement(S + session, "en", spec["q"][1])},
                      "hint": dict(zip(("ro", "en"), spec["hint"])), "options": {}, "ordered": False,
                      "answer": spec["ex"], "answer_en": spec.get("ex_en", spec["ex"]), "check": "b:" + session, "points": 6})
    for key, spec in EXACT.items():
        ref = S + key
        session, item = key.split("/")
        items.append({"id": _id(ref), "ref": ref, "subject": "informatica", "file": f"{S}{session}_subiect.pdf",
                      "page": spec["page"], "item": item, "problem": dict(zip(("ro", "en"), spec["q"])),
                      "hint": dict(zip(("ro", "en"), spec["hint"])), "options": {}, "ordered": True,
                      "answer": spec["ans"][0], "answer_en": spec["ans"][1], "check": "x:" + key, "points": 6})
    return items


def pseudo_items() -> list:
    """II.1.d: program items written in pseudocode."""
    items = []
    for session, spec in D.items():
        ref = f"{S}{session}/II.1.d"
        hint = D_HINT[spec["hint"]]
        items.append({"id": _id(ref), "ref": ref, "subject": "informatica", "file": f"{S}{session}_subiect.pdf",
                      "page": B[session]["page"], "item": "II.1.d", "kind": "program", "mode": "pseudo", "answer": "",
                      "problem": {"ro": _statement(S + session, "ro", spec["q"][0]), "en": _statement(S + session, "en", spec["q"][1])},
                      "hint": {"ro": hint[0], "en": hint[1]}, "tests": _d_tests(session), "rubric": D_RUBRIC,
                      "loops": expected_loops(session), "solution": spec["model"],
                      "starter": {"ro": algorithm(S + session), "en": pseudo_en(algorithm(S + session))}})
    return items


def check(spec: str, answer: str, lang: str) -> dict:
    kind, key = spec.split(":", 1)
    return check_b(key, answer, lang) if kind == "b" else check_exact(key, answer, lang)
