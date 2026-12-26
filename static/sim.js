// Exam simulation: a whole paper (or one subject) against the server's clock, graded at the end.
// Uses the helpers of index.html: $, T, lang, post, render, renderMath, esc, toast, store, codeStart,
// shrinkImage, photoError, docUrl, srcLabel, sourcesHtml, wireCitations.
const ST = {
  ro: {
    tab: "🎓 Simulare",
    intro: "Ca în ziua examenului: o lucrare întreagă din subiecte oficiale, cu ceas. Fără indiciu, barem sau „Întreabă” până predai. La final primești nota și corectarea pe barem.",
    full: "Toată lucrarea · 3 ore", partI: "Doar subiectul I · 1 oră", partII: "Doar subiectul II · 1 oră", partIII: "Doar subiectul III · 1 oră",
    start: "Începe simularea", starting: "Pregătesc lucrarea…", hold: "Ține apăsat pe sigiliu ca să începi", skip: "Sari peste",
    rules: (subj) => subj === "matematica"
      ? "La subiectul I scrii rezultatul în căsuță. Restul îl rezolvi pe hârtie, ca la examen; după ce predai ai 15 minute să fotografiezi foile."
      : "Grilele le alegi, răspunsurile scurte le scrii, codul îl scrii aici. Programele NU se pot rula: se testează abia la corectare, ca la examen.",
    left: "timp rămas", hand: "Predau lucrarea", handConfirm: "Sigur predai lucrarea? După asta nu mai poți schimba răspunsurile.",
    saved: "salvat", saving: "se salvează…", offline: "fără conexiune: răspunsurile rămân aici și se salvează când revine",
    paper: "Rezolvi pe hârtie. Fotografiezi foaia după ce predai.",
    yourAns: "Răspunsul tău", idea: "a) Descrierea metodei eficiente și de ce e eficientă (2 puncte)",
    code: "b) Programul", codeNote: "Nu se poate rula în timpul simulării.",
    timeUp: "⏰ Timpul a expirat. Lucrarea s-a predat cu ce era salvat.",
    photosTitle: "📸 Fotografiază rezolvările de pe hârtie",
    photosText: (m) => `Ai ${m} minute. Pentru fiecare exercițiu: o poză clară cu rezolvarea lui (de pe laptop sau de pe telefon, cu codul QR). Poți corecta textul citit dacă AI-ul a citit greșit ceva.`,
    addPhoto: "📷 Adaugă poză", fromPhone: "📱 De pe telefon", readOk: "✅ citit", noPhoto: "fără poză: 0 puncte",
    grade: "Corectează lucrarea", grading: "Corectez lucrarea pe barem… (durează puțin: grilele, testele programelor și pașii de la mate)",
    result: "Rezultatul simulării", nota: "Nota", points: "puncte", ofOficiu: "cu 10 puncte din oficiu",
    item: "Exercițiu", seeBarem: "Vezi baremul", yourAnswer: "Ai scris", expected: "Răspuns corect",
    empty: "necompletat", aiFailed: "nu s-a putut corecta automat (AI indisponibil)", expired: "exercițiul a expirat",
    judgeFailed: "compilatorul n-a mers la corectare", tests: (p, t) => `${p}/${t} teste`, notCompiled: "nu se compilează",
    again: "Simulare nouă", locked: "Ai o simulare în desfășurare. Termin-o întâi (sau predă lucrarea).",
    resume: "Am găsit simularea începută: continui de unde ai rămas.", gone: "Simularea a expirat pe server.",
    gT: "Ești în mijlocul testului", gWrite: "Până predai, restul site-ului (Întreabă, Profesorul, indiciile) așteaptă, ca la examen. Ce faci?",
    gPhotos: "Ai predat. Mai ai de fotografiat rezolvările de pe hârtie.", gGrading: "Corectez lucrarea. Durează puțin, apoi totul se deblochează.",
    gStay: "Continui testul", gHand: "Predau acum", gStayPh: "Continui cu pozele", gNoPh: "Corectează fără poze", gWait: "Bine, aștept",
    mySims: "Simulările mele", partName: { all: "lucrare completă", I: "subiectul I", II: "subiectul II", III: "subiectul III", diag: "test scurt (diagnostic)" },
  },
  en: {
    tab: "🎓 Mock exam",
    intro: "Like exam day: a whole paper from official exams, against the clock. No hints, grading scheme or \"Ask\" until you hand it in. At the end you get the grade and the barem grading.",
    full: "Whole paper · 3 hours", partI: "Only subject I · 1 hour", partII: "Only subject II · 1 hour", partIII: "Only subject III · 1 hour",
    start: "Start the mock exam", starting: "Preparing the paper…", hold: "Press and hold the seal to begin", skip: "Skip",
    rules: (subj) => subj === "matematica"
      ? "In subject I you type the result in the box. The rest you solve on paper, like the exam; after handing in you have 15 minutes to photograph the pages."
      : "Pick the multiple-choice answers, type the short ones, write the code here. Programs can NOT be run: they are tested only at grading, like the exam.",
    left: "time left", hand: "Hand in", handConfirm: "Hand in the paper? You can't change the answers after this.",
    saved: "saved", saving: "saving…", offline: "offline: your answers stay here and are saved when it's back",
    paper: "Solve it on paper. Photograph the page after handing in.",
    yourAns: "Your answer", idea: "a) Describe the efficient method and why it is efficient (2 points)",
    code: "b) The program", codeNote: "It can't be run during the mock exam.",
    timeUp: "⏰ Time is up. The paper was handed in with what was saved.",
    photosTitle: "📸 Photograph your written solutions",
    photosText: (m) => `You have ${m} minutes. For each exercise: one clear photo of its solution (from the laptop or the phone, with the QR code). You can fix the text if the AI misread something.`,
    addPhoto: "📷 Add photo", fromPhone: "📱 From phone", readOk: "✅ read", noPhoto: "no photo: 0 points",
    grade: "Grade the paper", grading: "Grading on the barem… (takes a little: multiple choice, program tests and the math steps)",
    result: "Mock exam result", nota: "Grade", points: "points", ofOficiu: "with the 10 points given by default",
    item: "Exercise", seeBarem: "See the grading", yourAnswer: "You wrote", expected: "Correct answer",
    empty: "left blank", aiFailed: "could not be graded automatically (AI unavailable)", expired: "the exercise expired",
    judgeFailed: "the compiler failed during grading", tests: (p, t) => `${p}/${t} tests`, notCompiled: "does not compile",
    again: "New mock exam", locked: "You have a mock exam running. Finish it first (or hand it in).",
    resume: "Found the mock exam you started: continuing where you left off.", gone: "The mock exam expired on the server.",
    gT: "You're in the middle of the test", gWrite: "Until you hand it in, the rest of the site (Ask, the Profesor, hints) waits, like at the exam. What now?",
    gPhotos: "Handed in. You still have to photograph your written solutions.", gGrading: "Grading your paper. It takes a little, then everything unlocks.",
    gStay: "Keep going", gHand: "Hand in now", gStayPh: "Back to the photos", gNoPh: "Grade without photos", gWait: "OK, I'll wait",
    mySims: "My mock exams", partName: { all: "whole paper", I: "subject I", II: "subject II", III: "subject III", diag: "short test (diagnostic)" },
  },
};
let sim = null, simTimer = null, simSaveTimer = null, simDirty = false, simPoll = null;
const simT = () => ST[lang];
function simRunning() { return !!sim && (sim.status === "writing" || sim.status === "photos" || sim.status === "grading"); }
function fmtTime(s) { s = Math.max(0, Math.floor(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
  return (h ? h + ":" : "") + String(m).padStart(h ? 2 : 1, "0") + ":" + String(x).padStart(2, "0"); }

function simStartHtml() {
  const t = simT();
  return `<div class="card">
    <p class="muted" style="margin-top:0">${t.intro}</p>
    <div class="row">
      <select id="sim-subject"><option value="matematica">${T[lang].math}</option><option value="informatica">${T[lang].cs}</option></select>
      <select id="sim-part"><option value="all">${t.full}</option><option value="I">${t.partI}</option>
        <option value="II">${t.partII}</option><option value="III">${t.partIII}</option></select>
      </div>
    <p class="muted" id="sim-rules"></p>
    <div class="seal-wrap"><button class="seal" id="sim-start" type="button" aria-label="${esc(t.start)}">
        <svg class="seal-ring" viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="56"/></svg><span class="seal-b">B</span></button>
      <div class="seal-t" id="sim-start-t">${t.hold}</div></div></div>`;
}
function simShowStart() {
  sim = null; store("bb_sim", "");
  $("sim-out").innerHTML = simStartHtml();
  const rules = () => $("sim-rules").textContent = simT().rules($("sim-subject").value);
  $("sim-subject").value = $("quiz-subject").value; rules();
  $("sim-subject").onchange = rules;
  holdToStart($("sim-start"), () => simStart(true));
}

// the start button is a jade seal: hold it for a second (a 3-hour exam is never started by a stray click)
function holdToStart(btn, go) {
  const HOLD = 1000; let t0 = 0, raf = 0, done = false;
  const ring = btn.querySelector(".seal-ring circle");
  const set = (k) => { ring.style.strokeDashoffset = String(352 * (1 - k)); btn.style.setProperty("--k", k); };
  const stop = () => { if (done) return; cancelAnimationFrame(raf); t0 = 0; btn.classList.remove("holding"); set(0); };
  const step = () => {
    const k = Math.min(1, (performance.now() - t0) / HOLD); set(k);
    if (k < 1) { raf = requestAnimationFrame(step); return; }
    done = true; btn.classList.remove("holding"); btn.classList.add("broken"); btn.disabled = true;
    if (navigator.vibrate) navigator.vibrate(30);
    setTimeout(go, STILL ? 0 : 420);
  };
  const begin = (e) => {
    if (done || t0 || btn.disabled) return;
    if (e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault(); simFxPreload(); t0 = performance.now(); btn.classList.add("holding"); raf = requestAnimationFrame(step);
  };
  btn.addEventListener("pointerdown", begin);
  btn.addEventListener("keydown", (e) => { if (!e.repeat) begin(e); });
  ["pointerup", "pointerleave", "pointercancel", "blur"].forEach(n => btn.addEventListener(n, stop));
  btn.addEventListener("keyup", stop);
  btn.addEventListener("contextmenu", (e) => e.preventDefault());
}

// the way in: a short Kling film from the jade mountain into a sunny study room, then the envelope opens
const SIM_SM = innerWidth < 760;
function simFxPreload() {
  if ($("simfx") || STILL || (navigator.connection && navigator.connection.saveData)) return;
  const d = document.createElement("div"); d.id = "simfx"; d.className = "simfx hidden"; d.setAttribute("aria-hidden", "true");
  d.innerHTML = `<video muted playsinline preload="auto" poster="/static/hero/sim-room${SIM_SM ? "-sm" : ""}.jpg"></video>
    <div class="env"><div class="env-paper"></div><div class="env-body"></div><div class="env-flap"></div><div class="env-seal">B</div></div>
    <button class="simfx-skip" type="button">${esc(simT().skip)} »</button>`;
  document.body.appendChild(d);
  d.querySelector("video").src = `/static/hero/sim-in${SIM_SM ? "-sm" : ""}.mp4`;
}
function simFilm() {      // resolves when the film ends (or is skipped); the paper loads meanwhile
  const d = $("simfx");
  if (!d) return Promise.resolve();
  const v = d.querySelector("video");
  d.classList.remove("hidden", "out", "env-on", "env-open"); document.documentElement.classList.add("intro-on");
  return new Promise(res => {
    let over = false;
    const end = () => { if (over) return; over = true; v.pause(); res(); };
    d.querySelector(".simfx-skip").onclick = end;
    const key = (e) => { if (e.key === "Escape") { document.removeEventListener("keydown", key); end(); } };
    document.addEventListener("keydown", key);
    v.onended = end; v.onerror = end;
    v.currentTime = 0; v.play().catch(end);
    setTimeout(() => { if (v.readyState < 2) end(); }, 4000);      // a slow network: no waiting for the film
  });
}
function simEnvelope() {  // the sealed envelope on the desk opens and the paper slides out
  const d = $("simfx");
  if (!d) return Promise.resolve();
  d.classList.add("env-on");
  return new Promise(res => {
    setTimeout(() => d.classList.add("env-open"), 450);
    setTimeout(() => d.classList.add("out"), 1900);
    setTimeout(() => { d.classList.add("hidden"); document.documentElement.classList.remove("intro-on"); res(); }, 2500);
  });
}
function simFxCancel() {
  const d = $("simfx"); if (d) { d.classList.add("hidden"); d.querySelector("video").pause(); }
  document.documentElement.classList.remove("intro-on");
}

// started by the tutor: a chosen subject / part (also the 15-minute diagnostic test, "diag")
function simStartWith(subject, part, go) {
  if (simRunning()) return;
  simShowStart();
  $("sim-subject").value = subject; $("sim-subject").onchange();
  if (part === "diag" && !$("sim-part").querySelector('[value="diag"]'))
    $("sim-part").insertAdjacentHTML("beforeend", `<option value="diag">🧪 ${simT().partName.diag} · 15 min</option>`);
  $("sim-part").value = part;
  if (go) simStart();
}

async function simStart(cinema) {
  const btn = $("sim-start"), label = $("sim-start-t"); btn.disabled = true; label.textContent = simT().starting;
  try {
    let seen = []; try { seen = JSON.parse(store("bb_seen") || "[]"); } catch (e) {}
    if (cinema) simFxPreload();
    const film = cinema ? simFilm() : Promise.resolve();
    const [r] = await Promise.all([post("/api/sim/start", { subject: $("sim-subject").value, part: $("sim-part").value, seen: seen.slice(-250), token }), film]);
    if (r.error) throw new Error(T[lang].errGeneric);
    sim = { id: r.sim_id, subject: r.subject, part: r.part, items: r.items, answers: {}, status: "writing",
            deadline: Date.now() + r.seconds_left * 1000 };
    store("bb_sim", sim.id);
    seen = seen.filter(k => !r.keys.includes(k)).concat(r.keys); store("bb_seen", JSON.stringify(seen.slice(-250)));
    simRenderPaper();
    if (cinema && $("simfx") && !$("simfx").classList.contains("hidden")) {
      $("sim-out").classList.add("paper-in"); $("sim-out").scrollIntoView({ block: "start" });
      await simEnvelope();
      setTimeout(() => $("sim-out").classList.remove("paper-in"), 900);
    }
  } catch (e) {
    simFxCancel(); toast(e.message);
    if ($("sim-start")) { simShowStart(); }
  }
}

function simItemHtml(e) {
  const t = simT(), a = sim.answers[e.slot] || {};
  let input;
  if (e.input === "choice") {
    input = `<div class="row sim-choice" data-slot="${e.slot}">${Object.keys(e.options).map(k =>
      `<button class="btn ghost${a.text === k ? " on" : ""}" data-k="${k}">${k}</button>`).join("")}</div>`;
  } else if (e.input === "box") {
    input = `<div class="answer-row"><input data-slot="${e.slot}" data-f="text" maxlength="300" placeholder="${esc(t.yourAns)}" value="${esc(a.text || "")}"></div>`;
  } else if (e.input === "photo") {
    input = `<p class="hint" style="margin-top:10px">✍️ ${t.paper}</p>`;
  } else {
    const start = a.code !== undefined ? a.code : codeStart(e, T[lang]);
    input = `${e.slot === "III.3" ? `<p class="muted" style="margin:10px 0 4px">${t.idea}</p>
        <textarea data-slot="${e.slot}" data-f="idea" maxlength="3000" style="min-height:70px">${esc(a.idea || "")}</textarea>
        <p class="muted" style="margin:10px 0 4px">${t.code}</p>` : ""}
      <textarea class="code" data-slot="${e.slot}" data-f="code" maxlength="20000" spellcheck="false" autocapitalize="off" autocomplete="off">${esc(start)}</textarea>
      <p class="muted" style="margin:4px 0 0;font-size:12.5px">🔒 ${t.codeNote}</p>`;
  }
  return `<div class="card sim-item" id="sim-${e.slot.replace(/\./g, "-")}">
    <div class="row" style="margin:0"><strong>${esc(e.slot)}</strong><span class="muted">· ${e.points} ${t.points}</span><span class="grow"></span>
      ${e.source ? `<a class="muted" href="${esc(docUrl(e.source.url))}" target="_blank" rel="noopener" style="font-size:12px">${esc(srcLabel(e.source.label))} ↗</a>` : ""}</div>
    <div class="body" style="margin-top:8px">${render(e.problem, "m" + e.slot.replace(/\./g, ""), false)}</div>${input}</div>`;
}

function simRenderPaper() {
  const t = simT();
  const nav = sim.items.map(e => `<a href="#sim-${e.slot.replace(/\./g, "-")}" class="chip">${e.slot}</a>`).join("");
  $("sim-out").innerHTML = `<div class="card sim-bar" id="sim-bar">
      <div class="row" style="margin:0"><span class="hg" aria-hidden="true"><video muted loop playsinline preload="none" poster="/static/hero/hourglass.jpg"></video></span><span class="sim-clock" id="sim-clock">--:--</span><span class="muted">${t.left}</span>
        <span class="muted" id="sim-save" style="font-size:12px"></span><span class="grow"></span>
        <button class="btn" id="sim-hand">${t.hand}</button></div>
      <div class="chips" style="margin-top:8px">${nav}</div></div>
    <p class="muted">${t.rules(sim.subject)}</p>
    ${sim.items.map(simItemHtml).join("")}`;
  renderMath($("sim-out"));
  const out = $("sim-out");
  out.querySelectorAll("[data-f]").forEach(el => {
    el.addEventListener("input", () => { (sim.answers[el.dataset.slot] ||= {})[el.dataset.f] = el.value; simDirty = true; simLocal(); });
    if (el.classList.contains("code")) el.addEventListener("keydown", (ev) => {
      if (ev.key === "Tab" && !ev.shiftKey) { ev.preventDefault(); el.setRangeText("    ", el.selectionStart, el.selectionEnd, "end"); el.dispatchEvent(new Event("input")); }
    });
    if (el.dataset.f === "code" && !(sim.answers[el.dataset.slot] || {}).code) (sim.answers[el.dataset.slot] ||= {}).code = el.value;
  });
  out.querySelectorAll(".sim-choice").forEach(row => row.querySelectorAll("button").forEach(b => b.onclick = () => {
    row.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
    (sim.answers[row.dataset.slot] ||= {}).text = b.dataset.k; simDirty = true; simLocal();
  }));
  $("sim-hand").onclick = () => { if (confirm(t.handConfirm)) simSubmit(false); };
  const hg = out.querySelector(".hg video");      // the hourglass: sand runs while the clock does
  if (!STILL && !(navigator.connection && navigator.connection.saveData)) { hg.src = "/static/hero/hourglass.mp4"; hg.play().catch(() => {}); }
  clearInterval(simTimer); simTimer = setInterval(simTick, 1000); simTick();
  if (typeof tutorRender === "function" && tutorOpen) tutorRender();      // the tutor goes quiet
  clearInterval(simSaveTimer); simSaveTimer = setInterval(simSave, 15000);
}
function simLocal() { try { store("bb_sim_answers", JSON.stringify({ id: sim.id, a: sim.answers })); } catch (e) {} }
function simTick() {
  if (!sim || sim.status !== "writing") return;
  const left = (sim.deadline - Date.now()) / 1000, c = $("sim-clock");
  if (c) { c.textContent = fmtTime(left); c.classList.toggle("low", left < 600); }
  const bar = $("sim-bar"); if (bar) bar.classList.toggle("low", left < 600);
  if (left <= 0) simSubmit(true);
}
async function simSave() {
  if (!sim || sim.status !== "writing" || !simDirty) return;
  const s = $("sim-save"); if (s) s.textContent = simT().saving;
  try {
    const r = await post("/api/sim/save", { sim_id: sim.id, answers: sim.answers });
    if (r.ok) { simDirty = false; sim.deadline = Date.now() + r.seconds_left * 1000; if (s) s.textContent = "✓ " + simT().saved; }
    else if (r.error === "time_up") simSubmit(true);
  } catch (e) { if (s) s.textContent = simT().offline; }
}

async function simSubmit(auto) {
  if (!sim || sim.status !== "writing") return;
  sim.status = "submitting"; clearInterval(simTimer); clearInterval(simSaveTimer);
  let r;
  try { r = await post("/api/sim/submit", { sim_id: sim.id, answers: sim.answers }); }
  catch (e) { sim.status = "writing"; toast(e.message); simTimer = setInterval(simTick, 1000); return; }
  if (r.error) { toast(simT().gone); simShowStart(); return; }
  if (auto) toast(simT().timeUp);
  sim.status = "photos";
  if (r.photo_slots.length) simPhotos(r.photo_slots, r.photo_seconds_left); else simFinish();
}

// ---------- after handing in (math): one photo per written solution ----------
function simPhotos(slots, secondsLeft) {
  const t = simT();
  sim.photoDeadline = Date.now() + secondsLeft * 1000;
  $("sim-out").innerHTML = `<div class="card sim-bar"><div class="row" style="margin:0"><span class="sim-clock" id="sim-clock"></span>
      <span class="muted">${t.left}</span><span class="grow"></span><button class="btn" id="sim-grade">${t.grade}</button></div></div>
    <div class="card"><h3 style="margin-top:0">${t.photosTitle}</h3><p class="muted">${t.photosText(Math.round(secondsLeft / 60))}</p></div>
    ${slots.map(slot => { const e = sim.items.find(x => x.slot === slot), id = slot.replace(/\./g, "-");
      return `<div class="card sim-item"><div class="row" style="margin:0"><strong>${esc(slot)}</strong>
          <span class="muted" id="ph-st-${id}">${t.noPhoto}</span><span class="grow"></span>
          <label class="btn ghost" style="cursor:pointer">${t.addPhoto}<input type="file" accept="image/*" capture="environment" hidden data-slot="${slot}"></label>
          <button class="btn ghost" data-phone="${slot}">${t.fromPhone}</button></div>
        <details style="margin-top:6px"><summary class="muted">${esc(e.problem.slice(0, 90))}…</summary>
          <div class="body">${render(e.problem, "p" + id, false)}</div></details>
        <textarea class="hidden" id="ph-tx-${id}" data-slot="${slot}" maxlength="4000" style="margin-top:8px"></textarea></div>`; }).join("")}`;
  renderMath($("sim-out"));
  $("sim-out").querySelectorAll("input[type=file]").forEach(inp => inp.onchange = () => inp.files[0] && simPhotoUpload(inp.dataset.slot, inp.files[0]));
  $("sim-out").querySelectorAll("[data-phone]").forEach(b => b.onclick = () => simPhone(b.dataset.phone));
  $("sim-out").querySelectorAll("textarea[id^=ph-tx-]").forEach(ta => ta.addEventListener("change", () =>
    post("/api/sim/photo", { sim_id: sim.id, slot: ta.dataset.slot, text: ta.value }).catch(() => {})));
  $("sim-grade").onclick = simFinish;
  for (const slot of slots) { const txt = (sim.answers[slot] || {}).text; if (txt) { const id = slot.replace(/\./g, "-");
    $("ph-tx-" + id).value = txt; $("ph-tx-" + id).classList.remove("hidden"); $("ph-st-" + id).textContent = simT().readOk; } }
  clearInterval(simTimer);
  simTimer = setInterval(() => {
    const left = (sim.photoDeadline - Date.now()) / 1000, c = $("sim-clock");
    if (c) { c.textContent = fmtTime(left); c.classList.toggle("low", left < 180); }
    if (left <= 0) { clearInterval(simTimer); simFinish(); }
  }, 1000);
}
async function simPhotoText(slot, text) {
  const id = slot.replace(/\./g, "-"), ta = $("ph-tx-" + id);
  await post("/api/sim/photo", { sim_id: sim.id, slot, text });
  if (ta) { ta.value = text; ta.classList.remove("hidden"); }
  $("ph-st-" + id).textContent = simT().readOk;
}
async function simPhotoUpload(slot, file) {
  const e = sim.items.find(x => x.slot === slot), st = $("ph-st-" + slot.replace(/\./g, "-"));
  st.innerHTML = `<span class="spinner"></span>${T[lang].readingPhoto}`;
  try {
    let blob; try { blob = await shrinkImage(file); } catch (er) { throw new Error(photoError("not_image")); }
    const q = new URLSearchParams({ quiz_id: e.quiz_id, client, country: $("country").value });
    const res = await fetch(`/api/photo/read?${q}`, { method: "POST", headers: { "Content-Type": "image/jpeg" }, body: blob });
    const d = await res.json().catch(() => ({}));
    if (!res.ok || !d.text) throw new Error(photoError(d.error));
    await simPhotoText(slot, d.text);
  } catch (er) { st.textContent = er.message; }
}
async function simPhone(slot) {
  const e = sim.items.find(x => x.slot === slot), t = T[lang];
  let s; try { s = await post("/api/photo/session", { quiz_id: e.quiz_id }); } catch (er) { toast(photoError(er.message)); return; }
  const m = document.createElement("div"); m.className = "modal";
  m.innerHTML = `<div class="modal-box"><h2>${t.scanTitle} · ${esc(slot)}</h2>
    <div style="background:#fff;border-radius:12px;padding:6px;margin:10px auto;width:max-content;max-width:100%">${s.qr_svg}</div>
    <p>${t.scanText}</p><p class="muted" id="sim-scan"><span class="spinner"></span>${t.scanWait}</p>
    <button class="btn ghost" id="sim-scan-cancel">${t.cancel}</button></div>`;
  document.body.appendChild(m);
  const close = () => { clearInterval(simPoll); m.remove(); };
  m.querySelector("#sim-scan-cancel").onclick = close;
  clearInterval(simPoll);
  simPoll = setInterval(async () => {
    let d; try { d = await (await fetch(`/api/photo/status/${encodeURIComponent(s.code)}`, { cache: "no-store" })).json(); } catch (er) { return; }
    if (d.status === "reading") $("sim-scan").innerHTML = `<span class="spinner"></span>${t.scanReading}`;
    else if (d.status === "done") { close(); simPhotoText(slot, d.text); }
    else if (d.status === "expired" || d.status === "error") { close(); toast(d.status === "expired" ? t.scanExpired : photoError(d.error)); }
  }, 2000);
}

// ---------- grading and the result ----------
async function simFinish() {
  if (!sim || sim.status === "grading" || sim.status === "done") return;
  clearInterval(simTimer);
  // texts corrected by hand in the photo boxes count too
  for (const ta of document.querySelectorAll("textarea[id^=ph-tx-]")) {
    if (ta.value.trim()) await post("/api/sim/photo", { sim_id: sim.id, slot: ta.dataset.slot, text: ta.value }).catch(() => {});
  }
  sim.status = "grading";
  $("sim-out").innerHTML = `<div class="card muted"><span class="spinner"></span>${simT().grading}</div>`;
  try { await post("/api/sim/finish", { sim_id: sim.id }); } catch (e) {}
  simWaitResult();
}
async function simWaitResult() {
  clearInterval(simPoll);
  simPoll = setInterval(async () => {
    let r; try { r = await post("/api/sim/result", { sim_id: sim.id, token }); } catch (e) { return; }
    if (r.error) { clearInterval(simPoll); toast(simT().gone); simShowStart(); return; }
    if (r.status === "done") { clearInterval(simPoll); sim.status = "done"; store("bb_sim", ""); store("bb_sim_answers", ""); simShowResult(r);
      if (r.points > 0 && typeof addPoints === "function") setTimeout(() => { addPoints(r.points); toast(`+${r.points} 🌱`); }, 900);
      if (typeof inboxHook === "function") setTimeout(() => inboxHook("sim_done", { label: r.nota !== undefined ? `${r.nota.toFixed(2)}` : `${r.points}/${r.max}` }), 2500); }
  }, 2500);
}
function simDetail(r) {
  const t = simT();
  if (r.detail === "empty") return `<span class="muted">${t.empty}</span>`;
  if (r.detail === "ai_failed") return `<span class="err">${t.aiFailed}</span>`;
  if (r.detail === "expired") return `<span class="muted">${t.expired}</span>`;
  if (r.detail === "judge_failed") return `<span class="err">${t.judgeFailed}</span>`;
  let h = "";
  if (r.input === "box" || r.input === "choice") h += `<div class="muted">${t.yourAnswer}: <b>${esc(r.answer)}</b>${r.points < r.max && r.expected ? ` · ${t.expected}: <b>${esc(r.expected)}</b>` : ""}</div>`;
  if (r.input === "code") h += `<div class="muted">${r.compiled === false ? t.notCompiled : r.total ? t.tests(r.passed, r.total) : ""}${r.idea_comment ? ` · a) ${esc(r.idea_comment)} (${r.idea_points}/2)` : ""}</div>`;
  if (r.lines && r.lines.length) h += `<ul class="muted" style="margin:4px 0">${r.lines.map(l => `<li>${typeof l === "string" ? esc(l) : Array.isArray(l) ? esc(l.join(" "))
    : l.ro ? `${esc(l[lang] || l.ro)}${l.max !== undefined ? ` · <b>${l.got}/${l.max}p</b>` : ""}` : esc(l.text || "")}</li>`).join("")}</ul>`;
  if (r.steps && r.steps.length) h += `<ul class="muted" style="margin:4px 0">${r.steps.map(s => `<li>${s.awarded}/${s.points} · ${esc(s.comment || s.text)}</li>`).join("")}</ul>`;
  if (r.summary) h += `<div class="muted">${esc(r.summary)}</div>`;
  return h;
}
function simShowResult(r) {
  const t = simT();
  const pct = r.max ? r.points / r.max : 0;
  $("sim-out").innerHTML = `<div class="card" style="text-align:center">
      <h2 style="margin:0">${t.result}</h2>
      ${r.nota !== undefined ? `<div class="sim-nota ${pct >= .6 ? "ok" : "low"}">${r.nota.toFixed(2)}</div><div class="muted">${t.nota} · ${r.points}/${r.max} ${t.points} ${t.ofOficiu}</div>`
        : `<div class="sim-nota ${pct >= .6 ? "ok" : "low"}">${r.points}/${r.max}</div><div class="muted">${t.points} · ${t.partName[r.part]}</div>`}
      <div class="row" style="justify-content:center;margin-top:12px"><button class="btn" id="sim-again">${t.again}</button></div></div>
    ${r.items.map((x, i) => `<div class="card sim-item"><div class="row" style="margin:0"><strong>${esc(x.slot)}</strong>
        <span class="sim-pts ${x.points === x.max ? "ok" : x.points ? "mid" : "low"}">${x.points}/${x.max}</span><span class="grow"></span>
        <button class="btn ghost" data-barem="${i}">${t.seeBarem}</button></div>
        ${simDetail(x)}<div id="sim-sol-${i}"></div></div>`).join("")}`;
  $("sim-again").onclick = simShowStart;
  $("sim-out").querySelectorAll("[data-barem]").forEach(b => b.onclick = async () => {
    const i = +b.dataset.barem, e = sim.items[i], box = $("sim-sol-" + i);
    b.disabled = true; box.innerHTML = `<p class="muted"><span class="spinner"></span>${T[lang].thinking}</p>`;
    try {
      const s = await post("/api/quiz/solution", { quiz_ref: e.quiz_ref, quiz_id: e.quiz_id });
      if (s.error) throw new Error(T[lang].expired);
      box.innerHTML = `<div class="body" style="margin-top:10px">${render(s.answer, "b" + i)}</div>${sourcesHtml(s.sources, "b" + i)}`;
      renderMath(box); wireCitations(box); b.remove();
    } catch (er) { box.innerHTML = `<p class="err">${esc(er.message)}</p>`; b.disabled = false; }
  });
  if (typeof renderScore === "function") renderScore();
  if (typeof tutorAfterSim === "function") tutorAfterSim(r.part);
  window.scrollTo({ top: $("view-sim").offsetTop - 10, behavior: "smooth" });
}

// ---------- leaving a running test: not silently, a clear choice ----------
// simGuard() → true when a test is running (and the choice window is shown): the caller stops there
function simGuard() {
  if (!simRunning()) return false;
  const t = simT(), back = () => { w.remove(); showTab("sim"); setTimeout(() => $("view-sim")?.scrollIntoView({ behavior: STILL ? "auto" : "smooth", block: "start" }), 60); };
  document.getElementById("sim-guard")?.remove();
  const w = document.createElement("div"); w.id = "sim-guard"; w.setAttribute("role", "dialog"); w.setAttribute("aria-modal", "true");
  const m = Math.max(0, Math.round((sim.deadline - Date.now()) / 60000));
  const btns = sim.status === "writing" ? `<button class="btn" data-a="stay">${t.gStay}</button><button class="btn ghost" data-a="hand">${t.gHand}</button>`
    : sim.status === "photos" ? `<button class="btn" data-a="stay">${t.gStayPh}</button><button class="btn ghost" data-a="nophoto">${t.gNoPh}</button>`
    : `<button class="btn" data-a="stay">${t.gWait}</button>`;
  w.innerHTML = `<div class="pw-card sg-card"><div class="sg-ico">⏳</div><h2>${t.gT}</h2>
    ${sim.status === "writing" ? `<p class="sg-left"><b>${m}</b> min ${t.left}</p>` : ""}
    <p class="pw-sub">${sim.status === "writing" ? t.gWrite : sim.status === "photos" ? t.gPhotos : t.gGrading}</p>
    <div class="sg-btns">${btns}</div></div>`;
  document.body.appendChild(w);
  w.addEventListener("click", (e) => { if (e.target === w) back(); });
  w.addEventListener("keydown", (e) => { if (e.key === "Escape") back(); });
  w.querySelector('[data-a="stay"]').onclick = back;
  const h = w.querySelector('[data-a="hand"]'); if (h) h.onclick = () => { back(); simSubmit(false); };
  const n = w.querySelector('[data-a="nophoto"]'); if (n) n.onclick = () => { back(); simFinish(); };
  setTimeout(() => w.querySelector('[data-a="stay"]').focus(), 50);
  return true;
}

// ---------- a reloaded page continues the running simulation ----------
async function simResume() {
  const id = store("bb_sim"); if (!id) return false;
  let r; try { r = await post("/api/sim/status", { sim_id: id }); } catch (e) { return false; }
  if (r.error) { store("bb_sim", ""); return false; }
  let local = {}; try { const l = JSON.parse(store("bb_sim_answers") || "{}"); if (l.id === id) local = l.a || {}; } catch (e) {}
  sim = { id, subject: r.subject, part: r.part, items: r.items, answers: { ...r.answers, ...local }, status: r.status,
          deadline: Date.now() + r.seconds_left * 1000 };
  showTab("sim"); toast(simT().resume);
  if (r.status === "writing") { simDirty = true; simRenderPaper(); }
  else if (r.status === "photos") simPhotos(r.items.filter(e => e.input === "photo").map(e => e.slot), r.photo_seconds_left);
  else { $("sim-out").innerHTML = `<div class="card muted"><span class="spinner"></span>${simT().grading}</div>`; simWaitResult(); }
  return true;
}
window.addEventListener("beforeunload", (e) => {   // closing / reloading the page during a test: the browser asks first
  if (sim && (sim.status === "writing" || sim.status === "photos")) { if (sim.status === "writing") simSave(); e.preventDefault(); e.returnValue = ""; }
});
