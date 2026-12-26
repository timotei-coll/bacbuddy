// "Misiunea": in the Profesor mode every message goes to the agent (app/mission.py). It shows its steps
// live (in the chat while it works, then in the journal on the right), opens the exercises itself, and
// decides again after every attempt. The goal stays in the right margin; while an exercise is open the
// crown is small and a bar in the corner keeps the goal, the step and what the agent says.
// Uses index.html ($, lang, post, esc, render, renderMath, store, token, client, showTab, newQuiz,
// currentQuiz, toast), tutor.js (tutorSend, tutorRender, tutorMsgs, tutorBusy, tutorStore, tutorMsgHtml,
// tutorAction, tutorAfterAttempt, pt) and prof.js (profOn, profMini, profWire, profRing).
const MS = {
  ro: { goal: "Scopul tău", today: "Azi",
        road: (n, g) => n > 0 ? `Pentru ${g} îți lipsesc ~${n} puncte` : `Ești pe drumul spre ${g}: ține-o tot așa!`,
        roadNow: (p, g) => `acum ~${p}/90 puncte · nota ~${g}`, rough: (n) => `estimare aproximativă: doar ${n} ${n === 1 ? "exercițiu lucrat" : "exerciții lucrate"}`,
        notTried: "netestat", streak: (n) => n === 1 ? "🔥 1 zi" : `🔥 ${n} zile la rând`,
        daily: "Misiunea zilei", dailyLine: (d) => `~${d.minutes} min · ${d.reviews ? `${d.reviews} reluări${d.chapters.length ? " + " : ""}` : ""}${d.chapters.join(", ")}`,
        start: "Începe", dailyDone: "✅ Făcută azi", dailyAgain: "Încă o sesiune", week: "Săptămâna ta",
        par: "Raport pentru părinți", parInvite: "📧 Trimite-le raportul", parEmail: "Adresa de e-mail a părintelui",
        parName: "Cum să-ți spună în raport (opțional, ex. Andrei)", parSend: "Trimite invitația", cancel: "Renunț",
        parNote: "O dată pe săptămână, duminică seara, părintele primește progresul tău (zile lucrate, nota estimată, simulări) și cel mult două sfaturi pentru părinți, bazate pe felul în care lucrezi. Nu primește răspunsurile tale și nici conversațiile cu Profesorul. Raportul pornește doar după ce părintele confirmă din mail.",
        parPending: (e) => `⏳ Așteaptă confirmarea de la ${e}`, parActive: (e) => `✅ Merge la ${e}, duminică seara`,
        parStoppedParent: "Părintele a oprit raportul.", parStoppedYou: "Ai oprit raportul.",
        parStop: "Oprește raportul", parStopQ: "Sigur? Părintele va primi un mail că raportul a fost oprit.", parStopQPending: "Sigur? Invitația trimisă nu va mai fi valabilă.", yesStop: "Da, opresc",
        parAgain: "Trimite o invitație nouă",
        gateT: "Înainte să începi: adresa unui părinte", gateGo: "Trimite și continuă", gateOut: "Ies din Profesor",
        gateB: "Modul Pro include un raport săptămânal pentru părinți. Scrie adresa de e-mail a unui părinte: îi trimitem un mail să confirme.",
        gateLock: "Verifică adresa: după ce o trimiți nu o mai poți schimba. Dacă părintele nu confirmă în 14 zile, ți-o cerem din nou.",
        parLocked: "Adresa a fost deja trimisă.", parActiveOnly: (e) => `✅ Raportul merge la ${e}, duminică seara`,
        parExpired: "",  parSent: "Invitația a plecat. Raportul pornește când părintele confirmă.",
        parErr: { email: "Adresa nu pare corectă.", limit: "Ai trimis deja 3 invitații azi. Încearcă mâine.",
                  same: "Invitația a fost deja trimisă la adresa asta.", pro: "Raportul pentru părinți e doar în Pro.",
                  locked: "Adresa a fost deja trimisă și nu se mai poate schimba." },
        wd: ["Du", "Lu", "Ma", "Mi", "Jo", "Vi", "Sâ"], redo: (n) => `🔁 ${n}`,
        again: "🔄 Explică-mi altfel",
        styles: ["Explică-mi altfel, cu un exemplu concret cu numere mici.", "Explică-mi altfel, în pași mai mici, câte unul pe rând.",
                 "Explică-mi altfel, cu un desen (un grafic sau un tabel)."], ask: "Întreabă-l pe Profesor", askPh: "Ce nu înțelegi?", setGoal: "Spune-mi și scopul (nota și data) și îl țin aici.", noGoal: "Încă n-ai un scop. Scrie-mi, de exemplu: „vreau 9 la mate pe 22 iunie”.",
        days: (n) => n === 0 ? "examenul e azi" : n === 1 ? "mai e o zi" : `mai sunt ${n} zile`, now: (g) => `acum ~${g}`,
        focus: "azi", journal: "Ce face agentul", empty: "Spune-mi ce vrei să lucrezi: îți pregătesc eu sesiunea.",
        working: "Agentul lucrează", step: (p, n) => `exercițiul ${p} din ${n}`, yes: "Da", no: "Nu acum",
        goalSaved: "✅ Am salvat scopul. De acum îți aleg exercițiile după el.", noChange: "Bine, nu schimb nimic.",
        goalCard: (g) => `**${g.subject === "matematica" ? "Mate" : "Info"} · nota ${g.target} · ${g.exam_date}**${g.focus_name ? `\nÎncep cu: ${g.focus_name}` : ""}`,
        nextIn: (s) => `se deschide în ${s} s`, openNow: "Deschide acum", stay: "Mai stau aici", back: "Înapoi la Profesor", sessionDone: "Sesiune terminată" },
  en: { goal: "Your goal", today: "Today",
        road: (n, g) => n > 0 ? `For a ${g} you're missing ~${n} points` : `You're on track for ${g}: keep it up!`,
        roadNow: (p, g) => `now ~${p}/90 points · grade ~${g}`, rough: (n) => `a rough estimate: only ${n} ${n === 1 ? "exercise" : "exercises"} done`,
        notTried: "not tried", streak: (n) => n === 1 ? "🔥 1 day" : `🔥 ${n} days in a row`,
        daily: "Today's mission", dailyLine: (d) => `~${d.minutes} min · ${d.reviews ? `${d.reviews} to redo${d.chapters.length ? " + " : ""}` : ""}${d.chapters.join(", ")}`,
        start: "Start", dailyDone: "✅ Done today", dailyAgain: "One more session", week: "Your week",
        par: "Report for parents", parInvite: "📧 Send them the report", parEmail: "Your parent's e-mail address",
        parName: "What the report should call you (optional, e.g. Andrei)", parSend: "Send the invitation", cancel: "Cancel",
        parNote: "Once a week, on Sunday evening, your parent gets your progress (days studied, estimated grade, mock exams) and at most two tips for parents based on how you work. They never get your answers or your chats with the tutor. The report starts only after your parent confirms by mail.",
        parPending: (e) => `⏳ Waiting for ${e} to confirm`, parActive: (e) => `✅ Goes to ${e}, Sunday evening`,
        parStoppedParent: "Your parent stopped the report.", parStoppedYou: "You stopped the report.",
        parStop: "Stop the report", parStopQ: "Sure? Your parent will get a mail saying the report was stopped.", parStopQPending: "Sure? The invitation you sent will no longer work.", yesStop: "Yes, stop it",
        parAgain: "Send a new invitation",
        gateT: "Before you start: a parent's address", gateGo: "Send and continue", gateOut: "Leave the tutor",
        gateB: "The Pro mode includes a weekly report for parents. Write a parent's e-mail address: we send them a mail to confirm.",
        gateLock: "Check the address: once sent you can't change it. If your parent doesn't confirm within 14 days, we ask you again.",
        parLocked: "The address was already sent.", parActiveOnly: (e) => `✅ The report goes to ${e}, Sunday evening`,
        parExpired: "",  parSent: "The invitation is on its way. The report starts when your parent confirms.",
        parErr: { email: "That address doesn't look right.", limit: "You already sent 3 invitations today. Try tomorrow.",
                  same: "The invitation was already sent to this address.", pro: "The parents' report is Pro only.",
                  locked: "The address was already sent and can't be changed." },
        wd: ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"], redo: (n) => `🔁 ${n}`,
        again: "🔄 Explain it differently",
        styles: ["Explain it differently, with a concrete example with small numbers.", "Explain it differently, in smaller steps, one at a time.",
                 "Explain it differently, with a drawing (a graph or a table)."], ask: "Ask the Profesor", askPh: "What don't you get?", setGoal: "Tell me your goal too (grade and date) and I'll keep it here.", noGoal: "No goal yet. Tell me, for example: \"I want a 9 in math on 22 June\".",
        days: (n) => n === 0 ? "the exam is today" : n === 1 ? "one day left" : `${n} days left`, now: (g) => `now ~${g}`,
        focus: "today", journal: "What the agent does", empty: "Tell me what you want to work on: I'll prepare the session.",
        working: "The agent is working", step: (p, n) => `exercise ${p} of ${n}`, yes: "Yes", no: "Not now",
        goalSaved: "✅ Goal saved. From now on I pick your exercises by it.", noChange: "Fine, I won't change anything.",
        goalCard: (g) => `**${g.subject === "matematica" ? "Math" : "CS"} · grade ${g.target} · ${g.exam_date}**${g.focus_name ? `\nStarting with: ${g.focus_name}` : ""}`,
        nextIn: (s) => `opens in ${s} s`, openNow: "Open now", stay: "Stay here", back: "Back to the Profesor", sessionDone: "Session finished" },
};
const ms = () => MS[lang];
let misState = { goal: null, mission: null }, misLive = [], misBound = "", misTimer = 0, misSay = "", misBusy = false;

