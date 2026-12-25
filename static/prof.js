// Profesor mode: the whole screen becomes BacBuddy, one entity drawn as a crown of golden lines.
// It falls from the sky and lands with a boom; every function sits on the edges of the screen tied to it
// by a thread (it lights the ones it recommends, but the student can press any of them); the problems
// it proposes wait on the right; it pulses word by word as it speaks. Opening a function shrinks it to a
// small ring in the corner that follows the student. Uses index.html ($, lang, STILL, showTab) and
// tutor.js (tutorOpen, tutorBusy, tutorAction, tutorMsgs, pt, closeTutor).
const PS = {
  ro: { title: "BacBuddy", fns: "Funcții", props: "Probleme propuse", none: "Când îți propun ceva, apare aici.",
        back: "Înapoi la BacBuddy", ask: "Întreabă", quiz: "Quiz", sim: "Simulare", diag: "Test scurt", plan: "Plan", prog: "Progres", hist: "Istoric" },
  en: { title: "BacBuddy", fns: "Functions", props: "Proposed problems", none: "When I propose something, it shows up here.",
        back: "Back to BacBuddy", ask: "Ask", quiz: "Quiz", sim: "Mock exam", diag: "Short test", plan: "Plan", prog: "Progress", hist: "History" },
};
const FNS = ["ask", "quiz", "sim", "diag", "plan", "prog", "hist"];
const FN_ICON = { ask: "?", quiz: "◎", sim: "⧗", diag: "✦", plan: "☰", prog: "↗", hist: "⟲" };
const ACT_NODE = { quiz: "quiz", similar: "quiz", sim: "sim", diag: "diag", plan: "plan" };

// ---------- the crown: layers of zigzag teeth, each a little smaller and turned further ----------
const Tunnel = (() => {
  const LAYERS = 9, TEETH = 36, HOLE = 0.42, DEPTH = 0.22;
  function draw(g, cx, cy, R, s) {
    const depth = DEPTH + s.voice * 0.07;            // the teeth stretch when it speaks
    const alpha = Math.min(0.95, 0.42 + s.pulse * 0.35 + s.think * 0.1);
    g.lineWidth = R < 60 ? 0.6 : 0.8;
    for (let l = 0; l < LAYERS; l++) {
      const f = l / (LAYERS - 1), fly = s.fly ? s.fly(l) : 0;
      const ro = R * (1 - f * (1 - HOLE - depth)) * (1 + fly * 2.6), ri = ro - R * depth;
      // all layers turn together; the twist between them only breathes, so the crown keeps its shape
      const rot = s.spin + f * (0.9 + Math.sin(s.t * 0.4) * 0.3 + s.think * 0.5) + fly * (l % 2 ? 3 : -3);
      const lean = 0.12 + s.think * 0.1;
      g.strokeStyle = `rgba(236, 206, 128, ${(alpha * (1 - fly * 0.7)).toFixed(3)})`;
      g.beginPath();
      for (let j = 0; j <= TEETH; j++) {
        const a = rot + j / TEETH * Math.PI * 2, b = a + Math.PI / TEETH + lean;
        if (j === 0) g.moveTo(cx + Math.cos(a) * ro, cy + Math.sin(a) * ro); else g.lineTo(cx + Math.cos(a) * ro, cy + Math.sin(a) * ro);
        if (j < TEETH) g.lineTo(cx + Math.cos(b) * ri, cy + Math.sin(b) * ri);
      }
      g.stroke();
    }
    return R * HOLE;
  }
  function dots(g, cx, cy, hole, s, mx, my) {         // the dot grid in the hole: lit by the pointer and by the voice
    const step = Math.max(12, hole / 8);
    for (let y = cy - hole; y <= cy + hole; y += step) for (let x = cx - hole; x <= cx + hole; x += step) {
      const d = Math.hypot(x - cx, y - cy);
      if (d > hole * 0.9) continue;
      const lit = Math.max(0, 1 - Math.hypot(x - mx, y - my) / 110);
      const wave = s.voice * Math.max(0, Math.sin(d * 0.08 - s.t * 14)) * 0.5;
      g.fillStyle = `rgba(236, 206, 128, ${(0.06 + lit * 0.5 + wave).toFixed(3)})`;
      const z = 1.4 + lit * 1.4 + wave * 2;
      g.fillRect(x - z / 2, y - z / 2, z, z);
    }
  }
  return { draw, dots };
})();

