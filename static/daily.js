// The problem of the day, on the whole screen at the first visit of each day (after the intro):
// two big cards, "Pentru toți" (the same problem for every student today) and "Doar pentru tine"
// (made from your weakest chapter; only in Profesor mode, otherwise the card stays turned over
// with a lock). Both are written by the AI and checked by a second AI (app/daily.py).
"use strict";

const DY = {
  ro: { title: "Problema zilei", all: "Pentru toți", mine: "Doar pentru tine",
        allNote: "Aceeași problemă pentru toți elevii de azi, scrisă de AI din programa de Bacalaureat.", mineNote: "Din capitolul unde pierzi cele mai multe puncte. O rezolvi complet, iar Profesorul o notează pe barem, ca la Bacalaureat.",
        solve: "Rezolv-o", later: "Mai târziu", done: "✓ Rezolvată azi", writing: "Profesorul o scrie acum…",
        official: "Azi e o problemă din subiectele oficiale.", next: "Următoarea în",
        lockT: "Problema ta", lockB: "Făcută după greșelile tale, în fiecare zi, și notată pe barem ca la Bacalaureat.", toProf: "Intră în modul Profesor",
        back: "← Problemele zilei", chatT: "💬 Întreabă Profesorul", chatPh: "Scrie o întrebare…", send: "Trimite",
        chatHi: "Sunt aici dacă te blochezi. Îți explic teoria sau îți dau un pont, dar rezultatul nu ți-l spun până nu încerci tu. 🙂",
        chips: ["De unde încep?", "Explică-mi teoria", "Ce formulă folosesc?"], chipsFull: ["Cum se punctează la Bacalaureat?", "Ce pași cere baremul?"],
        chatErr: "Nu pot răspunde acum. Încearcă din nou.", full: (p) => `${p} puncte · rezolvare completă, notată ca la Bacalaureat`,
        budget: "Problemele personale de luna asta s-au terminat. Lucrează azi la cea pentru toți!", retry: "Profesorul n-a reușit încă o problemă bună. Revino în câteva minute.",
        noData: "Mai rezolvă câteva probleme la {s}, ca să văd unde pierzi puncte. Apoi ți-o fac.", err: "N-am putut pregăti problema. Încearcă din nou.",
        math: "Matematică", cs: "Informatică", btn: "☀️ Problema zilei" },
  en: { title: "Problem of the day", all: "For everyone", mine: "Just for you",
        allNote: "The same problem for every student today, written by the AI from the Baccalaureate syllabus.", mineNote: "From the chapter where you lose the most points. You solve it in full and the Profesor grades it on a barem, like at the Baccalaureate.",
        solve: "Solve it", later: "Later", done: "✓ Solved today", writing: "The Profesor is writing it…",
        official: "Today it's a problem from the official papers.", next: "Next one in",
        lockT: "Your problem", lockB: "Made from your own mistakes, every day, and graded on a barem like at the Baccalaureate.", toProf: "Enter Profesor mode",
        back: "← Problems of the day", chatT: "💬 Ask the Profesor", chatPh: "Type a question…", send: "Send",
        chatHi: "I'm here if you get stuck. I'll explain the theory or give you a tip, but I won't tell you the result before you try. 🙂",
        chips: ["Where do I start?", "Explain the theory", "Which formula do I use?"], chipsFull: ["How is it graded at the Baccalaureate?", "Which steps does the barem want?"],
        chatErr: "I can't answer right now. Try again.", full: (p) => `${p} points · full solution, graded like at the Baccalaureate`,
        budget: "This month's personal problems are used up. Work on the one for everyone today!", retry: "The Profesor hasn't made a good problem yet. Come back in a few minutes.",
        noData: "Solve a few more {s} problems so I can see where you lose points. Then I'll make yours.", err: "Couldn't prepare the problem. Try again.",
        math: "Math", cs: "Computer Science", btn: "☀️ Problem of the day" },
};
const dyT = () => DY[lang] || DY.ro;
let dySubject = null, dyPoll = 0;

