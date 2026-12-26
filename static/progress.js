// The progress screen (opened from the Profesor mode): a ring per subject, then one card per chapter.
// Honest about little data: a chapter needs CH_MIN exercises and a subject SUBJ_MIN before any number is
// shown; until then it says so and offers to ask the Profesor for a few exercises.
// Uses index.html ($, T, lang, esc, STILL, closeProgress, showTab, newQuiz) and tutor.js (tutorSend).
const CH_MIN = 3, SUBJ_MIN = 5;
const PG = {
  ro: { subj: { matematica: "Matematică", informatica: "Informatică" }, ex: (n) => `${n} ${n === 1 ? "exercițiu" : "exerciții"}`,
        total: "exerciții lucrate", solved: "rezolvate complet", avg: "media punctajelor",
        few: "Încă puține date", noData: (s, n, need) => n >= need ? `Ai ${n} exerciții la ${s}, dar din capitole diferite. Ca să-ți spun sincer unde stai, am nevoie de cel puțin ${CH_MIN} din același capitol.`
          : `Încă nu am destule detalii despre tine la ${s}. Am nevoie de cel puțin ${need} exerciții ca să-ți spun sincer unde stai${n ? ` (ai ${n})` : ""}.`,
        askProf: "Cere exerciții Profesorului", askMsg: (s) => `Dă-mi 3 exerciții scurte de ${s.toLowerCase()}, din capitole diferite, ca să-ți faci o idee despre nivelul meu.`,
        thin: "Prea puține date încă", thinNote: (n) => `mai ${n === 1 ? "un exercițiu" : n + " exerciții"} și apare`,
        weak: "de lucrat", ok: "aproape", strong: "stăpânit", practice: "Exersează", hints: (h) => `${h} cu indiciu`,
        weakest: "Cel mai mult contează acum", rule: `Un capitol apare după ${CH_MIN} exerciții, o materie după ${SUBJ_MIN}. Sub 60% e „de lucrat”, 60–80% „aproape”, peste 80% „stăpânit”.` },
  en: { subj: { matematica: "Mathematics", informatica: "Computer Science" }, ex: (n) => `${n} ${n === 1 ? "exercise" : "exercises"}`,
        total: "exercises done", solved: "fully solved", avg: "average score",
        few: "Not enough data yet", noData: (s, n, need) => n >= need ? `You have ${n} exercises in ${s}, but from different chapters. To tell you honestly where you stand, I need at least ${CH_MIN} from the same chapter.`
          : `I don't know enough about you in ${s} yet. I need at least ${need} exercises to tell you honestly where you stand${n ? ` (you have ${n})` : ""}.`,
        askProf: "Ask the Profesor for exercises", askMsg: (s) => `Give me 3 short ${s} exercises from different chapters, so you get an idea of my level.`,
        thin: "Too little data yet", thinNote: (n) => `${n} more and it shows`,
        weak: "to work on", ok: "almost", strong: "mastered", practice: "Practise", hints: (h) => `${h} with a hint`,
        weakest: "What matters most now", rule: `A chapter shows after ${CH_MIN} exercises, a subject after ${SUBJ_MIN}. Below 60% is “to work on”, 60–80% “almost”, above 80% “mastered”.` },
};
const pgT = () => PG[lang === "en" ? "en" : "ro"];

function pgRing(pct, known) {                     // an SVG ring that fills up (or a dashed one: unknown yet)
  const R = 46, C = 2 * Math.PI * R;
  return `<svg class="pg-ring${known ? "" : " unknown"}" viewBox="0 0 110 110" aria-hidden="true">
    <circle cx="55" cy="55" r="${R}" class="tr"/>
    ${known ? `<circle cx="55" cy="55" r="${R}" class="fl" style="stroke-dasharray:${C};stroke-dashoffset:${C};--to:${C * (1 - pct)}"/>` : ""}
  </svg>`;
}
const pgLevel = (a) => a < 0.6 ? "weak" : a < 0.8 ? "ok" : "strong";