// ---------- state ----------
const prof = {
  s: { t: 0, spin: 0, pulse: 0, voice: 0, think: 0, fly: null },
  mode: "idle", calm: 0, raf: 0, last: 0, mx: -1e4, my: -1e4, trail: [], call: new Set(), geo: null, mini: false,
};
const profOn = () => document.body.classList.contains("prof");

function profHtml() {
  const s = PS[lang];
  return `<canvas id="pst-canvas" aria-hidden="true"></canvas>
    <nav class="pcol pfns" aria-label="${s.fns}"><div class="pcap">${s.fns}</div>
      ${FNS.map(k => `<button class="pnode" type="button" data-k="${k}"><i>${FN_ICON[k]}</i><span>${s[k]}</span></button>`).join("")}</nav>
    <div class="pmid"><div class="pring" id="pring"><div class="pst-title" id="pst-title">${s.title}</div></div>
      <div class="pst-chat" id="pst-chat"></div></div>
    <aside class="pcol pprops"><div class="pcap">${s.props}</div><div id="pprops"></div></aside>`;
}
function profGeo() {
  const st = $("pst"), box = $("pring"); if (!st || !box) return null;
  const a = st.getBoundingClientRect(), b = box.getBoundingClientRect();
  const R = Math.max(40, Math.min(b.width * 0.5, b.height * 0.5) - 6);
  return { w: a.width, h: a.height, cx: b.left - a.left + b.width / 2, cy: b.top - a.top + b.height / 2, R, small: a.width < 760 };
}
function profLayout() {
  const g = profGeo(); if (!g) return; prof.geo = g;
  const c = $("pst-canvas"), d = Math.min(devicePixelRatio || 1, 1.5);
  c.width = Math.round(g.w * d); c.height = Math.round(g.h * d);
  c.getContext("2d").setTransform(d, 0, 0, d, 0, 0);
  // where each thread ends: the inner edge of its button
  const a = $("pst").getBoundingClientRect();
  g.ends = {};
  document.querySelectorAll(".pnode").forEach(n => {
    const r = n.getBoundingClientRect(); if (!r.width) return;
    g.ends[n.dataset.k] = [r.right - a.left + 6, r.top - a.top + r.height / 2];
  });
  const m = $("pmini-c"); if (m) { m.width = m.height = 64 * d; m.getContext("2d").setTransform(d, 0, 0, d, 0, 0); }
}

// ---------- the frame ----------
function profFrame(now) {
  prof.raf = 0;
  if (!profOn() || document.hidden) return;
  const dt = Math.min(0.05, (now - (prof.last || now)) / 1000); prof.last = now;
  const s = prof.s;
  s.t += dt;
  s.think += ((prof.mode === "think" ? 1 : 0) - s.think) * Math.min(1, dt * 3);
  s.spin += dt * (0.07 + s.think * 0.5) * (1 - prof.calm * 0.7);
  s.pulse = Math.max(0, s.pulse - dt * 2.2);
  s.voice = Math.max(0, s.voice - dt * 3);
  if (prof.mini) {
    const m = $("pmini-c"), g = m.getContext("2d");
    g.clearRect(0, 0, 64, 64); g.globalCompositeOperation = "lighter";
    Tunnel.draw(g, 32, 32, 29 * (1 + s.pulse * 0.05 + s.voice * 0.04), s);
  } else if (prof.geo) {
    const geo = prof.geo, g = $("pst-canvas").getContext("2d");
    g.clearRect(0, 0, geo.w, geo.h);
    // the cursor leaves a soft shadow that fades
    const keep = now - 520;
    prof.trail = prof.trail.filter(p => p.t > keep);
    prof.trail.forEach(p => {
      const k = (p.t - keep) / 520, rad = 26 + (1 - k) * 18;
      const gr = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, rad);
      gr.addColorStop(0, `rgba(236, 206, 128, ${(0.05 * k).toFixed(3)})`); gr.addColorStop(1, "rgba(236, 206, 128, 0)");
      g.fillStyle = gr; g.fillRect(p.x - rad, p.y - rad, rad * 2, rad * 2);
    });
    g.globalCompositeOperation = "lighter";
    const R = geo.R * (1 + s.pulse * 0.025 + s.voice * 0.02);
    const hole = Tunnel.draw(g, geo.cx, geo.cy, R, s);
    // threads from the crown to every function on the left edge; a recommended one glows
    if (!geo.small && geo.ends) Object.entries(geo.ends).forEach(([k, [x1, y1]], i) => {
      const on = prof.call.has(k), ang = Math.atan2(y1 - geo.cy, x1 - geo.cx);
      const x0 = geo.cx + Math.cos(ang) * R, y0 = geo.cy + Math.sin(ang) * R;
      const mx = (x0 + x1) / 2;
      g.strokeStyle = on ? `rgba(255, 224, 140, ${(0.7 + Math.sin(s.t * 6) * 0.2).toFixed(3)})` : "rgba(236, 206, 128, .16)";
      g.lineWidth = on ? 1.8 : 1;
      g.beginPath(); g.moveTo(x0, y0); g.bezierCurveTo(mx, y0, mx, y1, x1, y1); g.stroke();
      const u = (s.t * (on ? 0.8 : 0.22) + i / 6) % 1, v = 1 - u;   // light running from the crown out to the button
      const px = v * v * v * x0 + 3 * v * v * u * mx + 3 * v * u * u * mx + u * u * u * x1;
      const py = v * v * v * y0 + 3 * v * v * u * y0 + 3 * v * u * u * y1 + u * u * u * y1;
      g.fillStyle = on ? "rgba(255, 236, 170, .95)" : "rgba(236, 206, 128, .4)";
      const z = on ? 4 : 2; g.fillRect(px - z / 2, py - z / 2, z, z);
    });
    g.globalCompositeOperation = "source-over";
    Tunnel.dots(g, geo.cx, geo.cy, hole, s, prof.mx, prof.my);
  }
  if (!STILL) prof.raf = requestAnimationFrame(profFrame);
}
function profStart() { if (!prof.raf) { prof.last = 0; prof.raf = requestAnimationFrame(profFrame); } }

