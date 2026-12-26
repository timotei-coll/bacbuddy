// The inbox in the bottom-left corner: letters in sealed envelopes. A letter opens (the flap
// lifts, the paper unfolds) and is signed by hand in front of you. Who writes:
//   BacBuddy  - a new level (with the shareable card), records, the week's summary, new exam
//               papers, the countdown to the Baccalaureate (each student sets their own exam date);
//   Profesorul - written by the AI from the student's history (after a mock exam, or advice every
//               few days; 1 a day and 5 $ a month in all, see app/letters.py), else from templates.
// Everything stays in this browser (localStorage), like the points.
"use strict";

const IB = {
  ro: {
    inbox: "Scrisori", empty: "Nicio scrisoare încă.", close: "Închide", back: "← Înapoi la scrisori",
    from: { bacbuddy: "BacBuddy", prof: "Profesorul" }, sign: { bacbuddy: "BacBuddy", prof: "Profesorul" },
    dear: "Dragă elevule,",
    levelT: (n) => `Felicitări: ${n}!`,
    levelB: (n, f, m, pts) => `Ai ajuns la nivelul **${n}**, cu ${pts} de puncte strânse până acum.\n\n${m}\n\nDe azi, tot site-ul îți vorbește cu un font nou, ${f}, iar pagina a luat culoarea copacului tău. Mai jos e cardul tău, dacă vrei să te lauzi puțin.`,
    share: "Distribuie", download: "Descarcă",
    bacAskT: "Când dai Bacalaureatul?", bacAskB: "Ca să știu cât timp mai avem, spune-mi data primei tale probe scrise. Îți scriu din când în când câte zile au rămas, ca să le folosim bine.",
    bacSave: "Salvează data", bacSaved: (d) => `Am notat: ${d}. Ne vedem acolo! 🎓`, bacChange: "Schimbă data Bacalaureatului",
    bacT: (d) => d === 1 ? "Mâine e Bacalaureatul!" : `Mai sunt ${d} zile până la Bacalaureat`,
    bacB: (d) => d === 1 ? "Mâine e ziua. Ai muncit pentru asta. Dormi bine, mănâncă ceva bun și intră liniștit: știi mai mult decât crezi. Baftă! 🍀"
      : d <= 7 ? `Încă ${d} zile. Acum nu mai învățăm lucruri noi: repetăm ce știm, facem câte o simulare și ne odihnim.`
      : d <= 30 ? `Încă ${d} zile. E momentul simulărilor complete: câte una pe săptămână, cu ceasul pornit, ca la examen.`
      : `Încă ${d} zile. E timp destul dacă lucrăm puțin în fiecare zi: câteva probleme pe zi fac diferența.`,
    weekT: "Săptămâna ta pe BacBuddy",
    weekB: (w) => `Săptămâna asta ai strâns **${w.points} de puncte**; copacul tău e acum **${w.level}**.` +
      (w.n ? `\n\nAi lucrat **${w.n} ${w.n === 1 ? "problemă" : "probleme"}**${w.best ? `; cel mai bine ți-a mers la **${w.best}**` : ""}${w.weak && w.weak !== w.best ? `, iar **${w.weak}** mai vrea puțină atenție` : ""}.` : "") +
      `\n\nPunctele rămân ale tale, deci fiecare săptămână îl duce mai aproape de copacul de aur. Hai mai departe!`,
    recT: { full: "Primul tău 10/10!", prog: "Primul program perfect!", streak: (n) => `${n} răspunsuri corecte la rând!`, days: (n) => `${n} zile la rând pe BacBuddy` },
    recB: { full: "Ai luat toate punctele pe o rezolvare completă, ca la examen. Exact așa arată o lucrare de 10. Ține minte cum ai gândit-o!",
            prog: "Programul tău a trecut toate testele din prima. Corectorul de la Bacalaureat ar fi mulțumit. 👏",
            streak: (n) => `${n} la rând, fără greșeală. Asta e concentrare adevărată!`,
            days: (n) => `Ai intrat ${n} zile la rând. Puțin în fiecare zi bate mult o dată pe lună.` },
    newT: "Au apărut subiecte noi!", newB: (l) => `Am adăugat pe site:\n\n${l.map(x => "- " + x).join("\n")}\n\nLe găsești în Quiz și în simulări.`,
    tryNew: "Încearcă o problemă", toProf: "Vorbește cu Profesorul",
    profT: "Un gând de la Profesor", simT: "Despre simularea ta",
    revT: "Azi reluăm câteva probleme", redo: "↻ Reia",
    revB: (n, again) => again ? `Le-ai greșit acum mai bine de o săptămână. Acum e momentul ideal să le reiei: dacă îți ies, rămân ale tale pentru Bacalaureat.`
      : `Acum câteva zile ${n === 1 ? "o problemă nu ți-a ieșit" : "câteva probleme nu ți-au ieșit"}. Creierul ține minte cel mai bine când revii după câteva zile, nu imediat. Reia-le acum, fără grabă:`,
    profB: (c) => c ? `M-am uitat peste ce ai lucrat. La **${c}** încă pierzi puncte, așa că săptămâna asta hai să facem acolo câteva probleme în fiecare zi. Ia-le pe rând și citește baremul după fiecare: acolo se văd punctele pe care le lași pe masă.`
      : "Mă bucur că lucrezi. Ca să-ți pot da sfaturi pe măsură, mai fă câteva probleme din capitole diferite, apoi îți scriu exact unde merită să insistăm.",
    simB: (n) => `Am văzut simularea${n ? ` (${n})` : ""}. Cel mai important lucru acum: uită-te la itemii unde ai pierdut puncte și refă-i în Quiz, din același capitol. Nota de la o simulare nu e o sentință, e o hartă.`,
  },
  en: {
    inbox: "Letters", empty: "No letters yet.", close: "Close", back: "← Back to letters",
    from: { bacbuddy: "BacBuddy", prof: "The Profesor" }, sign: { bacbuddy: "BacBuddy", prof: "Profesorul" },
    dear: "Dear student,",
    levelT: (n) => `Congratulations: ${n}!`,
    levelB: (n, f, m, pts) => `You reached **${n}**, with ${pts} points so far.\n\n${m}\n\nFrom today the whole site speaks to you in a new font, ${f}, and the page took the colour of your tree. Your card is below, if you want to show off a little.`,
    share: "Share", download: "Download",
    bacAskT: "When is your Baccalaureate?", bacAskB: "So I know how much time we have, tell me the date of your first written exam. Now and then I'll write how many days are left, so we use them well.",
    bacSave: "Save the date", bacSaved: (d) => `Noted: ${d}. See you there! 🎓`, bacChange: "Change the Baccalaureate date",
    bacT: (d) => d === 1 ? "The Baccalaureate is tomorrow!" : `${d} days to the Baccalaureate`,
    bacB: (d) => d === 1 ? "Tomorrow is the day. You worked for it. Sleep well, eat something good and walk in calm: you know more than you think. Good luck! 🍀"
      : d <= 7 ? `${d} more days. No new topics now: we revise what we know, do one mock exam and rest.`
      : d <= 30 ? `${d} more days. Time for full mock exams: one a week, with the clock running, like the real thing.`
      : `${d} more days. Plenty of time if we work a little every day: a few problems a day make the difference.`,
    weekT: "Your week on BacBuddy",
    weekB: (w) => `This week you earned **${w.points} points**; your tree is now **${w.level}**.` +
      (w.n ? `\n\nYou worked on **${w.n} ${w.n === 1 ? "problem" : "problems"}**${w.best ? `; your best chapter was **${w.best}**` : ""}${w.weak && w.weak !== w.best ? `, and **${w.weak}** needs a bit more care` : ""}.` : "") +
      `\n\nThe points stay yours, so every week brings it closer to the golden tree. Keep going!`,
    recT: { full: "Your first 10/10!", prog: "Your first perfect program!", streak: (n) => `${n} correct answers in a row!`, days: (n) => `${n} days in a row on BacBuddy` },
    recB: { full: "Full marks on a complete written solution, exam style. That is what a 10 looks like. Remember how you thought it through!",
            prog: "Your program passed every test at the first run. The Baccalaureate examiner would be pleased. 👏",
            streak: (n) => `${n} in a row, no mistakes. That's real focus!`,
            days: (n) => `You came ${n} days in a row. A little every day beats a lot once a month.` },
    newT: "New exam papers are in!", newB: (l) => `New on the site:\n\n${l.map(x => "- " + x).join("\n")}\n\nYou'll find them in Quiz and in the mock exams.`,
    tryNew: "Try a problem", toProf: "Talk to the Profesor",
    profT: "A thought from the Profesor", simT: "About your mock exam",
    revT: "Today we revisit a few problems", redo: "↻ Redo",
    revB: (n, again) => again ? `You got these wrong more than a week ago. Now is the ideal moment to redo them: once they work, they stay yours for the Baccalaureate.`
      : `A few days ago ${n === 1 ? "one problem didn't work out" : "a few problems didn't work out"}. Memory holds best when you come back after a few days, not right away. Redo them now, calmly:`,
    profB: (c) => c ? `I looked at what you've done. You still lose points on **${c}**, so this week let's do a few problems there every day. One at a time, and read the barem after each: that's where the points you leave on the table show.`
      : "I'm glad you're practising. To give you advice that fits, do a few more problems from different chapters, then I'll write exactly where it's worth insisting.",
    simB: (n) => `I saw your mock exam${n ? ` (${n})` : ""}. Most important now: look at the items where you lost points and redo them in Quiz, from the same chapter. A mock exam grade is not a sentence, it's a map.`,
  },
};
const ibT = () => IB[lang] || IB.ro;