async function misStream(path, body, onEv) {
  const res = await fetch("/api/mission/" + path, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, lang, client, country: $("country").value, pro: typeof proKey === "function" ? proKey() : "", ...body }) });
  if (!res.ok || !res.body) throw new Error(pt().errAi);
  const reader = res.body.getReader(), dec = new TextDecoder();
  let buf = "", done = null;
  for (;;) {
    const { value, done: end } = await reader.read();
    if (value) buf += dec.decode(value, { stream: true });
    let k;
    while ((k = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, k).trim(); buf = buf.slice(k + 1);
      if (!line) continue;
      let m; try { m = JSON.parse(line); } catch (e) { continue; }
      if (m.error === "pro" && typeof proForget === "function") { proForget(true); throw new Error(pt().errAi); }
      if (m.error === "parent") { misPar = { status: "none", required: true }; misGate(); throw new Error(ms().gateT); }
      if (m.done) done = m; else onEv(m);
    }
    if (end) {                   // a short answer without a final newline (e.g. {"error":"pro"})
      let m = null; try { m = buf.trim() ? JSON.parse(buf) : null; } catch (e) {}
      if (m && m.error === "pro") { if (typeof proForget === "function") proForget(true); throw new Error(pt().errAi); }
      if (m && m.error === "parent") { misPar = { status: "none", required: true }; misGate(); throw new Error(ms().gateT); }
      if (m && m.error) throw new Error(pt().errAi);
      break;
    }
  }
  if (done && done.state) misSetState(done.state);
  if (done && done.error) throw new Error(pt().errAi);
  return done || {};
}
let misParAsked = false;
function misSetState(s) {
  misState = s || { goal: null, mission: null }; misPanel(); misBar();
  if (!misParAsked && typeof proKey === "function" && proKey()) { misParAsked = true; misParentLoad(); }
}
async function misLoad() {
  try { misSetState(await post("/api/mission/state", { token })); } catch (e) {}
}

