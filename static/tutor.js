// "Profesorul": the site turns into an agent; the chat with the AI tutor stays on the right.
// Uses the helpers of index.html (T, lang, post, render, renderMath, sourcesHtml, wireCitations, esc,
// toast, store, token, showTab, newQuiz, currentQuiz) and of sim.js (simRunning, simStartWith).
const PT = {
  ro: {
    btn: "🧑‍🏫 Profesor", title: "BacBuddy", close: "Închide modul profesor", toSite: "⬅ Site", toChat: "🧑‍🏫 Chat",
    ph: "Scrie-i profesorului… (ex.: „ce să lucrez azi?”, „explică-mi Viète”)", send: "Trimite",
    left: (n) => `${n} mesaje rămase azi`, thinking: "Profesorul se gândește…",
    act: { quiz: "📘 Exercițiu oficial", similar: "✨ Exercițiu creat de mine", sim: "🎓 Simulare", diag: "🧪 Test scurt", plan: "🗺️ Planul de bătaie",
           progress: "📊 Progresul meu", history: "⟲ Istoric", daily: "☀️ Problema zilei", ask: "❓ Întreabă",
           lang: { ro: "🌐 Română", en: "🌐 English" }, sound: { on: "🔊 Pornește sunetele", off: "🔇 Oprește sunetele" } },
    subj: { matematica: "mate", informatica: "info" },
    making: "Creez un exercițiu nou și îl verific cu un al doilea AI…", notVerified: "N-am reușit să creez un exercițiu verificat de data asta. Mai încearcă o dată.",
    planMaking: "Scriu planul de bătaie…", myPlan: "🗺️ Planul tău", newPlan: "Actualizează planul",
    explainMiss: "❓ Explică-mi unde am greșit", explainMissMsg: "Am greșit la exercițiul deschis acum. Unde am greșit și cum ar trebui să gândesc? (fără să-mi dai răspunsul final dacă e încă blocat)",
    analyzeSim: "📊 Analizează simularea", analyzeSimMsg: "Tocmai am terminat o simulare. Analizeaz-o: unde am pierdut puncte, ce să repar întâi?",
    level: "📍 Spune-mi nivelul meu", levelMsg: "Am terminat testul scurt. Unde mă aflu acum și ce să lucrez?",
    simLock: "🔒 Ai o simulare pornită, așa că acum nu pot vorbi cu tine (ar fi copiat 😉). Vorbim imediat ce o predai. Notez tot ce lucrezi.", simPh: "🔒 Vorbim după ce predai simularea", toSim: "Mergi la simulare", reset: "Conversație nouă",
    errAi: "Profesorul nu răspunde acum. Mai încearcă puțin mai târziu.",
    hello: "Bună! Te ajut să înveți pentru Bacalaureat: îți spun unde ești, ce să lucrezi și îți dau exerciții. Scrie-mi ce vrei.",
  },
  en: {
    btn: "🧑‍🏫 Tutor", title: "BacBuddy", close: "Close tutor mode", toSite: "⬅ Site", toChat: "🧑‍🏫 Chat",
    ph: "Write to your tutor… (e.g. \"what should I do today?\", \"explain Vieta\")", send: "Send",
    left: (n) => `${n} messages left today`, thinking: "Your tutor is thinking…",
    act: { quiz: "📘 Official exercise", similar: "✨ Exercise made by me", sim: "🎓 Mock exam", diag: "🧪 Short test", plan: "🗺️ Study plan",
           progress: "📊 My progress", history: "⟲ History", daily: "☀️ Problem of the day", ask: "❓ Ask",
           lang: { ro: "🌐 Română", en: "🌐 English" }, sound: { on: "🔊 Sounds on", off: "🔇 Sounds off" } },
    subj: { matematica: "math", informatica: "CS" },
    making: "Making a new exercise and checking it with a second AI…", notVerified: "I couldn't make a checked exercise this time. Try again.",
    planMaking: "Writing your study plan…", myPlan: "🗺️ Your plan", newPlan: "Update the plan",
    explainMiss: "❓ Explain my mistake", explainMissMsg: "I got the open exercise wrong. Where is my mistake and how should I think? (don't give me the final answer if it's still locked)",
    analyzeSim: "📊 Analyse the mock exam", analyzeSimMsg: "I just finished a mock exam. Analyse it: where did I lose points, what should I fix first?",
    level: "📍 Tell me my level", levelMsg: "I finished the short test. Where do I stand now and what should I work on?",
    simLock: "🔒 You have a mock exam running, so I can't talk to you now (that would be cheating 😉). We talk as soon as you hand it in. I'm noting everything you do.", simPh: "🔒 We talk after you hand in the mock exam", toSim: "Go to the mock exam", reset: "New conversation",
    errAi: "The tutor isn't answering right now. Try again a bit later.",
    hello: "Hi! I help you prepare for the Baccalaureate: I tell you where you stand, what to work on, and give you exercises. Write to me.",
  },
};
let tutorOpen = false, tutorBusy = false, tutorMsgs = [], tutorChipsFor = new Set(), tutorChips = [];
const pt = () => PT[lang];
// the conversation stays as it was left; a message repeated right after itself (old greetings) shows once
function tutorLoad() {
  try { tutorMsgs = JSON.parse(store("bb_tutor") || "[]"); } catch (e) { tutorMsgs = []; }
  tutorMsgs = tutorMsgs.filter((m, i, a) => !m.err && !(i && a[i - 1].role === m.role && a[i - 1].content === m.content)
                                            && !(m.greet && a.slice(0, i).some(x => x.greet && x.content === m.content)));
}
function tutorStore() { store("bb_tutor", JSON.stringify(tutorMsgs.filter(m => !m.err).slice(-40))); }   // errors are not kept