// A letter keeps what it was written from (tpl: the kind and its numbers; i18n: the AI's letter in
// both languages), so it reads in the page's language whatever the language was when it came.
const ibName = (x) => !x ? "" : typeof x === "string" ? x : (x[lang] || x.ro || "");
function ibCompose(p) {
  const t = ibT(), belt = (i) => (BELTS[i] || BELTS[0])[lang], f = (x, n) => typeof x === "function" ? x(n) : x;
  switch (p.k) {
    case "level": return { title: t.levelT(belt(p.i)), body: t.levelB(belt(p.i), (BELTS[p.i] || BELTS[0]).font, MOTIVATION[lang][p.i] || "", p.pts) };
    case "bacAsk": return { title: t.bacAskT, body: t.bacAskB };
    case "bac": return { title: t.bacT(p.days), body: t.bacB(p.days) };
    case "week": return { title: t.weekT, body: t.weekB({ ...p.w, level: belt(p.w.lv), best: ibName(p.w.best), weak: ibName(p.w.weak) }) };
    case "record": return t.recT[p.what] ? { title: f(t.recT[p.what], p.n), body: f(t.recB[p.what], p.n) } : null;
    case "new": return { title: t.newT, body: t.newB(p.list.map(x => typeof srcLabel === "function" ? srcLabel(x) : x)) };
    case "prof": return { title: t.profT, body: t.profB(ibName(p.weak)) };
    case "sim": return { title: t.simT, body: t.simB(p.label || "") };
    case "rev": return { title: t.revT, body: t.revB(p.n, p.again) };
    case "sync": if (typeof syT === "function") { const s = syT(); return { title: s.introT, body: s.introB }; }
  }
  return null;
}
// letters kept before tpl existed: recognised from their key or title, where that is enough
function ibOld(l) {
  const k = l.key || "", a = l.act || {}, num = +((l.title || "").match(/\d+/) || [0])[0];
  let m;
  if ((m = k.match(/^level-(\d+)$/))) return ibCompose({ k: "level", i: +m[1], pts: a.points || 0 });
  if (k === "bac-ask") return ibCompose({ k: "bacAsk" });
  if (k === "sync-intro") return ibCompose({ k: "sync" });
  if (/^bac-.+-\d+$/.test(k)) return ibCompose({ k: "bac", days: num || 1 });
  if (k.startsWith("rev-")) return ibCompose({ k: "rev", n: (a.items || []).length || 1, again: /săptămân|a week ago/.test(l.body || "") });
  if (l.kind === "record")
    for (const L of ["ro", "en"]) for (const [what, v] of Object.entries(IB[L].recT))
      if ((typeof v === "function" ? v(num) : v) === l.title) return ibCompose({ k: "record", what, n: num });
  return null;
}
function ibText(l) {
  return (l.i18n && l.i18n[lang]) || (l.tpl && ibCompose(l.tpl)) || ibOld(l) || l;
}
const IB_MAX = 40, BAC_MARKS = [365, 200, 100, 60, 30, 14, 7, 3, 1];