function dyDone() { try { return JSON.parse(store("bb_daily_done") || "{}"); } catch (e) { return {}; } }
function dyMark(kind, subject) {
  const d = dyDone(), day = ibDay(); const today = d.day === day ? d : { day };
  today[kind + "-" + subject] = true; store("bb_daily_done", JSON.stringify(today));
}
function dyIsDone(kind, subject) { const d = dyDone(); return d.day === ibDay() && !!d[kind + "-" + subject]; }
// a solved quiz that was a problem of the day (called from addPoints)
function dailySolved() { if (currentQuiz && currentQuiz.daily) dyMark(currentQuiz.daily, currentQuiz.daily_subject || $("quiz-subject").value); }

function dyLeft() {
  const now = new Date(), next = new Date(now); next.setHours(24, 0, 0, 0);
  const s = Math.max(0, Math.floor((next - now) / 1000));
  return [s / 3600, (s % 3600) / 60, s % 60].map(x => String(Math.floor(x)).padStart(2, "0")).join(":");
}

function dailyOpen() {
  if (typeof simGuard === "function" && simGuard()) return;     // not during a test
  dyRestore();                               // the Quiz's answer box, if it was in the solving screen
  let d = document.getElementById("daily");
  if (!d) {
    d = document.createElement("div"); d.id = "daily"; d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true");
    document.body.appendChild(d);
    d.addEventListener("keydown", (e) => { if (e.key === "Escape") dailyClose(); });
  }
  dySubject = dySubject || $("quiz-subject").value || "matematica";
  store("bb_daily_seen", ibDay());
  const t = dyT(), day = new Date().toLocaleDateString(lang === "ro" ? "ro-RO" : "en-GB", { weekday: "long", day: "numeric", month: "long" });
  const prof = document.body.classList.contains("prof");
  d.className = STILL ? "still" : "";
  d.innerHTML = `<div class="dy-sun" aria-hidden="true"></div>
    <div class="dy-in">
      <div class="dy-top"><small>${esc(day)}</small><h2>☀️ ${t.title}</h2>
        <div class="dy-subj" role="group">${["matematica", "informatica"].map(s => `<button type="button" data-s="${s}" class="${s === dySubject ? "on" : ""}">${s === "matematica" ? t.math : t.cs}</button>`).join("")}</div></div>
      <div class="dy-cards">
        <article class="dy-card all" data-k="all"><div class="dy-face"><span class="dy-tag">${t.all}</span><h3 class="dy-ch">…</h3><p class="dy-note">${t.allNote}</p><div class="dy-act"></div></div></article>
        <article class="dy-card mine${prof ? "" : " locked"}" data-k="personal">
          ${prof ? `<div class="dy-face"><span class="dy-tag">${t.mine}</span><span class="pro-tag">PRO</span><h3 class="dy-ch">…</h3><p class="dy-note">${t.mineNote}</p><div class="dy-act"></div></div>`
            : `<div class="dy-face dy-back"><div class="dy-lock" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/></svg></div>
              <span class="dy-tag">${t.mine}</span><span class="pro-tag">PRO</span><h3>${t.lockT}</h3><p class="dy-note">${t.lockB}</p><div class="dy-act"><button class="btn" type="button" id="dy-prof">${t.toProf}</button></div></div>`}
        </article>
      </div>
      <div class="dy-foot"><span class="dy-next">${t.next} <b id="dy-clock">${dyLeft()}</b></span><button class="btn ghost" type="button" id="dy-later">${t.later}</button></div>
    </div>`;
  d.classList.remove("hidden"); document.body.classList.add("dy-on");
  d.querySelector("#dy-later").onclick = dailyClose;
  d.querySelectorAll(".dy-subj button").forEach(b => b.onclick = () => { dySubject = b.dataset.s; dailyOpen(); });
  const pb = d.querySelector("#dy-prof");
  if (pb) pb.onclick = () => { dailyClose(); if (typeof openTutor === "function") openTutor(); setTimeout(dailyOpen, STILL ? 300 : 3200); };
  // a little 3D tilt under the mouse
  if (!STILL) d.querySelectorAll(".dy-card").forEach(c => {
    c.onpointermove = (e) => { const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      c.style.transform = `rotateY(${x * 10}deg) rotateX(${-y * 8}deg) translateZ(0)`; };
    c.onpointerleave = () => { c.style.transform = ""; };
  });
  clearInterval(dyPoll);
  const tick = setInterval(() => { const c = document.getElementById("dy-clock"); if (c) c.textContent = dyLeft(); else clearInterval(tick); }, 1000);
  dyFill(d.querySelector(".dy-card.all"), false);
  if (prof) dyFill(d.querySelector(".dy-card.mine"), true);
  setTimeout(() => d.querySelector(".dy-act button, #dy-later")?.focus(), 400);
}
function dailyClose() {
  const d = document.getElementById("daily"); if (!d) return;
  clearInterval(dyPoll); dyRestore(); d.classList.add("hidden"); document.body.classList.remove("dy-on");
}

