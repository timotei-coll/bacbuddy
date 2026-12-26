"""Build app/programs.json: the "write the C/C++ program" items checked by running tests.

* II.1.c: for each II.1 algorithm of the quiz bank there is a reference program written from the
  official pseudocode and a set of inputs; the reference must give the official answer of II.1.a.
* III.1, III.2, III.3: the subject III problems of app/programs_iii.py; the reference must give the
  official example's answer, and where the statement allows several answers our tests have one.
The expected outputs come from running the reference in the judge. Each item also gets the lines
of its official barem (app/program_check.py turns them into estimated points).

Run on the server (it needs the judge):  python3 -m app.programs_build
"""
import hashlib
import json
import re
from pathlib import Path

from app import judge, program_check
from app.program_gen import generate
from app.cpp_format import pretty
from app.programs_iii import ITEMS as III, OFFICIAL_IDEA, model_source

ROOT = Path(__file__).resolve().parent
BANK = ROOT / "quiz_bank.json"
OUT = ROOT / "programs.json"

H = "#include <iostream>\nusing namespace std;\nint main(){\n"
REF = {
    "informatica/01_2026_iunie": (H + """ long long n,y,s=0,x=0,p=1; cin>>n;
 do{ cin>>y; if(y>x){ s=s+y; x=y; } else if(x==y) s=s-y; p=p+1; } while(!(p>n));
 cout<<s; }""", ["1 5", "5 1 2 3 4 5", "6 5 5 5 2 5 7", "4 9 9 9 9", "7 3 3 1 4 4 4 2", "3 10 20 20"]),
    "informatica/02_2026_iunie_rezerva": (H + """ long long m,n,k,nr=0,x; cin>>m>>n>>k;
 for(long long i=m;i<=n;i++){ x=i; do{ if(x%10==k) nr++; x=x/10; } while(x!=0); }
 cout<<nr; }""", ["1 20 1", "100 199 0", "5 5 5", "998 1002 9", "10 99 7", "1 1 0"]),
    "informatica/03_2026_august": (H + """ long long n,s=0,i=1,j,nr; cin>>n;
 while(s<n){ j=i; nr=0; while(j!=0){ nr=nr+j%2; j=j/2; } if(nr==1) s=s+i; i=i+1; }
 cout<<s; }""", ["1", "2", "7", "100", "1000", "64"]),
    "informatica/11_2027_model": (H + """ long long x,y,n=1; int ok; cin>>x>>y;
 while(x>0){ ok=1; while(ok==1){ if(x%2==0){ y=y*y; x=x/2; } else { x=x-1; ok=0; } } n=n*y; }
 cout<<n; }""", ["0 5", "1 7", "3 3", "10 3", "5 2", "6 1", "2 9", "13 2"]),
    "informatica/04_2026_speciala": (H + """ long long n,nr=0,d=2,p; cin>>n;
 while(d*d<=n){ p=0; while(n%d==0){ p=1; n=n/d; } nr=nr+p; d=d+1; }
 if(n!=1) nr=nr+1; cout<<nr; }""", ["2", "12", "97", "1024", "30030", "999999"]),
    "informatica/05_2025_iunie": (H + """ long long m,n,nr=0,i,x; cin>>m>>n; i=m;
 do{ x=1; while(x*x<i) x=x+1; if(x*x==i) nr=i; else i=i+1; } while(!(i>n || nr!=0));
 cout<<nr; }""", ["1 1", "2 3", "10 30", "26 35", "50 60", "82 99"]),
    "informatica/06_2025_iunie_rezerva": (H + """ long long n,d=2,x=1,y=1; cin>>n;
 while(n>1){ if(n%d==0){ x=d; y=y*d; while(n%d==0) n=n/d; } d=d+1; }
 cout<<x<<' '<<y; }""", ["2", "13", "360", "1001", "1024", "9699690"]),
    "informatica/07_2025_august": (H + """ long long x,y,cx=0,cy=0; cin>>x>>y;
 while(x>=10 || y>=10){ while(x+y!=0){ cx=cx+x%10; x=x/10; cy=cy+y%10; y=y/10; }
   x=cx; cx=0; y=cy; cy=0; }
 if(x==y) cout<<"DA "<<x; else cout<<"NU "<<x<<" "<<y; }""", ["1 2", "5 50", "123 321", "99 18", "1000 1", "98765 4321"]),
    "informatica/08_2025_speciala": (H + """ long long m,n,x,c; cin>>m>>n;
 for(long long i=n;i>=m;i--){ x=i; c=x%10; do{ x=x/10; } while(x%10==c); if(x==0) cout<<i<<' '; }
 }""", ["1 20", "100 120", "1 9", "200 230", "990 1000", "4440 4450"]),
    "informatica/09_2024_iulie": (H + """ long long n,p=1,x; cin>>n;
 for(long long i=1;i<=n;i++){ cin>>x; do{ x=x/3; } while(!(x<=3)); if(x!=0) p=p*x; }
 cout<<p; }""", ["1 4", "3 0 2 81", "4 100 3 7 50", "5 1 2 3 4 5", "2 9 12", "6 30 31 32 33 34 35"]),
    "informatica/10_2024_august": (H + """ long long n,x=-1,y=-1; cin>>n;
 while(n>9){ if(x==-1) x=n%100; else y=n%100; n=n/10; }
 if(x<y) n=(n*100+x)*100+y; else n=(n*100+y)*100+x;
 cout<<n; }""", ["7", "15", "1234", "90807", "100000", "987654"]),
}