const profRing = {         // what tutor.js talks to
  set(m) { prof.mode = m; profStart(); },
  calm(on) { prof.calm = on ? 1 : 0; },
  pulse(k = 1) { prof.s.pulse = Math.min(1.6, prof.s.pulse + k); profStart(); },
  word(strong) { prof.s.voice = Math.min(1.2, prof.s.voice + (strong ? 0.9 : 0.45)); prof.s.pulse = Math.min(1.2, prof.s.pulse + (strong ? 0.5 : 0.15)); },
};

// ---------- building and wiring ----------
function profInit() {
  const st = document.createElement("div");
  st.id = "pst"; st.className = "pst"; st.innerHTML = profHtml();
  document.body.appendChild(st);
  $("pst-chat").appendChild($("tutor-panel"));          // the chat lives under the crown
  const mini = document.createElement("button");
  mini.id = "pmini"; mini.className = "pmini"; mini.type = "button";
  mini.innerHTML = `<canvas id="pmini-c" width="64" height="64" aria-hidden="true"></canvas><span id="pmini-t">${PS[lang].back}</span>`;
  mini.onclick = () => profMini(false);
  document.body.appendChild(mini);
  profWire();
  addEventListener("resize", () => { if (profOn()) { profLayout(); profStart(); } });
  document.addEventListener("visibilitychange", profStart);
  // every action of the tutor that opens a part of the site takes the student there, the crown follows small
  const base = tutorAction;
  tutorAction = (a) => { if (a && !["plan", "lang", "sound"].includes(a.type)) profMini(true); return base(a); };
}
function profWire() {
  document.querySelectorAll(".pnode").forEach(b => b.onclick = () => profNode(b.dataset.k));
  $("pst").addEventListener("pointermove", (e) => {
    const r = $("pst").getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    prof.mx = x; prof.my = y;
    const p = prof.trail[prof.trail.length - 1];
    if (!p || Math.hypot(p.x - x, p.y - y) > 6) prof.trail.push({ x, y, t: performance.now() });
    if (prof.trail.length > 40) prof.trail.shift();
  });
  $("pst").addEventListener("pointerleave", () => { prof.mx = prof.my = -1e4; });
  profProps();
}
function profLang() {
  const st = $("pst"); if (!st) return;
  const panel = $("tutor-panel");
  st.innerHTML = profHtml(); $("pst-chat").appendChild(panel);
  $("pmini-t").textContent = PS[lang].back;
  profWire(); if (profOn()) requestAnimationFrame(profLayout);
}
function profNode(k) {
  prof.call.delete(k); document.querySelector(`.pnode[data-k="${k}"]`)?.classList.remove("call");
  const subject = $("quiz-subject").value;
  if (k === "plan") { tutorAction({ type: "plan" }); return; }
  if (k === "diag") { tutorAction({ type: "diag", subject }); return; }
  profMini(true);
  if (k === "prog") { openProgress(); return; }
  if (k === "hist") { if (typeof openHist === "function") openHist(); return; }
  showTab(k);
  setTimeout(() => $("view-" + k)?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);
}
// a chapter key (m_matrice) as words (Matrice)
const profChapter = (c) => { const w = String(c).replace(/^[mi]_/, "").replace(/_/g, " "); return w.charAt(0).toUpperCase() + w.slice(1); };
// the problems it proposed, newest first; any of them can be opened at any time
function profProps() {
  const box = $("pprops"); if (!box) return;
  const seen = new Set(), items = [];
  for (let i = tutorMsgs.length - 1; i >= 0 && items.length < 6; i--) {
    const m = tutorMsgs[i]; if (m.role !== "assistant") continue;
    (m.actions || []).forEach(a => {
      if (!["quiz", "similar", "diag", "sim"].includes(a.type)) return;
      const key = [a.type, a.subject, a.chapter || "", a.part || ""].join("|");
      if (seen.has(key) || items.length >= 6) return; seen.add(key); items.push(a);
    });
  }
  const t = pt();
  box.innerHTML = items.length ? items.map((a, i) => `<button class="pprop" type="button" data-i="${i}">
      <b>${t.act[a.type]}</b><span>${a.subject ? t.subj[a.subject] : ""}${a.chapter ? " · " + esc(profChapter(a.chapter)) : ""}${a.part && a.part !== "all" ? " · " + esc(a.part) : ""}</span></button>`).join("")
    : `<p class="pnone">${PS[lang].none}</p>`;
  box.querySelectorAll(".pprop").forEach(b => b.onclick = () => tutorAction(items[+b.dataset.i]));
}

