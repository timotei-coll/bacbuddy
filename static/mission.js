// "Misiunea": in the Profesor mode every message goes to the agent (app/mission.py). It shows its steps
// live (in the chat while it works, then in the journal on the right), opens the exercises itself, and
// decides again after every attempt. The goal stays in the right margin; while an exercise is open the
// crown is small and a bar in the corner keeps the goal, the step and what the agent says.
// Uses index.html ($, lang, post, esc, render, renderMath, store, token, client, showTab, newQuiz,
// currentQuiz, toast), tutor.js (tutorSend, tutorRender, tutorMsgs, tutorBusy, tutorStore, tutorMsgHtml,
// tutorAction, tutorAfterAttempt, pt) and prof.js (profOn, profMini, profWire, profRing).
const MS = {
  ro: { goal: "Scopul tău", today: "Azi", ask: "Întreabă-l pe Profesor", askPh: "Ce nu înțelegi?", setGoal: "Spune-mi și scopul (nota și data) și îl țin aici.", noGoal: "Încă n-ai un scop. Scrie-mi, de exemplu: „vreau 9 la mate pe 22 iunie”.",
        days: (n) => n === 0 ? "examenul e azi" : n === 1 ? "mai e o zi" : `mai sunt ${n} zile`, now: (g) => `acum ~${g}`,
        focus: "azi", journal: "Ce face agentul", empty: "Spune-mi ce vrei să lucrezi: îți pregătesc eu sesiunea.",
        working: "Agentul lucrează", step: (p, n) => `exercițiul ${p} din ${n}`, yes: "Da", no: "Nu acum",
        goalSaved: "✅ Am salvat scopul. De acum îți aleg exercițiile după el.", noChange: "Bine, nu schimb nimic.",
        goalCard: (g) => `**${g.subject === "matematica" ? "Mate" : "Info"} · nota ${g.target} · ${g.exam_date}**${g.focus_name ? `\nÎncep cu: ${g.focus_name}` : ""}`,
        nextIn: (s) => `se deschide în ${s} s`, openNow: "Deschide acum", stay: "Mai stau aici", back: "Înapoi la Profesor", sessionDone: "Sesiune terminată" },
  en: { goal: "Your goal", today: "Today", ask: "Ask the Profesor", askPh: "What don't you get?", setGoal: "Tell me your goal too (grade and date) and I'll keep it here.", noGoal: "No goal yet. Tell me, for example: \"I want a 9 in math on 22 June\".",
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
      if (m.done) done = m; else onEv(m);
    }
    if (end) break;
  }
  if (done && done.state) misSetState(done.state);
  if (done && done.error) throw new Error(pt().errAi);
  return done || {};
}
function misSetState(s) { misState = s || { goal: null, mission: null }; misPanel(); misBar(); }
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
  const today = m && !m.done ? `<div class="pm-goal pm-today"><div class="pcap">📍 ${t.today}</div><b>${esc(m.title)}</b>
      <span>${esc(t.step(m.pos + 1, m.total))}</span><i class="pm-bar"><i style="width:${Math.round(m.pos / Math.max(1, m.total) * 100)}%"></i></i></div>` : "";
  const log = (misLive.length ? misLive : (m && m.log) || []).slice(-7);
  const head = "";
  box.innerHTML = goal + today + `<div class="pm-log"><div class="pcap">${t.journal}</div>${head}
    ${log.length ? log.map((s, i) => `<div class="pm-step${i === log.length - 1 ? " last" : ""}${s.wait ? " wait" : ""}"><i>${esc(s.icon || "•")}</i>
      <div><b>${esc(s.text || "")}</b>${s.detail ? `<span>${esc(s.detail)}</span>` : ""}</div></div>`).join("") : `<p class="pnone">${esc(t.empty)}</p>`}</div>`;
}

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
    ${misSay ? `<div class="pmb-say">${render(misSay, "pmb", false)}</div>` : ""}`;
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
  box.innerHTML = misQA.map(x => `<div class="q">${esc(x.q)}</div>${x.a === null ? '<div class="a"><span class="spinner"></span></div>'
    : `<div class="a">${render(x.a, "pmq", false)}</div>`}`).join("") +
    `<form class="pmb-ask" id="pmb-form"><input id="pmb-in" maxlength="500" placeholder="${esc(t.askPh)}"><button type="submit">➤</button></form>`;
  renderMath(box);
  $("pmb-form").onsubmit = (e) => { e.preventDefault(); misAsk($("pmb-in").value); };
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
  const t = pt(); return [t.explainMissMsg, t.analyzeSimMsg, t.levelMsg].includes(text);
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
tutorMsgHtml = function (m, i) {
  let h = misMsgHtml(m, i);
  if (m.steps && m.steps.length) h = h.replace('<div class="body">', `<div class="pm-trace">${m.steps.map(s => `<div class="pm-live">${esc(s.icon)} ${esc(s.text)}${s.detail ? ` <span>${esc(s.detail)}</span>` : ""}</div>`).join("")}</div><div class="body">`);
  if (m.ask && !m.answered) h = h.replace(/<\/div>$/, `<div class="tp-acts"><button class="tp-act pm-yes" data-m="${i}">${ms().yes}</button><button class="tp-act pm-no" data-m="${i}">${ms().no}</button></div></div>`);
  return h;
};
const misRender = tutorRender;
tutorRender = function () {
  misRender();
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

// ---------- wiring into the Profesor mode ----------
const misWire = profWire;
profWire = function () { misWire(); misPanel(); };
const misOpenNow = openTutorNow;
openTutorNow = function () { misOpenNow(); misLoad(); };
const misClose = closeTutor;
closeTutor = function () { misClose(); const b = $("pmbar"); if (b) b.classList.add("off"); clearInterval(misTimer); };
// the mode may already be open when the page loads (it was left open): fill the margins then
setTimeout(() => { if (typeof profOn === "function" && profOn()) misLoad(); }, 600);
