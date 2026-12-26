---
name: bac-subiecte-noi
description: Caută pe site-urile oficiale (subiecte{an}.edu.ro) subiecte și modele noi de Bacalaureat la Matematică M_mate-info și Informatică C/C++, le pregătește pentru BacBuddy (exerciții, răspunsuri, pași, programe, traducere EN, căutare), rulează toate verificările și trimite pachetul la aprobare pe mail. Folosește la rularea programată din 3 în 3 luni (15 ian/apr/iul/oct, task-ul local „bacbuddy-subiecte-noi”) sau când utilizatorul scrie /bac-subiecte-noi.
---

# Agentul de subiecte noi (BacBuddy)

Proiectul e în `C:\Users\User\Desktop\Claude\bacbuddy` (checkout-ul principal, pe `main`). Răspunzi în română, simplu.
Scopul: material oficial nou → gata de pus pe site → **aprobat de proprietar pe mail** → abia apoi pe site.

## Rularea automată (programată)
La rularea programată nu e nimeni de întrebat: faci tot singur, de la Pasul 0 la Pasul 5, și **singurul lucru pe care îl primește utilizatorul e mailul** (de aprobare, „nimic nou” sau „eroare”).
- Pregătești **toate** seturile complete găsite (`new` + `pending`), oricâte sunt, într-un **singur pachet** (un singur mail de aprobare). Nu alegi doar unul.
- Nu te oprești să ceri OK: aprobarea din mail e OK-ul. Dacă ceva te blochează (eroare, cost peste plafon, verificări care nu pot trece), lași deoparte ce nu merge, continui cu restul, și scrii în raport; dacă nu rămâne nimic de trimis, trimiți mailul de eroare (Pasul 1).
- Pasul care durează cel mai mult e `app.ingest` (vectorii pentru căutare, pe procesor): rulează-l în fundal și așteaptă-l, nu-l opri.

## Reguli care nu se încalcă
- **Nimic nu ajunge pe site fără „Aprob” din mail.** Nu rula `deploy\deploy.ps1` pentru material nou; folosești doar `deploy\stage.ps1` (sala de așteptare).
- Lucrezi într-un **folder de lucru separat** (git worktree), pe ramura `subiecte-noi/<data>`, **pornită din commit-ul live** — niciodată în checkout-ul principal (acolo pot lucra alte sesiuni, cu modificări nesalvate; nu schimbi ramura acolo, nu faci stash/reset):
  ```
  $live = ssh root@213.199.42.42 cat /opt/bacbuddy/LIVE_COMMIT
  git -C C:\Users\User\Desktop\Claude\bacbuddy worktree add ..\bacbuddy-sn-<data> -b subiecte-noi/<data> $live
  ```
  Toate comenzile de mai jos le rulezi din `..\bacbuddy-sn-<data>`, cu Python-ul proiectului principal: `$py = "C:\Users\User\Desktop\Claude\bacbuddy\.venv\Scripts\python.exe"` și `$env:EMBED_CACHE_DIR = "C:\Users\User\Desktop\Claude\bacbuddy\.cache\fastembed"` (modelul de căutare deja descărcat). PDF-urile `pending` de la rulări vechi sunt în `bacbuddy\data\incoming` (folder neurmărit de git): copiază-le în `data\incoming` din folderul de lucru înainte de Pasul 1.
  Pachetul conține tot site-ul: dacă pornește din altă versiune, aprobarea ar da înapoi ce s-a urcat între timp (`stage.ps1` și `apply.sh` refuză asta).
- Nu folosi `git add .` (folderele `2/` și `bac_pdfs/` nu se adaugă); adaugi fișierele pe nume.
- Nu ceri și nu atingi chei, parole, `.env`. Mailul îl trimite serverul (cheia e acolo).
- Doar Matematică **M_mate-info** și Informatică **C/C++, specializarea mate-info (MI)**.
- Un exercițiu intră pe site doar dacă trece verificările automate. Ce nu trece se lasă deoparte și se scrie în raport — nu se „repară” răspunsul ca să treacă.
- Costuri AI: dacă ai nevoie de apeluri plătite (OpenRouter) pentru teste, plafon 0,50 $ pe rulare; verifici suma reală pe OpenRouter.

