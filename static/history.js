// The score history as a tunnel in time: the problems you tried float in a starry tunnel, the newest
// in front. Scroll / drag / arrows fly back in time; a click on the card in front turns it over
// (the corrected steps) and "Reia" opens the same official problem again.
"use strict";

const HT = {
  ro: { btn: "🗂 Istoric", title: "Istoricul tău", help: "Scroll sau trage ca să mergi în timp · click pe card ca să-l întorci",
        steps: "Corectarea pe pași", step: "Pasul", redo: "↻ Reia problema", more: "↻ Încă una din capitol",
        right: "Răspuns corect", wrong: "Răspuns greșit", prog: "Programul tău", points: "puncte",
        back: "↩ Întoarce", empty: "Tunelul e încă gol. Fiecare problemă corectată apare aici ca un card.", first: "Ia o problemă",
        made: "Problemă creată de Profesor", of: "din", locked: "Termină întâi simularea." },
  en: { btn: "🗂 History", title: "Your history", help: "Scroll or drag to travel in time · click the card to turn it over",
        steps: "Graded step by step", step: "Step", redo: "↻ Try it again", more: "↻ Another one from this chapter",
        right: "Correct answer", wrong: "Wrong answer", prog: "Your program", points: "points",
        back: "↩ Turn back", empty: "The tunnel is still empty. Every graded problem shows up here as a card.", first: "Get a problem",
        made: "Made by the Tutor", of: "of", locked: "Finish the mock exam first." },
};

const ht = { items: [], cam: 0, target: 0, raf: 0, last: 0, stars: null, open: false, snapT: 0, drag: null, vel: 0 };
const HT_GAP = 560;           // px between two cards in depth

function htEl() {
  let el = document.getElementById("htun");
  if (el) return el;
  el = document.createElement("div");
  el.id = "htun"; el.className = "hidden";
  el.setAttribute("role", "dialog"); el.setAttribute("aria-modal", "true"); el.setAttribute("aria-labelledby", "ht-title");
  el.innerHTML = `<canvas id="htun-c" aria-hidden="true"></canvas>
    <div class="ht-head"><div><h2 id="ht-title"></h2><p class="ht-sum"></p></div>
      <button class="ht-x" type="button" aria-label="Close">✕</button></div>
    <div class="ht-stage"><div class="ht-world"></div></div>
    <div class="ht-time" aria-live="polite"><b class="ht-day"></b><span class="ht-mon"></span>
      <div class="ht-rail"><i></i></div><span class="ht-n"></span></div>
    <p class="ht-help"></p>`;
  document.body.appendChild(el);
  el.querySelector(".ht-x").onclick = closeHist;
  const stage = el.querySelector(".ht-stage");
  stage.addEventListener("wheel", (e) => {
    e.preventDefault();
    const d = e.deltaMode === 1 ? e.deltaY * 40 : e.deltaY;
    htGo(ht.target + d * 0.0024, true);
  }, { passive: false });
  stage.addEventListener("pointerdown", (e) => {
    if (e.target.closest("button")) return;
    ht.drag = { x: e.clientX, y: e.clientY, t0: ht.target, moved: false, card: e.target.closest(".hcard") };
    stage.setPointerCapture(e.pointerId);
  });
  stage.addEventListener("pointermove", (e) => {
    const g = ht.drag; if (!g) return;
    const dx = e.clientX - g.x, dy = e.clientY - g.y;
    if (Math.abs(dx) + Math.abs(dy) > 6) g.moved = true;
    // up or left = deeper = older
    if (g.moved) htGo(g.t0 - (Math.abs(dy) > Math.abs(dx) ? dy : dx) / 200, true);
  });
  const up = () => {
    const g = ht.drag; ht.drag = null; if (!g) return;
    if (g.moved) { htGo(Math.round(ht.target)); return; }
    if (g.card) htClickCard(+g.card.dataset.i);
  };
  stage.addEventListener("pointerup", up);
  stage.addEventListener("pointercancel", () => { ht.drag = null; htGo(Math.round(ht.target)); });
  el.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closeHist(); return; }
    const k = { ArrowDown: 1, ArrowRight: 1, PageDown: 1, ArrowUp: -1, ArrowLeft: -1, PageUp: -1 }[e.key];
    if (k) { e.preventDefault(); htGo(Math.round(ht.target) + k); }
    else if (e.key === "Home") htGo(0); else if (e.key === "End") htGo(ht.items.length - 1);
    else if ((e.key === "Enter" || e.key === " ") && !e.target.closest("button")) { e.preventDefault(); htClickCard(Math.round(ht.cam)); }
  });
  addEventListener("resize", () => { if (ht.open) { htSize(); htRender(); } });
  return el;
}