// ---------- the right margin: goal + journal ----------
function misPanel() {
  const aside = document.querySelector(".pprops"); if (!aside) return;
  let box = $("pmission");
  if (!box) { box = document.createElement("div"); box.id = "pmission"; box.className = "pmission"; aside.prepend(box); }
  const t = ms(), g = misState.goal, m = misState.mission;
  const goal = g ? `<div class="pm-goal"><div class="pcap">🎯 ${t.goal}</div>
      <b>${g.subject === "matematica" ? (lang === "ro" ? "Mate" : "Math") : (lang === "ro" ? "Info" : "CS")} · ${esc(String(g.target))}</b>
      <span>${g.days !== null && g.days !== undefined ? esc(t.days(g.days)) : esc(g.exam_date)}${g.now ? " · " + esc(t.now(g.now)) : ""}</span>
      ${g.focus_name ? `<span class="pm-focus">${t.focus}: ${esc(g.focus_name)}</span>` : ""}
      ${g.now ? `<i class="pm-bar"><i style="width:${Math.max(4, Math.min(100, g.now / g.target * 100))}%"></i></i>` : ""}</div>`
    : m && !m.done ? `<div class="pm-goal pm-none"><div class="pcap">🎯 ${t.goal}</div><span>${esc(t.setGoal)}</span></div>`
    : `<div class="pm-goal pm-none"><div class="pcap">🎯 ${t.goal}</div><span>${esc(t.noGoal)}</span></div>`;
  const r = misState.road, st = misState.streak, d = misState.daily;
  const roadHtml = r && g ? `<div class="pm-road"><b>${esc(t.road(r.missing, r.target))}</b>
      <span>${esc(t.roadNow(r.expected, r.grade))}</span>
      ${r.steps.slice(0, 3).map(x => `<div class="pm-rs"><span>${esc(x.name)}</span><i>${x.share === null ? t.notTried : x.share + "%"}</i><em>+${x.gain}p</em></div>`).join("")}
      ${r.rough ? `<small>${esc(t.rough(r.tried))}</small>` : ""}</div>` : "";
  const goalFull = goal.replace(/<\/div>$/, (st && st.n ? `<span class="pm-streak">${esc(t.streak(st.n))}</span>` : "") + roadHtml + "</div>");
  const dailyHtml = d && d.total ? `<div class="pm-goal pm-daily"><div class="pcap">📅 ${t.daily}</div>
      <span>${esc(t.dailyLine(d))}</span>
      <div class="pm-dact">${d.done ? `<em>${t.dailyDone}</em>` : ""}${!(m && !m.done) ? `<button class="tp-chip" id="pm-daily-go" type="button">▶️ ${d.done ? t.dailyAgain : t.start}</button>` : ""}</div>
      ${misState.week ? `<details class="pm-week"><summary>${t.week}</summary>${misState.week.map(w => {
        const day = new Date(w.day + "T12:00:00"); return `<div><b>${t.wd[day.getDay()]}</b><span>${esc(w.chapters.join(" · ") || "—")}</span>${w.reviews ? `<i>${t.redo(w.reviews)}</i>` : ""}</div>`; }).join("")}</details>` : ""}</div>` : "";
  const today = m && !m.done ? `<div class="pm-goal pm-today"><div class="pcap">📍 ${t.today}</div><b>${esc(m.title)}</b>
      <span>${esc(t.step(m.pos + 1, m.total))}</span><i class="pm-bar"><i style="width:${Math.round(m.pos / Math.max(1, m.total) * 100)}%"></i></i></div>` : "";
  const log = (misLive.length ? misLive : (m && m.log) || []).slice(-7);
  const head = "";
  box.innerHTML = goalFull + dailyHtml + today + misParentHtml() + `<div class="pm-log"><div class="pcap">${t.journal}</div>${head}
    ${log.length ? log.map((s, i) => `<div class="pm-step${i === log.length - 1 ? " last" : ""}${s.wait ? " wait" : ""}"><i>${esc(s.icon || "•")}</i>
      <div><b>${esc(s.text || "")}</b>${s.detail ? `<span>${esc(s.detail)}</span>` : ""}</div></div>`).join("") : `<p class="pnone">${esc(t.empty)}</p>`}</div>`;
  const go = $("pm-daily-go"); if (go) go.onclick = () => misDaily();
  misParentWire();
}

