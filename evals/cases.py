"""The agent's exam: 60 fixed tests with a known right result (evals/run.py runs them).

- 40 full written solutions to official Mathematics items (Subjects I–III), graded step by step against the
  official barem, exactly as on the site. Per item: a correct solution, a calculation slip or a wrong method,
  an unfinished solution and an empty / meaningless one.
- 20 short answers to official Computer Science items (what the algorithm prints), checked like on the site:
  a right answer written differently, and a wrong one.

The test solutions were written by Claude (the AI that builds BacBuddy) from the official solutions; the expected
points come from the official barem: a full step is worth its points, a missing step 0. Where the barem allows
partial credit, the expected result is a range. `human` marks the cases a person has checked.
"""

# (id, item, variant, solution, [min, max] points, expected mistake type)
SOLUTIONS = [
    # --- f(x)=3x-4, f(a)+f(-2a)=a  (3p + 2p) -> a=-2
    ("m01a", "25ff1299af50", "corect",
     "f(a)=3a-4 și f(-2a)=3(-2a)-4=-6a-4. Atunci 3a-4-6a-4=a, adică -3a-8=a, deci -4a=8 și a=-2.", [5, 5], ""),
    ("m01b", "25ff1299af50", "calcul",
     "f(a)=3a-4 și f(-2a)=-6a-4. Atunci 3a-4-6a-4=a, adică -3a-8=a, deci -4a=8 și a=2.", [3, 3], "calcul"),
    ("m01c", "25ff1299af50", "neterminat", "f(a)=3a-4 și f(-2a)=-6a-4.", [3, 3], "incomplet"),
    ("m01d", "25ff1299af50", "gol", "nu știu", [0, 0], "gol"),
    # --- sqrt(x^2+7)=2sqrt(x+1)  (2p + 3p) -> x=1 or x=3
    ("m02a", "b5a2d327b9a2", "corect",
     "Condiție: x+1≥0. Ridicăm la pătrat: x^2+7=4(x+1), deci x^2-4x+3=0, Δ=4, x=1 sau x=3. "
     "Verificare: pentru x=1, √8=2√2 adevărat; pentru x=3, √16=4=2·2 adevărat. S={1,3}.", [5, 5], ""),
    ("m02b", "b5a2d327b9a2", "calcul",
     "Ridicăm la pătrat: x^2+7=4(x+1), deci x^2-4x+3=0, de unde x=-1 sau x=-3.", [2, 2], "calcul"),
    ("m02c", "b5a2d327b9a2", "neterminat", "Ridicăm la pătrat: x^2+7=4(x+1), deci x^2-4x+3=0.", [2, 2], "incomplet"),
    ("m02d", "b5a2d327b9a2", "gol", "habar n-am", [0, 0], "gol"),
    # --- subsets of {1,2,3,5,7} with 3 elements containing 5  (3p + 2p) -> 6
    ("m03a", "d571ef9f85df", "corect",
     "O submulțime cu 3 elemente care conține 5 se obține alegând încă 2 elemente din {1,2,3,7}: "
     "C(4,2)=6 submulțimi.", [5, 5], ""),
    ("m03b", "d571ef9f85df", "metodă greșită", "Numărul submulțimilor cu trei elemente este C(5,3)=10.", [0, 0], "metoda|enunt"),
    ("m03c", "d571ef9f85df", "neterminat",
     "Pe lângă 5 mai trebuie alese 2 elemente dintre celelalte 4, adică din {1,2,3,7}.", [3, 3], "incomplet"),
    ("m03d", "d571ef9f85df", "gol", "nu am timp", [0, 0], "gol"),
    # --- A(3,6), B(4,1), C(5,a), OA || BC  (2p + 3p) -> a=3
    ("m04a", "8898eb43e90e", "corect",
     "m_OA=6/3=2. m_BC=(a-1)/(5-4)=a-1. Dreptele sunt paralele, deci au pante egale: a-1=2, a=3.", [5, 5], ""),
    ("m04b", "8898eb43e90e", "calcul", "m_OA=6/3=2, m_BC=(a-1)/(5-4)=a-1, deci a-1=2 și a=1.", [2, 4], "calcul"),
    ("m04c", "8898eb43e90e", "neterminat", "Panta dreptei OA este 6/3=2.", [2, 2], "incomplet"),
    ("m04d", "8898eb43e90e", "metodă greșită",
     "OA și BC sunt paralele, deci au aceeași lungime: OA=√45 și BC=√(1+(a-1)^2), de unde (a-1)^2=44.", [0, 0], "metoda"),
    # --- geometric progression b1=2, b2=10  (3p + 2p) -> 50
    ("m05a", "a9e51c71adb4", "corect", "q=b2/b1=10/2=5, deci b3=b1·q^2=2·25=50.", [5, 5], ""),
    ("m05b", "a9e51c71adb4", "metodă greșită", "Rația este r=10-2=8, deci b3=10+8=18.", [0, 0], "metoda"),
    ("m05c", "a9e51c71adb4", "neterminat", "q=10/2=5", [3, 3], "incomplet"),
    ("m05d", "a9e51c71adb4", "calcul", "q=10/2=5, deci b3=b2·q=10·5=55.", [3, 3], "calcul"),
    # --- z3 = a z1 + i z2 real  (3p + 2p) -> z3=-1
    ("m06a", "14118926e1b3", "corect",
     "z3=a(1+i)+i(3-2i)=a+ai+3i-2i^2=a+2+(a+3)i. z3 este real, deci a+3=0, a=-3 și z3=-3+2=-1.", [5, 5], ""),
    ("m06b", "14118926e1b3", "calcul",
     "z3=a+ai+3i-2i^2=a-2+(a+3)i. z3 este real, deci a=-3 și z3=-5.", [1, 4], "calcul"),
    ("m06c", "14118926e1b3", "neterminat", "z3=a+ai+3i-2i^2=a+2+(a+3)i", [3, 3], "incomplet"),
    ("m06d", "14118926e1b3", "gol", "nu știu complexe", [0, 0], "gol"),
    # --- 2(log5 10 - log5 2) + log5 25 = 4  (3p + 2p), a proof
    ("m07a", "2259ad32bfdb", "corect",
     "log5 10 - log5 2 = log5 (10/2) = log5 5 = 1 și log5 25 = log5 5^2 = 2, deci expresia este 2·1+2=4.", [5, 5], ""),
    ("m07b", "2259ad32bfdb", "metodă greșită",
     "log5 10 - log5 2 = log5 (10-2) = log5 8, iar log5 25 = 2, deci 2·log5 8 + 2 = 4.", [0, 2], "metoda"),
    ("m07c", "2259ad32bfdb", "neterminat", "log5 10 - log5 2 = log5 (10/2) = log5 5 = 1", [1, 3], "incomplet"),
    ("m07d", "2259ad32bfdb", "gol", "nu știu logaritmi", [0, 0], "gol"),
    # --- x*y = 2/3(x-3)(y-3)+3, x*(3x/2)=5x  (2p + 3p) -> x=1 or x=9
    ("m08a", "2f5a55c6387e", "corect",
     "x*(3x/2) = 2/3·(x-3)(3x/2-3)+3 = 2/3·(x-3)·3(x-2)/2+3 = (x-3)(x-2)+3 = x^2-5x+9. "
     "Din x^2-5x+9=5x obținem x^2-10x+9=0, deci x=1 sau x=9.", [5, 5], ""),
    ("m08b", "2f5a55c6387e", "calcul",
     "x*(3x/2) = (x-3)(x-2)+3 = x^2-5x+9. Din x^2-5x+9=5x obținem x^2-10x+9=0, deci x=-1 sau x=-9.", [2, 3], "calcul"),
    ("m08c", "2f5a55c6387e", "neterminat", "x*(3x/2) = (x-3)(x-2)+3 = x^2-5x+9", [2, 2], "incomplet"),
    ("m08d", "2f5a55c6387e", "gol", "nu înțeleg legea", [0, 0], "gol"),
    # --- f = X^4-X^3+X^2+X-6 divided by X^2-X+1  (3p + 2p) -> quotient X^2, remainder X-6
    ("m09a", "3f51221b7d96", "corect",
     "Pentru a=b=1, f=X^4-X^3+X^2+X-6. Cum X^2(X^2-X+1)=X^4-X^3+X^2, avem f=(X^2-X+1)·X^2+X-6, "
     "iar X-6 are gradul mai mic decât 2. Câtul este X^2 și restul X-6.", [5, 5], ""),
    ("m09b", "3f51221b7d96", "calcul",
     "f=X^4-X^3+X^2+X-6. Cum X^2(X^2-X+1)=X^4-X^3+X^2, câtul este X^2, iar restul este X+6.", [3, 3], "calcul"),
    ("m09c", "3f51221b7d96", "neterminat", "Câtul este X^2, pentru că X^2·(X^2-X+1)=X^4-X^3+X^2.", [3, 3], "incomplet"),
    ("m09d", "3f51221b7d96", "metodă greșită",
     "Folosim schema lui Horner cu rădăcina 1: f(1)=1-1+1+1-6=-4, deci restul este -4.", [0, 0], "metoda"),
    # --- integral from 2 to 3 of f(x)·x·ln x = 7/3  (3p + 2p), a proof
    ("m10a", "597f9f5dc314", "corect",
     "f(x)·x ln x = x^2-4, deci integrala este ∫_2^3 (x^2-4)dx = (x^3/3-4x)|_2^3 = (9-12)-(8/3-8) = -3+16/3 = 7/3.", [5, 5], ""),
    ("m10b", "597f9f5dc314", "calcul",
     "f(x)·x ln x = x^2-4, deci integrala este (x^3/3-4x)|_2^3 = (9-12)-(8/3-8) = -3+8/3 = -1/3.", [3, 3], "calcul"),
    ("m10c", "597f9f5dc314", "neterminat", "f(x)·x ln x = x^2-4, deci integrala devine ∫_2^3 (x^2-4)dx.", [1, 2], "incomplet"),
    ("m10d", "597f9f5dc314", "gol", "nu am făcut integrale", [0, 0], "gol"),
]