## Pasul 0 — întâi verifici pachetul anterior
`ssh root@213.199.42.42 "ls /opt/bacbuddy/staging; cat /opt/bacbuddy/staging/*/DECISION /opt/bacbuddy/staging/*/DONE 2>/dev/null"`
- Dacă un pachet are `DECISION=approved` și `DONE` (și `apply.log` se termină cu „publicat pe site”): e pe site. Unește ramura în `main` din checkout-ul principal: `git -C ..\bacbuddy merge --ff-only refs/heads/subiecte-noi/<data>`, apoi `git -C ..\bacbuddy push origin main`, apoi șterge folderul de lucru (`git worktree remove --force ..\bacbuddy-sn-<data>`) și ramura. Dacă `main` are modificări nesalvate în aceleași fișiere ca ramura, nu uni: scrii asta în raportul/mailul rulării.
- `rejected`: întreabă-l ce n-a fost bine (dacă e în conversație) și notează în raportul următor.
- Încă fără decizie: amintește-i utilizatorului că așteaptă mailul; nu face pachet nou peste el.

## Pasul 1 — caută
`python -m app.exam_watch scan` (cu `.venv\Scripts\python`).
- Descarcă arhivele noi de pe `subiecte{an}.edu.ro/{an}/bacalaureat/Subiecte_si_bareme/`, `.../modeledesubiecte/probescrise/`, `.../simulare/simulare_bac_XII/` (anul curent și următorul) și păstrează în `data/incoming/` doar PDF-urile noi (după SHA-256; lista în `data/sources.json`).
- De lucrat = `new` (descărcate acum) **plus** `pending` (găsite la o rulare anterioară, dar încă nepregătite pentru site; le vezi și cu `python -m app.exam_watch pending`). Nu le ignora pe cele din `pending`.
- Dacă **și `new`, și `pending` sunt goale**: trimiți mailul „nimic nou” și te oprești:
  `ssh root@213.199.42.42 "cd /opt/bacbuddy && sudo -u bacbuddy .venv/bin/python -m app.review nothing '<ce ai verificat: câte arhive, ce ani, data>'"`
  (fiecare rulare se termină cu un mail, ca utilizatorul să știe că agentul a mers). Apoi îi spui utilizatorului „Nimic nou pe site-urile oficiale, ți-am trimis mail”.
- Dacă rularea se oprește din cauza unei erori (site-ul oficial nu răspunde etc.), trimiți tot un mail `nothing` cu subiectul „BacBuddy · agentul de subiecte: eroare” și textul erorii (al 3-lea argument e subiectul).
- Fiecare set = subiect + barem (aceeași arhivă, aceeași variantă). Set incomplet → îl treci în raport, nu îl procesezi.

## Pasul 2 — verifici că e bun
Pentru fiecare set: deschide PDF-urile și confirmă că e M_mate-info / informatică MI C/C++, că baremul corespunde subiectului (aceeași variantă) și că nu e o copie a unei sesiuni existente cu alt nume.

