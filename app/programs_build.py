"""Build app/programs.json: the "write the C/C++ program" items (II.1.c) checked by running tests.

For each II.1 algorithm of the quiz bank there is a reference program written from the official
pseudocode and a set of inputs. The expected outputs come from running the reference in the judge,
and the reference must also give the official answer of II.1.a on its input, or the build stops.

Run on the server (it needs the judge):  python3 -m app.programs_build
"""
import hashlib
import json
import re
from pathlib import Path

from app import judge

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
            "item": "II.1.c", "kind": "program",
            "problem": {"ro": _statement(a["problem"]["ro"], "ro"), "en": _statement(a["problem"]["en"], "en")},
            "hint": HINT, "tests": tests, "time": 1.0,
        })
        print(f"{session}: ok, {len(tests)} tests (official input {official!r} -> {first['got'].strip()!r})")
    OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", OUT, len(items))


if __name__ == "__main__":
    build()