// the same letter twice (same key, or the same title and text): one stays, read if any copy was read
function ibDedupe(list) {
  const seen = new Map(), out = [];
  for (const x of [...list].sort((a, b) => a.ts - b.ts)) {
    const ks = [x.key, `${x.kind}|${x.title}|${x.body}`].filter(Boolean), k = ks.find(k => seen.has(k));
    if (k) { if (x.read) seen.get(k).read = true; continue; }
    ks.forEach(k => seen.set(k, x)); out.push(x);
  }
  return out.sort((a, b) => b.ts - a.ts);
}
function ibLoad() { try { return ibDedupe(JSON.parse(store("bb_inbox") || "[]")); } catch (e) { return []; } }
function ibSave(list) { store("bb_inbox", JSON.stringify(list.slice(0, IB_MAX))); if (typeof syncSoon === "function") syncSoon(); }
function ibMeta(patch) {
  let m = {}; try { m = JSON.parse(store("bb_inbox_meta") || "{}"); } catch (e) {}
  if (patch) { m = { ...m, ...patch }; store("bb_inbox_meta", JSON.stringify(m)); if (typeof syncSoon === "function") syncSoon(); }
  return m;
}
const ibDay = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

// ---------- the corner button ----------
function ibButton() {
  let b = document.getElementById("inbox-btn");
  if (b) return b;
  b = document.createElement("button");
  b.id = "inbox-btn"; b.type = "button";
  b.innerHTML = `<svg viewBox="0 0 40 30" aria-hidden="true"><rect x="1.5" y="1.5" width="37" height="27" rx="3.5"/><path d="M2.5 3.5 20 17 37.5 3.5"/></svg><i class="ib-n hidden"></i>`;
  b.onclick = () => ibOpen();
  document.body.appendChild(b);
  return b;
}
function ibBadge() {
  const b = ibButton(), n = ibLoad().filter(x => !x.read).length, t = ibT();
  const i = b.querySelector(".ib-n"); i.textContent = n > 9 ? "9+" : n; i.classList.toggle("hidden", !n);
  b.setAttribute("aria-label", `${t.inbox}${n ? ` (${n})` : ""}`); b.title = t.inbox;
}

