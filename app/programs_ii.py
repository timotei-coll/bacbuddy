"""Informatics II.3 items that ask for C/C++ code (a sequence or a structure), checked by the judge.

mode "snippet": the student writes only the sequence; we put it inside main(), after the variables the
                statement gives (pre) and before the lines that print what we check (post);
mode "global":  the student writes a definition (a struct and its variable); our main() uses it with the
                expressions from the statement.
Each test prints one aspect (one row of the matrix, one field of the struct...), so the tests passed
give the barem points per aspect. The outputs are made on the server by running the model solution.
"""
S = "informatica/"

ROWS5 = ["0", "1", "2", "3", "4"]


def _row(n, base=0):
    return ("{int bb_r; cin >> bb_r; for (int bb_c = %d; bb_c < %d; bb_c++) cout << a[bb_r][bb_c] << ' '; cout << '\\n';}"
            % (base, base + n))


MATRIX_RUBRIC = [
    ["expresie de accesare a unui element al tabloului", "an expression accessing an element of the array", 1, r"re:\ba\s*\[\s*i\s*\]\s*\[\s*j\s*\]"],
    ["valori ale elementelor atribuite conform cerinței (teste)", "values of the elements assigned as required (tests)", 4, "tests"],
    ["secvență completă, fără alte variabile, corectitudine globală", "complete sequence, no other variables, overall correctness", 1, "all_novars"],
]


def _struct_rubric(tag, ro_fields, en_fields):
    return [
        [f"definire a structurii, cu eticheta {tag}", f"definition of the structure, with the tag {tag}", 1, rf"re:\bstruct\s+{tag}\b"],
        [f"câmpurile cerute ({ro_fields}) (teste)", f"the fields asked ({en_fields}) (tests)", 3, "tests"],
        ["declarare a variabilei conform cerinței", "declaration of the variable as required", 1, "compiled"],
        ["corectitudine globală a secvenței", "overall correctness", 1, "all"],
    ]