function progressRender(r, box) {
  const t = pgT(), subs = ["matematica", "informatica"];
  const info = subs.map(s => {
    const list = r.subjects[s] || [], n = list.reduce((a, c) => a + c.n, 0);
    const ready = list.filter(c => c.n >= CH_MIN), known = n >= SUBJ_MIN && ready.length > 0;
    const avg = n ? list.reduce((a, c) => a + c.avg * c.n, 0) / n : 0;
    return { s, list, n, ready, thin: list.filter(c => c.n < CH_MIN), known, avg };
  });
  const head = `<div class="pg-rings">${info.map((x, i) => `
      <div class="pg-rcard ${x.known ? pgLevel(x.avg) : "unknown"}" style="--d:${i * 120}ms">
        <div class="pg-rwrap">${pgRing(x.avg, x.known)}<div class="pg-rnum">${x.known ? `<b data-to="${Math.round(x.avg * 100)}">0</b><small>%</small>` : "<b>?</b>"}</div></div>
        <div class="pg-rname">${t.subj[x.s]}</div><div class="pg-rmeta">${x.known ? t.ex(x.n) : t.few}</div>
      </div>`).join("")}</div>
    <div class="pg-chips"><span><b>${r.total}</b> ${t.total}</span><span><b>${r.solved}</b> ${t.solved}</span>
      ${r.total >= SUBJ_MIN ? `<span><b>${Math.round(r.avg * 100)}%</b> ${t.avg}</span>` : ""}</div>`;
  const ranked = info.filter(x => x.known).flatMap(x => x.ready), worst = ranked.length ? ranked.reduce((a, c) => c.avg < a.avg ? c : a) : null;
  const focus = worst && worst.avg < 0.8 ? `<div class="pg-focus"><span>🎯 ${t.weakest}</span><b>${esc(worst.name)}</b>
      <button class="btn" type="button" data-ch="${esc(worst.chapter)}" data-s="${worst.subject}">${t.practice}</button></div>` : "";
  let k = 0;
  const sections = info.map(x => {
    if (!x.known) return `<section class="pg-sec"><h3>${t.subj[x.s]}</h3>
        <div class="pg-empty"><div class="pg-eico">🔍</div><p>${t.noData(t.subj[x.s], x.n, SUBJ_MIN)}</p>
        <button class="btn" type="button" data-ask="${x.s}">💬 ${t.askProf}</button></div></section>`;
    const cards = x.ready.map(c => {
      const lv = pgLevel(c.avg);
      return `<div class="pg-card ${lv}" style="--d:${200 + (k++) * 60}ms">
          <div class="pg-ctop"><span class="pg-cname">${esc(c.name)}</span><span class="pg-tag">${t[lv]}</span></div>
          <div class="pg-cpct"><b>${Math.round(c.avg * 100)}%</b><div class="pg-bar"><i style="--w:${Math.max(4, Math.round(c.avg * 100))}%"></i></div></div>
          <div class="pg-cmeta">${t.ex(c.n)} · ${c.solved} ${t.solved}${c.hint ? ` · ${t.hints(c.hint)}` : ""}</div>
          <button class="pg-go" type="button" data-ch="${esc(c.chapter)}" data-s="${c.subject}">${t.practice} →</button>
        </div>`;
    }).join("");
    const thin = x.thin.length ? `<div class="pg-thin"><span>⏳ ${t.thin}:</span>${x.thin.map(c =>
      `<em>${esc(c.name)} <small>${t.thinNote(CH_MIN - c.n)}</small></em>`).join("")}</div>` : "";
    return `<section class="pg-sec"><h3>${t.subj[x.s]}</h3><div class="pg-grid">${cards}</div>${thin}</section>`;
  }).join("");
  box.innerHTML = `<div class="pg">${head}${focus}${sections}
    ${typeof simListHtml === "function" ? simListHtml(r.sims, T[lang]) : ""}<p class="pg-rule">${t.rule}</p></div>`;

  // what the buttons do
  box.querySelectorAll("[data-ch]").forEach(b => b.onclick = () => {
    closeProgress(); if (typeof profMini === "function" && document.body.classList.contains("prof")) profMini(true);
    showTab("quiz"); if ($("quiz-subject").value !== b.dataset.s) $("quiz-subject").value = b.dataset.s;
    newQuiz({ chapter: b.dataset.ch }); setTimeout(() => $("view-quiz")?.scrollIntoView({ behavior: STILL ? "auto" : "smooth", block: "start" }), 80);
  });
  box.querySelectorAll("[data-ask]").forEach(b => b.onclick = () => {
    closeProgress();
    const go = () => { if (typeof profMini === "function") profMini(false); if (typeof tutorSend === "function") tutorSend(t.askMsg(t.subj[b.dataset.ask])); };
    if (typeof tutorOpen !== "undefined" && tutorOpen) go(); else if (typeof openTutor === "function") { openTutor(); setTimeout(go, STILL ? 200 : 2600); }
  });
  // the entrance: rings fill, numbers count up, bars grow
  requestAnimationFrame(() => {
    box.querySelector(".pg")?.classList.add("in");
    box.querySelectorAll(".pg-rnum b[data-to]").forEach(el => {
      const to = +el.dataset.to; if (STILL) { el.textContent = to; return; }
      const t0 = performance.now(); (function step(now) { const p = Math.max(0, Math.min(1, (now - t0) / 1100)); el.textContent = Math.round(to * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(step); })(t0);
    });
  });
}