// ---------- the weekly report for parents (Pro): the address, the invitation, the stop ----------
let misPar = null, misParMsg = "";
async function misParentLoad() {
  try { misPar = await post("/api/parents/status", { token }); } catch (e) { misPar = null; }
  misPanel();
  if (misPar && misPar.required && document.body.classList.contains("prof")) misGate();
}
function misParentHtml() {
  const pro = typeof proKey === "function" && proKey();
  if (!pro || !misPar || misPar.error || misPar.required) return "";
  const t = ms(), p = misPar;
  // owner's rule: once the parent has confirmed (or stopped it), the student no longer sees anything about the report
  const line = p.status === "pending" ? t.parPending(p.email) : "";
  return line ? `<div class="pm-goal pm-parent"><div class="pcap">👪 ${t.par}</div><span>${esc(line)}</span></div>` : "";
}
function misParentWire() {}

// the required window: every Pro student gives a parent's address once (owner's rule), before the agent works
function misGate() {
  if (!misPar || !misPar.required || $("pm-gate")) return;
  const t = ms();
  const g = document.createElement("div"); g.id = "pm-gate"; g.className = "pm-gate";
  g.innerHTML = `<form class="pm-gatebox" id="pm-gateform"><div class="pcap">👪 ${t.par}</div><h2>${esc(t.gateT)}</h2>
    <p>${esc(t.gateB)}</p><p class="pm-gatenote">${esc(t.parNote)}</p>
    <input type="email" id="pm-gate-email" required maxlength="254" placeholder="${esc(t.parEmail)}" autocomplete="off">
    <input type="text" id="pm-gate-name" maxlength="30" placeholder="${esc(t.parName)}">
    <p class="pm-gatelock">${esc(t.gateLock)}</p><em class="pm-parmsg" id="pm-gate-msg"></em>
    <div class="pm-dact"><button class="tp-chip pm-gatego" type="submit">${t.gateGo}</button><button class="tp-chip ghost" type="button" id="pm-gate-out">${t.gateOut}</button></div></form>`;
  document.body.appendChild(g);
  requestAnimationFrame(() => g.classList.add("on"));
  setTimeout(() => $("pm-gate-email") && $("pm-gate-email").focus(), 300);
  $("pm-gate-out").onclick = () => { misGateClose(); if (typeof closeTutor === "function") closeTutor(); };
  $("pm-gateform").onsubmit = async (e) => {
    e.preventDefault();
    const btn = e.submitter; if (btn) btn.disabled = true;
    let r; try { r = await post("/api/parents/set", { token, email: $("pm-gate-email").value, name: $("pm-gate-name").value }); }
    catch (er) { $("pm-gate-msg").textContent = er.message; if (btn) btn.disabled = false; return; }
    if (r.error && r.error !== "locked") { $("pm-gate-msg").textContent = t.parErr[r.error] || T[lang].errGeneric; if (btn) btn.disabled = false; return; }
    misPar = r; misParMsg = r.error ? "" : t.parSent; misGateClose(); misPanel();
  };
}
function misGateClose() { const g = $("pm-gate"); if (g) { g.classList.remove("on"); setTimeout(() => g.remove(), 350); } }