ITEMS = {
    "01_2026_iunie": dict(
        mode="snippet", pre="int i, j, a[5][5] = {0};", post=_row(5), tests=ROWS5, max_assign=4, page=2,
        rubric=MATRIX_RUBRIC,
        problem={"ro": "Variabilele `i` şi `j` sunt de tip întreg, iar variabila `a` memorează un tablou bidimensional cu 5 linii "
                       "şi 5 coloane, numerotate de la 0 la 4, având iniţial toate elementele nule. Fără a utiliza alte variabile, "
                       "scrieți secvența C/C++ de mai jos, înlocuind punctele de suspensie cu instrucțiuni adecvate, dintre care "
                       "cel mult patru atribuiri, astfel încât, în urma executării secvenței obținute, tabloul memorat în "
                       "variabila `a` să aibă elementele de mai jos.\n\n```\nfor(i=0;i<5;i++)\n  for(j=0;j<5;j++)\n   ..................\n```\n\n"
                       "```\n0 9 10 19 20\n1 8 11 18 21\n2 7 12 17 22\n3 6 13 16 23\n4 5 14 15 24\n```",
                 "en": "The variables `i` and `j` are integers, and `a` stores a two-dimensional array with 5 rows and 5 columns, "
                       "numbered from 0 to 4, with all elements initially zero. Without using other variables, write the C/C++ "
                       "code below, replacing the dots with suitable instructions, of which at most four assignments, so that "
                       "after it runs the array `a` has the elements below.\n\n```\nfor(i=0;i<5;i++)\n  for(j=0;j<5;j++)\n   ..................\n```\n\n"
                       "```\n0 9 10 19 20\n1 8 11 18 21\n2 7 12 17 22\n3 6 13 16 23\n4 5 14 15 24\n```"},
        hint={"ro": "Pe coloanele pare valorile cresc în jos, pe cele impare scad. Coloana j începe de la 5·j.",
              "en": "On the even columns the values grow downwards, on the odd ones they fall. Column j starts at 5·j."},
        starter="for(i=0;i<5;i++)\n  for(j=0;j<5;j++)\n    ",
        model="for(i=0;i<5;i++)\n  for(j=0;j<5;j++)\n    if(j%2==0) a[i][j]=5*j+i;\n    else a[i][j]=5*j+4-i;\n"),
    "03_2026_august": dict(
        mode="snippet", pre="int i, j, a[6][6];\nfor (int bb_x = 0; bb_x < 6; bb_x++) for (int bb_y = 0; bb_y < 6; bb_y++) a[bb_x][bb_y] = -7;",
        post=_row(5, 1), tests=["1", "2", "3", "4", "5"], max_assign=3, page=2, rubric=MATRIX_RUBRIC,
        problem={"ro": "Variabilele `i` și `j` sunt de tip întreg, iar variabila `a` memorează un tablou bidimensional cu 5 linii și 5 "
                       "coloane, numerotate de la 1 la 5, cu elemente numere întregi. Fără a utiliza alte variabile, scrieți "
                       "secvența C/C++ de mai jos, înlocuind punctele de suspensie cu instrucțiuni adecvate, dintre care cel mult "
                       "trei atribuiri, astfel încât, în urma executării secvenței obținute, tabloul memorat în variabila `a` să "
                       "aibă elementele de mai jos.\n\n```\nfor(i=1;i<=5;i++)\n  for(j=1;j<=5;j++)\n   ..................\n```\n\n"
                       "```\n2 3 2 3 2\n3 0 3 0 3\n2 3 2 3 2\n3 0 3 0 3\n2 3 2 3 2\n```",
                 "en": "The variables `i` and `j` are integers, and `a` stores a two-dimensional array with 5 rows and 5 columns, "
                       "numbered from 1 to 5, with integer elements. Without using other variables, write the C/C++ code below, "
                       "replacing the dots with suitable instructions, of which at most three assignments, so that after it runs "
                       "the array `a` has the elements below.\n\n```\nfor(i=1;i<=5;i++)\n  for(j=1;j<=5;j++)\n   ..................\n```\n\n"
                       "```\n2 3 2 3 2\n3 0 3 0 3\n2 3 2 3 2\n3 0 3 0 3\n2 3 2 3 2\n```"},
        hint={"ro": "Uită-te la paritatea lui i și a lui j: amândouă impare → 2, amândouă pare → 0, altfel 3.",
              "en": "Look at the parity of i and j: both odd → 2, both even → 0, otherwise 3."},
        starter="for(i=1;i<=5;i++)\n  for(j=1;j<=5;j++)\n    ",
        model="for(i=1;i<=5;i++)\n  for(j=1;j<=5;j++)\n    if(i%2==1 && j%2==1) a[i][j]=2;\n    else if(i%2==0 && j%2==0) a[i][j]=0;\n    else a[i][j]=3;\n"),
    "11_2027_model": dict(
        mode="snippet", pre="int i, j, a[8][8];\nfor (int bb_x = 0; bb_x < 8; bb_x++) for (int bb_y = 0; bb_y < 8; bb_y++) a[bb_x][bb_y] = -1;",
        post=_row(8), tests=[str(k) for k in range(8)], max_assign=3, page=2, rubric=MATRIX_RUBRIC,
        problem={"ro": "Variabilele `i` și `j` sunt de tip întreg, iar variabila `a` memorează un tablou bidimensional cu 8 linii și 8 "
                       "coloane, numerotate de la 0, având inițial toate elementele egale cu -1. Scrieți secvența de instrucțiuni "
                       "C/C++ de mai jos, înlocuind punctele de suspensie cu instrucțiuni adecvate, dintre care cel mult trei de "
                       "atribuire, astfel încât, în urma executării secvenței obținute, variabila `a` să memoreze tabloul de mai jos.\n\n"
                       "```\nfor(i=0;i<8;i++)\n  for(j=0;j<8;j++)\n    ..................\n```\n\n```\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n```",
                 "en": "The variables `i` and `j` are integers, and `a` stores a two-dimensional array with 8 rows and 8 columns, "
                       "numbered from 0, with all elements initially equal to -1. Write the C/C++ code below, replacing the dots with "
                       "suitable instructions, of which at most three assignments, so that after it runs `a` stores the array below.\n\n"
                       "```\nfor(i=0;i<8;i++)\n  for(j=0;j<8;j++)\n    ..................\n```\n\n```\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n2 2 0 0 2 2 7 7\n```"},
        hint={"ro": "Toate liniile sunt la fel: valoarea depinde doar de coloana j, în perechi de câte două coloane.",
              "en": "All the rows are the same: the value depends only on the column j, in pairs of two columns."},
        starter="for(i=0;i<8;i++)\n  for(j=0;j<8;j++)\n    ",
        model="for(i=0;i<8;i++)\n  for(j=0;j<8;j++)\n    if(j==2 || j==3) a[i][j]=0;\n    else if(j<6) a[i][j]=2;\n    else a[i][j]=7;\n"),
    "09_2024_iulie": dict(
        mode="snippet", pre="int i, j, a[9][9] = {0};", post=_row(9), tests=[str(k) for k in range(9)], max_assign=4, page=2,
        rubric=MATRIX_RUBRIC,
        problem={"ro": "Variabilele `i` şi `j` sunt de tip întreg, iar variabila `a` memorează un tablou bidimensional cu 9 linii şi 9 "
                       "coloane, numerotate începând de la 0, având iniţial toate elementele nule. Scrieţi secvenţa de instrucţiuni "
                       "de mai jos, înlocuind punctele de suspensie cu instrucțiuni adecvate, dintre care cel mult patru de "
                       "atribuire, astfel încât, în urma executării secvenţei obţinute, variabila `a` să memoreze tabloul de mai jos.\n\n"
                       "```\nfor(i=0;i<9;i++)\n  for(j=0;j<9;j++)\n    ..................\n```\n\n"
                       "```\n4 4 4 4 2 2 2 2 2\n4 4 4 2 2 2 2 2 2\n4 4 2 2 2 2 2 2 2\n4 2 2 2 2 2 2 2 2\n2 2 2 2 2 2 2 2 2\n"
                       "2 2 2 2 2 2 2 2 4\n2 2 2 2 2 2 2 4 4\n2 2 2 2 2 2 4 4 4\n2 2 2 2 2 4 4 4 4\n```",
                 "en": "The variables `i` and `j` are integers, and `a` stores a two-dimensional array with 9 rows and 9 columns, "
                       "numbered from 0, with all elements initially zero. Write the code below, replacing the dots with suitable "
                       "instructions, of which at most four assignments, so that after it runs `a` stores the array below.\n\n"
                       "```\nfor(i=0;i<9;i++)\n  for(j=0;j<9;j++)\n    ..................\n```\n\n"
                       "```\n4 4 4 4 2 2 2 2 2\n4 4 4 2 2 2 2 2 2\n4 4 2 2 2 2 2 2 2\n4 2 2 2 2 2 2 2 2\n2 2 2 2 2 2 2 2 2\n"
                       "2 2 2 2 2 2 2 2 4\n2 2 2 2 2 2 2 4 4\n2 2 2 2 2 2 4 4 4\n2 2 2 2 2 4 4 4 4\n```"},
        hint={"ro": "Uită-te la suma i+j a elementelor egale cu 4, în cele două colțuri.",
              "en": "Look at the sum i+j of the elements equal to 4, in the two corners."},
        starter="for(i=0;i<9;i++)\n  for(j=0;j<9;j++)\n    ",
        model="for(i=0;i<9;i++)\n  for(j=0;j<9;j++)\n    if(i+j<=3 || i+j>=13) a[i][j]=4;\n    else a[i][j]=2;\n"),
    "02_2026_iunie_rezerva": dict(
        mode="snippet", pre="char s[51], t[51];\ncin.getline(s, 51); t[0] = 0;", post="cout << t << '\\n';",
        tests=["POP Grigore", "IONESCU Ana", "Li Bo", "VASILESCU Maria", "DUMITRU Ion"], compare="lines", page=2,
        rubric=[["determinare a șirului cerut (teste)", "the required string obtained (tests)", 5, "tests"],
                ["declarare a eventualelor variabile, corectitudine globală", "declaration of any other variables, overall correctness", 1, "all"]],
        problem={"ro": "Variabilele `s` și `t` permit accesul la câte un șir de cel mult 50 de caractere; inițial `t` accesează un șir "
                       "vid, iar `s` un șir ce memorează, în această ordine, numele și prenumele unui profesor, separate printr-un "
                       "spațiu și formate din litere mari și mici ale alfabetului limbii engleze. Scrieți o secvență de instrucțiuni "
                       "C/C++ în urma executării căreia variabila `t` accesează șirul format, în această ordine, din titlu (Prof.), "
                       "urmat de prenume și nume, separate prin câte un spațiu, ca în exemplu. Declarați eventuale alte variabile "
                       "necesare.\n\nExemplu: dacă `s` accesează șirul `POP Grigore`, atunci `t` accesează șirul `Prof. Grigore POP`",
                 "en": "The variables `s` and `t` each give access to a string of at most 50 characters; at first `t` is an empty "
                       "string, and `s` stores, in this order, the last name and the first name of a teacher, separated by a "
                       "space and made of upper and lower case English letters. Write a C/C++ sequence after which `t` holds the "
                       "string made, in this order, of the title (Prof.), then the first name and the last name, separated by "
                       "single spaces, as in the example. Declare any other variables you need.\n\nExample: if `s` holds "
                       "`POP Grigore`, then `t` holds `Prof. Grigore POP`"},
        hint={"ro": "strchr(s,' ') îți dă adresa spațiului; strcat lipește la sfârșit, strncat lipește doar primele k caractere.",
              "en": "strchr(s,' ') gives the address of the space; strcat appends, strncat appends only the first k characters."},
        starter="// s și t sunt deja declarate: char s[51], t[51];\n",
        starter_en="// s and t are already declared: char s[51], t[51];\n",
        model="strcpy(t, \"Prof. \");\nstrcat(t, strchr(s, ' ') + 1);\nstrcat(t, \" \");\nstrncat(t, s, strchr(s, ' ') - s);\n"),
    "04_2026_speciala": dict(
        mode="global", tests=["1", "2", "3"], page=2,
        harness="int main() { int bb_k; cin >> bb_k;\n"
                "  if (bb_k == 1) { s.numar = 150; cout << s.numar << '\\n'; }\n"
                "  if (bb_k == 2) { s.stea[0].magnitudine = -1.25; s.stea[0].distanta = 1000000; "
                "cout << s.stea[0].magnitudine << ' ' << s.stea[0].distanta << '\\n'; }\n"
                "  if (bb_k == 3) { s.stea[199].distanta = 7; cout << (sizeof(s.stea) / sizeof(s.stea[0]) >= 200) << '\\n'; }\n}\n",
        rubric=_struct_rubric("observator", "numar; stea cu magnitudine reală și distanță", "numar; stea with a real magnitude and a distance"),
        problem={"ro": "Variabila `s` memorează datele înregistrate la un observator astronomic: numărul de stele observate (număr "
                       "natural din intervalul [10,200]), precum și, pentru fiecare stea, magnitudinea aparentă (număr real) și "
                       "distanța în ani-lumină față de Pământ (număr natural din intervalul [1,10⁶]). Știind că expresiile C/C++ de "
                       "mai jos au ca valori numărul de stele observate, magnitudinea aparentă a primei stele și distanța în "
                       "ani-lumină a acesteia față de Pământ, scrieți definiția unei structuri cu eticheta `observator`, care "
                       "permite memorarea datelor precizate, și declarați corespunzător variabila `s`.\n\n"
                       "```\ns.numar    s.stea[0].magnitudine    s.stea[0].distanta\n```",
                 "en": "The variable `s` stores the data recorded at an astronomical observatory: the number of stars observed (a "
                       "natural number in [10,200]) and, for each star, its apparent magnitude (a real number) and its distance "
                       "from the Earth in light years (a natural number in [1,10⁶]). Knowing that the C/C++ expressions below "
                       "give the number of stars, the apparent magnitude of the first star and its distance, write the "
                       "definition of a structure with the tag `observator` that can store these data, and declare the variable "
                       "`s`.\n\n```\ns.numar    s.stea[0].magnitudine    s.stea[0].distanta\n```"},
        hint={"ro": "stea e un tablou de 200 de structuri, fiecare cu magnitudine (double) și distanta (int).",
              "en": "stea is an array of 200 structures, each with magnitudine (double) and distanta (int)."},
        starter="",
        model="struct stea_info {\n    double magnitudine;\n    int distanta;\n};\nstruct observator {\n    int numar;\n    stea_info stea[200];\n} s;\n"),
    "05_2025_iunie": dict(
        mode="global", tests=["1", "2", "3"], page=2,
        harness="int main() { int bb_k; cin >> bb_k;\n"
                "  if (bb_k == 1) { p.cod = 42; cout << p.cod << '\\n'; }\n"
                "  if (bb_k == 2) { p.pret = 12.75; cout << p.pret << '\\n'; }\n"
                "  if (bb_k == 3) { p.informatii[0] = 7; p.informatii[2] = 100; cout << p.informatii[0] << ' ' << p.informatii[2] "
                "<< ' ' << (sizeof(p.informatii) / sizeof(p.informatii[0]) >= 3) << '\\n'; }\n}\n",
        rubric=_struct_rubric("prajitura", "cod, pret; informatii cu trei numere", "cod, pret; informatii with three numbers"),
        problem={"ro": "Variabila `p` memorează simultan, pentru un tip de prăjitură, codul (un număr natural de două cifre), prețul "
                       "(număr real) și un set de trei numere naturale din intervalul [1,10²], reprezentând informații specifice, "
                       "în această ordine: tipul glazurii, tipul cremei principale și numărul de blaturi. Știind că expresiile C/C++ "
                       "de mai jos au ca valori codul, prețul, respectiv tipul glazurii pentru o prăjitură, scrieți definiția unei "
                       "structuri cu eticheta `prajitura`, care permite memorarea datelor despre o prăjitură, și declarați "
                       "corespunzător variabila `p`.\n\n```\np.cod   p.pret   p.informatii[0]\n```",
                 "en": "The variable `p` stores, for a type of cake, its code (a two-digit natural number), its price (a real "
                       "number) and a set of three natural numbers in [1,10²] with specific information, in this order: the type "
                       "of glaze, the type of main cream and the number of layers. Knowing that the C/C++ expressions below give "
                       "the code, the price and the type of glaze of a cake, write the definition of a structure with the tag "
                       "`prajitura` that can store the data about a cake, and declare the variable `p`.\n\n"
                       "```\np.cod   p.pret   p.informatii[0]\n```"},
        hint={"ro": "informatii e un tablou de 3 întregi, pret e real (double).", "en": "informatii is an array of 3 integers, pret is real (double)."},
        starter="",
        model="struct prajitura {\n    int cod;\n    double pret;\n    int informatii[3];\n} p;\n"),
    "07_2025_august": dict(
        mode="global", tests=["1", "2", "3"], page=2,
        harness="template<class T> void bb_set(T &x, const char *v) { if constexpr (is_array<T>::value) strcpy(x, v); else x = v; }\n"
                "template<class T> int bb_cap(T &x) { if constexpr (is_array<T>::value) return sizeof(x) >= 31; else return 1; }\n"
                "int main() { int bb_k; cin >> bb_k;\n"
                "  if (bb_k == 1) { b.greutate = 10000; b.metal.pret = 10000; cout << b.greutate * b.metal.pret << '\\n'; }\n"
                "  if (bb_k == 2) { bb_set(b.metal.denumire, \"aur\"); b.metal.pret = 350; cout << b.metal.denumire << ' ' << b.metal.pret << '\\n'; }\n"
                "  if (bb_k == 3) { cout << bb_cap(b.metal.denumire) << '\\n'; }\n}\n",
        rubric=_struct_rubric("bijuterie", "greutate; metal cu denumire și pret", "greutate; metal with denumire and pret"),
        problem={"ro": "Variabila `b` memorează simultan date despre o bijuterie: greutatea acesteia, exprimată în grame, și metalul "
                       "prețios din care este confecționată (denumirea și prețul unui gram din acel metal). Greutatea bijuteriei și "
                       "prețul unui gram de metal sunt numere naturale din intervalul [1,10⁴], iar denumirea este un șir de maximum "
                       "30 de caractere. Știind că expresiile C/C++ de mai jos au ca valori numele metalului din care este "
                       "confecționată bijuteria, respectiv prețul acesteia, scrieți definiția unei structuri cu eticheta "
                       "`bijuterie`, care permite memorarea datelor precizate mai sus, și declarați corespunzător variabila `b`.\n\n"
                       "```\nb.metal.denumire      b.greutate*b.metal.pret\n```",
                 "en": "The variable `b` stores data about a piece of jewellery: its weight in grams and the precious metal it is made "
                       "of (the name and the price of one gram of that metal). The weight and the price of a gram are natural "
                       "numbers in [1,10⁴], and the name is a string of at most 30 characters. Knowing that the C/C++ expressions "
                       "below give the name of the metal and the price of the jewel, write the definition of a structure with the "
                       "tag `bijuterie` that can store these data, and declare the variable `b`.\n\n"
                       "```\nb.metal.denumire      b.greutate*b.metal.pret\n```"},
        hint={"ro": "metal e el însuși o structură, cu denumire (char[31]) și pret.", "en": "metal is itself a structure, with denumire (char[31]) and pret."},
        starter="",
        model="struct bijuterie {\n    int greutate;\n    struct {\n        char denumire[31];\n        int pret;\n    } metal;\n} b;\n"),
    "08_2025_speciala": dict(
        mode="snippet", globals="struct punct { int x, y; };\nstruct figura { punct A, B; } d;",
        pre="cin >> d.A.x >> d.A.y >> d.B.x >> d.B.y;", post="cout << '\\n';",
        tests=["0 5 5 0", "0 5 6 0", "-3 4 2 -1", "1 1 2 0", "0 10 3 0", "-5 -2 -1 -6", "2 9 9 1"], page=2,
        rubric=[["acces la câmpurile de pe primul nivel al înregistrării", "access to the first-level fields of the record", 2, r"re:\bd\s*\.\s*[AB]\b"],
                ["acces la câmpurile de pe al doilea nivel", "access to the second-level fields", 2, r"re:\.\s*[AB]\s*\.\s*[xy]\b"],
                ["corespondență mesaje-proprietate (teste)", "messages matching the property (tests)", 1, "tests"],
                ["corectitudine globală a secvenței", "overall correctness", 1, "all"]],
        problem={"ro": "În declarările de mai jos variabila `d` memorează în câmpurile `A` și `B` coordonatele, în sistemul de "
                       "coordonate xOy, ale vârfurilor din stânga – sus, respectiv din dreapta – jos ale unui dreptunghi cu laturile "
                       "paralele cu axele sistemului de coordonate. Scrieți o secvență de instrucțiuni C/C++ în urma executării "
                       "căreia se afișează pe ecran mesajul `DA`, dacă figura corespunzătoare variabilei `d` este pătrat sau mesajul "
                       "`NU` în caz contrar.\n\n```\nstruct punct\n       { int x,y;\n       };\nstruct figura\n       { punct A, B;\n       } d;\n```",
                 "en": "In the declarations below, the variable `d` stores in the fields `A` and `B` the coordinates, in the xOy "
                       "system, of the top-left and of the bottom-right corners of a rectangle with sides parallel to the axes. "
                       "Write a C/C++ sequence that prints `DA` if the figure of `d` is a square, or `NU` otherwise.\n\n"
                       "```\nstruct punct\n       { int x,y;\n       };\nstruct figura\n       { punct A, B;\n       } d;\n```"},
        hint={"ro": "Lățimea e B.x − A.x, înălțimea e A.y − B.y.", "en": "The width is B.x − A.x, the height is A.y − B.y."},
        starter="// d e deja declarat și are coordonatele citite.\n",
        starter_en="// d is already declared and holds the coordinates.\n",
        model="if (d.B.x - d.A.x == d.A.y - d.B.y) cout << \"DA\";\nelse cout << \"NU\";\n"),
    "10_2024_august": dict(
        mode="snippet", globals="struct interval { char nota1; char nota2; } m;", pre="cin >> m.nota1 >> m.nota2;",
        post="cout << '\\n';", page=2,
        tests=["C E", "C D", "D F", "E G", "E A", "F A", "G B", "G A", "F G", "D B"],
        rubric=[["expresie de acces la un câmp al structurii", "an expression accessing a field of the structure", 1, r"re:\bm\s*\.\s*nota[12]\b"],
                ["afișare a datelor conform cerinței (teste)", "the data printed as required (tests)", 4, "tests"],
                ["corectitudine globală a secvenței", "overall correctness", 1, "all"]],
        problem={"ro": "Gama muzicală conține, în această ordine, notele do, re, mi, fa, sol, la, si. Două note formează un interval "
                       "muzical, iar acesta este numit terță dacă, în ordinea din gamă, între cele două note există o singură altă "
                       "notă muzicală. În notația englezească se folosesc unele litere mari ale alfabetului pentru notele muzicale, "
                       "astfel: litera A pentru nota la, litera B pentru nota si, apoi, în ordine, litera C pentru nota do, litera D "
                       "pentru nota re, litera E pentru nota mi, litera F pentru nota fa și litera G pentru nota sol. Variabila `m`, "
                       "declarată mai jos, memorează literele corespunzătoare notației englezești pentru două note care formează un "
                       "interval muzical, date în ordinea din gamă. Știind că în câmpul `nota1` se memorează una dintre literele C, "
                       "D, E, F sau G, scrieți o secvență de instrucțiuni C/C++ în urma executării căreia să se afișeze pe ecran "
                       "mesajul `TERTA`, dacă intervalul respectiv formează o terță, sau mesajul `NU`, în caz contrar.\n\n"
                       "```\nstruct interval\n{ char nota1;\n  char nota2;\n}m;\n```\n\nExemplu: dacă în câmpul `nota1` se memorează "
                       "litera G (pentru nota sol), iar în câmpul `nota2` se memorează litera B (pentru nota si), se afișează "
                       "mesajul `TERTA`.",
                 "en": "The musical scale has, in this order, the notes do, re, mi, fa, sol, la, si. Two notes form an interval, called "
                       "a third if, in the order of the scale, there is exactly one other note between them. In English notation "
                       "letters are used: A for la, B for si, then, in order, C for do, D for re, E for mi, F for fa and G for sol. "
                       "The variable `m`, declared below, stores the English letters of two notes that form an interval, given in "
                       "the order of the scale. Knowing that `nota1` holds one of the letters C, D, E, F or G, write a C/C++ "
                       "sequence that prints `TERTA` if the interval is a third, or `NU` otherwise.\n\n"
                       "```\nstruct interval\n{ char nota1;\n  char nota2;\n}m;\n```\n\nExample: if `nota1` holds G (sol) and "
                       "`nota2` holds B (si), the message `TERTA` is printed."},
        hint={"ro": "Pentru C, D, E terța e cu două litere mai departe (C→E); pentru F și G gama trece de la G la A.",
              "en": "For C, D, E the third is two letters further (C→E); for F and G the scale goes on from G to A."},
        starter="// m e deja declarat și are notele citite.\n",
        starter_en="// m is already declared and holds the notes.\n",
        model="if ((m.nota1 <= 'E' && m.nota2 == m.nota1 + 2) || (m.nota1 >= 'F' && m.nota2 == m.nota1 - 5)) cout << \"TERTA\";\n"
              "else cout << \"NU\";\n"),
}