function tutorPanelHtml() {
  const t = pt();
  return `<canvas id="tp-canvas" class="tp-ring" aria-hidden="true"></canvas><div class="tp-head"><strong>${t.title}</strong><span class="grow"></span>
      <button class="linkbtn" id="tp-reset" title="${t.reset}">↺</button>
      <button class="linkbtn tp-mobile" id="tp-site">${t.toSite}</button>
      <button class="pclose" id="tp-close" aria-label="${t.close}">✕</button></div>
    <div class="tp-msgs" id="tp-msgs"></div>
    <div class="tp-in"><textarea id="tp-text" maxlength="1500" rows="2" placeholder="${esc(t.ph)}"></textarea>
      <div class="row" style="margin:6px 0 0"><span class="muted" id="tp-left" style="font-size:12px"></span><span class="grow"></span>
      <button class="btn" id="tp-send">${t.send}</button></div></div>`;
}

function tutorMsgHtml(m, i) {
  if (m.role === "user") return `<div class="tp-msg me">${esc(m.content)}</div>`;
  const acts = (m.actions || []).map((a, k) => `<button class="tp-act" data-m="${i}" data-a="${k}">${tutorActLabel(a)}</button>`).join("");
  return `<div class="tp-msg bot"><div class="body">${render(m.content, "t" + i, !!(m.sources && m.sources.length))}</div>
    ${m.sources && m.sources.length ? sourcesHtml(m.sources, "t" + i) : ""}${acts ? `<div class="tp-acts">${acts}</div>` : ""}</div>`;
}
function tutorRender() {
  const box = $("tp-msgs"); if (!box) return;
  const t = pt();
  box.innerHTML = (tutorMsgs.length ? "" : `<div class="tp-msg bot">${esc(t.hello)}</div>`)
    + tutorMsgs.map(tutorMsgHtml).join("")
    + (simRunning() ? `<div class="tp-note">${t.simLock}<br><button class="tp-chip" id="tp-tosim" type="button">${t.toSim} →</button></div>` : tutorChips.map((c, k) => `<button class="tp-chip" data-k="${k}">${esc(c.label)}</button>`).join(""))
    + (tutorBusy ? `<div class="tp-msg bot muted"><span class="spinner"></span>${tutorBusy === true ? t.thinking : tutorBusy}</div>` : "");
  renderMath(box); wireCitations(box);
  box.querySelectorAll(".tp-act").forEach(b => b.onclick = () => tutorAction(tutorMsgs[+b.dataset.m].actions[+b.dataset.a]));
  box.querySelectorAll(".tp-chip").forEach(b => b.onclick = () => { const c = tutorChips.splice(+b.dataset.k, 1)[0]; tutorSend(c.msg); });
  box.scrollTop = box.scrollHeight;
  if (typeof profAfterRender === "function") profAfterRender(box, tutorMsgs.length, !!tutorBusy);
  const locked = simRunning();
  $("tp-text").placeholder = locked ? t.simPh : t.ph;
  const go = $("tp-tosim"); if (go) go.onclick = () => { if (typeof profMini === "function") profMini(true); showTab("sim"); setTimeout(() => $("view-sim")?.scrollIntoView({ behavior: "smooth", block: "start" }), 80); };
  $("tp-text").disabled = locked || !!tutorBusy; $("tp-send").disabled = locked || !!tutorBusy;
}
function tutorChip(label, msg) {         // a suggestion that costs nothing until it is clicked
  if (!tutorOpen) return;
  tutorChips = tutorChips.filter(c => c.label !== label).concat({ label, msg }).slice(-3);
  tutorRender();
}