// today's mission: one click, then the agent opens everything itself
async function misDaily() {
  if (tutorBusy || misBusy) return;
  misLive = []; misBusy = true; misPanel();
  try {
    await misStream("daily", {}, misEvent);
  } catch (e) { toast(e.message); }
  misBusy = false; tutorStore(); tutorRender(); misPanel(); misBar();
}
// the events of a stream that opens a session (run, daily, sim)
function misEvent(ev) {
  if (ev.step) { misLive = misLive.filter(x => !(x.wait && x.text === ev.step.text)); misLive.push(ev.step); misPanel(); misBar(); }
  if (ev.say) { misSay = ev.say; tutorMsgs.push({ role: "assistant", content: ev.say, ts: Date.now(), agent: true }); tutorRender(); misBar(); }
  if (ev.open) { if (ev.later) { misPending = ev.open; } else setTimeout(() => misOpen(ev.open), 700); }
}
let misPending = null;

// ---------- the bar in the corner while an exercise is open ----------
function misBar() {
  let bar = $("pmbar");
  if (!bar) {                    // built once: the head changes, the chat and the countdown stay
    bar = document.createElement("div"); bar.id = "pmbar"; bar.className = "pmbar";
    bar.innerHTML = `<button class="pmb-fold" id="pmb-fold" type="button" aria-label="−"></button><div id="pmb-head"></div>
      <div class="pmb-chat" id="pmb-chat"></div><div class="pmb-acts"><span id="pmb-ask-btn"></span><span id="pmb-next"></span></div>`;
    document.body.appendChild(bar);
    $("pmb-fold").onclick = () => { store("bb_pmbar", store("bb_pmbar") === "small" ? "" : "small"); misBar(); };
  }
  const m = misState.mission, g = misState.goal, t = ms();
  bar.classList.toggle("off", !m && !g);
  const last = (misLive.length ? misLive : (m && m.log) || []).slice(-1)[0];
  bar.classList.toggle("small", store("bb_pmbar") === "small");
  $("pmb-fold").textContent = store("bb_pmbar") === "small" ? "▴" : "▾";
  $("pmb-head").innerHTML = `${g ? `<div class="pmb-goal">🎯 ${g.subject === "matematica" ? (lang === "ro" ? "Mate" : "Math") : (lang === "ro" ? "Info" : "CS")} ${esc(String(g.target))}${g.days != null ? " · " + esc(t.days(g.days)) : ""}</div>` : ""}
    ${m && !m.done ? `<div class="pmb-pos">${esc(m.title) + " · " + esc(t.step(m.pos + 1, m.total))}</div>` : ""}
    ${last && !(m && m.done && misSay) ? `<div class="pmb-step">${esc(last.icon || "")} ${esc(last.text || "")}${misBusy ? ' <span class="spinner"></span>' : ""}</div>` : ""}
    ${misSay ? `<div class="pmb-say">${misGraphs(misSay, (c) => render(c, "pmb", false))}</div>` : ""}`;
  renderMath($("pmb-head"));
  const ask = $("pmb-ask-btn");                 // talk to the Profesor about this exercise, right here
  ask.innerHTML = misOwns() && !misAskOpen ? `<button class="tp-chip" id="pmb-ask" type="button">💬 ${t.ask}</button>` : "";
  if ($("pmb-ask")) $("pmb-ask").onclick = () => { misAskOpen = true; misChatDraw(); misBar(); $("pmb-in") && $("pmb-in").focus(); };
}