// a new letter; fly: {x, y} = where the envelope starts its flight to the corner
function inboxAdd(letter, fly) {
  const list = ibLoad();
  if (letter.key && list.some(x => x.key === letter.key)) return;
  const l = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), ts: Date.now(), read: false, from: "bacbuddy", ...letter };
  list.unshift(l); ibSave(list);
  const b = ibButton();
  const land = () => { ibBadge(); if (!STILL) { b.classList.remove("ib-bump"); void b.offsetWidth; b.classList.add("ib-bump"); } };
  if (!fly || STILL) { land(); return l; }
  const env = document.createElement("div"); env.className = "ib-fly"; env.innerHTML = ibEnvelope(l, true);
  document.body.appendChild(env); sfx("fly");
  const r = b.getBoundingClientRect(), x1 = r.left + r.width / 2, y1 = r.top + r.height / 2;
  env.animate([
    { transform: `translate(${fly.x}px, ${fly.y}px) translate(-50%,-50%) scale(1.4) rotate(-8deg)`, opacity: 0 },
    { transform: `translate(${fly.x}px, ${fly.y - 40}px) translate(-50%,-50%) scale(1.4) rotate(-4deg)`, opacity: 1, offset: 0.2 },
    { transform: `translate(${(fly.x + x1) / 2}px, ${Math.min(fly.y, y1) - 120}px) translate(-50%,-50%) scale(.9) rotate(10deg)`, offset: 0.6 },
    { transform: `translate(${x1}px, ${y1}px) translate(-50%,-50%) scale(.35) rotate(0)`, opacity: 0.9 }],
    { duration: 1300, easing: "cubic-bezier(.45,.05,.3,1)", fill: "forwards" }).onfinish = () => { env.remove(); land(); };
  return l;
}

const IB_SEAL = { level: "var(--lv)", record: "#c8642c", week: "#d4a93a", bac: "#b0392f", new: "#2f6b55", prof: "#1f3a2e" };
function ibEnvelope(l, big) {
  return `<span class="ib-env${big ? " big" : ""}"><span class="ib-flap"></span><span class="ib-seal" style="background:${IB_SEAL[l.kind] || "var(--lv)"}">${l.from === "prof" ? "P" : "B"}</span></span>`;
}