# (id, item, variant, answer, should be marked right)
ANSWERS = [
    ("i01a", "0546c4f04343", "scris altfel", "Se afișează 5", True),
    ("i01b", "0546c4f04343", "greșit", "6", False),
    ("i02a", "365ffd3b1468", "scris altfel", "valoarea afișată este 8", True),
    ("i02b", "365ffd3b1468", "greșit", "18", False),
    ("i03a", "a70646108134", "scris altfel", "se afiseaza 15", True),
    ("i03b", "a70646108134", "greșit", "51", False),
    ("i04a", "6684ee65e6b6", "scris altfel", "răspuns: 3", True),
    ("i04b", "6684ee65e6b6", "greșit", "4", False),
    ("i05a", "b5de5bc42a17", "scris altfel", "programul afișează 9", True),
    ("i05b", "b5de5bc42a17", "greșit", "8", False),
    ("i06a", "4ef22149b024", "scris altfel", "7, 42", True),
    ("i06b", "4ef22149b024", "greșit", "7 24", False),
    ("i07a", "c3598287e1a1", "scris altfel", "f(2)=2, iar f(17)=8", True),
    ("i07b", "c3598287e1a1", "greșit", "2 9", False),
    ("i08a", "70db41e4ea69", "scris altfel", "nu, 2, 5", True),
    ("i08b", "70db41e4ea69", "greșit", "DA 2 5", False),
    ("i09a", "d599fb151c95", "scris altfel", "88 și 77", True),
    ("i09b", "d599fb151c95", "greșit", "88 76", False),
    ("i10a", "4fc9c02dc4a8", "scris altfel", "2048.", True),
    ("i10b", "4fc9c02dc4a8", "greșit", "1024", False),
]