async function dyFill(card, personal, tries = 0) {
  const t = dyT(), subject = dySubject, act = card.querySelector(".dy-act"), ch = card.querySelector(".dy-ch");
  let r;
  try { r = await post("/api/daily", { subject, token, personal }); } catch (e) { r = { error: "net" }; }
  if (!document.body.contains(card) || subject !== dySubject) return;
  if (r.error === "no_data") {
    ch.textContent = t.mine; act.innerHTML = `<p class="dy-note">${esc(t.noData.replace("{s}", subject === "matematica" ? t.math : t.cs))}</p>`; return;
  }
  if (r.error) { act.innerHTML = `<p class="dy-note">${r.error === "budget" ? t.budget : t.err}</p>`; return; }
  ch.textContent = r.chapter || "…";
  if (r.later) { act.innerHTML = `<p class="dy-note">${t.retry}</p>`; return; }
  const kind = personal ? "personal" : "all";
  if (!r.ready) {
    act.innerHTML = `<p class="dy-wait"><span class="spinner"></span>${t.writing}</p>`;
    if (tries < 30) setTimeout(() => dyFill(card, personal, tries + 1), 4000);
    else act.innerHTML = `<p class="dy-note">${t.err}</p>`;
    return;
  }
  const done = dyIsDone(kind, subject);
  act.innerHTML = `${r.points ? `<p class="dy-pts">${t.full(r.points)}</p>` : ""}<button class="btn${done ? " ghost" : ""}" type="button">${done ? t.done : t.solve}</button>`;
  act.querySelector("button").onclick = async (e) => {
    const b = e.currentTarget; b.disabled = true;
    let q; try { q = await post("/api/daily", { subject, token, personal, open: true }); } catch (err) { q = { error: "net" }; }
    if (q.error) { b.disabled = false; toast(t.err); return; }
    q.daily = kind; q.daily_subject = subject;
    dySolve(q, card);
  };
}