HINT = {
    "ro": "Traduce fiecare structură pe rând: `citește` → `cin>>`, `scrie` → `cout<<`, `[a/b]` → `a/b` (numere întregi), "
          "`cât timp … execută` → `while(…)`, `repetă … până când C` → `do { … } while(!(C));`, "
          "`pentru i ← a,b execută` → `for(i=a; i<=b; i++)`.",
    "en": "Translate each structure in turn: `read` → `cin>>`, `write` → `cout<<`, `[a/b]` → `a/b` (integers), "
          "`while … do` → `while(…)`, `repeat … until C` → `do { … } while(!(C));`, "
          "`for i ← a,b do` → `for(i=a; i<=b; i++)`.",
}


# the barem of II.1.c: (points for decisions, points for loops) differ between sessions
II_POINTS = {"informatica/01_2026_iunie": (3, 2), "informatica/03_2026_august": (2, 3), "informatica/10_2024_august": (3, 2)}


def _rubric_ii(session: str) -> list:
    ifs, loops = II_POINTS.get(session, (2, 3))
    return [["variabile declarate", "variables declared", 1, "compiled"],
            ["date citite", "data read", 1, "read"],
            ["date afișate", "data printed", 1, "write"],
            ["instrucțiuni de decizie", "decision statements", ifs, "ifs"],
            ["instrucțiuni repetitive", "loop statements", loops, "loops"],
            ["atribuiri", "assignments", 1, "assign"],
            ["corectitudine globală (toate testele)", "overall correctness (all tests)", 1, "all"]]


def _rubric_iii(key: str, cfg: dict) -> list:
    if key == "III.1":
        lines = [["antetul subprogramului", "subprogram header", 3 if cfg.get("out_param") else 2, "header"],
                 ["valoarea determinată conform cerinței (teste)", "value computed as required (tests)", 6, "tests"]]
        if cfg.get("prints"):
            lines.append(["afișarea datelor și cazul „nu exista”", "printing and the \"nu exista\" case", 1, "write"])
        elif not cfg.get("out_param"):
            lines.append(["returnarea rezultatului", "returning the result", 1, "return"])
        return lines + [["variabile locale, corectitudine globală (toate testele)",
                         "local variables, overall correctness (all tests)", 1, "all"]]
    if key == "III.2":
        what = ("o variabilă pentru tabloul bidimensional", "a variable for the 2D array") if cfg["data"] == "array2d" else \
               ("o variabilă pentru șirul de caractere", "a variable for the string")
        return [[what[0], what[1], 1, cfg["data"]],
                ["date citite", "data read", 1, "read"],
                ["prelucrare conform cerinței (teste)", "processing as required (tests)", 6, "tests"],
                ["date afișate", "data printed", 1, "write"],
                ["variabile simple, corectitudine globală (toate testele)", "simple variables, overall correctness (all tests)", 1, "all"]]
    op = ("citire din fișier", "reading from the file") if cfg.get("infile") else ("scriere în fișier", "writing to the file")
    return [[f"operații cu fișiere: declarare, deschidere, {op[0]}", f"file operations: declaring, opening, {op[1]}", 1, "files"],
            ["valori determinate conform cerinței (teste)", "values computed as required (tests)", 5, "tests"],
            ["algoritm eficient (testul mare, memorie)", "efficient algorithm (big test, memory)", 1, "efficient"],
            ["variabile, afișare, corectitudine globală (toate testele)", "variables, output, overall correctness (all tests)", 1, "all"]]


def _need(text: str) -> dict:
    """How many decisions and loops the pseudocode has (the C++ program needs as many)."""
    block = text.split("```")[1] if "```" in text else text
    return {"ifs": len(re.findall(r"\bdacă\b", block)),
            "loops": len(re.findall(r"\bcât timp\b|\brepetă\b|\bpentru\b", block))}