// where to fly; while scrolling it snaps to the nearest card after a short pause
function htGo(t, soft) {
  const n = ht.items.length;
  ht.target = Math.max(0, Math.min(Math.max(0, n - 1), t));
  clearTimeout(ht.snapT);
  if (soft) ht.snapT = setTimeout(() => { if (!ht.drag) htGo(Math.round(ht.target)); }, 170);
  if (STILL) { ht.cam = ht.target; htRender(); } else htLoop();
}

function htClickCard(i) {
  const card = document.querySelector(`.hcard[data-i="${i}"]`); if (!card) return;
  if (Math.abs(i - ht.cam) > 0.4) { htGo(i); return; }
  card.classList.toggle("flip");
}

async function openHist() {
  const el = htEl(), h = HT[lang];
  el.querySelector("#ht-title").textContent = h.title;
  el.querySelector(".ht-help").textContent = h.help;
  el.querySelector(".ht-sum").textContent = "";
  el.querySelector(".ht-world").innerHTML = `<div class="ht-wait"><span class="spinner"></span></div>`;
  el.classList.remove("hidden"); document.body.style.overflow = "hidden";
  ht.open = true; htSize();
  el.querySelector(".ht-x").focus();
  try {
    const r = await post("/api/history", { token });
    htShow(r.items || []);
  } catch (e) {
    el.querySelector(".ht-world").innerHTML = `<p class="ht-empty err">${esc(e.message)}</p>`;
  }
  htLoop();
}

function closeHist() {
  const el = document.getElementById("htun"); if (!el) return;
  el.classList.add("hidden"); document.body.style.overflow = "";
  ht.open = false; cancelAnimationFrame(ht.raf); ht.raf = 0;
  document.getElementById("hist-btn")?.focus();
}

const htColor = (x) => x.score >= x.max && x.max ? "full" : x.score > 0 ? "mid" : "zero";
const htCap = (s) => String(s).charAt(0).toUpperCase() + String(s).slice(1);
const htChapter = (c) => typeof profChapter === "function" && c ? profChapter(c) : "";

function htShow(items) {
  const el = htEl(), h = HT[lang], t = T[lang], world = el.querySelector(".ht-world");
  ht.items = items;
  const got = items.reduce((a, x) => a + x.score, 0), max = items.reduce((a, x) => a + x.max, 0);
  el.querySelector(".ht-sum").textContent = items.length
    ? `${t.historySummary(items.length, max ? Math.round(100 * got / max) : 0)} · ${t.historyNote}` : t.historyNote;
  if (!items.length) {
    world.innerHTML = `<div class="ht-empty"><p>${h.empty}</p><button class="btn" type="button" id="ht-first">${h.first}</button></div>`;
    world.querySelector("#ht-first").onclick = () => htRedo({});
    el.querySelector(".ht-time").classList.add("hidden"); el.querySelector(".ht-help").classList.add("hidden");
    return;
  }
  el.querySelector(".ht-time").classList.remove("hidden"); el.querySelector(".ht-help").classList.remove("hidden");
  const date = (ts) => new Date(ts * 1000).toLocaleDateString(lang === "ro" ? "ro-RO" : "en-GB", { day: "numeric", month: "short", year: "numeric" });
  world.innerHTML = items.map((x, i) => {
    const [src, item] = String(srcLabel(x.label || "")).split(" · ");
    const scored = x.kind === "redactare" || x.kind === "program";
    const score = scored ? `${x.score}/${x.max}p` : x.score ? "✓" : "✗";
    return `<div class="hcard ${htColor(x)}" data-i="${i}"><div class="hc-in">
      <div class="hc-f">
        <div class="hc-top"><span>${esc(src || h.made)}</span><span>${esc(item || "")}</span></div>
        <h3>${esc(htCap(htChapter(x.chapter) || (t.kindShort || {})[x.kind] || x.kind))}</h3>
        <div class="hc-kind">${esc((t.kindShort || {})[x.kind] || x.kind)}${scored ? " · " + t.attemptsN(x.attempts) : ""}</div>
        <div class="hc-score"><span>${score}</span></div>
        <div class="hc-date">${esc(date(x.ts))}</div>
      </div>
      <div class="hc-b">${htBack(x, h)}</div>
    </div></div>`;
  }).join("");
  world.querySelectorAll(".hc-redo").forEach(b => b.onclick = (e) => {
    e.stopPropagation(); const x = ht.items[+b.dataset.i];
    htRedo(b.dataset.how === "item" ? { item: x.item } : { chapter: x.chapter });
  });
  world.querySelectorAll(".hc-turn").forEach(b => b.onclick = (e) => { e.stopPropagation(); b.closest(".hcard").classList.remove("flip"); });
  ht.target = 0;
  ht.cam = STILL ? 0 : -3.5;          // they come from far away, the newest stops in front
  htRender();
}

