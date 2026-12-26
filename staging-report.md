# Pachet subiecte noi · 2026-12-27 · modelele de Bacalaureat 2027 (mate + info)

## Ce s-a găsit
Scanare: 17 arhive pe subiecte2026.edu.ro și subiecte.edu.ro/2027. 6 seturi complete (subiect + barem) nepregătite:
- **2027 model** – Matematică M_mate-info (`Bac_2027_E_c_Matematica_modele.zip`) → **în acest pachet** (`11_2027_model`)
- **2027 model** – Informatică MI C/C++ (`Bac_2027_E_d_Informatica_modele.zip`) → **în acest pachet** (`11_2027_model`)
- 2026 model (mate, info) și 2026 simulare (mate, info) → **nu sunt în pachet**: sunt materiale de dinaintea examenului 2026, mai puțin utile acum; le pregătesc la cererea ta, într-un pachet separat.

Verificat: e M_mate-info / informatică MI C/C++, baremul e al aceleiași variante, nu e copie a unei sesiuni existente (asemănare maximă a textului cu sesiunile de pe site: 36–46%).

## Ce intră pe site
**Matematică 2027 model** (18 cerințe, toate cu pașii din barem RO+EN):
- Quiz cu răspuns scurt (9): I.1 `-1`, I.2 `t=4`, I.3 `x=4`, I.4 `10`, I.6 `√3`, II.1.c `a=3 și b=-2`, II.2.b `a=3/2`, II.2.c `(2,2,8), (2,3,5) și (2,4,4)`, III.1.b `a=1 sau a=3` — fiecare comparat cu rândul din barem (identic).
- Demonstrații corectate pe pașii din barem (9): I.5, II.1.a, II.1.b, II.2.a, III.1.a, III.1.c, III.2.a, III.2.b, III.2.c.
- Verificare independentă: un AI a rezolvat singur cele 9 itemi scurți în RO și EN: 17/18 identice cu baremul; singura diferență (II.1.c RO, AI a dat b=-4) e o greșeală a AI-ului: A² = 2I₃ − A ⇒ A³ = 3A − 2I₃, deci b=-2 ca în barem.

**Informatică 2027 model** (14 cerințe):
- Grilă I.1–I.5 (A, D, C, D, B) și II.1.a (`2048`) — rezolvate de mână, identice cu baremul.
- II.1.b: algoritmul oficial e rulat pe numerele elevului (3p/număr; corecte: 3, 4, 5).
- II.1.d: algoritm în pseudocod rulat pe 12 teste lângă cel oficial + verificarea structurii (cât timp → repetă, cu tratarea lui x=0).
- II.2: drum ≥3 și circuit neelementar, verificate după proprietate (3p + 3p, 2p parțial ca în barem).
- II.3 (tabloul 8×8): modelul ia 6/6 pe teste.
- II.1.c, III.1, III.2, III.3: programe C++ verificate pe server (judge): referința dă răspunsul oficial (II.1.a `2048`, exemplele III), modelele trec toate testele. III.1 acceptă perechile în orice ordine (cum cere enunțul).

**Engleză:** PDF-uri EN pentru toate 4 documentele (mate: refăcute ca originalul; info: traducere suprapusă), decupajele itemilor RO+EN, căutarea (tabul Întreabă) include noile PDF-uri.

## Lăsat deoparte
- Nimic din cele două modele 2027.
- Observație (veche, nu din pachet): în PDF-urile EN de informatică exponenții se pierd (10⁴ apare „104”) — la toate sesiunile.

## Verificări
- `barem_review`: toate trec (198 probleme cu pași).
- `verify_all`: **problems: 0** (grile = barem, inclusiv formatul nou „Răspuns corect: A” din 2027 — am învățat verificarea să-l citească; II.1.a = barem; verificări exacte RO+EN; II.1.d).
- Simulare informatică doar cu itemii 2027, rezolvată cu răspunsurile oficiale, corectată pe server cu judge-ul real: **89/90** în RO și în EN (singurul punct pierdut: descrierea mea scurtă de la III.3 a), notată corect 1/2 de AI; o descriere completă ia 2/2, una greșită 0/2).
- Răspunsuri greșite: punctaj parțial după barem (II.1.b `3 6` → 3/6, II.2 drum scurt + circuit elementar → 4/6), răspunsul nu se arată după prima încercare.
- Mate 2027: răspunsuri scrise altfel sunt acceptate (`minus 1`, `sqrt(3)`, `3 și -2`), cele greșite respinse; demonstrații notate de AI pe pașii baremului (II.1.a, III.2.a: corect → 5/5, greșit → respins cu sfat).
- `programs_build` pe server: 54 itemi, cei 5 noi „ok”, cei vechi neschimbați.

## Cost AI
~0,02 $ (verificarea independentă a răspunsurilor).

## De știut înainte de „Aprob”
- Pachetul conține tot site-ul de la commit-ul `0cd7a39` (live acum: Misiunea, Pro) + materialul nou. Pachetul de azi-noapte pornea din `c6979ed` și ar fi dat înapoi aceste funcții, de aceea a fost refăcut peste versiunea live.
- Dacă se urcă altceva pe site înainte de aprobare, serverul **refuză** pachetul (nu mai dă înapoi nimic) și îți trimite mail că trebuie refăcut.
- Dacă instalarea nu merge, serverul pune singur înapoi versiunea de dinainte.
- „Aprob” repornește serverul (simulările/quiz-urile deschise în acel moment se pierd), ca la orice actualizare.
- Căutare: 353 de bucăți de text, refăcută azi peste versiunea live; imaginile itemilor refăcute.
- Verificări refăcute azi: `verify_all` **problems: 0** (grile 54, II.1.a 11, exacte 22, II.1.d 11), `barem_review`: toate trec.
- PDF-urile 2027 sunt marcate „folosite” în `data/sources.json` (nu mai apar ca „în așteptare” la rularea următoare).