// ---------- the small chat in the corner: questions about the open exercise ----------
let misAskOpen = false, misQA = [], misQAFor = "";
function misOwns() {           // the open exercise is one the agent gave (its own help rules apply)
  const m = misState.mission;
  return !!(typeof profOn === "function" && profOn() && m && !m.done && currentQuiz && currentQuiz.quiz_id && currentQuiz.quiz_id === misBound);
}
function misChatDraw() {
  const box = $("pmb-chat"); if (!box) return;
  if (misQAFor !== misBound) { misQA = []; misQAFor = misBound; misAskOpen = misAskOpen && false; }
  if (!misAskOpen) { box.innerHTML = ""; return; }
  const t = ms();
  const lastDone = misQA.length && misQA[misQA.length - 1].a !== null;
  box.innerHTML = misQA.map(x => `<div class="q">${esc(x.q)}</div>${x.a === null ? '<div class="a"><span class="spinner"></span></div>'
    : `<div class="a">${misGraphs(x.a, (c) => render(c, "pmq", false))}</div>`}`).join("") +
    (lastDone ? `<button class="tp-chip pmb-again" id="pmb-again" type="button">${t.again}</button>` : "") +
    `<form class="pmb-ask" id="pmb-form"><input id="pmb-in" maxlength="500" placeholder="${esc(t.askPh)}"><button type="submit">➤</button></form>`;
  renderMath(box);
  $("pmb-form").onsubmit = (e) => { e.preventDefault(); misAsk($("pmb-in").value); };
  if ($("pmb-again")) $("pmb-again").onclick = () => misAsk(t.styles[misStyle++ % 3]);
}
async function misAsk(text) {
  text = String(text || "").trim();
  if (!text || misQA.some(x => x.a === null)) return;
  const item = { q: text, a: null }; misQA.push(item); misChatDraw();
  // the Profesor's chat, about the open exercise: the server keeps the answer locked until it is allowed
  const hist = [];
  if (misSay) hist.push({ role: "assistant", content: misSay });
  misQA.forEach(x => { hist.push({ role: "user", content: x.q }); if (x.a) hist.push({ role: "assistant", content: x.a }); });
  try {
    const r = await tutorStream({ messages: hist.slice(-10), quiz_id: misBound }, (soFar) => { item.a = soFar; misChatDraw(); });
    item.a = r.reply || item.a || "…";
  } catch (e) { item.a = e.message; }
  tutorMsgs.push({ role: "user", content: text, ts: Date.now() }, { role: "assistant", content: item.a, ts: Date.now() });
  tutorStore(); misChatDraw();
  $("pmb-in") && $("pmb-in").focus();
}

// ---------- opening what the agent prepared, at once ----------
async function misOpen(o) {
  if (!o) return;
  clearInterval(misTimer); $("pmb-next") && ($("pmb-next").innerHTML = "");
  misSay = ""; misAskOpen = false; misQA = [];
  if (typeof profMini === "function") profMini(true);
  tutorMobile(false);
  showTab("quiz"); if (o.subject) $("quiz-subject").value = o.subject;
  await newQuiz(o.given ? { given: o.given } : { item: o.item });
  if (currentQuiz && currentQuiz.quiz_id) {
    misBound = currentQuiz.quiz_id; misChatDraw();
    try { await post("/api/mission/bind", { token, quiz_id: misBound, pro: typeof proKey === "function" ? proKey() : "" }); } catch (e) {}
  }
  setTimeout(() => $("view-quiz")?.scrollIntoView({ behavior: "smooth", block: "start" }), 120);
  misBar();
}
function misCountdown(o, good) {       // the next exercise opens by itself; the student can wait or open it now
  const box = $("pmb-next"); if (!box) { misOpen(o); return; }
  let left = good ? 5 : 15; const t = ms();          // after a miss: time to read the official barem first
  const draw = () => box.innerHTML = `<button class="tp-chip" id="pmb-now" type="button">➡️ ${t.openNow} · ${t.nextIn(left)}</button><button class="linkbtn" id="pmb-stay" type="button">${t.stay}</button>`;
  draw();
  $("pmb-now").onclick = () => misOpen(o);
  $("pmb-stay").onclick = () => { clearInterval(misTimer); box.innerHTML = `<button class="tp-chip" id="pmb-now2" type="button">➡️ ${t.openNow}</button>`; $("pmb-now2").onclick = () => misOpen(o); };
  clearInterval(misTimer);
  misTimer = setInterval(() => { left--; if (left <= 0) { clearInterval(misTimer); misOpen(o); } else { draw(); $("pmb-now").onclick = () => misOpen(o); $("pmb-stay").onclick = () => { clearInterval(misTimer); box.innerHTML = `<button class="tp-chip" id="pmb-now2" type="button">➡️ ${t.openNow}</button>`; $("pmb-now2").onclick = () => misOpen(o); }; } }, 1000);
}