// the back of a card: the points of each barem step, or right / wrong, and the way back to it
function htBack(x, h) {
  const i = ht.items.indexOf(x);
  let body;
  if (x.kind === "redactare" && x.steps && x.steps.length) {
    body = `<h4>${h.steps}</h4><div class="hc-steps">${x.steps.map(([a, p], n) =>
      `<div class="hc-step"><span>${h.step} ${n + 1}</span><span class="hc-dots">${
        Array.from({ length: p }, (_, k) => `<i class="${k < a ? "on" : ""}"></i>`).join("")}</span><b>${a}/${p}</b></div>`).join("")}</div>`;
  } else if (x.kind === "redactare" || x.kind === "program") {
    const pct = x.max ? Math.round(100 * x.score / x.max) : 0;
    body = `<h4>${x.kind === "program" ? h.prog : h.steps}</h4><div class="hc-big">${x.score}<small>/${x.max} ${h.points}</small></div>
      <div class="hc-bar"><i style="width:${Math.max(3, pct)}%"></i></div>`;
  } else {
    body = `<div class="hc-big ${x.score ? "ok" : "no"}">${x.score ? "✓" : "✗"}</div><h4>${x.score ? h.right : h.wrong}</h4>`;
  }
  const redo = x.item ? `<button class="btn hc-redo" type="button" data-i="${i}" data-how="item">${h.redo}</button>`
    : x.chapter ? `<button class="btn hc-redo" type="button" data-i="${i}" data-how="chapter">${h.more}</button>` : "";
  return `${body}<div class="hc-acts">${redo}<button class="btn ghost hc-turn" type="button">${h.back}</button></div>`;
}

function htRedo(opts) {
  if (typeof simRunning === "function" && simRunning()) { toast(HT[lang].locked); return; }
  closeHist();
  if (typeof profOn === "function" && profOn() && typeof profMini === "function") profMini(true);
  showTab("quiz");
  newQuiz(opts);
  setTimeout(() => document.getElementById("view-quiz")?.scrollIntoView({ behavior: STILL ? "auto" : "smooth", block: "start" }), 80);
}

// ---------- drawing ----------
function htSize() {
  const c = document.getElementById("htun-c"); if (!c) return;
  const dpr = Math.min(1.5, devicePixelRatio || 1);
  c.width = Math.round(innerWidth * dpr); c.height = Math.round(innerHeight * dpr);
  c.style.width = innerWidth + "px"; c.style.height = innerHeight + "px";
  if (!ht.stars) ht.stars = Array.from({ length: innerWidth < 760 ? 140 : 240 }, () => ({
    x: Math.random() * 2 - 1, y: Math.random() * 2 - 1, z: Math.random(), g: Math.random() < 0.18 }));
}

function htLoop() {
  if (ht.raf || !ht.open) return;
  ht.last = performance.now();
  const step = (now) => {
    const dt = Math.min(50, now - ht.last); ht.last = now;
    const prev = ht.cam;
    ht.cam += (ht.target - ht.cam) * (1 - Math.exp(-dt / 140));
    if (Math.abs(ht.target - ht.cam) < 0.0008) ht.cam = ht.target;
    ht.vel = (ht.cam - prev) / Math.max(1, dt) * 16;
    htRender(); htStars(dt);
    // keep the slow star drift while open; without motion settings it stops after one frame
    ht.raf = ht.open && !STILL && !document.hidden ? requestAnimationFrame(step) : 0;
  };
  ht.raf = requestAnimationFrame(step);
}
document.addEventListener("visibilitychange", () => { if (!document.hidden && ht.open) htLoop(); });