## Pasul 3 — îl pregătești (ca la sesiunile existente)
Denumire: `data/<materie>/NN_AAAA_<sesiune>_subiect.pdf` / `_barem.pdf`, NN = următorul număr liber (ex. `11_2027_model`, `12_2026_simulare`). Apoi, în ordinea asta:
1. **Căutare (tabul Întreabă):** `python -m app.ingest` → `index/`; apoi `python -m app.pdf_crops <sesiune>` (imaginile itemilor).
2. **Exerciții Quiz** — urmează exact forma intrărilor existente:
   - `app/quiz_bank.json`: enunț RO+EN, răspuns din barem, hint RO+EN, `ref` = `materie/sesiune/item`;
   - `app/barem_steps.json`: pașii din barem cu punctaje (mate), apoi `python -m app.barem_review` → 0 erori;
   - informatică II.1.b / II.1.d / II.2 / II.3: specificațiile din `app/info_ii.py` (B, D, EXACT) și `app/programs_ii.py`;
   - informatică II.1.c și III: `app/programs_iii.py` (model + idee oficială), apoi `programs_build` pe server, **într-o copie, nu în site-ul live**: `git archive -o $env:TEMP\pb.tar HEAD`, `scp` în `/tmp/pb-<data>.tar`, pe server `mkdir /tmp/pb-<data> && tar -xf /tmp/pb-<data>.tar -C /tmp/pb-<data> && chown -R bacbuddy /tmp/pb-<data> && cd /tmp/pb-<data> && sudo -u bacbuddy /opt/bacbuddy/.venv/bin/python -m app.programs_build`, apoi aduci înapoi `app/programs.json` cu `scp` și ștergi `/tmp/pb-<data>*`. Refuză orice model care nu ia tot punctajul pe teste;
   - capitolele vin singure din `app/chapters.py`; verifică noul exercițiu în distribuție.
3. **Marchează PDF-urile folosite** în `data/sources.json`: la fiecare PDF din `data/incoming` pus pe site, `used_as` = `materie/NN_..._subiect.pdf` (sau `_barem`) și `status` = `used`; altfel rămâne „pending” la fiecare rulare.
4. **Engleză:** subiect + barem — informatică prin `python -m app.en_overlay extract/apply`, matematică prin `app/en_docs.py` (JSON tradus de mână → PDF). Fiecare segment tradus complet.

## Pasul 4 — verifici tot
- `python -m app.verify_all` → `problems: 0` (grile = barem, II.1.a = barem, verificări exacte RO+EN, II.1.d, pașii din barem).
- Mate: pentru fiecare răspuns scurt nou, compară-l cu rândul din barem (cum s-a făcut la verificarea din 24 dec 2026) și scrie comparația în raport.
- Programele: rezultatul `programs_build` de pe server (toate modelele „full”).
- Pornește serverul local dacă e nevoie de o privire (NU pe portul 8000 — e ocupat de HIT-LAB).
- Costul real OpenRouter: pe server, din endpoint-ul `https://openrouter.ai/api/v1/key` cu `INFERENCE_API_KEY` din `.env` — afișezi doar `usage`/`usage_daily`, niciodată cheia.

## Pasul 5 — trimiți la aprobare
1. Commit pe ramura `subiecte-noi/<data>` (fișiere pe nume).
2. Scrie `staging-report.md` (în română, scurt): ce s-a găsit (arhivă, URL), ce exerciții au intrat (pe item), ce a fost lăsat deoparte și de ce, rezultatele verificărilor, costul AI.
3. `powershell -File deploy\stage.ps1 -Server root@213.199.42.42 -Id <data> -Summary "<ex: modelele 2027 la mate și info>" -Python $py -Pdfs "data\matematica\NN_..._subiect.pdf,data\matematica\NN_..._barem.pdf,..."` (căile din `data\<materie>\`, nu din `incoming`: din ele se află sesiunile noi)
   `stage.ps1` face singur rezumatul din mail (`app/review_pack.py`: materii, câte cerințe, verificări trecute/căzute, exemple). Previzualizare fără mail: pe server `python -m app.review send <id> /tmp/preview.html`.
4. Verifici pe server că mailul a plecat (`stage.ps1` scrie `sent`). Spune-i utilizatorului (dacă rularea e interactivă): pachetul așteaptă, a primit mail pe adresa de verificare (sau, dacă serverul nu are încă cheia Resend, mailul e în `/opt/bacbuddy/staging/<id>/mail.eml`).
După „Aprob” serverul publică singur (deploy/approvals/apply.sh) și trimite mail de confirmare; ramura se unește în `main` la rularea următoare (Pasul 0) sau când utilizatorul cere.