// ---------- every message in the Profesor mode goes to the agent ----------
const misChat = tutorSend;                       // the plain chat, for questions and explanations
function misIsChip(text) {
  const t = pt(); return [t.explainMissMsg, t.analyzeSimMsg, t.levelMsg, ...ms().styles].includes(text);
}
tutorSend = async function (text) {
  text = String(text || $("tp-text").value || "").trim();
  if (!text || tutorBusy || simRunning()) return;
  if (!profOn() || misIsChip(text) || (typeof proKey === "function" && !proKey())) return misChat(text);
  $("tp-text").value = "";
  const user = { role: "user", content: text, ts: Date.now() };
  tutorMsgs.push(user);
  misLive = []; misBusy = true;
  const live = () => {                             // the steps, live, under the crown
    tutorBusy = `<b>${esc(ms().working)}…</b>` + misLive.map(s => `<div class="pm-live">${esc(s.icon)} ${esc(s.text)}${s.detail && s.detail !== "…" ? ` <span>${esc(s.detail)}</span>` : ""}</div>`).join("");
    tutorRender(); misPanel();
  };
  live();
  let talk = false;
  try {
    const seen = (() => { try { return JSON.parse(store("bb_seen") || "[]").slice(-250); } catch (e) { return []; } })();
    await misStream("run", { text, seen }, (ev) => {
      if (ev.step) { misLive = misLive.filter(s => !(s.wait && s.text === ev.step.text)); misLive.push(ev.step); if (typeof profRing !== "undefined") profRing.pulse(0.6); live(); }
      if (ev.talk) talk = true;
      if (ev.say) tutorMsgs.push({ role: "assistant", content: ev.say, ts: Date.now(), agent: true });
      if (ev.ask) tutorMsgs.push({ role: "assistant", content: ev.ask.text + (ev.ask.kind === "goal" ? "\n\n" + ms().goalCard(ev.ask.goal) : ""), ts: Date.now(), ask: ev.ask, agent: true });
      if (ev.open) { tutorMsgs.push({ role: "assistant", content: misLive.length ? `**${misLive[misLive.length - 1].text}**` : "▶️", ts: Date.now(), agent: true, steps: misLive.slice() }); setTimeout(() => misOpen(ev.open), 900); }
    });
  } catch (e) {
    tutorMsgs.push({ role: "assistant", content: e.message, ts: Date.now(), err: true });
  }
  misBusy = false; tutorBusy = false;
  if (talk) { tutorMsgs.splice(tutorMsgs.indexOf(user), 1); tutorRender(); return misChat(text); }
  tutorStore(); tutorRender(); misPanel(); misBar();
};