// ---------- the drawer with the list ----------
function ibOpen(id) {
  let d = document.getElementById("inbox");
  if (!d) {
    d = document.createElement("div"); d.id = "inbox"; d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true");
    document.body.appendChild(d);
    d.addEventListener("click", (e) => { if (e.target === d) ibClose(); });
    d.addEventListener("keydown", (e) => { if (e.key === "Escape") ibClose(); });
  }
  d.classList.remove("hidden"); document.body.classList.add("ib-on");
  if (id) ibRead(id); else ibList();
}
function ibClose() {
  const d = document.getElementById("inbox"); if (!d) return;
  d.classList.add("hidden"); document.body.classList.remove("ib-on"); ibBadge();
  document.getElementById("inbox-btn")?.focus();
}
function ibList() {
  const d = document.getElementById("inbox"), t = ibT(), list = ibLoad();
  const date = (ts) => new Date(ts).toLocaleDateString(lang === "ro" ? "ro-RO" : "en-GB", { day: "numeric", month: "short" });
  d.innerHTML = `<div class="ib-drawer"><div class="ib-head"><h2>✉ ${t.inbox}</h2><button class="ib-x" type="button" aria-label="${t.close}">✕</button></div>
    ${list.length ? `<div class="ib-list">${list.map(l => `<button class="ib-item${l.read ? "" : " new"}" type="button" data-id="${l.id}">
      ${ibEnvelope(l)}<span class="ib-meta"><b>${esc(ibText(l).title)}</b><small>${esc(t.from[l.from] || l.from)} · ${esc(date(l.ts))}</small></span></button>`).join("")}</div>`
      : `<p class="ib-empty">${t.empty}</p>`}
    <div class="ib-foot">${typeof syncPanel === "function" ? `<button class="ib-link" type="button" id="ib-sync">${syT().open}</button>` : ""}
    ${store("bb_bac_date") ? `<button class="ib-link" type="button" id="ib-bac">${t.bacChange}</button>` : ""}</div></div>`;
  d.querySelector(".ib-x").onclick = ibClose;
  d.querySelectorAll(".ib-item").forEach(b => b.onclick = () => ibRead(b.dataset.id));
  const sy = d.querySelector("#ib-sync"); if (sy) sy.onclick = () => syncPanel("show");
  const bac = d.querySelector("#ib-bac"); if (bac) bac.onclick = () => { const l = ibBacAsk(true); ibRead(l.id); };
  (d.querySelector(".ib-item") || d.querySelector(".ib-x")).focus();
}

// ---------- reading a letter: the flap lifts, the paper comes out, the signature writes itself ----------
function ibRead(id) {
  const d = document.getElementById("inbox"), t = ibT(), list = ibLoad(), l = list.find(x => x.id === id);
  if (!l) { ibList(); return; }
  l.read = true; ibSave(list); ibBadge(); if (!STILL) sfx("open");
  const when = new Date(l.ts).toLocaleDateString(lang === "ro" ? "ro-RO" : "en-GB", { day: "numeric", month: "long", year: "numeric" });
  const sign = t.sign[l.from] || "BacBuddy", tx = ibText(l);
  d.innerHTML = `<div class="ib-stage${STILL ? " still" : ""}">
    <button class="ib-back" type="button">${t.back}</button>
    <div class="ib-open">${ibEnvelope(l, true)}</div>
    <article class="ib-paper" tabindex="-1">
      <div class="ib-date">${esc(when)}</div>
      <h3>${esc(tx.title)}</h3>
      <p class="ib-dear">${t.dear}</p>
      <div class="ib-body">${typeof render === "function" ? render(tx.body || "", "l" + l.id, false) : esc(tx.body || "")}</div>
      <div class="ib-acts"></div>
      <svg class="ib-sign" viewBox="0 0 340 90" aria-label="${esc(sign)}"><text x="8" y="66">${esc(sign)}</text></svg>
    </article></div>`;
  d.querySelector(".ib-back").onclick = ibList;
  if (typeof renderMath === "function") renderMath(d.querySelector(".ib-body"));
  ibActions(l, d.querySelector(".ib-acts"));
  // the signature: draw the outline with the pen, then fill the ink
  const txt = d.querySelector(".ib-sign text");
  requestAnimationFrame(() => {
    let len = 900; try { len = Math.ceil(txt.getComputedTextLength() * 3.2); } catch (e) {}
    txt.style.strokeDasharray = len; txt.style.strokeDashoffset = STILL ? 0 : len;
    if (!STILL) txt.animate([{ strokeDashoffset: len }, { strokeDashoffset: 0 }], { duration: 2200, delay: 1100, easing: "ease-in-out", fill: "forwards" });
  });
  setTimeout(() => d.querySelector(".ib-paper")?.focus(), STILL ? 0 : 900);
}