function htStars(dt) {
  const c = document.getElementById("htun-c"); if (!c || !ht.stars) return;
  const g = c.getContext("2d"), W = c.width, H = c.height, cx = W / 2, cy = H * 0.52, F = Math.min(W, H) * 0.55;
  g.clearRect(0, 0, W, H);
  // forward in time = the stars stream past you; back = they pull away
  const speed = (STILL ? 0 : 0.00006 * dt) + ht.vel * 0.05;
  for (const s of ht.stars) {
    const z0 = s.z;
    s.z -= speed;
    if (s.z <= 0.02) { s.z += 1; s.x = Math.random() * 2 - 1; s.y = Math.random() * 2 - 1; continue; }
    if (s.z > 1) { s.z -= 1; continue; }
    const px = cx + s.x / s.z * F, py = cy + s.y / s.z * F;
    if (px < -10 || px > W + 10 || py < -10 || py > H + 10) continue;
    const a = Math.min(1, (1 - s.z) * 1.4), r = Math.max(0.6, (1 - s.z) * 2.2) * (W / innerWidth);
    g.strokeStyle = g.fillStyle = s.g ? `rgba(236,206,128,${a})` : `rgba(243,235,223,${a * 0.8})`;
    if (Math.abs(ht.vel) > 0.01) {        // streaks while flying
      const qx = cx + s.x / z0 * F, qy = cy + s.y / z0 * F;
      g.lineWidth = r; g.beginPath(); g.moveTo(qx, qy); g.lineTo(px, py); g.stroke();
    } else { g.beginPath(); g.arc(px, py, r, 0, 6.283); g.fill(); }
  }
}

function htRender() {
  const el = document.getElementById("htun"); if (!el || !ht.items.length) return;
  const W = innerWidth, H = innerHeight, mob = W < 760;
  el.querySelectorAll(".hcard").forEach(card => {
    const i = +card.dataset.i, d = i - ht.cam;
    if (d < -1 || d > 7) { card.style.display = "none"; return; }
    card.style.display = "";
    // a winding path through the tunnel; the card in front sits in the middle
    // deeper cards swing wider, so the perspective does not hide them behind the one in front
    const k = Math.min(1, Math.abs(d)) * (1 + Math.max(0, d) * 0.6);
    const x = Math.sin(i * 2.1 + 0.6) * W * (mob ? 0.24 : 0.26) * k;
    const y = Math.cos(i * 1.7) * H * 0.1 * k;
    const ry = -Math.sin(i * 2.1 + 0.6) * 16 * k;
    const op = d < 0 ? Math.max(0, 1 + d * 1.35) : d > 5 ? Math.max(0, 1 - (d - 5) / 2) : 1;
    card.style.transform = `translate(-50%,-50%) translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,${(-d * HT_GAP).toFixed(1)}px) rotateY(${ry.toFixed(2)}deg)`;
    card.style.opacity = op.toFixed(3);
    card.style.zIndex = String(1000 - Math.round(d * 10));
    card.classList.toggle("front", Math.abs(d) < 0.4);
    card.style.pointerEvents = op < 0.25 ? "none" : "";
    if (Math.abs(d) > 0.6) card.classList.remove("flip");
  });
  // the clock on the side: the date of the card in front and how far back you are
  const i = Math.max(0, Math.min(ht.items.length - 1, Math.round(ht.cam))), x = ht.items[i];
  const dt = new Date(x.ts * 1000), loc = lang === "ro" ? "ro-RO" : "en-GB";
  el.querySelector(".ht-day").textContent = dt.getDate();
  el.querySelector(".ht-mon").textContent = dt.toLocaleDateString(loc, { month: "long", year: "numeric" });
  el.querySelector(".ht-n").textContent = `${i + 1} ${HT[lang].of} ${ht.items.length}`;
  el.querySelector(".ht-rail i").style.height = `${ht.items.length > 1 ? (Math.max(0, ht.cam) / (ht.items.length - 1)) * 100 : 100}%`;
}

function histInit() {
  const b = document.getElementById("hist-btn"); if (!b) return;
  b.textContent = HT[lang].btn;
  b.onclick = openHist;
}
// histInit runs from applyLang (index.html), once the language is known