// the confirmation cards (goal, mock exam): the human approval points
const misMsgHtml = tutorMsgHtml;
// [[graph:...]] tags are taken out before the Markdown (a "*" in a formula would turn into italics) and drawn after
function misGraphs(text, draw) {
  const found = [];
  const clean = String(text || "").replace(/\[\[graph:[^\]]{1,160}\]\]/g, (m) => { found.push(m); return `GRAPHSLOT${found.length - 1}X`; });
  let h = draw(clean);
  found.forEach((g, k) => { h = h.replace(`GRAPHSLOT${k}X`, typeof graphFill === "function" ? graphFill(g) : ""); });
  return h;
}
let misStyle = 0;
tutorMsgHtml = function (m, i) {
  let h = misGraphs(m.content, (c) => misMsgHtml({ ...m, content: c }, i));
  const lastBot = i === tutorMsgs.length - 1 && m.role === "assistant" && !m.err && !m.ask && !m.agent && !tutorBusy;
  if (lastBot && i > 0) h = h.replace(/<\/div>$/, `<div class="tp-acts"><button class="tp-act pm-again" type="button">${ms().again}</button></div></div>`);
  if (m.steps && m.steps.length) h = h.replace('<div class="body">', `<div class="pm-trace">${m.steps.map(s => `<div class="pm-live">${esc(s.icon)} ${esc(s.text)}${s.detail ? ` <span>${esc(s.detail)}</span>` : ""}</div>`).join("")}</div><div class="body">`);
  if (m.ask && !m.answered) h = h.replace(/<\/div>$/, `<div class="tp-acts"><button class="tp-act pm-yes" data-m="${i}">${ms().yes}</button><button class="tp-act pm-no" data-m="${i}">${ms().no}</button></div></div>`);
  return h;
};
const misRender = tutorRender;
tutorRender = function () {
  misRender();
  document.querySelectorAll(".pm-again").forEach(b => b.onclick = () => misChat(ms().styles[misStyle++ % 3]));
  document.querySelectorAll(".pm-yes").forEach(b => b.onclick = () => misAnswer(+b.dataset.m, true));
  document.querySelectorAll(".pm-no").forEach(b => b.onclick = () => misAnswer(+b.dataset.m, false));
};
async function misAnswer(i, yes) {
  const m = tutorMsgs[i]; if (!m || !m.ask || m.answered) return;
  m.answered = true;
  if (!yes) { tutorMsgs.push({ role: "assistant", content: ms().noChange, ts: Date.now() }); tutorStore(); tutorRender(); return; }
  if (m.ask.kind === "goal") {
    try {
      const r = await post("/api/mission/confirm", { token, kind: "goal", data: m.ask.goal, pro: typeof proKey === "function" ? proKey() : "" });
      if (r.state) misSetState(r.state);
      tutorMsgs.push({ role: "assistant", content: ms().goalSaved, ts: Date.now() });
      if (typeof profRing !== "undefined") profRing.flash();
    } catch (e) { toast(pt().errAi); m.answered = false; }
  } else if (m.ask.kind === "sim") {
    tutorAction({ type: "sim", subject: m.ask.subject, part: m.ask.part });
  }
  tutorStore(); tutorRender();
}

// ---------- after every attempt: the agent decides what comes next ----------
const misAfter = tutorAfterAttempt;
tutorAfterAttempt = async function (r) {
  misAfter(r);
  if (!profOn() || !currentQuiz || currentQuiz.quiz_id !== misBound || !misState.mission || misState.mission.done) return;
  misBusy = true; misSay = ""; misBar();
  let open = null;
  for (let k = 0; k < 2; k++) {       // a busy minute or a network hiccup: one more try, so the session never stalls
    let got = false;
    try {
      await misStream("next", { quiz_id: misBound, method: (r && r.method) || "" }, (ev) => {
        got = true;
        if (ev.step) { misLive = (misState.mission && misState.mission.log ? misState.mission.log.slice(-6) : misLive).concat(ev.step); misPanel(); misBar(); }
        if (ev.say) { misSay = ev.say; tutorMsgs.push({ role: "assistant", content: ev.say, ts: Date.now(), agent: true }); misBar(); }
        if (ev.open) open = ev.open;
      });
      break;
    } catch (e) { if (got) break; await new Promise(res => setTimeout(res, 6000)); }
  }
  misBusy = false; misLive = []; tutorStore(); misBar(); misPanel();
  if (open) misCountdown(open, !!(r && (r.good || r.correct || r.solved || r.full || r.pending)));
};

// ---------- after a mock exam: where the points went, then a repair session ----------
const misAfterSimOrig = typeof tutorAfterSim === "function" ? tutorAfterSim : null;
tutorAfterSim = async function (part) {
  const id = typeof sim !== "undefined" && sim && sim.id;
  const pro = typeof proKey === "function" && proKey();
  if (!profOn() || !pro || !id) { if (misAfterSimOrig) misAfterSimOrig(part); return; }
  misLive = []; misBusy = true; misPending = null; misPanel(); misBar();
  try { await misStream("sim", { sim_id: id }, misEvent); } catch (e) { if (misAfterSimOrig) misAfterSimOrig(part); }
  misBusy = false; tutorStore(); tutorRender(); misPanel(); misBar();
  if (misPending) { const o = misPending; misPending = null; misCountdown(o, false); }   // time to read the result first
};

// ---------- wiring into the Profesor mode ----------
const misWire = profWire;
profWire = function () { misWire(); misPanel(); };
const misOpenNow = openTutorNow;
openTutorNow = function () {
  misOpenNow(); misLoad();
  if (misPar && misPar.required) setTimeout(misGate, 900);     // after the Profesor's entrance
};
const misClose = closeTutor;
closeTutor = function () { misClose(); const b = $("pmbar"); if (b) b.classList.add("off"); clearInterval(misTimer); };
// the mode may already be open when the page loads (it was left open): fill the margins then
setTimeout(() => { if (typeof profOn === "function" && profOn()) misLoad(); }, 600);
