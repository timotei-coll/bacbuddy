"""Subject III of the informatics BAC (2024–2026): the C/C++ problems, checked by running tests.

For each problem: the statement (Romanian as in the official subject, and English), a reference
solution written from the statement, the official example (the reference must give its answer,
or the build stops), the test inputs (expected outputs come from the reference) and a hint.

III.1 = write a subprogram (we call it from our own main: "harness"); III.2 = a program that reads
from the keyboard; III.3 = an efficient program working with the file bac.txt / bac.in.
"""
import random

INC = "#include <bits/stdc++.h>\nusing namespace std;\n"


def _matrix(seed, m, n, lo, hi, distinct=False, col_unique_min=False):
    r = random.Random(seed)
    if distinct:
        vals = r.sample(range(lo, hi + 1), m * n)
        rows = [vals[i * n:(i + 1) * n] for i in range(m)]
    elif col_unique_min:
        cols = [r.sample(range(lo, hi + 1), m) for _ in range(n)]
        rows = [[cols[j][i] for j in range(n)] for i in range(m)]
    else:
        rows = [[r.randint(lo, hi) for _ in range(n)] for _ in range(m)]
    return f"{m} {n}\n" + "\n".join(" ".join(map(str, row)) for row in rows) + "\n"


def _seq10(limit=10 ** 9):
    f = [0, 0, 1]
    while 4 * f[-1] - 3 * f[-2] - 2 * f[-3] <= limit:
        f.append(4 * f[-1] - 3 * f[-2] - 2 * f[-3])
    return f


S10 = _seq10()