function ibActions(l, box) {
  const t = ibT(), a = l.act || {};
  if (a.type === "card" && typeof drawCard === "function") {
    const canvas = drawCard(a.level), url = canvas.toDataURL("image/png"), b = BELTS[a.level];
    box.innerHTML = `<img class="ib-card" alt="card" src="${url}"><div class="row"><button class="btn" type="button" id="ib-share">${t.share}</button>
      <a class="btn ghost" id="ib-dl" download="bacbuddy-${b.en.replace(/ /g, "-").toLowerCase()}.png" href="${url}" style="text-decoration:none">${t.download}</a></div>`;
    const log = () => { try { post("/api/event", { kind: "share_card" }); } catch (e) {} };
    box.querySelector("#ib-dl").onclick = log;
    box.querySelector("#ib-share").onclick = () => canvas.toBlob(async (blob) => {
      const file = new File([blob], "bacbuddy.png", { type: "image/png" });
      const data = { title: "BacBuddy", text: `${b[lang]} · ${T[lang].cardLine(a.points || score.points)} · ${location.origin}`, files: [file] };
      try { if (navigator.canShare && navigator.canShare(data)) { await navigator.share(data); log(); } else box.querySelector("#ib-dl").click(); } catch (e) {}
    });
  } else if (a.type === "bac") {
    const cur = store("bb_bac_date") || "";
    box.innerHTML = `<div class="row"><input type="date" id="ib-date" value="${esc(cur)}" min="${ibDay()}"><button class="btn" type="button" id="ib-save">${t.bacSave}</button></div><p class="muted" id="ib-ok"></p>`;
    box.querySelector("#ib-save").onclick = () => {
      const v = box.querySelector("#ib-date").value; if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) { box.querySelector("#ib-date").focus(); return; }
      store("bb_bac_date", v); store("bb_bac_ts", String(Date.now())); ibMeta({ bacSent: [] });
      box.querySelector("#ib-ok").textContent = t.bacSaved(new Date(v + "T12:00").toLocaleDateString(lang === "ro" ? "ro-RO" : "en-GB", { day: "numeric", month: "long", year: "numeric" }));
      setTimeout(ibCountdown, 400);
    };
  } else if (a.type === "redo") {
    box.innerHTML = (a.items || []).map((x, k) => `<div class="ib-redo"><span>${esc(typeof srcLabel === "function" ? srcLabel(x.label) : x.label)}</span><button class="btn ghost" type="button" data-k="${k}">${t.redo}</button></div>`).join("");
    box.querySelectorAll("button").forEach(b => b.onclick = () => {
      const x = a.items[+b.dataset.k]; ibClose(); showTab("quiz");
      if (x.subject && $("quiz-subject").value !== x.subject) $("quiz-subject").value = x.subject;
      newQuiz({ item: x.id }); setTimeout(() => $("view-quiz")?.scrollIntoView({ behavior: STILL ? "auto" : "smooth", block: "start" }), 80);
    });
  } else if (a.type === "sync" && typeof syncPanel === "function") {
    box.innerHTML = `<button class="btn" type="button">${syT().open}</button>`;
    box.querySelector("button").onclick = () => syncPanel("show");
  } else if (a.type === "quiz") {
    box.innerHTML = `<button class="btn" type="button">${t.tryNew}</button>`;
    box.querySelector("button").onclick = () => { ibClose(); showTab("quiz"); newQuiz(a.chapter ? { chapter: a.chapter } : {}); setTimeout(() => $("view-quiz")?.scrollIntoView({ behavior: STILL ? "auto" : "smooth", block: "start" }), 80); };
  } else if (a.type === "prof") {
    box.innerHTML = `<button class="btn" type="button">${t.toProf}</button>`;
    box.querySelector("button").onclick = () => { ibClose(); if (typeof openTutor === "function" && !document.body.classList.contains("prof")) openTutor(); };
  }
}

