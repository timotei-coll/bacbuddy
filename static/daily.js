// The problem of the day, on the whole screen at the first visit of each day (after the intro):
// two big cards, "Pentru toți" (the same problem for every student today) and "Doar pentru tine"
// (made from your weakest chapter; only in Profesor mode, otherwise the card stays turned over
// with a lock). Both are written by the AI and checked by a second AI (app/daily.py).
"use strict";

const DY = {
  ro: { title: "Problema zilei", all: "Pentru toți", mine: "Doar pentru tine",
        allNote: "Aceeași problemă pentru toți elevii de azi.", mineNote: "Făcută din capitolul unde pierzi cele mai multe puncte.",
        solve: "Rezolv-o", later: "Mai târziu", done: "✓ Rezolvată azi", writing: "Profesorul o scrie acum…",
        official: "Azi e o problemă din subiectele oficiale.", next: "Următoarea în",
        lockT: "Problema ta", lockB: "Făcută după ce greșești tu, în fiecare zi.", toProf: "Intră în modul Profesor",
        noData: "Mai rezolvă câteva probleme la {s}, ca să văd unde pierzi puncte. Apoi ți-o fac.", err: "N-am putut pregăti problema. Încearcă din nou.",
        math: "Matematică", cs: "Informatică", btn: "☀️ Problema zilei" },
  en: { title: "Problem of the day", all: "For everyone", mine: "Just for you",
        allNote: "The same problem for every student today.", mineNote: "Made from the chapter where you lose the most points.",
        solve: "Solve it", later: "Later", done: "✓ Solved today", writing: "The Profesor is writing it…",
        official: "Today it's a problem from the official papers.", next: "Next one in",
        lockT: "Your problem", lockB: "Made from your own mistakes, every day.", toProf: "Enter Profesor mode",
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
          ${prof ? `<div class="dy-face"><span class="dy-tag">${t.mine}</span><h3 class="dy-ch">…</h3><p class="dy-note">${t.mineNote}</p><div class="dy-act"></div></div>`
            : `<div class="dy-face dy-back"><div class="dy-lock" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/></svg></div>
              <span class="dy-tag">${t.mine}</span><h3>${t.lockT}</h3><p class="dy-note">${t.lockB}</p><div class="dy-act"><button class="btn" type="button" id="dy-prof">${t.toProf}</button></div></div>`}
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
  clearInterval(dyPoll); d.classList.add("hidden"); document.body.classList.remove("dy-on");
}

async function dyFill(card, personal, tries = 0) {
  const t = dyT(), subject = dySubject, act = card.querySelector(".dy-act"), ch = card.querySelector(".dy-ch");
  let r;
  try { r = await post("/api/daily", { subject, token, personal }); } catch (e) { r = { error: "net" }; }
  if (!document.body.contains(card) || subject !== dySubject) return;
  if (r.error === "no_data") {
    ch.textContent = t.mine; act.innerHTML = `<p class="dy-note">${esc(t.noData.replace("{s}", subject === "matematica" ? t.math : t.cs))}</p>`; return;
  }
  if (r.error) { act.innerHTML = `<p class="dy-note">${t.err}</p>`; return; }
  ch.textContent = r.chapter || "…";
  const kind = personal ? "personal" : "all";
  if (!r.ready) {
    act.innerHTML = `<p class="dy-wait"><span class="spinner"></span>${t.writing}</p>`;
    if (tries < 30) setTimeout(() => dyFill(card, personal, tries + 1), 4000);
    else act.innerHTML = `<p class="dy-note">${t.err}</p>`;
    return;
  }
  const done = dyIsDone(kind, subject);
  act.innerHTML = `${r.made ? "" : `<p class="dy-note">${t.official}</p>`}<button class="btn${done ? " ghost" : ""}" type="button">${done ? t.done : t.solve}</button>`;
  act.querySelector("button").onclick = async (e) => {
    const b = e.currentTarget; b.disabled = true;
    let q; try { q = await post("/api/daily", { subject, token, personal, open: true }); } catch (err) { q = { error: "net" }; }
    if (q.error) { b.disabled = false; toast(t.err); return; }
    q.daily = kind; q.daily_subject = subject;
    if (q.daily_label) q.label = q.daily_label;
    dailyClose(); showTab("quiz");
    if ($("quiz-subject").value !== subject) $("quiz-subject").value = subject;
    newQuiz({ given: q });
    setTimeout(() => $("view-quiz")?.scrollIntoView({ behavior: STILL ? "auto" : "smooth", block: "start" }), 80);
  };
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
