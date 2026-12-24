// The 3D ring of mode cards under the video (Întreabă / Quiz / Simulare / Profesor).
// One click on any card turns it to the front and opens that mode. Arrows, the mouse wheel
// or a swipe only turn the ring; Enter opens the card in front. The old tab buttons stay
// (hidden) and do the real work, so the simulation lock and everything else keep working.
(function () {
  const ring = document.getElementById("ring");
  if (!ring) return;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const MODES = [
    { key: "ask",  img: "intreaba", label: () => document.getElementById("tab-ask").textContent },
    { key: "quiz", img: "quiz",     label: () => document.getElementById("tab-quiz").textContent },
    { key: "sim",  img: "simulare", label: () => document.getElementById("tab-sim").textContent },
    { key: "prof", img: "profesor", label: () => document.getElementById("tutor-btn-label").textContent },
  ];
  const N = MODES.length;
  const clean = s => (s || "").replace(/^[^\p{L}\p{N}]+/u, "").trim();   // drop the emoji in front

  const stage = document.createElement("div");
  stage.className = "ring-stage";
  const cards = MODES.map((m, i) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "rcard"; b.dataset.mode = m.key;
    b.innerHTML = `<span class="rimg" style="background-image:url(/static/hero/card-${m.img}.webp)"></span><span class="rlabel"></span><span class="rshine"></span>`;
    b.addEventListener("click", e => { if (!dragged) choose(i); e.preventDefault(); });
    stage.appendChild(b);
    return b;
  });
  ring.appendChild(stage);
  const dots = document.createElement("div");
  dots.className = "ring-dots";
  dots.innerHTML = MODES.map((m, i) => `<button type="button" aria-label="${m.key}" data-i="${i}"></button>`).join("");
  dots.addEventListener("click", e => { const i = e.target.dataset.i; if (i != null) choose(+i); });
  ring.appendChild(dots);

  function labels() {
    MODES.forEach((m, i) => {
      const t = clean(m.label());
      cards[i].querySelector(".rlabel").textContent = t;
      cards[i].setAttribute("aria-label", t);
    });
  }
  labels();
  const mo = new MutationObserver(labels);
  ["tab-ask", "tab-quiz", "tab-sim", "tutor-btn-label"].forEach(id =>
    mo.observe(document.getElementById(id), { childList: true, characterData: true, subtree: true }));

  // pos = which card is in front; fractional while dragging
  let pos = 0, open = 0;
  const wrapDiff = d => ((d % N) + N + N / 2) % N - N / 2;        // -N/2 .. N/2
  function layout(animate) {
    const small = ring.clientWidth < 560;
    const R = small ? ring.clientWidth * 0.38 : 300;
    stage.classList.toggle("anim", animate && !still);
    cards.forEach((c, i) => {
      const d = wrapDiff(i - pos);                   // 0 = front, ±1 = sides, ±2 = back
      const a = d * (2 * Math.PI / N);
      const x = Math.sin(a) * R, z = (Math.cos(a) - 1) * R * 0.9;
      const ry = -d * 38, s = 1 - Math.min(Math.abs(d), 2) * 0.14;
      c.style.transform = `translate3d(${x.toFixed(1)}px, 0, ${z.toFixed(1)}px) rotateY(${ry.toFixed(1)}deg) scale(${s.toFixed(3)})`;
      c.style.opacity = Math.abs(d) > 1.6 ? 0.35 : 1 - Math.abs(d) * 0.22;
      c.style.filter = Math.abs(d) < 0.5 ? "none" : `blur(${Math.min(Math.abs(d) * 1.2, 2.4).toFixed(1)}px) saturate(.85)`;
      c.style.zIndex = String(100 - Math.round(Math.abs(d) * 10));
      c.classList.toggle("front", Math.abs(d) < 0.5);
      c.classList.toggle("on", i === open);
      c.tabIndex = Math.abs(d) < 0.5 ? 0 : -1;
    });
    const f = ((Math.round(pos) % N) + N) % N;
    dots.querySelectorAll("button").forEach((b, i) => b.classList.toggle("on", i === f));
  }
  function turnTo(i) {                               // the shortest way round
    pos = pos + wrapDiff(i - pos);
    layout(true);
  }
  function choose(i) {
    turnTo(i);
    const m = MODES[i];
    if (m.key === "prof") { document.getElementById("tutor-btn").click(); return; }
    document.getElementById("tab-" + m.key).click();
    sync();                                           // during a simulation the site may keep "sim" open
    const view = document.getElementById("view-" + MODES[open].key);
    if (view && view.getBoundingClientRect().top > innerHeight * 0.6)
      scrollTo({ top: scrollY + view.getBoundingClientRect().top - innerHeight * 0.35, behavior: still ? "auto" : "smooth" });
  }
  function sync() {                                   // follow the tab that is really open
    const k = ["ask", "quiz", "sim"].find(n => document.getElementById("tab-" + n).classList.contains("on"));
    const i = MODES.findIndex(m => m.key === k);
    if (i >= 0) { open = i; turnTo(i); } else layout(true);
  }
  ["tab-ask", "tab-quiz", "tab-sim"].forEach(id =>
    new MutationObserver(sync).observe(document.getElementById(id), { attributes: true, attributeFilter: ["class"] }));

  // keyboard: arrows turn, Enter opens
  ring.addEventListener("keydown", e => {
    if (e.key === "ArrowRight") { turnTo(Math.round(pos) + 1); e.preventDefault(); }
    if (e.key === "ArrowLeft") { turnTo(Math.round(pos) - 1); e.preventDefault(); }
    if (e.key === "Enter" || e.key === " ") { choose(((Math.round(pos) % N) + N) % N); e.preventDefault(); }
  });
  // mouse wheel over the ring turns it (one card per notch, not too fast)
  let wheelAt = 0;
  ring.addEventListener("wheel", e => {
    const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
    if (Math.abs(d) < 4) return;
    e.preventDefault();
    const now = performance.now();
    if (now - wheelAt < 380) return;
    wheelAt = now;
    turnTo(Math.round(pos) + (d > 0 ? 1 : -1));
  }, { passive: false });
  // drag / swipe
  let down = null, dragged = false;
  ring.addEventListener("pointerdown", e => { down = { x: e.clientX, pos }; dragged = false; });
  addEventListener("pointermove", e => {
    if (!down) return;
    const dx = e.clientX - down.x;
    if (Math.abs(dx) > 6) dragged = true;
    if (!dragged) return;
    pos = down.pos - dx / (ring.clientWidth < 560 ? 160 : 260);
    layout(false);
  });
  addEventListener("pointerup", () => {
    if (!down) return;
    down = null;
    if (dragged) { turnTo(Math.round(pos)); setTimeout(() => { dragged = false; }, 0); }
  });

  // the light on the front card follows the mouse a little
  ring.addEventListener("pointermove", e => {
    const f = cards.find(c => c.classList.contains("front"));
    if (!f || down) return;
    const r = f.getBoundingClientRect();
    f.style.setProperty("--mx", ((e.clientX - r.left) / r.width * 100).toFixed(0) + "%");
    f.style.setProperty("--my", ((e.clientY - r.top) / r.height * 100).toFixed(0) + "%");
  });

  addEventListener("resize", () => layout(false));
  layout(false);
  sync();
})();

// horizontal strips (example questions, source cards): the mouse wheel scrolls them sideways,
// and lets the page scroll again once the strip reaches its end
document.addEventListener("wheel", e => {
  const strip = e.target.closest && e.target.closest("#examples, .sources");
  if (!strip || Math.abs(e.deltaX) > Math.abs(e.deltaY) || strip.scrollWidth <= strip.clientWidth + 2) return;
  const atEnd = e.deltaY > 0 ? strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 2 : strip.scrollLeft <= 0;
  if (atEnd) return;
  e.preventDefault();
  strip.scrollLeft += e.deltaY;
}, { passive: false });