ITEMS = {
    # ------------------------------------------------------------------ 2026 iunie
    "informatica/01_2026_iunie": {
        "III.1": dict(
            mode="function", func="ImparPar", params=1,
            problem={
                "ro": "Numim **număr uniform** asociat unei valori naturale numărul obținut din aceasta prin eliminarea fie a "
                      "tuturor cifrelor sale pare, fie a tuturor cifrelor sale impare. Exemplu: lui 19472 i se asociază numerele "
                      "uniforme 197 și 42.\n\nSubprogramul `ImparPar` are un singur parametru, `n`, prin care primește un număr "
                      "natural cu toate cifrele nenule (n∈[11,10⁹)), având cel puțin o cifră pară și cel puțin o cifră impară. "
                      "Subprogramul returnează un număr obținut din cifrele numărului uniform impar asociat lui `n`, urmate de "
                      "cifrele numărului uniform par asociat lui `n`, ca în exemplu. Scrieți definiția completă a subprogramului."
                      "\n\nExemplu: dacă n=19472, subprogramul returnează numărul 19742.",
                "en": "We call a **uniform number** associated with a natural value the number obtained from it by removing either "
                      "all its even digits or all its odd digits. Example: 19472 has the uniform numbers 197 and 42.\n\nThe "
                      "subprogram `ImparPar` has a single parameter, `n`, through which it receives a natural number with all "
                      "digits nonzero (n∈[11,10⁹)), with at least one even digit and at least one odd digit. The subprogram "
                      "returns the number made of the digits of the odd uniform number of `n`, followed by the digits of the even "
                      "uniform number of `n`, as in the example. Write the complete definition of the subprogram.\n\nExample: if "
                      "n=19472, the subprogram returns the number 19742."},
            ref="long long ImparPar(long long n){ long long imp=0,par=0,pi=1,pp=1;\n"
                " while(n){ int c=n%10; if(c%2){ imp=c*pi+imp; pi*=10; } else { par=c*pp+par; pp*=10; } n/=10; }\n"
                " return imp*pp+par; }",
            harness="int main(){ long long n; while(cin>>n) cout<<ImparPar(n)<<'\\n'; return 0; }",
            examples=[("19472", "19742")],
            tests=["12\n21\n", "2468135\n13572468\n", "987654321\n", "111112\n211111\n", "29\n92\n456\n",
                   "123456789\n999999992\n"],
            hint={"ro": "Parcurge cifrele de la dreapta (`n%10`, `n/10`) și construiește două numere: unul din cifrele impare, "
                        "altul din cele pare, păstrând ordinea (`x = c*p + x; p = p*10;`). La final lipește-le: `imp*10^(nr. cifre pare) + par`.",
                  "en": "Go through the digits from the right (`n%10`, `n/10`) and build two numbers: one from the odd digits, one "
                        "from the even digits, keeping their order (`x = c*p + x; p = p*10;`). At the end join them: "
                        "`odd*10^(number of even digits) + even`."}),
        "III.2": dict(
            data="string",
            problem={
                "ro": "Scrieți un program C/C++ care citește de la tastatură un cuvânt format din cel puțin două și cel mult 100 "
                      "de caractere, numai litere mici ale alfabetului englez, și afișează pe ecran mesajul `alterneaza`, dacă în "
                      "text nu există două vocale sau două consoane pe poziții consecutive, sau mesajul `nu alterneaza`, în caz "
                      "contrar.\n\nExemplu: pentru cuvintele `imunopolizaharide` sau `pas` se afișează mesajul `alterneaza`, iar "
                      "pentru cuvântul `aer` se afișează mesajul `nu alterneaza`.",
                "en": "Write a C/C++ program that reads from the keyboard a word of at least two and at most 100 characters, only "
                      "lowercase letters of the English alphabet, and prints the message `alterneaza` if the text has no two "
                      "vowels and no two consonants on consecutive positions, or the message `nu alterneaza` otherwise.\n\n"
                      "Example: for the words `imunopolizaharide` or `pas` the message `alterneaza` is printed, and for the word "
                      "`aer` the message `nu alterneaza` is printed."},
            ref=INC + "int main(){ char s[105]; cin>>s; int n=strlen(s); bool ok=true;\n"
                " auto v=[](char c){ return strchr(\"aeiou\",c)!=NULL; };\n"
                " for(int i=1;i<n;i++) if(v(s[i])==v(s[i-1])) ok=false;\n cout<<(ok?\"alterneaza\":\"nu alterneaza\"); }",
            examples=[("imunopolizaharide", "alterneaza"), ("pas", "alterneaza"), ("aer", "nu alterneaza")],
            tests=["ab\n", "bb\n", "ia\n", "programare\n", "ba" * 50 + "\n", "ba" * 49 + "bb\n", "zuzuzuzy\n"],
            hint={"ro": "Scrie o funcție/condiție care spune dacă o literă e vocală (a, e, i, o, u). Apoi compară fiecare literă "
                        "`s[i]` cu cea dinainte, `s[i-1]`: dacă sunt amândouă vocale sau amândouă consoane, nu alternează.",
                  "en": "Write a function/condition telling whether a letter is a vowel (a, e, i, o, u). Then compare each letter "
                        "`s[i]` with the one before, `s[i-1]`: if both are vowels or both consonants, it does not alternate."}),
        "III.3": dict(
            infile="bac.txt",
            problem={
                "ro": "De-a lungul timpului, o persoană a participat la mai multe concursuri de șah și de go. Un rezultat "
                      "**motivant** corespunde unei poziții mai bune (cu un număr mai mic) în clasamentul unui concurs, comparativ "
                      "cu poziția obținută la concursul anterior de același tip.\n\nFișierul `bac.txt` conține un șir de cel mult "
                      "10⁴ numere naturale, reprezentând rezultatele obținute la concursurile la care a participat, în ordine "
                      "cronologică: pentru fiecare dintre rezultate, câte o pereche formată din poziția ocupată în clasamentul "
                      "concursului corespunzător (un număr din intervalul [1,300]), urmată de valoarea 1, dacă acesta a fost "
                      "concurs de șah, sau de valoarea 2, dacă acesta a fost concurs de go. Fiecare pereche se află pe câte o linie "
                      "a fișierului, cu valorile separate printr-un spațiu.\n\nSe cere să se afișeze pe ecran, separate printr-un "
                      "spațiu, două valori naturale, reprezentând, în această ordine, numărul de rezultate motivante obținute la "
                      "concursurile de șah, respectiv la cele de go. Proiectați un algoritm eficient din punctul de vedere al "
                      "timpului de executare și al spațiului de memorie utilizat.\n\nExemplu: dacă fișierul conține numerele de mai "
                      "jos, pe ecran se afișează `3 2` (la șah: poziția 3 după poziția 7, poziția 1 după poziția 5 și poziția 1 după "
                      "poziția 2; la go: poziția 5 după poziția 8, poziția 1 după poziția 5).\n\n```\n6 1\n8 2\n7 1\n5 2\n3 1\n4 1\n"
                      "5 1\n1 2\n4 2\n1 1\n2 1\n1 1\n```\n\na. Descrieți în limbaj natural algoritmul proiectat, justificând "
                      "eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător algoritmului proiectat. (8p.)",
                "en": "Over time, a person took part in several chess and go competitions. A **motivating** result is a better "
                      "position (a smaller number) in the ranking of a competition, compared with the position at the previous "
                      "competition of the same kind.\n\nThe file `bac.txt` contains a sequence of at most 10⁴ natural numbers, the "
                      "results of the competitions, in chronological order: for each result, a pair made of the position in the "
                      "ranking (a number in [1,300]), followed by the value 1 if it was a chess competition or 2 if it was a go "
                      "competition. Each pair is on its own line of the file, the values separated by a space.\n\nPrint on the "
                      "screen, separated by a space, two natural values: the number of motivating results at chess, then at go. "
                      "Design an algorithm that is efficient in execution time and memory used.\n\nExample: if the file contains "
                      "the numbers below, the screen shows `3 2` (chess: position 3 after 7, 1 after 5 and 1 after 2; go: 5 after "
                      "8, 1 after 5).\n\n```\n6 1\n8 2\n7 1\n5 2\n3 1\n4 1\n5 1\n1 2\n4 2\n1 1\n2 1\n1 1\n```\n\na. Describe the "
                      "algorithm in natural language and justify its efficiency. (2p.)\nb. Write the corresponding C/C++ program. (8p.)"},
            ref=INC + "int main(){ ifstream f(\"bac.txt\"); int p,c,ups=-1,upg=-1,ns=0,ng=0;\n"
                " while(f>>p>>c){ if(c==1){ if(ups!=-1&&p<ups) ns++; ups=p; } else { if(upg!=-1&&p<upg) ng++; upg=p; } }\n"
                " cout<<ns<<' '<<ng; }",
            examples=[("6 1\n8 2\n7 1\n5 2\n3 1\n4 1\n5 1\n1 2\n4 2\n1 1\n2 1\n1 1\n", "3 2")],
            tests=["5 1\n", "5 1\n4 1\n3 1\n", "3 2\n3 2\n3 2\n", "10 2\n9 1\n8 2\n7 1\n8 1\n9 2\n", "1 1\n300 2\n2 1\n299 2\n"],
            gen=[("chess_go", 1)],
            hint={"ro": "Nu e nevoie să păstrezi tot fișierul: citește perechile pe rând și ține minte doar ultima poziție la șah și "
                        "ultima la go (pornesc cu -1 = „încă niciun concurs”). La fiecare pereche compari cu ultima poziție de același tip.",
                  "en": "You don't need to keep the whole file: read the pairs one by one and remember only the last chess position and "
                        "the last go position (they start at -1 = \"no competition yet\"). Compare each pair with the last position of the same kind."}),
    },
    # ------------------------------------------------------------------ 2026 iunie rezervă
    "informatica/02_2026_iunie_rezerva": {
        "III.1": dict(
            mode="function", func="pagini", params=1,
            problem={
                "ro": "O editură realizează seturi turistice, formate din câte o broșură de prezentare a zonei locale și câte un "
                      "catalog al producătorilor locali, astfel încât dacă o broșură are p pagini, atunci p este un număr prim, iar "
                      "catalogul din același set are 3·p pagini.\n\nSubprogramul `pagini` are un parametru, `n`, prin care primește "
                      "un număr natural (n∈[2,10⁴]). Subprogramul returnează valoarea 1 dacă, folosind toate cele n pagini, se poate "
                      "realiza un set turistic, sau valoarea 0 în caz contrar. Scrieți în C/C++ definiția completă a subprogramului."
                      "\n\nExemplu: dacă n=44, subprogramul returnează valoarea 1 (se poate obține o broșură de 11 pagini și un "
                      "catalog de 33=3·11 pagini), iar dacă n=48 sau n=27, subprogramul returnează 0.",
                "en": "A publisher makes tourist sets, each made of a brochure about the local area and a catalogue of local "
                      "producers, so that if a brochure has p pages, then p is a prime number, and the catalogue of the same set "
                      "has 3·p pages.\n\nThe subprogram `pagini` has one parameter, `n`, through which it receives a natural number "
                      "(n∈[2,10⁴]). The subprogram returns 1 if a tourist set can be made using all n pages, or 0 otherwise. Write "
                      "the complete definition of the subprogram in C/C++.\n\nExample: if n=44, the subprogram returns 1 (a brochure "
                      "of 11 pages and a catalogue of 33=3·11 pages), and if n=48 or n=27, it returns 0."},
            ref="int pagini(int n){ if(n%4) return 0; int p=n/4; if(p<2) return 0;\n"
                " for(int d=2;d*d<=p;d++) if(p%d==0) return 0; return 1; }",
            harness="int main(){ long long n; while(cin>>n) cout<<pagini(n)<<'\\n'; return 0; }",
            examples=[("44\n48\n27\n", "1 0 0")],
            tests=["8\n12\n", "4\n2\n3\n", "9908\n9988\n", "10000\n9996\n", "28\n36\n52\n", "7\n68\n100\n"],
            hint={"ro": "Toate paginile: n = p + 3·p = 4·p. Deci n trebuie să se dividă cu 4, iar n/4 să fie număr prim "
                        "(verifici divizorii până la radical).",
                  "en": "All the pages: n = p + 3·p = 4·p. So n must be divisible by 4 and n/4 must be prime (check divisors up to "
                        "the square root)."}),
        "III.2": dict(
            data="array2d", compare="lines",
            problem={
                "ro": "Într-un tablou bidimensional, două coloane sunt numite **stabile** dacă suma valorilor de pe una dintre ele "
                      "este egală cu suma valorilor de pe cealaltă, iar cele două coloane sunt consecutive în tablou.\n\nScrieți un "
                      "program C/C++ care citește de la tastatură două numere naturale din intervalul [1,20], m și n, și m·n numere "
                      "naturale din intervalul [0,10), elemente ale unui tablou bidimensional cu m linii și n coloane, numerotate "
                      "începând de la 0. Programul afișează pe ecran toate perechile de numere x și y (x<y), pentru care coloanele x "
                      "și y sunt stabile în tabloul dat, sau mesajul `nu exista`, dacă nu există astfel de coloane. Fiecare pereche "
                      "se afișează pe câte o linie a ecranului, cu cele două valori în ordine strict crescătoare, separate prin câte "
                      "un spațiu.\n\nExemplu: pentru m=6, n=7 și tabloul de mai jos, se afișează pe ecran perechile `0 1`, `1 2`, "
                      "`5 6` (câte una pe linie), nu neapărat în această ordine.\n\n```\n2 6 1 0 4 0 0\n0 3 5 2 3 1 0\n2 0 0 0 1 0 1"
                      "\n6 0 5 0 6 0 1\n1 3 0 0 0 1 0\n1 0 1 0 2 0 0\n```",
                "en": "In a two-dimensional array, two columns are called **stable** if the sum of the values on one of them equals "
                      "the sum on the other, and the two columns are consecutive in the array.\n\nWrite a C/C++ program that reads "
                      "from the keyboard two natural numbers in [1,20], m and n, and m·n natural numbers in [0,10), the elements of "
                      "an array with m rows and n columns, numbered from 0. The program prints all the pairs x and y (x<y) for which "
                      "columns x and y are stable, or the message `nu exista` if there are no such columns. Each pair goes on its own "
                      "line, the two values in increasing order, separated by a space.\n\nExample: for m=6, n=7 and the array below, "
                      "the screen shows the pairs `0 1`, `1 2`, `5 6` (one per line), not necessarily in this order.\n\n```\n"
                      "2 6 1 0 4 0 0\n0 3 5 2 3 1 0\n2 0 0 0 1 0 1\n6 0 5 0 6 0 1\n1 3 0 0 0 1 0\n1 0 1 0 2 0 0\n```"},
            ref=INC + "int main(){ int m,n,a[21][21],s[21]={0}; cin>>m>>n; for(int i=0;i<m;i++) for(int j=0;j<n;j++){ cin>>a[i][j]; s[j]+=a[i][j]; }\n"
                " bool any=false; for(int j=0;j+1<n;j++) if(s[j]==s[j+1]){ cout<<j<<' '<<j+1<<'\\n'; any=true; }\n"
                " if(!any) cout<<\"nu exista\"; }",
            examples=[("6 7\n2 6 1 0 4 0 0\n0 3 5 2 3 1 0\n2 0 0 0 1 0 1\n6 0 5 0 6 0 1\n1 3 0 0 0 1 0\n1 0 1 0 2 0 0\n", "0 1\n1 2\n5 6")],
            tests=["1 1\n5\n", "2 3\n1 2 3\n4 5 6\n", "3 4\n0 0 0 0\n0 0 0 0\n0 0 0 0\n", "2 2\n9 0\n0 9\n",
                   _matrix(21, 20, 20, 0, 3), _matrix(22, 5, 12, 0, 1)],
            hint={"ro": "Calculează suma fiecărei coloane (`s[j] += a[i][j]`), apoi compară doar coloanele vecine: `s[j]` cu "
                        "`s[j+1]`. Ține minte dacă ai găsit măcar o pereche, ca să știi când afișezi `nu exista`.",
                  "en": "Compute the sum of each column (`s[j] += a[i][j]`), then compare only neighbouring columns: `s[j]` with "
                        "`s[j+1]`. Remember whether you found at least one pair, so you know when to print `nu exista`."}),
        "III.3": dict(
            outfile="bac.txt", no_array=True,
            problem={
                "ro": "Șirul 1, 2, 2, 5, 4, 11, 8, 23, 16, 47, ... este definit astfel: f₀=1, iar pentru orice n, număr natural "
                      "strict pozitiv, fₙ=3·fₙ₋₁-1, dacă n este impar, sau fₙ=2·fₙ₋₂, dacă n este par.\n\nSe citește de la "
                      "tastatură un număr natural x (x∈[4,10⁹]), termen al șirului dat. Se cere să se scrie în fișierul `bac.txt`, "
                      "în ordinea inversă apariției în șir, separați prin câte un spațiu, atât termenul citit, cât și toți cei care "
                      "îl preced în șir pe acesta, ca în exemplu. Proiectați un algoritm eficient din punctul de vedere al timpului de "
                      "executare și al spațiului de memorie utilizat.\n\nExemplu: dacă x=8, fișierul conține numerele "
                      "`8 11 4 5 2 2 1`\n\na. Descrieți în limbaj natural algoritmul proiectat, justificând eficiența acestuia. (2p.)"
                      "\nb. Scrieți programul C/C++ corespunzător algoritmului proiectat. (8p.)",
                "en": "The sequence 1, 2, 2, 5, 4, 11, 8, 23, 16, 47, ... is defined as: f₀=1, and for every natural n>0, "
                      "fₙ=3·fₙ₋₁-1 if n is odd, or fₙ=2·fₙ₋₂ if n is even.\n\nA natural number x (x∈[4,10⁹]), a term of the "
                      "sequence, is read from the keyboard. Write into the file `bac.txt`, in the reverse order of their appearance, "
                      "separated by spaces, the term read and all the terms before it, as in the example. Design an algorithm that is "
                      "efficient in execution time and memory used.\n\nExample: if x=8, the file contains `8 11 4 5 2 2 1`\n\na. "
                      "Describe the algorithm in natural language and justify its efficiency. (2p.)\nb. Write the corresponding "
                      "C/C++ program. (8p.)"},
            ref=INC + "int main(){ long long x,p; cin>>x; ofstream g(\"bac.txt\");\n"
                " if(x%2==0){ p=x; g<<p; } else { p=(x+1)/3; g<<x<<' '<<p; }\n"
                " while(p>1){ p/=2; g<<' '<<3*p-1<<' '<<p; } }",
            examples=[("8", "8 11 4 5 2 2 1")],
            tests=["4\n", "5\n", "23\n", "16\n", "536870912\n", "805306367\n"],
            hint={"ro": "Pare: f₂ₖ = 2ᵏ (puteri ale lui 2); impare: f₂ₖ₊₁ = 3·2ᵏ − 1. Mergi înapoi fără tablou: dacă știi termenul "
                        "par 2ᵏ, termenul dinainte e 3·2ᵏ⁻¹ − 1, apoi 2ᵏ⁻¹ ... Scrie direct în fișier pe măsură ce le afli.",
                  "en": "Even positions: f₂ₖ = 2ᵏ (powers of 2); odd: f₂ₖ₊₁ = 3·2ᵏ − 1. Go backwards without an array: from the even "
                        "term 2ᵏ, the one before is 3·2ᵏ⁻¹ − 1, then 2ᵏ⁻¹ ... Write each one into the file as soon as you find it."}),
    },
    # ------------------------------------------------------------------ 2026 august
    "informatica/03_2026_august": {
        "III.1": dict(
            mode="function", func="baza", params=2,
            problem={
                "ro": "Un număr este reprezentat în baza b dacă cifrele sale aparțin intervalului [0,b-1].\n\nSubprogramul `baza` "
                      "are doi parametri, `n` și `b`, prin care primește câte un număr natural (n∈[0,10⁹], b∈[2,10]). Subprogramul "
                      "returnează valoarea 1, dacă n este reprezentat în baza b, sau -1, în caz contrar. Scrieți definiția completă "
                      "a subprogramului C/C++.\n\nExemplu: dacă n=32412 și b=8, subprogramul returnează valoarea 1, iar dacă "
                      "n=32412 și b=3, subprogramul returnează valoarea -1.",
                "en": "A number is written in base b if its digits belong to the interval [0,b-1].\n\nThe subprogram `baza` has two "
                      "parameters, `n` and `b`, through which it receives two natural numbers (n∈[0,10⁹], b∈[2,10]). The "
                      "subprogram returns 1 if n is written in base b, or -1 otherwise. Write the complete definition of the C/C++ "
                      "subprogram.\n\nExample: if n=32412 and b=8, the subprogram returns 1, and if n=32412 and b=3, it returns -1."},
            ref="int baza(long long n,int b){ do{ if(n%10>=b) return -1; n/=10; } while(n); return 1; }",
            harness="int main(){ long long n,b; while(cin>>n>>b) cout<<baza(n,b)<<'\\n'; return 0; }",
            examples=[("32412 8\n32412 3\n", "1 -1")],
            tests=["0 2\n", "1000000000 2\n", "9 9\n8 9\n", "123 4\n123 3\n", "1 2\n2 2\n", "987654321 10\n"],
            hint={"ro": "Ia cifrele pe rând (`n%10`, apoi `n=n/10`); dacă găsești o cifră ≥ b, returnează -1. Atenție la n=0: "
                        "are o cifră (0), deci e în orice bază — un `do…while` o tratează corect.",
                  "en": "Take the digits one by one (`n%10`, then `n=n/10`); if a digit is ≥ b, return -1. Careful with n=0: it has "
                        "one digit (0), so it is in every base — a `do…while` handles it."}),
        "III.2": dict(
            data="string",
            problem={
                "ro": "Un text, de cel mult 200 de caractere, reprezintă o succesiune de date despre flori de tipuri distincte. "
                      "Pentru fiecare floare, textul conține câte o pereche formată, în această ordine, din denumire (un șir de cel "
                      "mult 20 de caractere, litere mici ale alfabetului limbii engleze) și o valoare naturală din intervalul [1,9], "
                      "reprezentând necesarul zilnic de lumină, dat în număr de ore; fiecare valoare din pereche este urmată de câte "
                      "un spațiu, ca în exemplu.\n\nScrieţi un program C/C++ care citeşte de la tastatură un text de tipul precizat "
                      "și afișează pe ecran denumirea florii cu cel mai mic necesar zilnic de lumină, iar dacă sunt mai multe astfel "
                      "de flori, se alege prima, în ordine alfabetică.\n\nExemplu: dacă se citește textul\n`lavanda 7 impatiens 3 "
                      "iris 5 dalie 6 begonie 3 petunie 7`\nse afișează pe ecran `begonie`",
                "en": "A text of at most 200 characters is a sequence of data about flowers of distinct kinds. For each flower, the "
                      "text has a pair made, in this order, of the name (a string of at most 20 lowercase English letters) and a "
                      "natural value in [1,9], the daily light needed, in hours; each value of the pair is followed by a space, as "
                      "in the example.\n\nWrite a C/C++ program that reads such a text from the keyboard and prints the name of the "
                      "flower that needs the least light per day; if there are several, the first one in alphabetical order is "
                      "chosen.\n\nExample: if the text\n`lavanda 7 impatiens 3 iris 5 dalie 6 begonie 3 petunie 7`\nis read, the "
                      "screen shows `begonie`"},
            ref=INC + "int main(){ string w,best; int v,bv=10; while(cin>>w>>v) if(v<bv||(v==bv&&w<best)){ best=w; bv=v; } cout<<best; }",
            examples=[("lavanda 7 impatiens 3 iris 5 dalie 6 begonie 3 petunie 7 \n", "begonie")],
            tests=["trandafir 5 \n", "zambila 2 anemona 2 bujor 2 \n", "lalea 1 lale 1 \n", "mac 9 crin 8 iasomie 7 garoafa 1 \n",
                   "a 4 b 3 c 2 d 1 e 1 \n", "orhidee 6 orhideea 6 cala 9 \n"],
            hint={"ro": "Citește perechile pe rând (denumire, apoi număr) și păstrează cea mai bună floare de până acum. O floare nouă "
                        "e mai bună dacă are mai puține ore, sau același număr de ore și denumirea e înainte alfabetic "
                        "(`strcmp(a,b) < 0`).",
                  "en": "Read the pairs one by one (name, then number) and keep the best flower so far. A new flower is better if it "
                        "needs fewer hours, or the same hours and its name comes first alphabetically (`strcmp(a,b) < 0`)."}),
        "III.3": dict(
            infile="bac.txt", unique="bits",
            problem={
                "ro": "În cadrul testării unor echipamente de comunicații se transmite un șir de biți (0 sau 1), care conține cel "
                      "puțin un bit 1, iar atât primul cât și ultimul bit sunt 0. Șirul conține cel puțin un **mesaj de "
                      "avertisment** de forma unei succesiuni de biți, aflați pe poziții consecutive în șir, dintre care doar unul "
                      "este 0. Lungimea mesajului este egală cu numărul biților care îl compun.\n\nFișierul `bac.txt` conține cel "
                      "mult 10⁶ numere naturale din mulțimea {0,1}, reprezentând șirul de biți transmis. Numerele sunt separate prin "
                      "câte un spațiu. Se cere să se afișeze pe ecran biții care compun cel mai lung mesaj de avertisment din șirul "
                      "aflat în fișier. Dacă există mai multe astfel de mesaje, se afișează doar biții unuia dintre acestea. Biții "
                      "afișați sunt separați prin câte un spațiu. Proiectați un algoritm eficient din punctul de vedere al timpului "
                      "de executare și al spațiului de memorie utilizat.\n\nExemplu: dacă fișierul conține numerele\n"
                      "`0 1 1 1 1 1 1 1 0 0 1 1 1 0 1 1 1 1 0 1 1 0`\nse afișează pe ecran `0 1 1 1 1 1 1 1` sau "
                      "`1 1 1 1 1 1 1 0` sau `1 1 1 0 1 1 1 1`\n\na. Descrieți în limbaj natural algoritmul proiectat, justificând "
                      "eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător algoritmului proiectat. (8p.)\n\n"
                      "(La testele de aici, cel mai lung mesaj e unic.)",
                "en": "While testing communication equipment, a sequence of bits (0 or 1) is sent; it has at least one bit 1, and "
                      "both the first and the last bit are 0. The sequence has at least one **warning message**: a run of bits on "
                      "consecutive positions of which exactly one is 0. The length of a message is the number of its bits.\n\nThe "
                      "file `bac.txt` contains at most 10⁶ natural numbers from {0,1}, the bits sent, separated by spaces. Print "
                      "on the screen the bits of the longest warning message in the file. If there are several, print the bits of "
                      "only one of them, separated by spaces. Design an algorithm that is efficient in execution time and memory "
                      "used.\n\nExample: if the file contains\n`0 1 1 1 1 1 1 1 0 0 1 1 1 0 1 1 1 1 0 1 1 0`\nthe screen shows "
                      "`0 1 1 1 1 1 1 1` or `1 1 1 1 1 1 1 0` or `1 1 1 0 1 1 1 1`\n\na. Describe the algorithm in natural language "
                      "and justify its efficiency. (2p.)\nb. Write the corresponding C/C++ program. (8p.)\n\n(In the tests here, "
                      "the longest message is unique.)"},
            ref=INC + "int main(){ ifstream f(\"bac.txt\"); int b; long long before=0,after=0,best=-1,bb=0,ba=0; bool seen=false;\n"
                " while(f>>b){ if(b==1) after++; else { if(seen&&before+1+after>best){ best=before+1+after; bb=before; ba=after; } before=after; after=0; seen=true; } }\n"
                " if(seen&&before+1+after>best){ best=before+1+after; bb=before; ba=after; }\n"
                " for(long long i=0;i<bb;i++) cout<<\"1 \"; cout<<0; for(long long i=0;i<ba;i++) cout<<\" 1\"; }",
            examples=[("0 1 1 1 1 1 1 1 0 0 1 1 1 0 1 1 1 1 0 1 1 0", "0 1 1 1 1 1 1 1")],
            tests=["0 1 1 1 0 1 0\n", "0 1 1 0 1 1 1 0\n", "0 0 1 1 1 1 1 0 1 1 0\n", "0 1 1 1 1 1 1 1 1 1 0 1 0\n",
                   "0 1 0 1 1 0 1 1 1 0 1 1 1 1 0 0\n"],
            gen=[("bits", 1)],
            hint={"ro": "Un mesaj maxim are un singur 0 și se întinde peste toți 1-ii din stânga lui și toți 1-ii din dreapta lui. "
                        "Citind bit cu bit, ține minte câți 1 erau înainte de ultimul 0 (`inainte`) și câți au venit după el "
                        "(`dupa`); la fiecare 0 nou, lungimea mesajului ultimului 0 e `inainte + 1 + dupa`.",
                  "en": "A longest message has one 0 and spreads over all the 1s left of it and all the 1s right of it. Reading bit "
                        "by bit, remember how many 1s were before the last 0 (`before`) and how many came after it (`after`); at each "
                        "new 0, the message of the previous 0 has length `before + 1 + after`."}),
    },
    "informatica/11_2027_model": {
        "III.1": dict(
            mode="function", func="parcele", params=2, compare="semicolon",
            harness="int main(){ int x,y; cin>>x>>y; parcele(x,y); return 0; }",
            problem={
                "ro": "Un grădinar are un teren dreptunghiular pe care îl împarte în parcele pătrate, toate de latură egală, număr "
                      "natural. Subprogramul `parcele` are doi parametri, `x` și `y`, prin care primește câte un număr natural din "
                      "intervalul [1,10⁴], reprezentând lățimea, respectiv lungimea terenului, măsurate în metri. Subprogramul afișează "
                      "pe ecran, pentru fiecare variantă de împărțire a terenului, o pereche formată din numărul de parcele obținute și "
                      "latura unei astfel de parcele, în această ordine. Valorile din pereche sunt separate prin expresia `cu latura`, "
                      "iar fiecare pereche este urmată de simbolul punct și virgulă (`;`), ca în exemplu. Scrieți definiția completă a "
                      "subprogramului C/C++.\n\nExemplu: pentru x=18 și y=24, se afișează pe ecran, cu perechile nu neapărat în "
                      "această ordine:\n`432 cu latura 1;108 cu latura 2;48 cu latura 3;12 cu latura 6;`",
                "en": "A gardener has a rectangular field that he divides into square plots, all with the same side, a natural number. "
                      "The subprogram `parcele` has two parameters, `x` and `y`, through which it receives two natural numbers from "
                      "[1,10⁴], the width and the length of the field, in metres. The subprogram prints, for each way of dividing the "
                      "field, a pair made of the number of plots obtained and the side of such a plot, in this order. The two values "
                      "of a pair are separated by the words `cu latura` (\"with side\"), and each pair is followed by a semicolon "
                      "(`;`), as in the example. Write the complete definition of the C/C++ subprogram.\n\nExample: for x=18 and "
                      "y=24 the screen shows, with the pairs not necessarily in this order:\n"
                      "`432 cu latura 1;108 cu latura 2;48 cu latura 3;12 cu latura 6;`"},
            ref="void parcele(int x,int y){ for(int d=1;d<=x&&d<=y;d++) if(x%d==0&&y%d==0) cout<<(x/d)*(y/d)<<\" cu latura \"<<d<<';'; }",
            examples=[("18 24\n", "432 cu latura 1;108 cu latura 2;48 cu latura 3;12 cu latura 6;")],
            tests=["1 1\n", "7 5\n", "10000 10000\n", "12 18\n", "9999 3\n", "1 10000\n", "64 48\n", "97 97\n"],
            hint={"ro": "Latura unei parcele trebuie să dividă și lățimea, și lungimea: încearcă pe rând toate numerele d de la 1 la "
                        "cel mai mic dintre x și y. Pentru fiecare d bun, numărul de parcele e (x/d)·(y/d).",
                  "en": "The side of a plot must divide both the width and the length: try every number d from 1 to the smaller of "
                        "x and y. For each good d, the number of plots is (x/d)·(y/d)."}),
        "III.2": dict(
            data="string",
            problem={
                "ro": "Într-un text de cel mult 200 de caractere, cuvintele sunt separate prin câte un spațiu și sunt formate din "
                      "litere mici ale alfabetului englez, cifre și simboluri din mulțimea parantezelor: `(`, `)`, `[`, `]`, `{`, `}`."
                      "\n\nScrieţi un program C/C++ care citeşte de la tastatură un text de tipul precizat și afișează pe ecran "
                      "numărul cuvintelor care conțin atât paranteze, cât și litere, în număr egal.\n\nExemplu: pentru textul\n"
                      "`a(b5) xyz [x1]y2 (x) {a6bc} 27 pq {ba}a)`\nse afișează pe ecran `3`",
                "en": "In a text of at most 200 characters, the words are separated by one space and are made of lowercase English "
                      "letters, digits and symbols from the set of brackets: `(`, `)`, `[`, `]`, `{`, `}`.\n\nWrite a C/C++ "
                      "program that reads such a text from the keyboard and prints the number of words that contain both brackets "
                      "and letters, in equal numbers.\n\nExample: for the text\n`a(b5) xyz [x1]y2 (x) {a6bc} 27 pq {ba}a)`\n"
                      "the screen shows `3`"},
            ref=INC + "int main(){ string w; int k=0; while(cin>>w){ int l=0,p=0; for(char c:w){ if(c>='a'&&c<='z') l++; "
                "else if(strchr(\"()[]{}\",c)) p++; } if(l>0&&l==p) k++; } cout<<k; }",
            examples=[("a(b5) xyz [x1]y2 (x) {a6bc} 27 pq {ba}a)\n", "3")],
            tests=["abc\n", "(a)\n", "()ab 12 ][ x{y}z\n", "{a} [b] (c) 9\n", "a( b) (ab)) [[x]] {}{}\n",
                   "q1w2e3(r)t[y]u{i}o)p( 12345 ((((zzzz)))) a\n"],
            hint={"ro": "Pentru fiecare cuvânt, numără literele și parantezele cu două contoare. Cuvântul se numără dacă are cel "
                        "puțin o literă și cele două contoare sunt egale. `strtok` sau citirea cu `cin>>` îți dau cuvintele pe rând.",
                  "en": "For each word, count the letters and the brackets with two counters. The word counts if it has at least one "
                        "letter and the two counters are equal. `strtok` or reading with `cin>>` gives you the words one by one."}),
        "III.3": dict(
            infile="bac.txt",
            problem={
                "ro": "La un concurs, fiecare echipă are câte un indicativ, număr natural din intervalul [10,99]; indicativele sunt "
                      "acordate la rând, în ordinea înscrierii. Fiecare echipă are de rezolvat câte trei probleme și fiecare problemă "
                      "este evaluată cel mult o dată și notată cu un punctaj, număr natural din intervalul [0,99]. Rezultatul pentru "
                      "fiecare problemă trimisă spre evaluare este înregistrat sub forma unui număr natural, format prin concatenarea, "
                      "în această ordine, a numărului problemei (1, 2 sau 3), a punctajului obținut și a indicativului echipei. "
                      "Problemele pentru care nu se trimit rezolvări spre evaluare sunt notate implicit cu câte 0 puncte. Clasamentul "
                      "se face în funcție de punctajul total obținut, în ordine descrescătoare, la punctaj egal departajarea fiind în "
                      "funcție de numărul de probleme cu punctaj 99, iar în caz de egalitate în funcție de ordinea înscrierii.\n\n"
                      "Fișierul `bac.txt` conține cel mult 10⁶ numere naturale din intervalul [10³,10⁵), reprezentând rezultatele "
                      "obținute la problemele evaluate. Numerele sunt separate prin câte un spațiu. Se cere să se afișeze pe ecran "
                      "indicativul primei echipe din clasament. Proiectați un algoritm eficient din punctul de vedere al timpului de "
                      "executare.\n\nExemplu: dacă fișierul conține\n`19912 19910 28012 38012 29011 3010 19015 38011 37015 22030 "
                      "29915 29910 18911`\nse afișează pe ecran `12` (primele cinci echipe din clasament sunt, în această ordine, "
                      "12, 15, 11, 10, 30, primele trei obținând câte 259 de puncte, primele două cu câte o problemă de punctaj 99 și "
                      "prima echipă fiind înscrisă înaintea celei de a doua).\n\na. Descrieți în limbaj natural algoritmul "
                      "proiectat, justificând eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător algoritmului "
                      "proiectat. (8p.)",
                "en": "In a contest, each team has a code, a natural number in [10,99]; the codes are given in turn, in the order the "
                      "teams register. Each team has three problems to solve and each problem is graded at most once, with a score, "
                      "a natural number in [0,99]. The result of each problem sent for grading is recorded as a natural number made "
                      "by joining, in this order, the problem number (1, 2 or 3), the score and the team code. Problems not sent for "
                      "grading count 0 points. The ranking is by total score, from highest to lowest; at equal scores the team with "
                      "more problems scored 99 comes first, and if still equal, the team that registered first.\n\nThe file "
                      "`bac.txt` contains at most 10⁶ natural numbers in [10³,10⁵), the results of the graded problems, separated by "
                      "spaces. Print on the screen the code of the first team in the ranking. Design an algorithm that is efficient "
                      "in execution time.\n\nExample: if the file contains\n`19912 19910 28012 38012 29011 3010 19015 38011 37015 "
                      "22030 29915 29910 18911`\nthe screen shows `12` (the first five teams of the ranking are, in this order, 12, "
                      "15, 11, 10, 30; the first three have 259 points each, the first two have one problem scored 99 each, and the "
                      "first team registered before the second).\n\na. Describe the algorithm in natural language and justify its "
                      "efficiency. (2p.)\nb. Write the corresponding C/C++ program. (8p.)"},
            ref=INC + "int p[100],nr[100];\nint main(){ ifstream f(\"bac.txt\"); long long x;\n"
                " while(f>>x){ int i=x%100; int t=x/100; int pct=(t>99)?t%100:t%10; p[i]+=pct; if(pct==99) nr[i]++; }\n"
                " int em=10; for(int i=11;i<=99;i++) if(p[i]>p[em]||(p[i]==p[em]&&nr[i]>nr[em])) em=i; cout<<em; }",
            examples=[("19912 19910 28012 38012 29011 3010 19015 38011 37015 22030 29915 29910 18911\n", "12")],
            tests=["10990 20010 30010 19911 29911\n", "19910 19911\n", "15010 24910 19911\n", "18011 19912 28012\n", "19920 25021 36021\n", "19930 19931 28031 28030 39931\n", "15050 15051 25051 25050\n", "1050 1051 29951 39950 29950\n", "38165 39867 19999 13287 27082 33742 3582 19972 3558 39910 1044 1067 39073 29858 24827 16373 2944 19065 19927 22399 14259 38072 29970 18058 3022 17782 31218 15318 29022 25067 38025 29036 3993 39927 27118 11013 29059 17893 25213 34770 16670\n", "39974 39950 3079 31288 21017 28070 39076 19989 12588 3051 32431 2556 38485 29867 2958 11039 25291 1787 39961 25071 34293 36071 2521 16417 28039 11090 29831 34248 24357 37717 19837 29975 39030 19992 29948 39090 29953 2068 28024 38921 29097 18048 19251 22084 34838 33839 27725 21045 25061 35062 3991 1013 3033 19057 2544 2536 28093 19076 14953 38711 31558 18058 29465 39936 19893 2047 2535 38068 2585 39965 3569 18065 29943 3057 3942 13130 25089 1979 18138 23083 1214 1981 12974 19891 39945 29930 24038 19747 39989 11331 18096 33244 19875 25069 15569 15071 28088 31037 31056 19966 19225 27732 2511 27881 3075 37720 19044 29849 15073 11098 3547 16684 15035 29851 33725 18718 16750 27960 38073 3598\n", "29824 21086 1081 31075 19082 29928 1596 21916 19964 17794 28072 38070 2434 31031 26960 29971 28099 18680 19922 19985 2043 27768 19056 19884 28636 24887 35233 17766 15115 1010 39078 21817 12763 31086 27611 35098 21092 14950 19955 18059 12033 2564 21073 39992 29988 22739 15083 1943 39955 3918 39881 25412 39883 29915 18891 2218 18012 15073 29030 21094 25074 12668 18067 2437 19871 38793 39041 28519 13941 35016 29920 19828 19947 2941 3979 37256 37237 18090 39013 1551 3573 29983 19988 14725 19870 29921 35076 26748 38045 21045 3534 34871 22180 19920 29898 29014 29095 3097 38719 29953 39062 15532 18060 25090 19848 35582 39094 29993 39920 3967 3990 2049 1995 29979 19958 2977 35064 29961 35680 29957 37035 1537 18026 37859 36910 15013 39977 27769 29884 3529 21054 15165 2067 39843 19034 34357 39869 19961 28051 39660 39942 19930 29982 19977 39817 21942 29889 29050 3947 39049 15040 11652 38063 29513 39046 38295 18236 19092 1038 29847 18087 3536 13629 39965 3551 11744 39844 3526 2027 39021 19942 2059 25023 19917 37784 2922 3961\n"],
            hint={"ro": "Ai doar 90 de echipe posibile: păstrează pentru fiecare indicativ i punctajul total p[i] și câte probleme de "
                        "99 are, nr[i]. Din fiecare număr x: i = x%100, iar punctajul e restul lui x/100 fără prima cifră (atenție: "
                        "punctajul poate avea o cifră sau două). La final parcurgi indicativele de la 10 la 99.",
                  "en": "There are only 90 possible teams: keep for each code i the total score p[i] and how many 99s it has, nr[i]. "
                        "From each number x: i = x%100, and the score is x/100 without its first digit (careful: the score can have "
                        "one or two digits). At the end go through the codes from 10 to 99."}),
    },
    # ------------------------------------------------------------------ 2026 specială
    "informatica/04_2026_speciala": {
        "III.1": dict(
            mode="function", func="moda", params=2, out_param=True,
            problem={
                "ro": "La o paradă de modă se prezintă modele de rochii și costume, iar ordinea acestora este dată ca o succesiune "
                      "de cifre, cele impare reprezentând rochii, iar cele pare costume; în prezentare este inclus cel puțin un "
                      "costum.\n\nSubprogramul `moda` are doi parametri:\n• `n`, prin care primește un număr natural din intervalul "
                      "[0,10⁹], ale cărui cifre, de la stânga la dreapta, corespund modelelor, în ordinea prezentării lor;\n• `pc`, "
                      "prin care furnizează numărul de ordine al primului costum prezentat.\nScrieți definiția completă a "
                      "subprogramului C/C++.\n\nExemplu: dacă n=576798 sau n=5700, atunci pc=3.",
                "en": "At a fashion show, dresses and suits are shown, and their order is given as a sequence of digits: odd digits "
                      "are dresses, even digits are suits; at least one suit is shown.\n\nThe subprogram `moda` has two parameters:"
                      "\n• `n`, through which it receives a natural number in [0,10⁹] whose digits, from left to right, are the "
                      "models in the order they are shown;\n• `pc`, through which it gives back the position of the first suit "
                      "shown.\nWrite the complete definition of the C/C++ subprogram.\n\nExample: if n=576798 or n=5700, then pc=3."},
            ref="void moda(long long n,int &pc){ int len=0; long long t=n; do{ len++; t/=10; } while(t);\n"
                " t=n; int i=len; do{ if(t%10%2==0) pc=i; i--; t/=10; } while(t); }",
            harness="int main(){ long long n; while(cin>>n) bb_out(moda, n); return 0; }",
            examples=[("576798\n5700\n", "3 3")],
            tests=["0\n", "8\n2\n", "1000000000\n", "999999998\n", "135792\n", "24\n42\n312\n"],
            hint={"ro": "`pc` e parametru de ieșire: în C++ îl scrii cu `&` (`int &pc`). Poziția se numără de la stânga, dar cifrele "
                        "le iei ușor de la dreapta: află întâi câte cifre are n; apoi, mergând de la dreapta, la fiecare cifră pară "
                        "pune `pc` = poziția ei — ultima scrisă e cea mai din stânga.",
                  "en": "`pc` is an output parameter: in C++ you write it with `&` (`int &pc`). The position counts from the left, but "
                        "digits are easy to take from the right: first count the digits of n; then, going from the right, at each "
                        "even digit set `pc` = its position — the last one written is the leftmost."}),
        "III.2": dict(
            data="array2d", unique="colmin",
            problem={
                "ro": "Scrieți un program C/C++ care citește de la tastatură două numere naturale din intervalul [2,50], m și n, și "
                      "elementele unui tablou bidimensional cu m linii şi n coloane, numere naturale din intervalul [0,10²]. "
                      "Programul transformă tabloul în memorie, interschimbând, pentru fiecare coloană, elementul său de valoare "
                      "minimă cu primul element al coloanei, dacă acest minim este par, sau cu ultimul element al coloanei, dacă "
                      "acest minim este impar. Dacă pe o coloană sunt mai multe elemente de valoare minimă, se alege doar unul dintre "
                      "acestea. Tabloul obținut este afișat pe ecran, linie cu linie, de sus în jos, fiecare linie a tabloului pe "
                      "câte o linie a ecranului, cu elementele parcurse de la stânga la dreapta, separate prin câte un spațiu.\n\n"
                      "Exemplu: pentru m=4, n=5 și tabloul\n```\n7 5 3 0 9\n1 2 1 9 7\n2 2 0 1 5\n5 6 1 2 8\n```\nse poate obține "
                      "tabloul\n```\n7 2 0 0 9\n5 5 1 9 7\n2 2 3 1 8\n1 6 1 2 5\n```\n(La testele de aici, minimul fiecărei coloane "
                      "e unic.)",
                "en": "Write a C/C++ program that reads from the keyboard two natural numbers in [2,50], m and n, and the elements of "
                      "an array with m rows and n columns, natural numbers in [0,10²]. The program changes the array in memory: for "
                      "each column, it swaps the minimum element of the column with the first element of the column if this minimum "
                      "is even, or with the last element of the column if it is odd. If a column has several minimum elements, only "
                      "one of them is chosen. The array obtained is printed row by row, from top to bottom, each row on its own line, "
                      "its elements from left to right separated by a space.\n\nExample: for m=4, n=5 and the array\n```\n"
                      "7 5 3 0 9\n1 2 1 9 7\n2 2 0 1 5\n5 6 1 2 8\n```\nthis array can be obtained\n```\n7 2 0 0 9\n5 5 1 9 7\n"
                      "2 2 3 1 8\n1 6 1 2 5\n```\n(In the tests here, the minimum of every column is unique.)"},
            ref=INC + "int main(){ int m,n,a[51][51]; cin>>m>>n; for(int i=0;i<m;i++) for(int j=0;j<n;j++) cin>>a[i][j];\n"
                " for(int j=0;j<n;j++){ int k=0; for(int i=1;i<m;i++) if(a[i][j]<a[k][j]) k=i; int t= a[k][j]%2==0 ? 0 : m-1; swap(a[k][j],a[t][j]); }\n"
                " for(int i=0;i<m;i++){ for(int j=0;j<n;j++) cout<<a[i][j]<<' '; cout<<'\\n'; } }",
            examples=[("4 5\n7 5 3 0 9\n1 2 1 9 7\n2 2 0 1 5\n5 6 1 2 8\n", "7 2 0 0 9\n5 5 1 9 7\n2 2 3 1 8\n1 6 1 2 5")],
            tests=["2 2\n4 3\n5 6\n", "3 3\n9 8 7\n1 0 2\n4 5 3\n", "2 4\n0 1 100 99\n100 0 1 98\n",
                   _matrix(41, 6, 5, 0, 100, col_unique_min=True), _matrix(42, 50, 50, 0, 100, col_unique_min=True),
                   _matrix(43, 7, 2, 0, 100, col_unique_min=True)],
            hint={"ro": "Lucrezi pe coloane: pentru coloana j, caută linia k a minimului (`if(a[i][j] < a[k][j]) k = i;`). Dacă "
                        "minimul e par, interschimbi `a[k][j]` cu `a[0][j]`, altfel cu `a[m-1][j]`.",
                  "en": "Work by columns: for column j, find the row k of the minimum (`if(a[i][j] < a[k][j]) k = i;`). If the minimum "
                        "is even, swap `a[k][j]` with `a[0][j]`, otherwise with `a[m-1][j]`."}),
        "III.3": dict(
            outfile="bac.txt", no_array=True,
            problem={
                "ro": "La o firmă de curierat, în prima lună nu s-a livrat niciun pachet, în cea de-a doua lună s-au livrat 3 "
                      "pachete, apoi numărul de pachete livrate în fiecare lună a fost egal cu suma dintre numărul de pachete livrate "
                      "în luna precedentă și dublul valorii absolute a diferenței dintre numărul de pachete livrate în cele două luni "
                      "precedente, obținând astfel șirul: 0 3 9 21 45 93 189 381 ...\n\nSe citesc de la tastatură două numere "
                      "naturale din intervalul [0,10⁹], reprezentând numărul de pachete livrate în ultima și respectiv penultima "
                      "lună, și se cere să se scrie în fișierul `bac.txt`, în ordine descrescătoare, separate prin câte un spațiu, "
                      "numărul de pachete livrate în fiecare lună. Proiectați un algoritm eficient din punctul de vedere al timpului "
                      "de executare și al memoriei utilizate.\n\nExemplu: dacă se citesc valorile 189 și 93, fișierul conține "
                      "numerele: `189 93 45 21 9 3 0`\n\na. Descrieți în limbaj natural algoritmul proiectat, justificând eficiența "
                      "acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător algoritmului proiectat. (8p.)",
                "en": "At a courier company, no parcel was delivered in the first month, 3 parcels in the second, and then the number "
                      "of parcels each month was the number of the month before plus twice the absolute difference between the two "
                      "months before, giving the sequence: 0 3 9 21 45 93 189 381 ...\n\nTwo natural numbers in [0,10⁹] are read "
                      "from the keyboard: the parcels delivered in the last and in the next-to-last month. Write into the file "
                      "`bac.txt`, in decreasing order, separated by spaces, the number of parcels delivered in every month. Design "
                      "an algorithm that is efficient in execution time and memory used.\n\nExample: if 189 and 93 are read, the "
                      "file contains: `189 93 45 21 9 3 0`\n\na. Describe the algorithm in natural language and justify its "
                      "efficiency. (2p.)\nb. Write the corresponding C/C++ program. (8p.)"},
            ref=INC + "int main(){ long long a,b; cin>>a>>b; ofstream g(\"bac.txt\"); g<<a<<' '<<b;\n"
                " while(b!=0){ long long c=b-(a-b)/2; g<<' '<<c; a=b; b=c; } }",
            examples=[("189 93", "189 93 45 21 9 3 0")],
            tests=["3 0\n", "9 3\n", "45 21\n", "765 381\n", "805306365 402653181\n", "12285 6141\n"],
            hint={"ro": "Mergi înapoi: dacă ultima lună are a pachete și penultima b, atunci a − b = 2·(b − c), deci luna dinainte "
                        "are c = b − (a − b)/2. Scrii fiecare valoare direct în fișier și te oprești la 0 — fără tablou.",
                  "en": "Go backwards: if the last month has a parcels and the one before has b, then a − b = 2·(b − c), so the month "
                        "before has c = b − (a − b)/2. Write each value straight into the file and stop at 0 — no array."}),
    },
    # ------------------------------------------------------------------ 2025 iunie
    "informatica/05_2025_iunie": {
        "III.1": dict(
            mode="function", func="ascendent", params=3,
            problem={
                "ro": "Numărul natural an este **ascendent** al numărului natural n, dacă oricare dintre cifrele lui an este mai mare "
                      "sau egală cu cifra unităților lui n. Exemplu: oricare dintre numerele 7, 9, 98 sau 7998 este ascendent al lui "
                      "827, dar numărul 857 nu este ascendent al lui 827.\n\nSubprogramul `ascendent` are trei parametri:\n• `n`, "
                      "prin care primește un număr natural (n∈[0,10³));\n• `x` și `y`, prin care primește câte un număr natural din "
                      "intervalul [0,10³) (x<y).\nSubprogramul returnează suma ascendenților lui n din intervalul [x,y], sau valoarea "
                      "0, dacă nu există niciun astfel de ascendent. Scrieți definiția completă a subprogramului C/C++.\n\nExemplu: "
                      "dacă n=827, x=9, y=800, subprogramul returnează 7893 (9+77+78+79+87+88+89+97+98+99+777+778+779+787+788+789+"
                      "797+798+799=7893).",
                "en": "The natural number an is an **ascendant** of the natural number n if every digit of an is greater than or "
                      "equal to the units digit of n. Example: each of 7, 9, 98 or 7998 is an ascendant of 827, but 857 is not.\n\n"
                      "The subprogram `ascendent` has three parameters:\n• `n`, a natural number (n∈[0,10³));\n• `x` and `y`, two "
                      "natural numbers in [0,10³) (x<y).\nThe subprogram returns the sum of the ascendants of n in the interval "
                      "[x,y], or 0 if there is none. Write the complete definition of the C/C++ subprogram.\n\nExample: if n=827, "
                      "x=9, y=800, the subprogram returns 7893 (9+77+78+79+87+88+89+97+98+99+777+778+779+787+788+789+797+798+799)."},
            ref="int ascendent(int n,int x,int y){ int u=n%10,s=0; for(int a=x;a<=y;a++){ int t=a; bool ok=true;\n"
                " do{ if(t%10<u) ok=false; t/=10; } while(t); if(ok) s+=a; } return s; }",
            harness="int main(){ long long n,x,y; while(cin>>n>>x>>y) cout<<ascendent(n,x,y)<<'\\n'; return 0; }",
            examples=[("827 9 800", "7893")],
            tests=["0 0 999\n", "9 0 999\n", "5 10 20\n", "21 1 20\n", "100 5 15\n", "56 60 70\n3 300 333\n"],
            hint={"ro": "Ia u = n%10. Parcurgi toate numerele de la x la y și, pentru fiecare, verifici cifră cu cifră că niciuna "
                        "nu e mai mică decât u; dacă da, îl adaugi la sumă.",
                  "en": "Let u = n%10. Go through all numbers from x to y and for each one check digit by digit that none is smaller "
                        "than u; if so, add it to the sum."}),
        "III.2": dict(
            data="string",
            problem={
                "ro": "Un cuvânt **semioglindit** se obţine dintr-un cuvânt cu 2·k (k∈[1,10²]) litere, prin interschimbarea în "
                      "acesta a secvenței formate din primele k litere cu secvența formată din ultimele k litere. Exemplu: din "
                      "cuvântul `platim` se obţine cuvântul semioglindit `timpla`.\n\nÎntr-un text de cel mult 200 de caractere, "
                      "cuvintele sunt formate din litere mici ale alfabetului englez și sunt separate prin câte un spaţiu. Scrieţi "
                      "un program C/C++ care citeşte de la tastatură un text de tipul precizat, pe care îl transformă în memorie, "
                      "prin înlocuirea fiecărui cuvânt cu număr par de litere cu cel semioglindit obținut din acesta. Programul "
                      "afișează pe ecran textul obținut, sau mesajul `nu exista`, dacă toate cuvintele au număr impar de litere.\n\n"
                      "Exemplu: pentru textul `am facut fotografii unei flori mari`\nse afişează pe ecran textul "
                      "`ma facut rafiifotog eiun flori rima`",
                "en": "A **half-mirrored** word is obtained from a word of 2·k letters (k∈[1,10²]) by swapping the first k letters "
                      "with the last k letters. Example: from the word `platim` we get `timpla`.\n\nIn a text of at most 200 "
                      "characters, the words are made of lowercase English letters and are separated by one space. Write a C/C++ "
                      "program that reads such a text from the keyboard and changes it in memory, replacing each word with an even "
                      "number of letters by its half-mirrored word. The program prints the text obtained, or the message "
                      "`nu exista` if all words have an odd number of letters.\n\nExample: for the text "
                      "`am facut fotografii unei flori mari`\nthe screen shows `ma facut rafiifotog eiun flori rima`"},
            ref=INC + "int main(){ string s; getline(cin,s); stringstream in(s); string w,out; bool any=false;\n"
                " while(in>>w){ if(w.size()%2==0){ int k=w.size()/2; w=w.substr(k)+w.substr(0,k); any=true; } out+= (out.empty()?\"\":\" \")+w; }\n"
                " cout<<(any?out:\"nu exista\"); }",
            examples=[("am facut fotografii unei flori mari\n", "ma facut rafiifotog eiun flori rima")],
            tests=["ana bob cel\n", "platim\n", "ab\n", "abc de fgh ijkl\n", "a\n", "informatica este frumoasa la bac\n"],
            hint={"ro": "Citește tot rândul (`cin.getline`), apoi ia cuvintele pe rând (`strtok` sau parcurgere). Pentru un cuvânt "
                        "de lungime 2k, interschimbi literele `w[i]` și `w[i+k]` pentru i de la 0 la k−1.",
                  "en": "Read the whole line (`cin.getline`), then take the words one by one (`strtok` or a scan). For a word of "
                        "length 2k, swap the letters `w[i]` and `w[i+k]` for i from 0 to k−1."}),
        "III.3": dict(
            infile="bac.in",
            problem={
                "ro": "Un tânăr pasionat de călătorii are o listă cu muzee virtuale și, pentru fiecare, câte un singur interval "
                      "orar, în care acesta poate fi vizitat online, gratuit. Tânărul dispune zilnic de același interval orar pentru "
                      "vizite; un muzeu este **convenabil** dacă poate fi vizitat online gratuit în timpul disponibil și dacă pentru "
                      "vizită îi poate aloca cel puțin o oră. Muzeele din listă sunt numerotate cu valori naturale consecutive, "
                      "începând cu 1, și cel puțin unul este convenabil.\n\nFișierul text `bac.in` conține cel mult 10⁵ linii, iar "
                      "pe fiecare linie câte o pereche de numere, reprezentând limitele câte unui interval orar: pe prima linie "
                      "intervalul orar de care tânărul dispune zilnic, iar pe fiecare dintre următoarele linii, intervalul orar de "
                      "vizitare gratuită pentru câte un muzeu, în ordinea din listă. Limitele intervalelor sunt ore fixe, numere "
                      "naturale din intervalul [8,22], iar cele aflate pe aceeași linie a fișierului sunt în ordine strict "
                      "crescătoare și sunt separate printr-un spațiu.\n\nSe cere să se afișeze pe ecran, separate printr-un spațiu, "
                      "două valori, reprezentând numărul de muzee convenabile, respectiv numărul de ordine al ultimului astfel de "
                      "muzeu din lista tânărului. Utilizați un algoritm eficient din punctul de vedere al timpului de executare şi "
                      "al memoriei utilizate.\n\nExemplu: dacă fișierul conține valorile de mai jos, pe ecran se afișează `3 4` "
                      "(pot fi vizitate trei muzee cu numerele de ordine 1, 2 și 4, în intervalele 16-18, 17-19, respectiv 18-19)."
                      "\n\n```\n16 19\n15 18\n17 21\n19 21\n18 20\n12 13\n```\n\na. Descrieți în limbaj natural algoritmul proiectat, "
                      "justificând eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător algoritmului proiectat. (8p.)",
                "en": "A young traveller has a list of virtual museums and, for each one, a single time interval in which it can be "
                      "visited online for free. Every day he has the same time interval for visits; a museum is **convenient** if it "
                      "can be visited for free in his available time and he can spend at least one hour on it. The museums are "
                      "numbered with consecutive natural numbers from 1, and at least one is convenient.\n\nThe text file `bac.in` "
                      "has at most 10⁵ lines, each with a pair of numbers, the limits of a time interval: the first line is his "
                      "daily available interval, each next line is the free visiting interval of a museum, in the order of the list. "
                      "The limits are whole hours, natural numbers in [8,22]; those on the same line are in strictly increasing "
                      "order, separated by a space.\n\nPrint on the screen, separated by a space, two values: the number of "
                      "convenient museums and the number of the last such museum in the list. Use an algorithm that is efficient in "
                      "execution time and memory used.\n\nExample: if the file contains the values below, the screen shows `3 4` "
                      "(museums 1, 2 and 4 can be visited, in the intervals 16-18, 17-19 and 18-19).\n\n```\n16 19\n15 18\n17 21\n"
                      "19 21\n18 20\n12 13\n```\n\na. Describe the algorithm in natural language and justify its efficiency. (2p.)\n"
                      "b. Write the corresponding C/C++ program. (8p.)"},
            ref=INC + "int main(){ ifstream f(\"bac.in\"); int a,b,c,d,k=0,cnt=0,last=0; f>>a>>b;\n"
                " while(f>>c>>d){ k++; if(min(b,d)-max(a,c)>=1){ cnt++; last=k; } } cout<<cnt<<' '<<last; }",
            examples=[("16 19\n15 18\n17 21\n19 21\n18 20\n12 13\n", "3 4")],
            tests=["8 10\n9 10\n", "10 12\n12 14\n8 11\n", "8 22\n8 9\n21 22\n10 20\n", "12 14\n8 22\n13 14\n12 13\n14 15\n11 12\n"],
            gen=[("museums", 1)],
            hint={"ro": "Două intervale [a,b] și [c,d] au în comun bucata [max(a,c), min(b,d)]. Muzeul e convenabil dacă "
                        "`min(b,d) - max(a,c) >= 1`. Citești liniile pe rând, numeri muzeele și ții minte doar ultimul convenabil.",
                  "en": "Two intervals [a,b] and [c,d] share the piece [max(a,c), min(b,d)]. A museum is convenient if "
                        "`min(b,d) - max(a,c) >= 1`. Read the lines one by one, count the museums and remember only the last convenient one."}),
    },
    # ------------------------------------------------------------------ 2025 iunie rezervă
    "informatica/06_2025_iunie_rezerva": {
        "III.1": dict(
            mode="function", func="consecutiv", params=2, out_param=True,
            problem={
                "ro": "Subprogramul `consecutiv` are doi parametri:\n• `n`, prin care primește un număr natural (n∈[1,10⁴]);\n"
                      "• `f`, prin care furnizează un număr natural cu proprietatea: (f-1)·f < n ≤ f·(f+1).\nScrieți definiția "
                      "completă a subprogramului C/C++.\n\nExemplu: dacă n=19 atunci f=4 (3·4 < 19 ≤ 4·5).",
                "en": "The subprogram `consecutiv` has two parameters:\n• `n`, through which it receives a natural number "
                      "(n∈[1,10⁴]);\n• `f`, through which it gives back a natural number such that (f-1)·f < n ≤ f·(f+1).\nWrite "
                      "the complete definition of the C/C++ subprogram.\n\nExample: if n=19 then f=4 (3·4 < 19 ≤ 4·5)."},
            ref="void consecutiv(int n,int &f){ f=1; while(f*(f+1)<n) f++; }",
            harness="int main(){ long long n; while(cin>>n) bb_out(consecutiv, n); return 0; }",
            examples=[("19", "4")],
            tests=["1\n2\n", "3\n6\n7\n", "10000\n", "9900\n9901\n", "20\n21\n", "5000\n42\n43\n"],
            hint={"ro": "`f` e parametru de ieșire (`int &f`). Pornești cu f=1 și îl crești cât timp f·(f+1) < n; când te oprești, "
                        "f·(f+1) ≥ n, iar (f−1)·f < n e adevărat de la sine.",
                  "en": "`f` is an output parameter (`int &f`). Start with f=1 and increase it while f·(f+1) < n; when you stop, "
                        "f·(f+1) ≥ n, and (f−1)·f < n holds by itself."}),
        "III.2": dict(
            data="array2d",
            problem={
                "ro": "Parcarea unui mall are locuri de parcare dispuse pe nr rânduri, câte np pe fiecare rând, unul lângă altul. "
                      "Trei prieteni vin cu câte o mașină la mall și caută un triplet de locuri libere alăturate, plasate toate trei "
                      "doar pe primul sau toate trei doar pe ultimul rând al parcării.\n\nScrieţi un program C/C++ care citeşte de "
                      "la tastatură două numere naturale din intervalul [3,50], nr și np, reprezentând numărul de rânduri din "
                      "parcare, respectiv numărul de locuri de pe fiecare rând, apoi nr·np valori din mulțimea {0,1}, elemente ale "
                      "unui tablou bidimensional cu nr linii și np coloane, reprezentând, în ordinea dispunerii lor pe rânduri, "
                      "starea locurilor de parcare (0, pentru loc liber, sau 1, pentru loc ocupat). Programul afișează pe ecran "
                      "numărul de triplete de locuri libere pe care le pot găsi prietenii.\n\nExemplu: pentru nr=4, np=5 și tabloul "
                      "de mai jos, se afișează pe ecran valoarea `3` (pe prima linie: locurile 2, 3, 4; pe ultima linie: locurile "
                      "1, 2, 3 sau 2, 3, 4).\n\n```\n1 0 0 0 1\n0 0 0 1 0\n0 1 0 0 0\n0 0 0 0 1\n```",
                "en": "A mall car park has nr rows of places, np places on each row, side by side. Three friends come, each with a "
                      "car, and look for a triplet of free neighbouring places, all three only on the first row or all three only "
                      "on the last row.\n\nWrite a C/C++ program that reads from the keyboard two natural numbers in [3,50], nr and "
                      "np (rows, places per row), then nr·np values from {0,1}, the elements of an array with nr rows and np "
                      "columns: the state of the places row by row (0 = free, 1 = taken). The program prints the number of triplets "
                      "of free places the friends can find.\n\nExample: for nr=4, np=5 and the array below, the screen shows `3` "
                      "(first row: places 2, 3, 4; last row: places 1, 2, 3 or 2, 3, 4).\n\n```\n1 0 0 0 1\n0 0 0 1 0\n"
                      "0 1 0 0 0\n0 0 0 0 1\n```"},
            ref=INC + "int main(){ int nr,np,a[51][51],c=0; cin>>nr>>np; for(int i=0;i<nr;i++) for(int j=0;j<np;j++) cin>>a[i][j];\n"
                " for(int i: {0,nr-1}) for(int j=0;j+2<np;j++) if(!a[i][j]&&!a[i][j+1]&&!a[i][j+2]) c++; cout<<c; }",
            examples=[("4 5\n1 0 0 0 1\n0 0 0 1 0\n0 1 0 0 0\n0 0 0 0 1\n", "3")],
            tests=["3 3\n0 0 0\n0 0 0\n0 0 0\n", "3 3\n1 1 1\n0 0 0\n1 1 1\n", _matrix(61, 3, 50, 0, 0), _matrix(62, 8, 9, 0, 1),
                   "4 6\n0 0 1 0 0 0\n0 0 0 0 0 0\n0 0 0 0 0 0\n1 0 0 0 1 0\n", _matrix(63, 50, 50, 0, 1)],
            hint={"ro": "Uită-te doar la linia 0 și la linia nr−1. Pe fiecare, pentru j de la 0 la np−3, verifici dacă `a[i][j]`, "
                        "`a[i][j+1]` și `a[i][j+2]` sunt toate 0 (tripletele se pot suprapune).",
                  "en": "Look only at row 0 and row nr−1. On each, for j from 0 to np−3, check whether `a[i][j]`, `a[i][j+1]` and "
                        "`a[i][j+2]` are all 0 (triplets may overlap)."}),
        "III.3": dict(
            infile="bac.in",
            problem={
                "ro": "La o loterie se generează aleatoriu un șir de numere naturale și pentru fiecare număr generat se inversează "
                      "ordinea cifrelor. Dintre valorile distincte obținute se extrag trei numere, în această ordine: cel mai mic, "
                      "cel mai mare dintre cele rămase, apoi cel mai mic dintre cele rămase.\n\nFișierul text `bac.in` conține cel "
                      "mult 10⁶ numere naturale din intervalul [1001,9999], cu cifra unităților nenulă, separate prin câte un "
                      "spațiu, reprezentând termenii șirului generat aleatoriu. Scrieți un program C/C++ care afișează pe ecran cele "
                      "trei numere, în ordinea extragerii acestora, separate prin câte un spațiu, iar dacă nu există trei astfel de "
                      "numere distincte, afișează mesajul `nu exista`. Proiectați un algoritm eficient din punctul de vedere al "
                      "timpului de executare și al memoriei utilizate.\n\nExemplu: dacă fișierul conține numerele\n"
                      "`1114 3212 3217 2855 7309 2131 2131 1238 7893`\nse afișează pe ecran `1312 9037 2123`\n\na. Descrieți în "
                      "limbaj natural algoritmul proiectat, justificând eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ "
                      "corespunzător algoritmului proiectat. (8p.)",
                "en": "A lottery randomly generates a sequence of natural numbers, and the digits of each number are reversed. From "
                      "the distinct values obtained, three numbers are drawn, in this order: the smallest, the largest of those "
                      "left, then the smallest of those left.\n\nThe text file `bac.in` contains at most 10⁶ natural numbers in "
                      "[1001,9999], with a nonzero units digit, separated by spaces. Write a C/C++ program that prints the three "
                      "numbers in the order they are drawn, separated by spaces, or the message `nu exista` if there are not three "
                      "distinct such numbers. Design an algorithm that is efficient in execution time and memory used.\n\nExample: "
                      "if the file contains\n`1114 3212 3217 2855 7309 2131 2131 1238 7893`\nthe screen shows `1312 9037 2123`\n\n"
                      "a. Describe the algorithm in natural language and justify its efficiency. (2p.)\nb. Write the corresponding "
                      "C/C++ program. (8p.)"},
            ref=INC + "int main(){ ifstream f(\"bac.in\"); static bool v[10000]; int x;\n"
                " while(f>>x){ int r=0; while(x){ r=r*10+x%10; x/=10; } v[r]=true; }\n"
                " vector<int> d; for(int i=1000;i<10000;i++) if(v[i]) d.push_back(i);\n"
                " if(d.size()<3) cout<<\"nu exista\"; else cout<<d[0]<<' '<<d.back()<<' '<<d[1]; }",
            examples=[("1114 3212 3217 2855 7309 2131 2131 1238 7893\n", "1312 9037 2123")],
            tests=["1111 2222\n", "1111 1111 2222 3333\n", "1001 9999 1001 9999 5005\n", "1234 4321 1234\n", "2001 3001 4001 5001 6001\n"],
            gen=[("lottery", 1)],
            hint={"ro": "Valorile inversate sunt tot între 1000 și 9999, deci un vector de apariții `v[10000]` ajunge: marchezi "
                        "fiecare valoare. La final parcurgi vectorul o dată: primele două marcate și ultima marcată.",
                  "en": "The reversed values are still between 1000 and 9999, so a presence array `v[10000]` is enough: mark each value. "
                        "At the end go through the array once: the first two marked and the last marked."}),
    },
    # ------------------------------------------------------------------ 2025 august
    "informatica/07_2025_august": {
        "III.1": dict(
            mode="function", func="teren", params=2, prints=True, compare="lines",
            problem={
                "ro": "Un fermier are un teren de formă dreptunghiulară, pe care vrea să îl împartă în parcele de arie egală, astfel "
                      "încât numărul de parcele și aria să fie valori naturale, iar numărul de parcele să fie par și strict mai mic "
                      "decât aria unei parcele. Subprogramul `teren` are doi parametri, `x` și `y`, prin care primește două numere "
                      "naturale din intervalul [2,100], reprezentând lungimea și lățimea terenului, măsurate în metri. Subprogramul "
                      "afișează toate soluțiile posibile de împărțire a terenului, fiecare soluție pe câte o linie a ecranului, sub "
                      "forma a două numere, separate prin mesajul `parcele de arie` și spații adecvate, unde primul număr reprezintă "
                      "numărul de parcele obținute, iar al doilea aria unei parcele corespunzătoare, ca în exemplu. Dacă nu există "
                      "nicio astfel de soluție, subprogramul afișează pe ecran mesajul `nu exista`. Scrieți definiția completă a "
                      "subprogramului C/C++.\n\nExemplu: pentru x=6 și y=8, subprogramul afișează pe ecran valorile de mai jos, nu "
                      "neapărat în această ordine (terenul poate fi împărțit și în 3 parcele de arie 16 sau 8 parcele de arie 6, dar "
                      "nu corespund cerinței).\n\n```\n2 parcele de arie 24\n4 parcele de arie 12\n6 parcele de arie 8\n```",
                "en": "A farmer has a rectangular field that he wants to split into plots of equal area, so that the number of plots "
                      "and the area are natural numbers, and the number of plots is even and strictly smaller than the area of a "
                      "plot. The subprogram `teren` has two parameters, `x` and `y`, two natural numbers in [2,100], the length and "
                      "width of the field in metres. The subprogram prints all the possible ways to split the field, each on its own "
                      "line, as two numbers separated by the message `parcele de arie` and suitable spaces: first the number of "
                      "plots, then the area of a plot, as in the example. If there is no such way, it prints the message "
                      "`nu exista`. Write the complete definition of the C/C++ subprogram.\n\nExample: for x=6 and y=8, the "
                      "subprogram prints the lines below, not necessarily in this order (the field could also be split into 3 plots "
                      "of area 16 or 8 plots of area 6, but they don't meet the requirement).\n\n```\n2 parcele de arie 24\n"
                      "4 parcele de arie 12\n6 parcele de arie 8\n```"},
            ref="void teren(int x,int y){ int A=x*y; bool any=false;\n"
                " for(int p=2;p*p<A;p+=2) if(A%p==0){ cout<<p<<\" parcele de arie \"<<A/p<<'\\n'; any=true; }\n"
                " if(!any) cout<<\"nu exista\"; }",
            harness="int main(){ long long x,y; cin>>x>>y; teren(x,y); return 0; }",
            examples=[("6 8", "2 parcele de arie 24\n4 parcele de arie 12\n6 parcele de arie 8")],
            tests=["2 2\n", "3 5\n", "2 3\n", "100 100\n", "7 9\n", "12 10\n", "2 4\n"],
            hint={"ro": "Aria totală e A = x·y. Numărul de parcele p trebuie să dividă A, să fie par și p < A/p (adică p·p < A). "
                        "Încearcă p = 2, 4, 6, ... cât timp p·p < A și ține minte dacă ai afișat ceva.",
                  "en": "The total area is A = x·y. The number of plots p must divide A, be even and p < A/p (that is p·p < A). Try "
                        "p = 2, 4, 6, ... while p·p < A and remember whether you printed anything."}),
        "III.2": dict(
            data="array2d",
            problem={
                "ro": "Scrieți un program C/C++ care citește de la tastatură două numere naturale din intervalul [2,10²], m și n, și "
                      "elementele unui tablou bidimensional cu m linii și n coloane, numere naturale distincte din intervalul "
                      "[0,10⁹]. Programul modifică tabloul în memorie, înlocuind valorile tuturor elementelor aflate pe coloana care "
                      "conține numărul minim memorat în tablou cu valoarea elementului aflat pe ultima linie și ultima coloană. "
                      "Tabloul obținut este afișat pe ecran, câte o linie a tabloului pe câte o linie a ecranului, elementele "
                      "fiecărei linii fiind separate prin câte un spațiu.\n\nExemplu: pentru m=3, n=4 și tabloul\n```\n17 12 5 19\n"
                      "10 16 2 4\n11 21 8 9\n```\nse obține tabloul\n```\n17 12 9 19\n10 16 9 4\n11 21 9 9\n```",
                "en": "Write a C/C++ program that reads from the keyboard two natural numbers in [2,10²], m and n, and the elements "
                      "of an array with m rows and n columns, distinct natural numbers in [0,10⁹]. The program changes the array in "
                      "memory: all the elements of the column that holds the minimum of the array get the value of the element on "
                      "the last row and last column. The array obtained is printed one row per line, the elements of each row "
                      "separated by a space.\n\nExample: for m=3, n=4 and the array\n```\n17 12 5 19\n10 16 2 4\n11 21 8 9\n```\n"
                      "we get the array\n```\n17 12 9 19\n10 16 9 4\n11 21 9 9\n```"},
            ref=INC + "int main(){ int m,n; static long long a[101][101]; cin>>m>>n; int cj=0; long long mn=LLONG_MAX;\n"
                " for(int i=0;i<m;i++) for(int j=0;j<n;j++){ cin>>a[i][j]; if(a[i][j]<mn){ mn=a[i][j]; cj=j; } }\n"
                " long long v=a[m-1][n-1]; for(int i=0;i<m;i++) a[i][cj]=v;\n"
                " for(int i=0;i<m;i++){ for(int j=0;j<n;j++) cout<<a[i][j]<<' '; cout<<'\\n'; } }",
            examples=[("3 4\n17 12 5 19\n10 16 2 4\n11 21 8 9\n", "17 12 9 19\n10 16 9 4\n11 21 9 9")],
            tests=["2 2\n5 1\n7 3\n", "2 3\n9 8 0\n4 5 6\n", "3 2\n0 10\n20 30\n40 50\n",
                   _matrix(71, 30, 40, 0, 10 ** 9, distinct=True), _matrix(72, 2, 100, 0, 10 ** 9, distinct=True),
                   _matrix(73, 100, 2, 0, 10 ** 9, distinct=True)],
            hint={"ro": "Întâi parcurgi tot tabloul și ții minte coloana minimului. Salvezi într-o variabilă valoarea "
                        "`a[m-1][n-1]` înainte să modifici ceva (altfel o poți pierde, dacă minimul e chiar pe ultima coloană), apoi "
                        "o pui pe toată coloana găsită.",
                  "en": "First go through the whole array and remember the column of the minimum. Save `a[m-1][n-1]` in a variable "
                        "before changing anything (you could lose it if the minimum is on the last column), then put it on the whole column."}),
        "III.3": dict(
            infile="bac.in",
            problem={
                "ro": "La o centrală solară se monitorizează stocul zilnic de energie produsă și stocul total calculat pentru fiecare "
                      "perioadă. Zilele de monitorizare sunt numerotate cu valori naturale consecutive, în ordine cronologică, "
                      "începând cu ziua 1. O **perioadă** este formată din cel puțin două zile de monitorizare, consecutive, iar "
                      "stocul total calculat pentru ea este suma stocurilor zilnice corespunzătoare. O zi este **validată** dacă "
                      "stocul zilnic este cel puțin egal cu limita zilnică, minZ; o perioadă este **validată** dacă stocul total "
                      "calculat pentru ea este cel puțin egal cu limita stabilită pentru perioade, minP, fiecare zi a perioadei este "
                      "validată, iar perioada este maximală în raport cu această proprietate (nu i se mai poate adăuga nicio zi "
                      "validată).\n\nFișierul text `bac.in` conține cel mult 10⁶ numere naturale din intervalul [1,10³]: pe prima "
                      "linie minZ și minP, iar pe a doua linie stocurile zilnice de energie produse în zile consecutive, în ordinea "
                      "monitorizării. Numerele aflate pe aceeași linie a fișierului sunt separate prin câte un spațiu.\n\nSe cere să "
                      "se afișeze pe ecran, pentru fiecare perioadă de producție validată, câte un triplet de numere, reprezentând "
                      "prima și ultima zi a perioadei, respectiv stocul total calculat pentru ea. Valorile din fiecare triplet se "
                      "afișează pe câte o linie a ecranului, separate prin câte un spațiu, iar dacă nu există nicio astfel de "
                      "perioadă, se afișează mesajul `nu exista`. Proiectați un algoritm eficient din punctul de vedere al memoriei "
                      "utilizate și al timpului de executare.\n\nExemplu: dacă fișierul conține valorile\n```\n10 40\n65 9 20 25 12 "
                      "14 7 3 11 15 12 8 19 50 21\n```\nse afișează pe ecran\n```\n3 6 71\n13 15 90\n```\n\na. Descrieți în limbaj "
                      "natural algoritmul proiectat, justificând eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător "
                      "algoritmului proiectat. (8p.)",
                "en": "At a solar plant, the energy produced each day and the total for each period are monitored. The days are "
                      "numbered with consecutive natural numbers, in chronological order, from day 1. A **period** is at least two "
                      "consecutive days, and its total is the sum of their daily values. A day is **validated** if its value is at "
                      "least the daily limit minZ; a period is **validated** if its total is at least the period limit minP, every "
                      "day in it is validated, and it is maximal with this property (no validated day can be added to it).\n\nThe "
                      "text file `bac.in` contains at most 10⁶ natural numbers in [1,10³]: on the first line minZ and minP, on the "
                      "second line the daily values, in order. Numbers on the same line are separated by a space.\n\nFor each "
                      "validated period, print a triplet: the first and the last day of the period and its total, one triplet per "
                      "line, separated by spaces; if there is no such period, print the message `nu exista`. Design an algorithm "
                      "that is efficient in memory used and execution time.\n\nExample: if the file contains\n```\n10 40\n65 9 20 25 "
                      "12 14 7 3 11 15 12 8 19 50 21\n```\nthe screen shows\n```\n3 6 71\n13 15 90\n```\n\na. Describe the "
                      "algorithm in natural language and justify its efficiency. (2p.)\nb. Write the corresponding C/C++ program. (8p.)"},
            ref=INC + "int main(){ ifstream f(\"bac.in\"); long long mz,mp,x,day=0,first=0,last=0,s=0; bool any=false; f>>mz>>mp;\n"
                " auto flush=[&](){ if(s>=mp&&last-first>=1){ cout<<first<<' '<<last<<' '<<s<<'\\n'; any=true; } s=0; first=last=0; };\n"
                " while(f>>x){ day++; if(x>=mz){ if(s==0) first=day; last=day; s+=x; } else flush(); }\n"
                " flush(); if(!any) cout<<\"nu exista\"; }",
            examples=[("10 40\n65 9 20 25 12 14 7 3 11 15 12 8 19 50 21\n", "3 6 71\n13 15 90")],
            tests=["10 40\n5 9 50 3\n", "5 10\n5 5\n", "5 11\n5 5 6 6\n", "100 150\n100 100 1 200 300 400 2 99 1000\n",
                   "1 1\n1 1 1 1 1 1\n"],
            gen=[("solar", 1)],
            hint={"ro": "O singură trecere prin fișier: cât timp zilele sunt validate (x ≥ minZ) aduni la perioada curentă și ții "
                        "minte prima și ultima zi. Când vine o zi nevalidată (sau se termină fișierul), verifici perioada (cel puțin "
                        "două zile, suma ≥ minP), o afișezi și o golești.",
                  "en": "One pass through the file: while the days are validated (x ≥ minZ), add to the current period and remember "
                        "its first and last day. When a non-validated day comes (or the file ends), check the period (at least two "
                        "days, sum ≥ minP), print it and reset it."}),
    },
    # ------------------------------------------------------------------ 2025 specială
    "informatica/08_2025_speciala": {
        "III.1": dict(
            mode="function", func="diviz", params=1,
            problem={
                "ro": "Subprogramul `diviz` are un singur parametru, `n`, prin care primește un număr natural (n∈[1,10⁹]). "
                      "Subprogramul returnează cel mai mare divizor al lui n care este pătrat perfect. Scrieți definiția completă a "
                      "subprogramului C/C++.\n\nExemplu: pentru n=72 subprogramul returnează 36, pentru n=16 subprogramul returnează "
                      "16, iar pentru n=15 subprogramul returnează 1.",
                "en": "The subprogram `diviz` has a single parameter, `n`, through which it receives a natural number (n∈[1,10⁹]). "
                      "The subprogram returns the largest divisor of n that is a perfect square. Write the complete definition of the "
                      "C/C++ subprogram.\n\nExample: for n=72 the subprogram returns 36, for n=16 it returns 16, and for n=15 it "
                      "returns 1."},
            ref="long long diviz(long long n){ long long b=1; for(long long d=1;d*d<=n;d++) if(n%(d*d)==0) b=d*d; return b; }",
            harness="int main(){ long long n; while(cin>>n) cout<<diviz(n)<<'\\n'; return 0; }",
            examples=[("72\n16\n15\n", "36 16 1")],
            tests=["1\n", "1000000000\n", "999999999\n", "999950884\n", "2\n4\n8\n", "720\n97\n"],
            hint={"ro": "Încearcă toate numerele d cu d·d ≤ n: dacă d·d divide n, e un candidat. Ultimul găsit e cel mai mare. "
                        "Ajung √n ≈ 31623 de pași, deci e rapid.",
                  "en": "Try all numbers d with d·d ≤ n: if d·d divides n, it is a candidate. The last one found is the largest. "
                        "That is √n ≈ 31623 steps, so it is fast."}),
        "III.2": dict(
            data="string",
            problem={
                "ro": "Într-un text de cel mult 100 de caractere cuvintele sunt formate doar din litere mici ale alfabetului englez "
                      "și sunt separate prin unul sau mai multe spații. Textul are cel puțin două cuvinte.\n\nScrieți un program "
                      "C/C++ care citește de la tastatură un text de tipul precizat mai sus și îl transformă în memorie prin "
                      "eliminarea sau inserarea unor spații și a unor cratime (simbolul -), astfel încât între oricare două cuvinte "
                      "consecutive în text să fie câte o cratimă, încadrată la stânga și la dreapta de câte un spațiu, ca în "
                      "exemplu. Programul afișează pe ecran textul obținut.\n\nExemplu: pentru textul\n"
                      "`anul     acesta devin         student`\nse obține\n`anul - acesta - devin - student`",
                "en": "In a text of at most 100 characters the words are made only of lowercase English letters and are separated "
                      "by one or more spaces. The text has at least two words.\n\nWrite a C/C++ program that reads such a text from "
                      "the keyboard and changes it in memory, removing or inserting spaces and hyphens (the symbol -), so that "
                      "between any two consecutive words there is one hyphen with one space on its left and one on its right, as in "
                      "the example. The program prints the text obtained.\n\nExample: for the text\n"
                      "`anul     acesta devin         student`\nwe get\n`anul - acesta - devin - student`"},
            ref=INC + "int main(){ string s,w,out; getline(cin,s); stringstream in(s); while(in>>w) out+=(out.empty()?\"\":\" - \")+w; cout<<out; }",
            examples=[("anul     acesta devin         student\n", "anul - acesta - devin - student")],
            tests=["ab cd\n", "a          b\n", "un  doi   trei    patru     cinci\n", "bac la informatica\n", "x y z t u v w\n"],
            hint={"ro": "Construiește un text nou: copiezi cuvintele pe rând și, între două cuvinte, pui exact \" - \". Spațiile "
                        "multiple le sari (ex. cu `strtok(s, \" \")`, care ignoră spațiile repetate).",
                  "en": "Build a new text: copy the words one by one and put exactly \" - \" between two words. Skip multiple spaces "
                        "(e.g. with `strtok(s, \" \")`, which ignores repeated spaces)."}),
        "III.3": dict(
            infile="bac.txt",
            problem={
                "ro": "Fișierul text `bac.txt` conține un șir de cel mult 10⁶ triplete de numere naturale din intervalul [1,10²], "
                      "numerele din fiecare triplet reprezentând lungimile laturilor câte unui triunghi. Fiecare triplet se află pe "
                      "câte o linie a fișierului, iar numerele care îl compun sunt separate prin câte un spațiu. Într-un triunghi "
                      "dreptunghic pătratul lungimii ipotenuzei este egal cu suma pătratelor lungimilor celor două catete.\n\nSe "
                      "cere să se afișeze pe ecran numărul maxim de triunghiuri dreptunghice din fișier care au aceeași lungime a "
                      "ipotenuzei. Proiectați un algoritm eficient din punctul de vedere al timpului de executare.\n\nExemplu: dacă "
                      "fișierul conține numerele de mai jos, pe ecran se afișează `3` (sunt trei triunghiuri de tipul cerut cu "
                      "ipotenuza 25: două au catetele 7, respectiv 24, și unul are catetele 15, respectiv 20).\n\n```\n6 10 6\n"
                      "7 24 25\n7 25 24\n25 14 13\n8 6 10\n15 20 25\n4 5 3\n```\n\na. Descrieți în limbaj natural algoritmul "
                      "proiectat, justificând eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător algoritmului "
                      "proiectat. (8p.)",
                "en": "The text file `bac.txt` contains a sequence of at most 10⁶ triplets of natural numbers in [1,10²], each "
                      "triplet being the side lengths of a triangle. Each triplet is on its own line, its numbers separated by a "
                      "space. In a right triangle, the square of the hypotenuse equals the sum of the squares of the two legs.\n\n"
                      "Print on the screen the largest number of right triangles in the file that have the same hypotenuse. Design "
                      "an algorithm that is efficient in execution time.\n\nExample: if the file contains the numbers below, the "
                      "screen shows `3` (three right triangles with hypotenuse 25: two with legs 7 and 24, one with legs 15 and "
                      "20).\n\n```\n6 10 6\n7 24 25\n7 25 24\n25 14 13\n8 6 10\n15 20 25\n4 5 3\n```\n\na. Describe the algorithm "
                      "in natural language and justify its efficiency. (2p.)\nb. Write the corresponding C/C++ program. (8p.)"},
            ref=INC + "int main(){ ifstream f(\"bac.txt\"); int t[3],c[101]={0},best=0;\n"
                " while(f>>t[0]>>t[1]>>t[2]){ sort(t,t+3); if(t[0]*t[0]+t[1]*t[1]==t[2]*t[2]) best=max(best,++c[t[2]]); } cout<<best; }",
            examples=[("6 10 6\n7 24 25\n7 25 24\n25 14 13\n8 6 10\n15 20 25\n4 5 3\n", "3")],
            tests=["1 1 1\n2 3 4\n", "3 4 5\n", "5 3 4\n4 5 3\n6 8 10\n10 8 6\n10 6 8\n", "65 72 97\n97 72 65\n60 80 100\n"],
            gen=[("triangles", 1)],
            hint={"ro": "Pentru fiecare triplet, găsește latura cea mai mare (ipotenuza posibilă) și verifică a²+b²=c². Ține un "
                        "vector de frecvență `nr[101]` indexat după ipotenuză — nu trebuie să păstrezi tripletele.",
                  "en": "For each triplet, find the largest side (the possible hypotenuse) and check a²+b²=c². Keep a frequency array "
                        "`nr[101]` indexed by the hypotenuse — you don't need to keep the triplets."}),
    },
    # ------------------------------------------------------------------ 2024 iulie
    "informatica/09_2024_iulie": {
        "III.1": dict(
            mode="function", func="majImp", params=2,
            problem={
                "ro": "Un număr natural se numește **major impar** dacă suma divizorilor săi proprii impari este strict mai mare "
                      "decât suma divizorilor săi proprii pari. Divizorii proprii ai unui număr sunt divizorii săi naturali diferiți "
                      "de 1 și de el însuși. Exemplu: 18 este număr major impar (divizorii săi proprii pari sunt 2, 6, cei impari 3, "
                      "9, iar 3+9>2+6).\n\nSubprogramul `majImp` are doi parametri, `a` și `b`, prin care primește câte un număr "
                      "natural (2≤a≤b≤10⁴). Subprogramul returnează cel mai mic număr major impar din intervalul [a,b], sau valoarea "
                      "0, dacă în interval nu există un astfel de număr. Scrieţi în C/C++ definiţia completă a subprogramului.\n\n"
                      "Exemplu: dacă a=16, b=30, atunci subprogramul returnează 18.",
                "en": "A natural number is called **odd-major** if the sum of its odd proper divisors is strictly greater than the "
                      "sum of its even proper divisors. The proper divisors of a number are its natural divisors other than 1 and "
                      "itself. Example: 18 is odd-major (its even proper divisors are 2, 6, its odd ones 3, 9, and 3+9>2+6).\n\nThe "
                      "subprogram `majImp` has two parameters, `a` and `b`, two natural numbers (2≤a≤b≤10⁴). It returns the "
                      "smallest odd-major number in [a,b], or 0 if there is none. Write the complete definition of the subprogram "
                      "in C/C++.\n\nExample: if a=16, b=30, the subprogram returns 18."},
            ref="int majImp(int a,int b){ for(int x=a;x<=b;x++){ int si=0,sp=0; for(int d=2;d<x;d++) if(x%d==0){ if(d%2) si+=d; else sp+=d; }\n"
                " if(si>sp) return x; } return 0; }",
            harness="int main(){ long long a,b; while(cin>>a>>b) cout<<majImp(a,b)<<'\\n'; return 0; }",
            examples=[("16 30", "18")],
            tests=["2 5\n", "2 7\n", "9 9\n", "10000 10000\n", "2 3\n4 4\n", "7 8\n100 120\n"],
            hint={"ro": "Pentru fiecare x de la a la b, aduni separat divizorii impari și pe cei pari dintre 2 și x−1. Primul x la "
                        "care suma impară e mai mare îl returnezi imediat; dacă nu există, la final returnezi 0.",
                  "en": "For each x from a to b, add up separately its odd and its even divisors between 2 and x−1. Return the first x "
                        "where the odd sum is larger straight away; if there is none, return 0 at the end."}),
        "III.2": dict(
            data="string",
            problem={
                "ro": "Într-un text, de cel mult 100 de caractere, cuvintele sunt formate din litere ale alfabetului englez și sunt "
                      "separate prin câte un spațiu. Textul are cel puțin două cuvinte.\n\nScrieți un program C/C++ care citește de "
                      "la tastatură un text de tipul precizat mai sus și afișează pe ecran mesajul `DA` și un număr natural n, "
                      "separate printr-un spațiu, dacă toate cuvintele din text au câte n litere, sau mesajul `NU` în cazul în care "
                      "nu toate cuvintele au același număr de litere.\n\nExemplu: dacă textul citit este `Ana are cel mai bun mar` "
                      "se afișează pe ecran `DA 3`, iar dacă textul citit este `Ana are cel mai dulce mar` se afișează pe ecran `NU`",
                "en": "In a text of at most 100 characters, the words are made of English letters and are separated by one space. "
                      "The text has at least two words.\n\nWrite a C/C++ program that reads such a text from the keyboard and prints "
                      "the message `DA` and a natural number n, separated by a space, if all the words have n letters, or the "
                      "message `NU` if not all words have the same number of letters.\n\nExample: if the text is "
                      "`Ana are cel mai bun mar` the screen shows `DA 3`, and if it is `Ana are cel mai dulce mar` the screen "
                      "shows `NU`"},
            ref=INC + "int main(){ string s,w; getline(cin,s); stringstream in(s); int n=-1; bool ok=true;\n"
                " while(in>>w){ if(n==-1) n=w.size(); else if((int)w.size()!=n) ok=false; } if(ok) cout<<\"DA \"<<n; else cout<<\"NU\"; }",
            examples=[("Ana are cel mai bun mar\n", "DA 3"), ("Ana are cel mai dulce mar\n", "NU")],
            tests=["ab cd\n", "a bb\n", "Informatica Informatica\n", "BAC bac Bac\n", "x y z\n", "unu doi trei\n"],
            hint={"ro": "Ia lungimea primului cuvânt ca reper, apoi compară fiecare cuvânt cu ea. Cu `strtok` obții cuvintele, "
                        "cu `strlen` lungimea fiecăruia.",
                  "en": "Take the length of the first word as the reference, then compare every word with it. `strtok` gives the "
                        "words, `strlen` the length of each."}),
        "III.3": dict(
            infile="bac.txt", unique="ladder",
            problem={
                "ro": "De-a lungul unui traseu montan este utilizată o succesiune de marcaje turistice, care trebuie urmate în acea "
                      "ordine. Pentru fiecare marcaj se cunoaște cota (înălțimea, măsurată în metri) la care este plasat. Numim "
                      "**scară** într-un traseu o secvență de marcaje aflate pe poziții consecutive în cadrul traseului, care au "
                      "drept cote numere consecutive, ordonate strict crescător. O scară este formată din cel puțin două marcaje, iar "
                      "lungimea acesteia este egală cu numărul de marcaje care o compun.\n\nFișierul `bac.txt` conține un șir de cel "
                      "mult 10⁶ numere naturale din intervalul [10,10⁴], separate prin câte un spațiu, reprezentând cotele marcajelor "
                      "turistice din cadrul unui traseu, în ordinea în care se succed în acesta. Se cere să se afișeze pe ecran, "
                      "separate prin câte un spațiu, în ordine strict crescătoare, cotele corespunzătoare marcajelor unei scări de "
                      "lungime maximă pe acest traseu. Dacă în cadrul traseului există mai multe astfel de scări, se afișează doar "
                      "cotele corespunzătoare marcajelor uneia dintre ele, iar dacă nu există nicio scară, pe ecran se afișează "
                      "mesajul `nu exista`. Proiectați un algoritm eficient din punctul de vedere al timpului de executare și al "
                      "spațiului de memorie utilizat.\n\nExemplu: dacă fișierul conține numerele\n"
                      "`500 600 601 405 569 570 700 701 625 626 627 520`\natunci pe ecran se afișează `625 626 627`\n\na. Descrieți "
                      "în limbaj natural algoritmul proiectat, justificând eficiența acestuia. (2p.)\nb. Scrieți programul C/C++ "
                      "corespunzător algoritmului proiectat. (8p.)\n\n(La testele de aici, scara de lungime maximă e unică.)",
                "en": "Along a mountain trail there is a sequence of markers, to be followed in that order. For each marker its "
                      "altitude (in metres) is known. A **ladder** is a run of markers on consecutive positions of the trail whose "
                      "altitudes are consecutive numbers, in strictly increasing order. A ladder has at least two markers; its "
                      "length is the number of its markers.\n\nThe file `bac.txt` contains a sequence of at most 10⁶ natural numbers "
                      "in [10,10⁴], separated by spaces, the altitudes of the markers in trail order. Print on the screen, separated "
                      "by spaces, in increasing order, the altitudes of a longest ladder. If there are several, print only one of "
                      "them; if there is no ladder, print the message `nu exista`. Design an algorithm that is efficient in "
                      "execution time and memory used.\n\nExample: if the file contains\n"
                      "`500 600 601 405 569 570 700 701 625 626 627 520`\nthe screen shows `625 626 627`\n\na. Describe the "
                      "algorithm in natural language and justify its efficiency. (2p.)\nb. Write the corresponding C/C++ program. "
                      "(8p.)\n\n(In the tests here, the longest ladder is unique.)"},
            ref=INC + "int main(){ ifstream f(\"bac.txt\"); long long x,prev=-5,len=0,best=0,bend=0;\n"
                " while(f>>x){ if(x==prev+1) len++; else len=1; if(len>best){ best=len; bend=x; } prev=x; }\n"
                " if(best<2) cout<<\"nu exista\"; else for(long long v=bend-best+1;v<=bend;v++) cout<<v<<' '; }",
            examples=[("500 600 601 405 569 570 700 701 625 626 627 520\n", "625 626 627")],
            tests=["10 12 14 13\n", "10 11 12 13\n", "50 40 41 42 43 30 31\n", "100 200 300 301\n", "20 21 21 22 23 24 10\n"],
            gen=[("ladder", 1)],
            hint={"ro": "Citind numerele pe rând, ține lungimea scării curente: dacă x = anterior + 1, crește; altfel pornește din "
                        "nou de la 1. Păstrează cea mai mare lungime și cota cu care se termină — din ele poți afișa toată scara, "
                        "fără tablou.",
                  "en": "Reading the numbers one by one, keep the length of the current ladder: if x = previous + 1 it grows, otherwise "
                        "it starts again at 1. Keep the longest length and the altitude it ends with — from these you can print the "
                        "whole ladder, with no array."}),
    },
    # ------------------------------------------------------------------ 2024 august
    "informatica/10_2024_august": {
        "III.1": dict(
            mode="function", func="moderat", params=1,
            problem={
                "ro": "Un număr natural nenul, n, se numește **moderat** dacă este egal cu produsul a două numere prime, iar acestea "
                      "sunt consecutive în șirul numerelor prime (2, 3, 5, 7, 11, 13, 17...).\n\nSubprogramul `moderat` are un singur "
                      "parametru, `n`, prin care primește un număr natural (n∈[1,10⁵]). Subprogramul returnează valoarea 1, dacă n "
                      "este un număr moderat, sau valoarea 0, în caz contrar. Scrieți definiția completă a subprogramului.\n\n"
                      "Exemplu: dacă n=35, subprogramul returnează 1 (35=5·7), iar dacă n=18 sau n=55 sau n=4, subprogramul "
                      "returnează 0.",
                "en": "A nonzero natural number n is called **moderate** if it is the product of two prime numbers that are "
                      "consecutive in the sequence of primes (2, 3, 5, 7, 11, 13, 17...).\n\nThe subprogram `moderat` has a single "
                      "parameter, `n`, a natural number (n∈[1,10⁵]). It returns 1 if n is moderate, or 0 otherwise. Write the "
                      "complete definition of the subprogram.\n\nExample: if n=35, the subprogram returns 1 (35=5·7), and if n=18 "
                      "or n=55 or n=4, it returns 0."},
            ref="int prim(int x){ if(x<2) return 0; for(int d=2;d*d<=x;d++) if(x%d==0) return 0; return 1; }\n"
                "int moderat(int n){ int p=2; while(p*p<=n && n%p) p++; if(p*p>n) return 0; int q=n/p; if(q==p||!prim(q)) return 0;\n"
                " for(int k=p+1;k<q;k++) if(prim(k)) return 0; return 1; }",
            harness="int main(){ long long n; while(cin>>n) cout<<moderat(n)<<'\\n'; return 0; }",
            examples=[("35\n18\n55\n4\n", "1 0 0 0")],
            tests=["6\n15\n", "1\n2\n", "9\n77\n", "323\n9797\n", "99221\n100000\n", "143\n221\n391\n"],
            hint={"ro": "Găsește cel mai mic divizor p > 1 al lui n (e prim). Atunci q = n/p trebuie să fie prim, diferit de p, și "
                        "între p și q să nu mai existe niciun număr prim.",
                  "en": "Find the smallest divisor p > 1 of n (it is prime). Then q = n/p must be prime, different from p, and there "
                        "must be no prime between p and q."}),
        "III.2": dict(
            data="array2d",
            problem={
                "ro": "O grădină este împărţită în parcele pătrate identice, dispuse pe rânduri succesive. Toate parcelele de pe un "
                      "rând conțin același tip de plante (doar flori sau doar gazon) și oricare două rânduri alăturate conțin tipuri "
                      "diferite de plante, pe primul rând fiind gazon. Pentru fiecare parcelă se memorează înălţimea acesteia, egală "
                      "cu înălțimea medie a plantelor conținute, exprimată în decimetri. Pentru a pune în valoare florile, fiecare "
                      "parcelă cu flori trebuie să fie mai înaltă cu cel puțin un decimetru decât oricare dintre parcelele cu gazon "
                      "de pe rândul vecin anterior. S-a hotărât tunderea parcelelor cu gazon prea înalte, astfel încât ele să fie "
                      "aduse la înălțimea maximă permisă.\n\nScrieți un program C/C++ care citește de la tastatură două numere "
                      "naturale din intervalul [2,10²], m și n, apoi elementele unui tablou bidimensional cu m linii şi n coloane, "
                      "numere naturale din intervalul [2,10], reprezentând înălţimile parcelelor, rând după rând, și pe fiecare rând "
                      "de la stânga la dreapta. Programul modifică apoi tabloul în memorie corespunzător situației terenului după "
                      "tunderea gazonului și afişează pe ecran tabloul obținut, fiecare linie a tabloului pe câte o linie a ecranului, "
                      "elementele de pe aceeași linie fiind separate prin câte un spațiu.\n\nExemplu: pentru m=4, n=6 și tabloul\n"
                      "```\n6 2 3 7 9 4\n7 8 5 9 8 5\n8 7 2 6 2 9\n7 2 5 9 3 8\n```\nse obține tabloul\n```\n4 2 3 4 4 4\n"
                      "7 8 5 9 8 5\n1 1 1 1 1 1\n7 2 5 9 3 8\n```",
                "en": "A garden is split into identical square plots, on successive rows. All plots of a row have the same kind of "
                      "plants (only flowers or only grass), any two neighbouring rows have different kinds, and the first row is "
                      "grass. For each plot its height is stored: the average height of its plants, in decimetres. To show off the "
                      "flowers, every flower plot must be at least one decimetre taller than any grass plot on the row just before "
                      "it. The grass plots that are too tall are cut down to the largest allowed height.\n\nWrite a C/C++ program "
                      "that reads from the keyboard two natural numbers in [2,10²], m and n, then the elements of an array with m "
                      "rows and n columns, natural numbers in [2,10], the heights of the plots, row by row, each row from left to "
                      "right. The program changes the array in memory to match the garden after the grass is cut, and prints it, "
                      "each row on its own line, its elements separated by a space.\n\nExample: for m=4, n=6 and the array\n```\n"
                      "6 2 3 7 9 4\n7 8 5 9 8 5\n8 7 2 6 2 9\n7 2 5 9 3 8\n```\nwe get the array\n```\n4 2 3 4 4 4\n7 8 5 9 8 5\n"
                      "1 1 1 1 1 1\n7 2 5 9 3 8\n```"},
            ref=INC + "int main(){ int m,n,a[101][101]; cin>>m>>n; for(int i=0;i<m;i++) for(int j=0;j<n;j++) cin>>a[i][j];\n"
                " for(int i=1;i<m;i+=2){ int mn=11; for(int j=0;j<n;j++) mn=min(mn,a[i][j]); for(int j=0;j<n;j++) if(a[i-1][j]>mn-1) a[i-1][j]=mn-1; }\n"
                " for(int i=0;i<m;i++){ for(int j=0;j<n;j++) cout<<a[i][j]<<' '; cout<<'\\n'; } }",
            examples=[("4 6\n6 2 3 7 9 4\n7 8 5 9 8 5\n8 7 2 6 2 9\n7 2 5 9 3 8\n", "4 2 3 4 4 4\n7 8 5 9 8 5\n1 1 1 1 1 1\n7 2 5 9 3 8")],
            tests=["2 2\n10 2\n3 9\n", "3 3\n9 9 9\n10 10 10\n9 9 9\n", "2 3\n2 2 2\n10 10 10\n", _matrix(101, 5, 7, 2, 10),
                   _matrix(102, 100, 100, 2, 10), _matrix(103, 2, 100, 2, 10)],
            hint={"ro": "Rândurile cu flori sunt cele cu indice impar (1, 3, 5, ... dacă numeri de la 0). Pentru fiecare astfel de "
                        "rând i, află minimul mn al rândului, apoi pe rândul de gazon i−1 orice valoare mai mare decât mn−1 devine mn−1.",
                  "en": "The flower rows are the ones with an odd index (1, 3, 5, ... counting from 0). For each such row i, find its "
                        "minimum mn, then on the grass row i−1 every value larger than mn−1 becomes mn−1."}),
        "III.3": dict(
            outfile="bac.txt", no_array=True,
            problem={
                "ro": "Șirul 0, 0, 1, 4, 13, 38, 105, 280, 729 ... este definit astfel: f₁=f₂=0, f₃=1, fₙ=4·fₙ₋₁-3·fₙ₋₂-2·fₙ₋₃ "
                      "(unde n este un număr natural n≥4).\n\nSe citesc de la tastatură trei numere naturale x, y și z "
                      "(x≤y<z≤10⁹), valorile a trei termeni aflați pe poziții consecutive în şirul dat, şi se cere să se scrie în "
                      "fişierul `bac.txt`, în ordine descrescătoare, separați prin câte un spațiu, toţi termenii şirului care sunt "
                      "mai mici sau egali cu z. Proiectați un algoritm eficient din punctul de vedere al timpului de executare și al "
                      "spațiului de memorie utilizat.\n\nExemplu: dacă se citesc numerele 38 105 280, fişierul conţine numerele "
                      "`280 105 38 13 4 1 0 0`\n\na. Descrieți în limbaj natural algoritmul proiectat, justificând eficiența "
                      "acestuia. (2p.)\nb. Scrieți programul C/C++ corespunzător algoritmului proiectat. (8p.)",
                "en": "The sequence 0, 0, 1, 4, 13, 38, 105, 280, 729 ... is defined as: f₁=f₂=0, f₃=1, fₙ=4·fₙ₋₁-3·fₙ₋₂-2·fₙ₋₃ "
                      "(for natural n≥4).\n\nThree natural numbers x, y and z (x≤y<z≤10⁹) are read from the keyboard: three terms on "
                      "consecutive positions of the sequence. Write into the file `bac.txt`, in decreasing order, separated by "
                      "spaces, all the terms of the sequence that are less than or equal to z. Design an algorithm that is efficient "
                      "in execution time and memory used.\n\nExample: if 38 105 280 are read, the file contains "
                      "`280 105 38 13 4 1 0 0`\n\na. Describe the algorithm in natural language and justify its efficiency. (2p.)\n"
                      "b. Write the corresponding C/C++ program. (8p.)"},
            ref=INC + "int main(){ long long x,y,z; cin>>x>>y>>z; ofstream g(\"bac.txt\"); g<<z<<' '<<y<<' '<<x;\n"
                " while(!(x==0&&y==0)){ long long w=(4*y-3*x-z)/2; g<<' '<<w; z=y; y=x; x=w; } }",
            examples=[("38 105 280", "280 105 38 13 4 1 0 0")],
            tests=["0 0 1\n", "0 1 4\n", "1 4 13\n", "105 280 729\n", " ".join(map(str, S10[-3:])) + "\n",
                   " ".join(map(str, S10[-6:-3])) + "\n"],
            hint={"ro": "Din formulă: fₙ₋₃ = (4·fₙ₋₁ − 3·fₙ₋₂ − fₙ) / 2. Pornind de la x, y, z mergi înapoi, scrii fiecare termen nou "
                        "în fișier și te oprești când ajungi la 0, 0 — fără tablou.",
                  "en": "From the formula: fₙ₋₃ = (4·fₙ₋₁ − 3·fₙ₋₂ − fₙ) / 2. Starting from x, y, z go backwards, write each new term "
                        "into the file and stop when you reach 0, 0 — no array."}),
    },
}