def _statement(text: str, lang: str) -> str:
    """The II.1.a text without its question: the algorithm, the notes, and the II.1.c task."""
    head, block = text.split("```", 1)
    notes = re.findall(r"(S-a notat cu .*?`c`\.|`a%b` is .*?`c`\.)", head)
    if lang == "ro":
        intro = "Se consideră algoritmul de mai jos, reprezentat în pseudocod."
        task = ("Scrieți programul C/C++ corespunzător algoritmului dat. Programul citește datele de la tastatură "
                "și afișează rezultatul pe ecran, ca în algoritm.")
    else:
        intro = "Consider the algorithm below, written in pseudocode."
        task = ("Write the C/C++ program corresponding to the given algorithm. The program reads the data from the "
                "keyboard and prints the result on the screen, as in the algorithm.")
    return " ".join([intro] + notes + [task]) + "\n\n```" + block


def build():
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    items = []
    for a in bank:
        if a.get("subject") != "informatica" or a.get("item") != "II.1.a":
            continue
        session = a["ref"].rsplit("/", 1)[0]
        if session not in REF:
            print("no reference for", session)
            continue
        source, inputs = REF[session]
        # the input of II.1.a: the numbers quoted in its question
        quoted = re.findall(r"`([\d, ]+)`", a["problem"]["ro"].split("```")[0])
        official = " ".join(x.replace(",", " ") for x in quoted)
        res = judge.run_tests(source, [{"in": official, "out": a["answer"]}] + [{"in": i, "out": ""} for i in inputs])
        if not res.get("compiled"):
            raise SystemExit(f"{session}: reference does not compile: {res}")
        first = res["tests"][0]
        if not first["ok"]:
            raise SystemExit(f"{session}: reference gives {first['got']!r} on {official!r}, official answer {a['answer']!r}")
        tests = [{"in": t["in"], "out": " ".join(t["got"].split())} for t in res["tests"][1:]]
        if any(t["status"] != "ok" for t in res["tests"]):
            raise SystemExit(f"{session}: reference failed on a test: {res['tests']}")
        items.append({
            "id": hashlib.sha1((session + "/II.1.c").encode()).hexdigest()[:12],
            "ref": session + "/II.1.c", "subject": "informatica", "file": a["file"], "page": a["page"],
            "item": "II.1.c", "kind": "program", "mode": "program",
            "problem": {"ro": _statement(a["problem"]["ro"], "ro"), "en": _statement(a["problem"]["en"], "en")},
            "hint": HINT, "tests": tests, "time": 1.0, "rubric": _rubric_ii(session), "need": _need(a["problem"]["ro"]),
            "solution": pretty(source),
        })
        print(f"{session}: ok, {len(tests)} tests (official input {official!r} -> {first['got'].strip()!r})")
    items += build_iii()
    items += build_ii3()
    OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", OUT, len(items))


def _norm(out: str) -> str:
    return "\n".join(" ".join(line.split()) for line in out.splitlines() if line.strip())


def _unique(kind: str, text: str):
    """Where the statement accepts several answers, our tests must have only one (else they'd be unfair)."""
    if kind == "bits":
        b = list(map(int, text.split()))
        zeros = [i for i, x in enumerate(b) if x == 0]
        lens = []
        for k, z in enumerate(zeros):
            left = z - (zeros[k - 1] + 1 if k else 0)
            right = (zeros[k + 1] if k + 1 < len(zeros) else len(b)) - z - 1
            lens.append(left + 1 + right)
        return lens.count(max(lens)) == 1
    if kind == "ladder":
        v = list(map(int, text.split()))
        runs, cur = [], 1
        for i in range(1, len(v)):
            cur = cur + 1 if v[i] == v[i - 1] + 1 else 1
            runs.append(cur)
        best = max(runs + [1])
        return best < 2 or runs.count(best) == 1      # each longest ladder reaches its length once
    if kind == "colmin":
        nums = list(map(int, text.split()))
        m, n, a = nums[0], nums[1], nums[2:]
        return all(sorted(a[i * n + j] for i in range(m)).count(min(a[i * n + j] for i in range(m))) == 1 for j in range(n))
    return True


PAGE_III = 2       # subject III starts on page 2 of every informatics subject 2024–2026