async function tutorCall(body) {
  const r = await post("/api/tutor/chat", { token, ...body, quiz_id: !$("view-quiz").classList.contains("hidden") && currentQuiz ? currentQuiz.quiz_id : "" });
  if (r.error) throw new Error(pt().errAi);
  if (r.left !== undefined) $("tp-left").textContent = pt().left(r.left);
  return r;
}
// the answer comes piece by piece (POST /api/tutor/stream: lines of JSON); onPiece(textSoFar)
async function tutorStream(body, onPiece) {
  const res = await fetch("/api/tutor/stream", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, lang, client, country: $("country").value, pro: typeof proKey === "function" ? proKey() : "", ...body }) });
  if (!res.ok || !res.body) throw new Error(pt().errAi);
  const reader = res.body.getReader(), dec = new TextDecoder();
  let buf = "", text = "", done = null;
  for (;;) {
    const { value, done: end } = await reader.read();
    if (value) buf += dec.decode(value, { stream: true });
    let k;
    while ((k = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, k).trim(); buf = buf.slice(k + 1);
      if (!line) continue;
      let m; try { m = JSON.parse(line); } catch (e) { continue; }
      if (m.d) { text += m.d; onPiece && onPiece(text); }
      if (m.done) done = m;
    }
    if (end) break;
  }
  if (!done && buf.trim()) { try { done = JSON.parse(buf.trim()); } catch (e) {} }   // an answer without a stream
  if (done && done.error === "pro" && typeof proForget === "function") proForget(true);
  if (!done || done.error) throw new Error(pt().errAi);
  return done;
}
async function tutorSend(text) {
  text = String(text || $("tp-text").value || "").trim();
  if (!text || tutorBusy || simRunning()) return;
  $("tp-text").value = "";
  tutorMsgs.push({ role: "user", content: text, ts: Date.now() }); tutorBusy = true; tutorRender();
  const quiz_id = !$("view-quiz").classList.contains("hidden") && currentQuiz ? currentQuiz.quiz_id : "";
  let msg = null, last = 0;
  try {
    const r = await tutorStream({ messages: tutorMsgs.slice(-12).map(m => ({ role: m.role, content: m.content + tutorTags(m) })), quiz_id }, (soFar) => {
      if (!msg) { msg = { role: "assistant", content: "", ts: Date.now() }; tutorMsgs.push(msg); tutorBusy = false; }
      msg.content = soFar;
      if (Date.now() - last > 90) { last = Date.now(); tutorRender(); }
    });
    if (!msg) { msg = { role: "assistant", content: "", ts: Date.now() }; tutorMsgs.push(msg); }
    Object.assign(msg, { content: r.reply, actions: r.actions || [], sources: r.sources || [] });
    if (r.left !== undefined) $("tp-left").textContent = pt().left(r.left);
    // the language and the sounds change at once, as the reply says (the button stays to redo it)
    const sw = msg.actions.filter(a => a.type === "lang" || a.type === "sound");
    if (sw.length) setTimeout(() => sw.forEach(tutorAction), 400);
  } catch (e) {
    if (msg) { msg.content = e.message; msg.err = true; } else tutorMsgs.push({ role: "assistant", content: e.message, ts: Date.now(), err: true });
  }
  tutorBusy = false; tutorStore(); tutorRender();
}
async function tutorGreet() {
  tutorBusy = true; tutorRender();
  try {
    const r = await tutorCall({ greeting: true, messages: [] });
    tutorMsgs.push({ role: "assistant", content: r.reply, actions: r.actions || [], ts: Date.now(), greet: true });
  } catch (e) { tutorMsgs.push({ role: "assistant", content: e.message, ts: Date.now(), err: true }); }
  tutorBusy = false; tutorStore(); tutorRender();
}