// ---------- full screen or the small ring in the corner ----------
function profMini(on) {
  if (!profOn()) return;
  prof.mini = !!on;
  document.body.classList.toggle("pmini-on", prof.mini);
  if (!prof.mini) { scrollTo({ top: 0 }); requestAnimationFrame(() => { profLayout(); profRing.pulse(0.8); }); }
  profStart();
}

// ---------- coming in: the site sinks away, the crown falls from the sky, the rings slam together, boom ----------
function profTurn(on) {
  setTimeout(simTabSync, 0);               // the mock exam tab exists only in this mode
  if (!on) { profLeave(); return; }
  prof.mini = false; document.body.classList.remove("pmini-on");
  requestAnimationFrame(() => { profLayout(); profStart(); profProps(); });
  if (STILL || performance.now() < 2500) return;          // reopened on page load: no show, just the mode
  const fx = document.createElement("div"); fx.className = "pfx";
  fx.innerHTML = `<div class="pfx-sky"></div><canvas></canvas><div class="pfx-wave"></div><div class="pfx-wave w2"></div><div class="pfx-flash"></div>`;
  document.body.appendChild(fx);
  document.body.classList.add("prof-arriving"); setTimeout(() => sfx("drop"), 450);
  const c = fx.querySelector("canvas"), d = Math.min(devicePixelRatio || 1, 1.5), W = innerWidth, H = innerHeight;
  c.width = W * d; c.height = H * d; const g = c.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0);
  requestAnimationFrame(() => {
    profLayout();
    const geo = prof.geo, st = $("pst").getBoundingClientRect();
    const endX = st.left + geo.cx, endY = st.top + geo.cy, R = geo.R;
    const s = { t: 0, spin: 0, pulse: 0, voice: 0, think: 0.6, fly: null };
    const WAIT = 450, DROP = 1700, SLAM = 1000, t0 = performance.now();
    const ease = (x) => 1 - Math.pow(1 - x, 3), easeIn = (x) => x * x;
    (function tick(now) {
      const e = now - t0 - WAIT;
      g.clearRect(0, 0, W, H);
      if (e > 0) {
        // the fall: it starts far up in the sky, small, and grows as it comes down to the centre
        const k = Math.min(1, e / DROP), y = -R * 1.6 + (endY + R * 1.6) * ease(k);
        const m = Math.max(0, Math.min(1, (e - DROP * 0.6) / SLAM));
        s.fly = (i) => 1 - ease(Math.max(0, Math.min(1, m * 1.5 - i * 0.06)));
        s.t += 0.016; s.spin += 0.06 * (1 - m) + 0.003;
        g.globalCompositeOperation = "lighter";
        // a faint echo above it: the trail of the fall
        if (k < 1) { g.globalAlpha = 0.25 * (1 - k); Tunnel.draw(g, endX, y - R * 0.5 * (1 - k), R * (0.3 + 0.7 * easeIn(k)) * 0.9, s); g.globalAlpha = 1; }
        Tunnel.draw(g, endX, y, R * (0.3 + 0.7 * ease(k)), s);
      }
      if (e < DROP * 0.6 + SLAM * 0.85) requestAnimationFrame(tick);
      else boom(endX, endY);
    })(t0);
  });
  function boom(x, y) {
    fx.style.setProperty("--x", x + "px"); fx.style.setProperty("--y", y + "px");
    fx.classList.add("boom"); sfx("boom");
    document.body.classList.add("prof-shake");
    if (navigator.vibrate) try { navigator.vibrate([40, 30, 70]); } catch (e) {}
    profRing.pulse(1.6);
    setTimeout(() => { document.body.classList.remove("prof-arriving"); c.remove(); }, 140);
    setTimeout(() => document.body.classList.remove("prof-shake"), 650);
    setTimeout(() => fx.remove(), 1700);
  }
}
function profLeave() {
  prof.call.clear(); prof.mini = false; document.body.classList.remove("pmini-on");
  if (STILL) return;
  sfx("leave");
  const w = document.querySelector(".wrap");
  w.classList.remove("pturn-out"); void w.offsetWidth; w.classList.add("pturn-out");
  setTimeout(() => w.classList.remove("pturn-out"), 950);
}