// ---------- solving it here: the problem on the left, a small chat with the Profesor beside it ----------
// The Quiz's own answer box moves into this screen (the same checking, hints, photos and barem)
// and goes back to its place when the screen closes.
let dyHome = null, dyMsgs = [];
async function dySolve(q, card) {
  const d = document.getElementById("daily"), t = dyT(), qo = $("quiz-out");
  if (!dyHome) dyHome = { parent: qo.parentNode, next: qo.nextSibling };
  if ($("quiz-subject").value !== q.daily_subject) $("quiz-subject").value = q.daily_subject;
  const full = q.kind === "redactare";
  d.querySelector(".dy-in").innerHTML = `<div class="dy-solve">
    <div class="dy-shead"><button class="btn ghost" type="button" id="dy-back">${t.back}</button>
      <span class="dy-tag">${esc(q.label || t.title)}</span>${q.topic ? `<small class="dy-topic">${esc(q.topic)}</small>` : ""}</div>
    <div class="dy-grid"><div class="dy-q"></div>
      <aside class="dy-chat" aria-label="${t.chatT}"><h4>${t.chatT}</h4><div class="dy-msgs" aria-live="polite"></div>
        <div class="dy-chips">${(full ? t.chipsFull : []).concat(t.chips).map(c => `<button type="button">${esc(c)}</button>`).join("")}</div>
        <form class="dy-form"><input maxlength="600" placeholder="${t.chatPh}" aria-label="${t.chatPh}"><button class="btn" type="submit">${t.send}</button></form>
        <small class="dy-left"></small></aside></div></div>`;
  d.scrollTop = 0;
  d.querySelector(".dy-q").appendChild(qo);
  d.querySelector("#dy-back").onclick = () => { dyRestore(); dailyOpen(); };
  dyMsgs = [];
  dyBubble("assistant", t.chatHi);
  const form = d.querySelector(".dy-form"), input = form.querySelector("input");
  form.onsubmit = (e) => { e.preventDefault(); dyAsk(input.value); input.value = ""; };
  d.querySelectorAll(".dy-chips button").forEach(b => b.onclick = () => dyAsk(b.textContent));
  await newQuiz({ given: q });
}
function dyBubble(role, text) {
  const box = document.querySelector(".dy-msgs"); if (!box) return null;
  const m = document.createElement("div"); m.className = "dy-m " + (role === "user" ? "me" : "ai");
  m.innerHTML = role === "user" ? esc(text) : render(text, "dy" + box.children.length, false);
  box.appendChild(m); renderMath(m); box.scrollTop = box.scrollHeight;
  return m;
}
async function dyAsk(text) {
  text = String(text || "").trim(); if (!text || !currentQuiz) return;
  const t = dyT();
  dyBubble("user", text); dyMsgs.push({ role: "user", content: text });
  const bub = dyBubble("assistant", "…"); bub.classList.add("wait"); bub.innerHTML = `<span class="spinner"></span>`;
  const box = document.querySelector(".dy-msgs"), show = (txt) => {
    bub.classList.remove("wait"); bub.innerHTML = render(txt, "dy" + box.children.length, false); renderMath(bub); box.scrollTop = box.scrollHeight; };
  let r, last = 0;
  try { r = await tutorStream({ messages: dyMsgs.slice(-10), quiz_id: currentQuiz.quiz_id },
          (soFar) => { if (Date.now() - last > 90) { last = Date.now(); show(soFar); } }); }
  catch (e) { r = { error: "net" }; }
  const reply = r.reply || t.chatErr;
  show(reply);
  if (r.reply && !r.limit) dyMsgs.push({ role: "assistant", content: reply });
  const left = document.querySelector(".dy-left");
  if (left && r.left !== undefined && typeof pt === "function") left.textContent = pt().left(r.left);
}
function dyRestore() {
  const qo = $("quiz-out");
  if (dyHome && qo.parentNode !== dyHome.parent) dyHome.parent.insertBefore(qo, dyHome.next);
}

// the button in the Quiz, and the first visit of the day (after the intro from space)
function dailyInit() {
  let b = document.getElementById("daily-btn");
  if (!b) {
    b = document.createElement("button"); b.id = "daily-btn"; b.type = "button"; b.className = "btn ghost";
    b.onclick = dailyOpen;
    const q = $("quiz-btn"); q.parentNode.insertBefore(b, q);
  }
  b.textContent = dyT().btn;
}
function dailyAuto() {
  if (store("bb_daily_seen") === ibDay()) return;
  let n = 0;
  const wait = setInterval(() => {
    const intro = document.getElementById("intro");
    const busy = (intro && !intro.classList.contains("hidden")) || document.body.classList.contains("ib-on") ||
      (typeof simRunning === "function" && simRunning()) || document.querySelector(".lvfx, .pfx");
    if (!busy || ++n > 120) { clearInterval(wait); if (!busy) setTimeout(() => { if (store("bb_daily_seen") !== ibDay()) dailyOpen(); }, 900); }
  }, 500);
}