// the action tags the reply had (the page shows them as buttons), given back so the AI keeps writing them
function tutorTags(m) {
  if (m.role !== "assistant" || !m.actions || !m.actions.length) return "";
  return "\n" + m.actions.map(a => {
    const arg = a.type === "ask" ? a.q : a.to ? a.to : [a.subject, a.chapter || (a.type === "sim" ? a.part : "")].filter(Boolean).join("|");
    return `[[${a.type}${arg ? ":" + arg : ""}]]`;
  }).join("\n");
}
function tutorActLabel(a) {
  const l = pt().act[a.type]; if (!l) return "";
  if (typeof l === "object") return l[a.to] || "";
  return l + (a.subject ? " · " + pt().subj[a.subject] : "");
}
async function tutorAction(a) {
  if (!a) return;
  // the switches act in place: the Profesor stays open
  if (a.type === "lang") { if (a.to === "ro" || a.to === "en") $("lang-" + a.to).click(); return; }
  if (a.type === "sound") {
    const on = localStorage.getItem("bb_sound") !== "off";
    if ((a.to === "off") === on) document.getElementById("sound-btn")?.click();
    return;
  }
  if (typeof simGuard === "function" && simGuard()) return;
  tutorMobile(false);
  if (a.type === "quiz") {
    showTab("quiz"); if (a.subject) $("quiz-subject").value = a.subject;
    newQuiz({ chapter: a.chapter || "" });
  } else if (a.type === "similar") {
    tutorBusy = pt().making; tutorRender();
    try {
      const r = await post("/api/tutor/similar", { token, subject: a.subject, chapter: a.chapter || "" });
      // a chapter of programs only: an official exercise of it instead
      if (r.error === "no_base" && a.chapter) { tutorBusy = false; tutorRender(); return tutorAction({ type: "quiz", subject: a.subject, chapter: a.chapter }); }
      if (r.error) throw new Error(r.reply || pt().notVerified);
      if (r.left !== undefined) $("tp-left").textContent = pt().left(r.left);
      showTab("quiz"); $("quiz-subject").value = a.subject; newQuiz({ given: r });
    } catch (e) { toast(e.message); }
    tutorBusy = false; tutorRender();
  } else if (a.type === "progress") { openProgress();
  } else if (a.type === "history") { if (typeof openHist === "function") openHist();
  } else if (a.type === "daily") { if (typeof dailyOpen === "function") dailyOpen();
  } else if (a.type === "ask") {
    showTab("ask"); const q = $("question"); if (q && a.q) { q.value = a.q; q.dispatchEvent(new Event("input")); }
    setTimeout(() => { $("view-ask")?.scrollIntoView({ behavior: "smooth", block: "start" }); q?.focus(); }, 80);
  } else if (a.type === "sim" || a.type === "diag") {
    showTab("sim"); simStartWith(a.subject || "matematica", a.type === "diag" ? "diag" : (a.part || "all"), a.type === "diag");
  } else if (a.type === "plan") {
    tutorBusy = pt().planMaking; tutorRender();
    try {
      const r = await post("/api/tutor/plan", { token });
      if (r.error) throw new Error(pt().errAi);
      tutorMsgs.push({ role: "assistant", content: r.plan ? `**${pt().myPlan}**\n\n${r.plan}` : r.reply, ts: Date.now() });
      if (r.left !== undefined) $("tp-left").textContent = pt().left(r.left);
    } catch (e) { toast(e.message); }
    tutorBusy = false; tutorStore(); tutorRender();
  }
}