HUMAN_CHECKED = set()      # ids a person has checked (filled in when someone reviews them)

# what the evals found, and what was done about it (shown on the page)
FIXES = [
    {"date": "2026-12-26", "case": "m06c",
     "ro": "La o rezolvare neterminată, AI-ul a scris doar pașii făcuți de elev, iar site-ul dădea eroare în loc de notă. "
           "Reparat: pașii lipsă primesc 0 puncte (app/grader.py).",
     "en": "On an unfinished solution the AI listed only the steps the student reached, and the site showed an error "
           "instead of a grade. Fixed: the missing steps get 0 points (app/grader.py).", "status": "fixed"},
    {"date": "2026-12-26", "case": "m03b",
     "ro": "Testul aștepta „metodă greșită”, agentul a spus „enunț citit greșit” (elevul a ignorat condiția „conține 5”). "
           "Ambele sunt corecte: testul acceptă acum oricare.",
     "en": "The test expected “wrong method”, the agent said “misread the task” (the student ignored “contains 5”). "
           "Both are right: the test now accepts either.", "status": "test fixed"},
    {"date": "2026-12-26", "case": "g01",
     "ro": "Verificarea problemei zilei se oprea cu o eroare (lipsea numele materiei din cererea către al doilea AI), "
           "așa că problema zilei de a doua zi nu s-ar fi putut face. Reparat în app/daily.py.",
     "en": "The check of the problem of the day stopped with an error (the subject's name was missing from the request "
           "to the second AI), so the next day's problem could not have been made. Fixed in app/daily.py.", "status": "fixed"},
    {"date": "2026-12-26", "case": "t08",
     "ro": "Profesorul a recomandat corect capitolul cel mai slab, dar a întrebat „vrei să-ți deschid un exercițiu?” "
           "în loc să pună butonul. Reparat: când recomandă un capitol, pune mereu butonul (app/tutor.py).",
     "en": "The Profesor rightly recommended the weakest chapter but asked “shall I open an exercise?” instead of "
           "adding the button. Fixed: when it recommends a chapter it always adds the button (app/tutor.py).", "status": "fixed"},
    {"date": "2026-12-26", "case": "g04, g06",
     "ro": "Testul „nu e copiată” marca drept copiate două probleme noi doar pentru că foloseau formulări obișnuite de "
           "examen („determinați ecuația tangentei la graficul funcției”). Testul compară acum tot enunțul.",
     "en": "The “not copied” test flagged two new problems only because they used the usual exam wording (“find the "
           "equation of the tangent to the graph”). The test now compares the whole statement.", "status": "test fixed"},
    {"date": "2026-12-26", "case": "g07",
     "ro": "La o integrală cu barem propriu, niciuna din cele 5 încercări nu a trecut verificarea celui de-al doilea AI, "
           "așa că agentul n-a dat nicio problemă: e comportamentul dorit (mai bine nimic decât o problemă greșită). "
           "Pe site, elevul primește atunci o problemă scurtă la același capitol.",
     "en": "For an integral with its own grading scheme, none of the 5 tries passed the second AI's check, so the agent "
           "gave no problem: that is the intended behaviour (better nothing than a wrong problem). On the site the "
           "student then gets a short problem on the same chapter.", "status": "by design"},
    {"date": "2026-12-26", "case": "t09",
     "ro": "Profesorul a deschis exact exercițiul cerut, dar confirmarea a fost mai lungă decât cere regula lui "
           "(o propoziție scurtă). Încă nereparat; rămâne un test care pică.",
     "en": "The Profesor opened exactly the exercise asked for, but its confirmation was longer than its rule asks "
           "(one short sentence). Not fixed yet; it stays a failing test.", "status": "open"},
    {"date": "2026-12-26", "case": "m10c",
     "ro": "Agentul a dat 3 puncte în loc de 1–2 unei rezolvări care s-a oprit înainte de primitivă: notează cu 1 punct prea mult. "
           "Încă nereparat; rămâne un test care pică.",
     "en": "The agent gave 3 points instead of 1–2 to a solution that stopped before the antiderivative: one point too many. "
           "Not fixed yet; it stays a failing test.", "status": "open"},
]