# ---------------------------------------------------------------------------------------------
# What the student sees after "Show the official barem": a model solution in the usual BAC style
# (iostream/fstream/cstring, char arrays, strtok), checked on all the tests like the reference.
# Items not listed here show their reference solution (it is already in that style).
MODELS = {
    ("informatica/11_2027_model", "III.2"): """#include <iostream>
#include <cstring>
using namespace std;
int main(){ char s[201],*p; int k=0,l,np; cin.getline(s,201); p=strtok(s," ");
 while(p!=NULL){ l=0; np=0;
   for(int i=0;p[i]!='\\0';i++){ if(p[i]>='a'&&p[i]<='z') l++; else if(strchr("()[]{}",p[i])!=NULL) np++; }
   if(l>0&&l==np) k++; p=strtok(NULL," "); }
 cout<<k; return 0; }""",
    ("informatica/11_2027_model", "III.3"): """#include <iostream>
#include <fstream>
using namespace std;
int p[100],nr[100];
int main(){ ifstream f("bac.txt"); int x,i,pct,em=10;
 while(f>>x){ i=x%100; if(x/100>99) pct=(x/100)%100; else pct=(x/100)%10; p[i]=p[i]+pct; if(pct==99) nr[i]=nr[i]+1; }
 for(i=11;i<=99;i++) if(p[i]>p[em]||(p[i]==p[em]&&nr[i]>nr[em])) em=i;
 cout<<em; return 0; }""",
    ("informatica/01_2026_iunie", "III.2"): """#include <iostream>
#include <cstring>
using namespace std;
int vocala(char c){ return strchr("aeiou",c)!=NULL; }
int main(){ char s[101]; int ok=1; cin>>s;
 for(int i=1;s[i]!='\\0';i++) if(vocala(s[i])==vocala(s[i-1])) ok=0;
 if(ok) cout<<"alterneaza"; else cout<<"nu alterneaza"; return 0; }""",
    ("informatica/03_2026_august", "III.2"): """#include <iostream>
#include <cstring>
using namespace std;
int main(){ char s[201],*p,nume[21],best[21]=""; int v,bv=10; cin.getline(s,201); p=strtok(s," ");
 while(p!=NULL){ strcpy(nume,p); p=strtok(NULL," "); v=p[0]-'0';
   if(v<bv||(v==bv&&strcmp(nume,best)<0)){ strcpy(best,nume); bv=v; } p=strtok(NULL," "); }
 cout<<best; return 0; }""",
    ("informatica/04_2026_speciala", "III.2"): """#include <iostream>
using namespace std;
int main(){ int m,n,a[51][51],k,t,aux; cin>>m>>n;
 for(int i=0;i<m;i++) for(int j=0;j<n;j++) cin>>a[i][j];
 for(int j=0;j<n;j++){ k=0; for(int i=1;i<m;i++) if(a[i][j]<a[k][j]) k=i;
   if(a[k][j]%2==0) t=0; else t=m-1; aux=a[k][j]; a[k][j]=a[t][j]; a[t][j]=aux; }
 for(int i=0;i<m;i++){ for(int j=0;j<n;j++) cout<<a[i][j]<<' '; cout<<'\\n'; } return 0; }""",
    ("informatica/05_2025_iunie", "III.2"): """#include <iostream>
#include <cstring>
using namespace std;
int main(){ char s[201],r[202]="",*p,aux; int n,gasit=0; cin.getline(s,201); p=strtok(s," ");
 while(p!=NULL){ n=strlen(p);
   if(n%2==0){ gasit=1; for(int i=0;i<n/2;i++){ aux=p[i]; p[i]=p[i+n/2]; p[i+n/2]=aux; } }
   if(r[0]!='\\0') strcat(r," "); strcat(r,p); p=strtok(NULL," "); }
 if(gasit) cout<<r; else cout<<"nu exista"; return 0; }""",
    ("informatica/05_2025_iunie", "III.3"): """#include <iostream>
#include <fstream>
using namespace std;
int main(){ ifstream f("bac.in"); int h1,h2,c1,c2,v1,v2,nrCrt=0,nr=0,ultim=0; f>>h1>>h2;
 while(f>>c1>>c2){ nrCrt++; if(c1>h1) v1=c1; else v1=h1; if(c2<h2) v2=c2; else v2=h2;
   if(v2-v1>=1){ nr++; ultim=nrCrt; } }
 cout<<nr<<' '<<ultim; return 0; }""",
    ("informatica/06_2025_iunie_rezerva", "III.2"): """#include <iostream>
using namespace std;
int main(){ int nr,np,a[51][51],t=0; cin>>nr>>np;
 for(int i=0;i<nr;i++) for(int j=0;j<np;j++) cin>>a[i][j];
 for(int j=0;j+2<np;j++){ if(a[0][j]==0&&a[0][j+1]==0&&a[0][j+2]==0) t++;
   if(a[nr-1][j]==0&&a[nr-1][j+1]==0&&a[nr-1][j+2]==0) t++; }
 cout<<t; return 0; }""",
    ("informatica/06_2025_iunie_rezerva", "III.3"): """#include <iostream>
#include <fstream>
using namespace std;
int v[10000];
int main(){ ifstream f("bac.in"); int x,y,min1=0,min2=0,mx=0;
 while(f>>x){ y=0; while(x!=0){ y=y*10+x%10; x=x/10; } v[y]=1; }
 for(int i=1000;i<=9999;i++) if(v[i]){ if(min1==0) min1=i; else if(min2==0) min2=i; mx=i; }
 if(min2==0||mx==min2) cout<<"nu exista"; else cout<<min1<<' '<<mx<<' '<<min2; return 0; }""",
    ("informatica/07_2025_august", "III.2"): """#include <iostream>
using namespace std;
int a[101][101];
int main(){ int m,n,mi=0,mj=0,v; cin>>m>>n;
 for(int i=0;i<m;i++) for(int j=0;j<n;j++){ cin>>a[i][j]; if(a[i][j]<a[mi][mj]){ mi=i; mj=j; } }
 v=a[m-1][n-1]; for(int i=0;i<m;i++) a[i][mj]=v;
 for(int i=0;i<m;i++){ for(int j=0;j<n;j++) cout<<a[i][j]<<' '; cout<<'\\n'; } return 0; }""",
    ("informatica/07_2025_august", "III.3"): """#include <iostream>
#include <fstream>
using namespace std;
int main(){ ifstream f("bac.in"); int minZ,minP,x,zi=0,prima=0,ultima=0,stoc=0,gasit=0; f>>minZ>>minP;
 while(f>>x){ zi++;
   if(x>=minZ){ if(stoc==0) prima=zi; ultima=zi; stoc=stoc+x; }
   else { if(stoc>=minP&&ultima-prima>=1){ cout<<prima<<' '<<ultima<<' '<<stoc<<'\\n'; gasit=1; } stoc=0; } }
 if(stoc>=minP&&ultima-prima>=1){ cout<<prima<<' '<<ultima<<' '<<stoc<<'\\n'; gasit=1; }
 if(!gasit) cout<<"nu exista"; return 0; }""",
    ("informatica/08_2025_speciala", "III.2"): """#include <iostream>
#include <cstring>
using namespace std;
int main(){ char s[101],r[301]="",*p; cin.getline(s,101); p=strtok(s," ");
 while(p!=NULL){ if(r[0]!='\\0') strcat(r," - "); strcat(r,p); p=strtok(NULL," "); }
 strcpy(s,r); cout<<s; return 0; }""",
    ("informatica/08_2025_speciala", "III.3"): """#include <iostream>
#include <fstream>
using namespace std;
int v[101];
int main(){ ifstream f("bac.txt"); int a,b,c,aux,mx=0;
 while(f>>a>>b>>c){ if(a>c){ aux=a; a=c; c=aux; } if(b>c){ aux=b; b=c; c=aux; }
   if(a*a+b*b==c*c){ v[c]++; if(v[c]>mx) mx=v[c]; } }
 cout<<mx; return 0; }""",
    ("informatica/09_2024_iulie", "III.2"): """#include <iostream>
#include <cstring>
using namespace std;
int main(){ char s[101],*p; int n=-1,ok=1; cin.getline(s,101); p=strtok(s," ");
 while(p!=NULL){ if(n==-1) n=strlen(p); else if((int)strlen(p)!=n) ok=0; p=strtok(NULL," "); }
 if(ok) cout<<"DA "<<n; else cout<<"NU"; return 0; }""",
    ("informatica/10_2024_august", "III.2"): """#include <iostream>
using namespace std;
int main(){ int m,n,a[101][101],mn; cin>>m>>n;
 for(int i=0;i<m;i++) for(int j=0;j<n;j++) cin>>a[i][j];
 for(int i=1;i<m;i+=2){ mn=a[i][0]; for(int j=1;j<n;j++) if(a[i][j]<mn) mn=a[i][j];
   for(int j=0;j<n;j++) if(a[i-1][j]>mn-1) a[i-1][j]=mn-1; }
 for(int i=0;i<m;i++){ for(int j=0;j<n;j++) cout<<a[i][j]<<' '; cout<<'\\n'; } return 0; }""",
}