// ---------- what writes letters ----------
function inboxLevel(i, from) {
  const b = BELTS[i], t = ibT();
  return inboxAdd({ kind: "level", key: `level-${i}`, title: t.levelT(b[lang]), tpl: { k: "level", i, pts: score.points },
    body: t.levelB(b[lang], b.font, MOTIVATION[lang][i] || "", score.points), act: { type: "card", level: i, points: score.points } }, from);
}
function ibBacAsk(force) {
  const t = ibT();
  return inboxAdd({ kind: "bac", key: force ? undefined : "bac-ask", title: t.bacAskT, body: t.bacAskB, tpl: { k: "bacAsk" }, act: { type: "bac" } }) ||
    ibLoad().find(x => x.key === "bac-ask");
}
function ibCountdown() {
  const v = store("bb_bac_date"); if (!v) return;
  const days = Math.ceil((new Date(v + "T08:00") - new Date()) / 86400000); if (days < 1) return;
  const sent = (ibMeta().bacSent || []).map(String), mark = BAC_MARKS.filter(m => days <= m).pop();
  if (mark === undefined || sent.includes(String(mark))) return;     // the server keeps them as text
  ibMeta({ bacSent: sent.concat(String(mark)) });
  const t = ibT();
  inboxAdd({ kind: "bac", key: `bac-${v}-${mark}`, title: t.bacT(days), body: t.bacB(days), tpl: { k: "bac", days }, act: { type: "quiz" } });
}
function ibDaysInRow() {
  const m = ibMeta(), days = new Set(m.days || []), today = ibDay();
  if (days.has(today)) return;
  days.add(today);
  const list = [...days].sort().slice(-60); ibMeta({ days: list });
  let n = 0; for (let d = new Date(); days.has(ibDay(d)); d.setDate(d.getDate() - 1)) n++;
  if ([3, 7, 14, 30].includes(n)) ibRecord("days", n);
}
function ibRecord(what, n) {
  const t = ibT(), m = ibMeta(), done = m.records || [], key = what + (n || "");
  if (done.includes(key)) return;
  ibMeta({ records: done.concat(key) });
  const title = typeof t.recT[what] === "function" ? t.recT[what](n) : t.recT[what];
  const body = typeof t.recB[what] === "function" ? t.recB[what](n) : t.recB[what];
  const c = document.getElementById("tree-c")?.getBoundingClientRect();
  inboxAdd({ kind: "record", title, body, tpl: { k: "record", what, n } }, c && c.width ? { x: c.left + c.width / 2, y: c.top + c.height / 2 } : null);
}
// the week's summary: on Sunday evening, or at the first visit of a new week for the one that ended
async function ibWeek() {
  const m = ibMeta(), now = new Date(), t = ibT();
  let week = null, points = 0;
  if (now.getDay() === 0 && now.getHours() >= 18 && m.weekSent !== score.week) { week = score.week; points = score.weekPts || 0; }
  else {
    let prev = null; try { prev = JSON.parse(store("bb_prev_week") || "null"); } catch (e) {}
    if (prev && prev.week !== score.week && m.weekSent !== prev.week && prev.points > 0) { week = prev.week; points = prev.points; }
  }
  if (!week) return;
  ibMeta({ weekSent: week });
  if (!points) return;
  const lv = beltIndex(score.points), w = { points, level: BELTS[lv][lang], n: 0, best: "", weak: "" }, keep = { points, lv, n: 0, best: "", weak: "" };
  try {     // what was worked on in the last 7 days, from the score history
    const r = await post("/api/history", { token }), since = Date.now() / 1000 - 7 * 86400;
    const items = (r.items || []).filter(x => x.ts >= since); w.n = items.length;
    const by = {};
    items.forEach(x => { if (!x.chapter || !x.max) return; const c = by[x.chapter] || (by[x.chapter] = [0, 0]); c[0] += x.score; c[1] += x.max; });
    const ch = Object.entries(by).map(([k, [s, mx]]) => [k, s / mx]).sort((a, b) => b[1] - a[1]);
    let names = {}; try { names = (await post("/api/progress", { token, lang })).names || {}; } catch (e) {}
    const nm = (k) => names[k] ? { ro: names[k][0], en: names[k][1] } : "";     // never the bare key (m_progresii)
    w.n = keep.n = items.length;
    if (ch.length) { keep.best = nm(ch[0][0]); keep.weak = ch.length > 1 ? nm(ch[ch.length - 1][0]) : ""; }
    w.best = ibName(keep.best); w.weak = ibName(keep.weak);
  } catch (e) {}
  inboxAdd({ kind: "week", key: "week-" + week, title: t.weekT, body: t.weekB(w), tpl: { k: "week", w: keep }, act: { type: "quiz" } });
}
async function ibSessions() {
  try {
    const r = await (await fetch("/api/sessions")).json(), all = r.sessions || [], m = ibMeta();
    if (!m.sessions) { ibMeta({ sessions: all }); return; }      // the first visit: nothing is "new"
    const fresh = all.filter(s => !m.sessions.includes(s));
    if (!fresh.length) return;
    ibMeta({ sessions: all });
    const t = ibT();
    inboxAdd({ kind: "new", title: t.newT, body: t.newB(fresh.map(x => typeof srcLabel === "function" ? srcLabel(x) : x)), tpl: { k: "new", list: fresh }, act: { type: "quiz" } });
  } catch (e) {}
}
// the Profesor: written by the AI when the server allows (1 a day, 5 $ a month), else a template
async function ibProf(reason, extra) {
  const t = ibT();
  let title = reason === "sim" ? t.simT : t.profT, body = "", tpl = null, i18n = null;
  if (typeof isPro === "function" && !isPro()) return;      // the Profesor's letters are Pro
  try {
    const r = await post("/api/letter", { token, reason });
    if (r.title && r.body) { title = r.title; body = r.body; i18n = r.i18n || null; }
    else if (r.error === "today" || r.error === "no_data" || r.error === "no_owner") { if (reason !== "sim") return; }
  } catch (e) {}
  if (!body) {
    if (reason === "sim") { body = t.simB(extra || ""); tpl = { k: "sim", label: extra || "" }; }
    else {
      let weak = "";
      try {
        const p = await post("/api/progress", { token, lang }), n = (p.names || {})[p.weakest_key];
        weak = n ? { ro: n[0], en: n[1] } : (p.weakest || "");
      } catch (e) {}
      body = t.profB(ibName(weak)); tpl = { k: "prof", weak };
    }
  }
  inboxAdd({ kind: "prof", from: "prof", title, body, tpl, i18n, act: { type: reason === "sim" ? "quiz" : "prof" } });
  ibMeta({ profAt: Date.now() });
}
// spaced repetition: an official problem you got wrong comes back after 3 days, and once more a week
// after that, unless you solved it fully in between (from the score history; one letter a day)
async function ibReview() {
  const m = ibMeta(), today = ibDay();
  if (m.revDay === today) return;
  let items = [];
  try { items = (await post("/api/history", { token })).items || []; } catch (e) { return; }
  const last = {};
  items.forEach(x => { if (x.item && (!last[x.item] || x.ts > last[x.item].ts)) last[x.item] = x; });
  const rev = m.rev || {}, now = Date.now() / 1000, DAY = 86400, due = [];
  Object.values(last).forEach(x => {
    if (!x.max || x.score >= x.max) return;                     // solved fully: nothing to review
    const r = rev[x.item] || { stage: 0, at: 0 };
    const since = (now - Math.max(x.ts, r.at)) / DAY;
    if ((r.stage === 0 && since >= 3) || (r.stage === 1 && since >= 7)) due.push([x, r.stage]);
  });
  if (!due.length) return;
  due.sort((a, b) => a[0].ts - b[0].ts);
  const pick = due.slice(0, 3), again = pick.every(([, st]) => st === 1), t = ibT();
  pick.forEach(([x, st]) => { rev[x.item] = { stage: st + 1, at: now }; });
  ibMeta({ rev, revDay: today });
  inboxAdd({ kind: "prof", from: "prof", key: "rev-" + today, title: t.revT, body: t.revB(pick.length, again), tpl: { k: "rev", n: pick.length, again },
    act: { type: "redo", items: pick.map(([x]) => ({ id: x.item, label: x.label, subject: x.subject })) } });
}
// the page tells the inbox what happened (index.html, sim.js)
function inboxHook(what, data) {
  try {
    if (what === "solved" && data.full && (data.kind === "program" || data.kind === "redactare")) ibRecord(data.kind === "program" ? "prog" : "full");
    if (what === "streak" && [5, 10, 20].includes(data)) ibRecord("streak", data);
    if (what === "sim_done") ibProf("sim", data && data.label);
  } catch (e) {}
}

function inboxInit() {
  ibBadge();
  if (!store("bb_bac_date")) ibBacAsk();
  ibDaysInRow(); ibCountdown();
  setTimeout(() => {
    ibWeek(); ibSessions(); ibReview();
    // advice from the Profesor every 4 days, once there is something to talk about
    const m = ibMeta();
    if (Date.now() - (m.profAt || 0) > 4 * 86400000 && (m.days || []).length >= 2) ibProf("advice");
  }, 4000);
}