def build_iii() -> list:
    items = []
    for session, problems in III.items():
        page = PAGE_III
        for key, cfg in problems.items():
            item = {
                "id": hashlib.sha1(f"{session}/{key}".encode()).hexdigest()[:12],
                "ref": f"{session}/{key}", "subject": "informatica", "file": f"{session}_subiect.pdf", "page": page,
                "item": key, "kind": "program", "mode": cfg.get("mode", "program"),
                "problem": cfg["problem"], "hint": cfg["hint"], "time": 1.0, "rubric": _rubric_iii(key, cfg),
            }
            for k in ("func", "params", "out_param", "harness", "infile", "outfile", "compare", "no_array"):
                if cfg.get(k):
                    item[k] = cfg[k]
            source = program_check.source_for(item, cfg["ref"])
            compare = item.get("compare", "tokens")
            io = (item.get("infile", ""), item.get("outfile", ""))
            ex = judge.run_tests(source, [{"in": i, "out": o} for i, o in cfg["examples"]], 1.0, *io, compare)
            if not ex.get("compiled"):
                raise SystemExit(f"{session}/{key}: reference does not compile: {ex.get('compile_error')}")
            if ex["passed"] != ex["total"]:
                raise SystemExit(f"{session}/{key}: reference fails the official example: {ex['tests']}")
            specs = [{"in": t} for t in cfg["tests"]] + [{"gen": g, "seed": sd} for g, sd in cfg.get("gen", [])]
            inputs = [judge.test_input(t) for t in specs]
            for t, text in zip(specs, inputs):
                if not _unique(cfg.get("unique", ""), text):
                    raise SystemExit(f"{session}/{key}: a test has several right answers: {text[:200]!r}")
            reply = judge._ask(source, inputs, 1.0, *io)
            runs = reply.get("runs") or []
            if len(runs) != len(specs) or any(r["status"] != "ok" for r in runs):
                raise SystemExit(f"{session}/{key}: reference failed a test: {[r.get('status') for r in runs]} {reply}")
            item["tests"] = [dict(t, out=_norm(r["out"])) for t, r in zip(specs, runs)]
            # the model solution shown after "show the official barem" must pass every test too
            model = model_source(session, key, cfg["ref"])
            check = judge.run_tests(program_check.source_for(item, model), item["tests"], 1.0, *io, compare)
            if check.get("passed") != len(item["tests"]):
                raise SystemExit(f"{session}/{key}: the model solution fails: {check.get('compile_error') or check.get('tests')}")
            item["solution"] = pretty(model)
            if key == "III.3" and session in OFFICIAL_IDEA:
                item["idea"] = dict(zip(("ro", "en"), OFFICIAL_IDEA[session]))
            items.append(item)
            print(f"{session}/{key}: ok, {len(specs)} tests ({len(cfg.get('gen', []))} big), page {page}")
    return items


def build_ii3() -> list:
    """II.3 items with C/C++ code: the model solution is run on every test to make the expected outputs."""
    from .programs_ii import ITEMS as II3, S as PREFIX
    items = []
    for session, cfg in II3.items():
        ref = f"{PREFIX}{session}/II.3"
        item = {"id": hashlib.sha1(ref.encode()).hexdigest()[:12], "ref": ref, "subject": "informatica",
                "file": f"{PREFIX}{session}_subiect.pdf", "page": cfg["page"], "item": "II.3", "kind": "program",
                "mode": cfg["mode"], "problem": cfg["problem"], "hint": cfg["hint"], "time": 1.0, "rubric": cfg["rubric"],
                "starter": {"ro": cfg.get("starter", ""), "en": cfg.get("starter_en", cfg.get("starter", ""))},
                "solution": cfg["model"]}
        for k in ("globals", "pre", "post", "harness", "max_assign", "compare"):
            if cfg.get(k):
                item[k] = cfg[k]
        source = program_check.source_for(item, cfg["model"])
        reply = judge._ask(source, cfg["tests"], 1.0)
        runs = reply.get("runs") or []
        if not reply.get("compiled") or len(runs) != len(cfg["tests"]) or any(r["status"] != "ok" for r in runs):
            raise SystemExit(f"{ref}: the model fails: {reply.get('compile_error') or [r.get('status') for r in runs]}")
        item["tests"] = [{"in": t, "out": _norm(r["out"])} for t, r in zip(cfg["tests"], runs)]
        full = program_check.rubric(item, cfg["model"], {"compiled": True, "passed": len(runs), "total": len(runs)})
        if full["score"] != full["max"]:
            raise SystemExit(f"{ref}: the model does not get all the points: {full}")
        items.append(item)
        print(f"{ref}: ok, {len(runs)} tests: {[t['out'] for t in item['tests']][:3]}")
    return items


if __name__ == "__main__":
    build()