def model_source(session: str, key: str, ref: str) -> str:
    """The model solution: ours in BAC style, or the reference with plain includes instead of bits/stdc++."""
    if (session, key) in MODELS:
        return MODELS[(session, key)]
    if not ref.startswith(INC):
        return ref
    body = ref[len(INC):]
    inc = "#include <iostream>\n"
    if "fstream" in body:
        inc += "#include <fstream>\n"
    if any(w in body for w in ("strlen", "strchr", "strcpy", "strtok")):
        inc += "#include <cstring>\n"
    return inc + "using namespace std;\n" + body


# The idea of the solution of III.3 as the official barem gives it ("O soluție posibilă ..."), and in English.
OFFICIAL_IDEA = {
    "informatica/11_2027_model": (
        "O soluție posibilă utilizează doi vectori de frecvență, p și nr, unde p_i memorează punctajul total obținut de echipa i, "
        "iar nr_i memorează numărul de probleme pentru care echipa i a primit 99 de puncte. Pe măsura citirii datelor din fișier se "
        "completează corespunzător cei doi vectori: pentru fiecare valoare x citită, se determină indicativul echipei i=x%100, "
        "punctajul obținut pentru problema curentă pct=(x/100)%100 (dacă x/100>99) sau pct=(x/100)%10 (dacă x/100<100), apoi se "
        "actualizează punctajul total al echipei i (p_i←p_i+pct), precum și, după caz, numărul de probleme de punctaj 99 (dacă "
        "pct=99, atunci nr_i←nr_i+1). După citirea tuturor datelor se parcurge vectorul p, de la stânga la dreapta, pentru "
        "determinarea echipei cerute (em), actualizându-se, după caz, echipa em (dacă p_i>p_em, respectiv dacă p_i=p_em și nr_i>nr_em).",
        "A possible solution uses two frequency arrays, p and nr: p_i is the total score of team i and nr_i the number of problems "
        "for which team i got 99 points. While reading the file both arrays are filled: for each value x read, the team code is "
        "i=x%100 and the score of the current problem is pct=(x/100)%100 (if x/100>99) or pct=(x/100)%10 (if x/100<100); then the "
        "total of team i grows (p_i←p_i+pct) and, if pct=99, so does the number of 99s (nr_i←nr_i+1). After reading all the data, "
        "the array p is gone through from left to right to find the team asked (em), changing em when p_i>p_em, or when p_i=p_em "
        "and nr_i>nr_em."),
    "informatica/01_2026_iunie": (
        "O soluţie posibilă determină, pe măsura citirii datelor, cele două numere cerute (ns și ng), și memorează poziția în "
        "clasamentul ultimului concurs de șah (ups, inițializată cu -1), respectiv de go (upg, inițializată cu -1); la fiecare pas se "
        "citesc câte două valori, p și c, și după caz, se incrementează ns (dacă c=1 și p<ups) și ng (dacă c=2 și p<upg) și se "
        "actualizează ups (dacă c=1) și upg (dacă c=2).",
        "A possible solution finds the two numbers (ns and ng) while reading the data, and remembers the ranking position of the last "
        "chess competition (ups, starting at -1) and of the last go competition (upg, starting at -1); at each step it reads two values, "
        "p and c, increments ns (if c=1 and p<ups) or ng (if c=2 and p<upg), and updates ups (if c=1) or upg (if c=2)."),
    "informatica/02_2026_iunie_rezerva": (
        "O soluție posibilă scrie valoarea x și o actualizează la [x/2]·3-1, doar dacă aceasta este pară, apoi, la fiecare pas scrie "
        "câte o pereche de termeni, x și [(x+1)/3], și actualizează valoarea lui x la [(x-1)/2]. Generarea se repetă cât timp x≥2.",
        "A possible solution writes the value x and changes it to [x/2]·3-1, only if x is even; then at each step it writes a pair of "
        "terms, x and [(x+1)/3], and changes x to [(x-1)/2]. This repeats while x≥2."),
    "informatica/03_2026_august": (
        "O soluție posibilă determină, pe măsura citirii din fișier, poziția curentă (pcrt), pozițiile ultimilor trei termeni nuli "
        "(p1, p2, p3, inițializate cu 0), precum și pozițiile termenilor nuli care permit identificarea secvenței de lungime maximă "
        "(p1m, p2m, p3m). La fiecare apariție a unei valori nule se actualizează p1, p2 și p3 și, după caz, p1m, p2m și p3m (dacă "
        "p3-p1>p3m-p1m). La final se afișează p2m-p1m-1 valori 1, urmate de un 0, apoi de alte p3m-p2m-1 valori 1.",
        "A possible solution keeps, while reading the file, the current position (pcrt), the positions of the last three zeros (p1, p2, "
        "p3, starting at 0), and the positions of the zeros that mark the longest message (p1m, p2m, p3m). At every zero it updates p1, "
        "p2, p3 and, if p3-p1>p3m-p1m, also p1m, p2m, p3m. At the end it prints p2m-p1m-1 ones, then a 0, then p3m-p2m-1 ones."),
    "informatica/04_2026_speciala": (
        "O soluţie posibilă utilizează trei valori corespunzătoare ultimelor trei numere din șir (x, y, z), care se actualizează la "
        "fiecare pas; inițial se afișează, în ordinea cerută, valorile date, apoi la fiecare pas se determină valoarea curentă (x) pe "
        "baza valorilor ultimelor două numere afișate (x=[(3·y-z)/2]), procedeu care se încheie după ce s-a afișat valoarea 0.",
        "A possible solution uses three values for the last three numbers of the sequence (x, y, z), updated at each step; first it "
        "writes the given values in the required order, then at each step it computes the current value (x) from the last two values "
        "written (x=[(3·y-z)/2]), and stops after writing 0."),
    "informatica/05_2025_iunie": (
        "O soluţie posibilă citește prima pereche din fișier (h1, h2), apoi, pe măsura citirii celorlalte perechi, se incrementează "
        "numărul de ordine al muzeului (nrCrt) și se calculează intersecția [v1,v2] dintre intervalul [h1,h2] și intervalul curent "
        "[crt1,crt2], unde v1=max(h1,crt1) și v2=min(h2,crt2); dacă intersecția permite cel puțin o oră de vizită (v1<v2) se "
        "incrementează contorul cerut (nrVizitate) și se actualizează numărul de ordine al muzeului cerut (ultim=nrCrt).",
        "A possible solution reads the first pair (h1, h2), then, while reading the other pairs, increments the museum number (nrCrt) "
        "and computes the intersection [v1,v2] of [h1,h2] with the current interval [crt1,crt2], where v1=max(h1,crt1) and "
        "v2=min(h2,crt2); if it allows at least one hour (v1<v2), it increments the counter (nrVizitate) and sets ultim=nrCrt."),
    "informatica/06_2025_iunie_rezerva": (
        "O soluţie posibilă determină, pe măsura citirii datelor din fișier, cele mai mici două valori, respectiv cea mai mare valoare "
        "dintre cele distincte, obținute după inversarea cifrelor (min1, min2 și max, min1<min2<max). Pentru fiecare valoare x citită "
        "se determină valoarea obținută prin inversarea ordinii cifrelor (y); dacă y<min1, se actualizează atât min2, cât și min1, "
        "altfel, dacă y>min1 și y<min2, se actualizează min2, iar altfel dacă y>max și y>min2 se actualizează max.",
        "A possible solution finds, while reading the file, the two smallest and the largest distinct values obtained by reversing the "
        "digits (min1, min2 and max, min1<min2<max). For each value x it computes its reverse y; if y<min1 it updates min2 and min1, "
        "else if min1<y<min2 it updates min2, else if y>max and y>min2 it updates max."),
    "informatica/07_2025_august": (
        "O soluţie posibilă citește primele două valori din fișier (minZ și minP), apoi, pe măsura citirii stocurilor zilnice, se "
        "incrementează numărul zilei curente (ziCrt), iar dacă stocul curent (x) corespunde unei zile validate (x≥minZ), se "
        "actualizează prima zi (prima=ziCrt, doar dacă stocCrt=0), ultima zi (ultima=ziCrt) și stocul total (stocCrt=stocCrt+x). Dacă "
        "ziua nu este validată sau s-a încheiat citirea, se afișează tripletul (prima, ultima, stocCrt), dacă stocCrt≥minP și "
        "ultima-prima≥1, apoi se reinițializează aceste trei valori cu 0.",
        "A possible solution reads minZ and minP, then, while reading the daily values, increments the current day (ziCrt); if the "
        "value x is a validated day (x≥minZ), it updates the first day (prima=ziCrt, only if stocCrt=0), the last day (ultima=ziCrt) "
        "and the total (stocCrt=stocCrt+x). When a day is not validated or the file ends, it prints (prima, ultima, stocCrt) if "
        "stocCrt≥minP and ultima-prima≥1, then resets the three values to 0."),
    "informatica/08_2025_speciala": (
        "O soluţie posibilă utilizează un vector de apariții v, în care vi este numărul de triunghiuri dreptunghice din fișier care au "
        "lungimea ipotenuzei egală cu i. Pentru fiecare triplet se identifică cea mai mare latură (i) și, dacă tripletul respectă "
        "proprietatea de triunghi dreptunghic, se incrementează vi. Numărul cerut este cea mai mare valoare din vectorul v.",
        "A possible solution uses a frequency array v, where v[i] is the number of right triangles in the file with hypotenuse i. For "
        "each triplet it finds the largest side (i) and, if the triplet is a right triangle, increments v[i]. The answer is the largest "
        "value in v."),
    "informatica/09_2024_iulie": (
        "O soluţie posibilă parcurge o dată fişierul, memorând pentru scara curentă și pentru cea căutată lungimea (lgCrt, respectiv "
        "lgMax, inițial 0) și ultimul termen (ultCrt, inițializat cu 0, respectiv ultMax); dacă x=ultCrt+1 se actualizează lgCrt, "
        "altfel lgCrt=1. La fiecare pas ultCrt=x și, după caz, lgMax și ultMax. Se afișează lgMax numere consecutive, primul fiind "
        "ultMax-lgMax+1. Mesajul se afișează dacă lgMax<2.",
        "A possible solution reads the file once, keeping for the current ladder and for the best one the length (lgCrt, lgMax, "
        "starting at 0) and the last term (ultCrt, starting at 0, and ultMax); if x=ultCrt+1, lgCrt grows, otherwise lgCrt=1. At each "
        "step ultCrt=x and, if needed, lgMax and ultMax are updated. It prints lgMax consecutive numbers starting with "
        "ultMax-lgMax+1, or the message if lgMax<2."),
    "informatica/10_2024_august": (
        "O soluție posibilă memorează ultimii trei termeni afișați, în ordine descrescătoare, z, y și x (z>y≥x) și determină termenul "
        "curent cu formula crt=[(4·y-3·x-z)/2]; inițial se afișează cei trei termeni citiți, apoi la fiecare pas se determină și se "
        "afișează termenul curent și se actualizează z, y și x; algoritmul se încheie după afișarea a două valori 0.",
        "A possible solution keeps the last three terms written, in decreasing order, z, y and x (z>y≥x), and computes the current term "
        "with crt=[(4·y-3·x-z)/2]; first it writes the three terms read, then at each step it computes and writes the current term and "
        "updates z, y and x; it stops after writing two zeros."),
}