// ---------- after every render of the chat: think / speak / guide ----------
let profSeen = -1;
function profAfterRender(box, count, busy) {
  profRing.set(busy ? "think" : "idle");
  const msgs = box.querySelectorAll(".tp-msg:not(.muted)");
  if (profSeen >= 0 && count > profSeen) {
    const fresh = [...msgs].slice(-(count - profSeen));
    fresh.forEach(m => { m.classList.add("note-in"); if (m.classList.contains("bot")) profSpeak(m); });
    const lastBot = tutorMsgs.slice(profSeen).reverse().find(x => x.role === "assistant");
    if (lastBot) { profGuide(lastBot.actions || []); if (prof.mini) profRing.pulse(1); }
  }
  profSeen = count;
  profProps();
  if (simRunning()) profGuide([{ type: "sim" }]);          // during a mock exam it points the way back to it
}
function profGuide(actions) {                 // the functions it recommends glow on the edge
  prof.call.clear();
  document.querySelectorAll(".pnode.call").forEach(n => n.classList.remove("call"));
  actions.forEach(a => { const k = ACT_NODE[a.type]; if (k) { prof.call.add(k); document.querySelector(`.pnode[data-k="${k}"]`)?.classList.add("call"); } });
}
function profSpeak(m) {                       // word by word, the crown pulsing with each word
  const body = m.querySelector(".body"); if (!body || STILL) return;
  const units = [];
  const walk = (el) => [...el.childNodes].forEach(n => {
    if (n.nodeType === 3) {
      if (!n.textContent.trim()) return;
      const frag = document.createDocumentFragment();
      n.textContent.split(/(\s+)/).forEach(p => {
        if (!p) return;
        if (/^\s+$/.test(p)) { frag.appendChild(document.createTextNode(p)); return; }
        const sp = document.createElement("span"); sp.className = "w"; sp.textContent = p; frag.appendChild(sp); units.push(sp);
      });
      n.replaceWith(frag);
    } else if (n.nodeType === 1) {
      if (n.classList.contains("katex") || n.tagName === "PRE" || n.classList.contains("cite")) { n.classList.add("w"); units.push(n); }
      else walk(n);
    }
  });
  walk(body);
  const extra = m.querySelectorAll(".tp-acts, .sources"); extra.forEach(e => e.classList.add("w-later"));
  let i = 0;
  (function next() {
    if (!m.isConnected) return;
    if (i >= units.length) { extra.forEach(e => e.classList.add("rise")); return; }
    const u = units[i++]; u.classList.add("on");
    const strong = /[.!?:]$/.test(u.textContent);
    profRing.word(strong);
    const box = $("tp-msgs"); if (box) box.scrollTop = box.scrollHeight;
    setTimeout(next, strong ? 220 : 55);
  })();
}