// ---------- the mode: open / close, phone layout, nudges ----------
function tutorMobile(chat) { document.body.classList.toggle("tp-chat", !!chat); }
function openTutor() {                   // the Profesor is Pro: the code first (static/pro.js)
  if (typeof proGate === "function") proGate(openTutorNow); else openTutorNow();
}
function openTutorNow() {
  tutorOpen = true; document.body.classList.add("prof"); tutorMobile(true);
  if (typeof profTurn === "function") profTurn(true);
  $("tutor-panel").innerHTML = tutorPanelHtml(); $("tutor-dot").classList.add("hidden");
  store("bb_tutor_on", "1");
  tutorLoad(); openTutorWire();
  // the greeting only the very first time (or after "start over"); otherwise the conversation goes on as it was
  if (!simRunning() && !tutorMsgs.length) tutorGreet();
  tutorNudged = false; store("bb_tutor_seen", String(Date.now() / 1000));
}
function closeTutor() {
  tutorOpen = false; document.body.classList.remove("prof", "tp-chat"); store("bb_tutor_on", "");
  if (typeof profTurn === "function") profTurn(false);
}

let tutorNudged = false;
async function tutorNudge() {
  if (tutorOpen || !token) return;
  try {
    const r = await post("/api/tutor/nudge", { token, since: +(store("bb_tutor_seen") || 0) });
    tutorNudged = !!r.nudge; $("tutor-dot").classList.toggle("hidden", !r.nudge);
  } catch (e) {}
}

// hooks called by the Quiz and the simulation
// the Profesor mode: when a problem is finished, 2-3 short tips under the correction (once per problem)
const tutorTipsFor = new Set();
async function tutorTips(r) {
  const id = currentQuiz && currentQuiz.quiz_id, box = $("verdict");
  if (!tutorOpen || !id || !box || tutorTipsFor.has(id) || !(r.solved || r.attempts_left === 0)) return;
  tutorTipsFor.add(id);
  const ro = lang !== "en", card = document.createElement("div"); card.className = "tips-card";
  card.innerHTML = `<div class="tips-h">💡 ${ro ? "Sfaturile Profesorului" : "The Profesor's tips"}</div><div class="tips-b"><span class="spinner"></span></div>`;
  box.appendChild(card);
  let t; try { t = await post("/api/tutor/tips", { token, quiz_id: id }); } catch (e) { t = {}; }
  if (!t.tips || !t.tips.length) { card.remove(); return; }
  card.querySelector(".tips-b").innerHTML = `<ul>${t.tips.map(x => `<li>${render(x, "tp" + id, false).replace(/^<p>|<\/p>$/g, "")}</li>`).join("")}</ul>`;
  renderMath(card);
}
function tutorAfterAttempt(r) {
  tutorTips(r);
  const wrong = r && (r.correct === false || (r.points !== undefined && r.max && r.points < r.max) || r.full === false);
  if (!wrong) { setTimeout(tutorNudge, 500); return; }
  if (!tutorOpen) { setTimeout(tutorNudge, 500); return; }
  const id = currentQuiz && currentQuiz.quiz_id;
  if (id && !tutorChipsFor.has(id)) { tutorChipsFor.add(id); tutorChip(pt().explainMiss, pt().explainMissMsg); }
}
function tutorAfterSim(part) {
  if (!tutorOpen) { tutorNudge(); return; }
  tutorRender();
  if (part === "diag") tutorChip(pt().level, pt().levelMsg); else tutorChip(pt().analyzeSim, pt().analyzeSimMsg);
}

function tutorInit() {
  if (typeof profInit === "function") profInit();
  $("tutor-btn").onclick = () => tutorOpen ? closeTutor() : openTutor();
  $("tutor-mini").onclick = () => tutorMobile(true);
  tutorNudge();                       // every visit starts on the main site, after the intro; the conversation is kept
  setInterval(tutorNudge, 90000);
}
function tutorLang() {
  $("tutor-btn-label").textContent = pt().btn; $("tutor-mini").textContent = pt().toChat;
  if (typeof profLang === "function") profLang();
  if (tutorOpen) { $("tutor-panel").innerHTML = tutorPanelHtml(); openTutorWire(); }
}
function openTutorWire() {
  $("tp-close").onclick = closeTutor; $("tp-site").onclick = () => tutorMobile(false);
  $("tp-reset").onclick = () => { tutorMsgs = []; tutorChips = []; tutorStore(); tutorGreet(); };
  $("tp-send").onclick = () => tutorSend();
  $("tp-text").addEventListener("focus", () => profRing.calm(true));     // while you write, the ring goes quiet
  $("tp-text").addEventListener("blur", () => profRing.calm(false));
  $("tp-text").addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); tutorSend(); } });
  tutorRender();
}
