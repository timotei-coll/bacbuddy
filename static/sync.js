// Linked devices (app/sync.py). In the inbox: "📱 Folosește pe alt dispozitiv" shows a code
// (6 letters, 10 minutes) and its QR; the other device types it (or scans the QR) and becomes the
// same student. From then on the points and the letters are merged through the server: each
// device sends the points it earned since its last sync (score.pend), so nothing is lost.
"use strict";

const SY = {
  ro: { open: "📱 Folosește pe alt dispozitiv", title: "Pe alt dispozitiv", show: "Arată codul", enter: "Am un cod",
        how: "Pe celălalt dispozitiv scanează QR-ul, sau intră pe site → ✉ Scrisori → „Folosește pe alt dispozitiv” → „Am un cod”.",
        expires: "Expiră în", expired: "Codul a expirat.", again: "Fă alt cod",
        enterHow: "Scrie codul de pe celălalt dispozitiv.", link: "Leagă dispozitivul",
        warn: "Dispozitivul acesta devine același elev cu celălalt: istoricul, punctele și scrisorile se unesc.",
        bad: "Cod greșit sau expirat. Fă unul nou pe celălalt dispozitiv.", ok: "Gata! Dispozitivele sunt legate. Reîncarc pagina…",
        same: "Codul e de pe acest dispozitiv: scrie-l pe celălalt.", back: "← Înapoi",
        introT: "Lucrezi și pe telefon?", introB: "Poți lega telefonul și laptopul: aceleași puncte, același copac, aceleași scrisori, pe amândouă. Fără cont și fără parolă: doar un cod de 6 litere.",
        err: "Nu merge acum. Încearcă din nou." },
  en: { open: "📱 Use on another device", title: "On another device", show: "Show the code", enter: "I have a code",
        how: "On the other device scan the QR, or open the site → ✉ Letters → “Use on another device” → “I have a code”.",
        expires: "Expires in", expired: "The code expired.", again: "Make a new code",
        enterHow: "Type the code from the other device.", link: "Link this device",
        warn: "This device becomes the same student as the other one: history, points and letters are joined.",
        bad: "Wrong or expired code. Make a new one on the other device.", ok: "Done! The devices are linked. Reloading…",
        same: "That code is from this device: type it on the other one.", back: "← Back",
        introT: "Studying on your phone too?", introB: "You can link your phone and laptop: the same points, the same tree, the same letters on both. No account, no password: just a 6-letter code.",
        err: "That didn't work. Try again." },
};
const syT = () => SY[lang] || SY.ro;
let syTimer = 0, syLast = 0, syBusy = false, syMyCode = "";

// ---------- merging with the server ----------
function syncSoon() {
  clearTimeout(syTimer);
  syTimer = setTimeout(syncNow, Math.max(2500, 8000 - (Date.now() - syLast)));
}
async function syncNow() {
  if (syBusy || !token) return;
  syBusy = true; syLast = Date.now();
  const d = score.pend || 0;
  let meta = {}; try { meta = JSON.parse(store("bb_inbox_meta") || "{}"); } catch (e) {}
  try {
    const res = await fetch("/api/sync/state", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, d, week: score.week, inbox: ibLoad(), meta,
        bac: store("bb_bac_date") || "", bac_ts: +(store("bb_bac_ts") || 0) }) });
    const s = await res.json();
    if (s.error || typeof s.points !== "number") return;
    const before = beltIndex(score.points);
    score.pend = (score.pend || 0) - d;
    score.points = s.points + score.pend;
    score.weekPts = Math.max(0, ((s.weeks || {})[score.week] || 0) + score.pend);
    if (beltIndex(score.points) > score.belt) score.belt = beltIndex(score.points);
    saveScore();
    // keep what arrived here while the request was on its way (it goes with the next sync)
    const ids = new Set((s.inbox || []).map(x => x.id)), local = ibLoad(), fresh = local.filter(x => !ids.has(x.id));
    const readHere = new Set(local.filter(x => x.read).map(x => x.id));
    (s.inbox || []).forEach(x => { if (readHere.has(x.id)) x.read = true; });
    store("bb_inbox", JSON.stringify(ibDedupe(fresh.concat(s.inbox || [])).slice(0, IB_MAX)));
    let now = {}; try { now = JSON.parse(store("bb_inbox_meta") || "{}"); } catch (e) {}
    const m = { ...now, ...(s.meta || {}) };
    for (const k of ["records", "days", "bacSent", "sessions"])          // lists: what was added here meanwhile stays
      if (Array.isArray(now[k])) m[k] = [...new Set([...(s.meta?.[k] || []), ...now[k]].map(String))];
    store("bb_inbox_meta", JSON.stringify(m));
    if (fresh.length) syncSoon();
    if (s.bac && s.bac_ts > +(store("bb_bac_ts") || 0)) { store("bb_bac_date", s.bac); store("bb_bac_ts", String(s.bac_ts)); }
    if (beltIndex(score.points) !== before || d) renderScore();
    ibBadge();
  } catch (e) {
  } finally { syBusy = false; }
}

// ---------- the panel in the inbox ----------
function syncPanel(mode, code) {
  const d = document.getElementById("inbox"); if (!d) return;
  const t = syT();
  d.innerHTML = `<div class="ib-drawer sy"><div class="ib-head"><button class="ib-link sy-back" type="button">${t.back}</button><button class="ib-x" type="button" aria-label="✕">✕</button></div>
    <h2 class="sy-h">${t.title}</h2>
    <div class="dy-subj sy-tabs" role="group"><button type="button" data-m="show" class="${mode === "show" ? "on" : ""}">${t.show}</button><button type="button" data-m="enter" class="${mode === "enter" ? "on" : ""}">${t.enter}</button></div>
    <div class="sy-body"></div></div>`;
  d.querySelector(".ib-x").onclick = ibClose;
  d.querySelector(".sy-back").onclick = ibList;
  d.querySelectorAll(".sy-tabs button").forEach(b => b.onclick = () => syncPanel(b.dataset.m));
  const body = d.querySelector(".sy-body");
  if (mode === "show") syShow(body); else syEnter(body, code || "");
}
async function syShow(body) {
  const t = syT();
  body.innerHTML = `<p class="dy-wait"><span class="spinner"></span></p>`;
  let r; try { r = await post("/api/sync/code", { token }); } catch (e) { r = { error: "net" }; }
  if (r.error) { body.innerHTML = `<p class="ib-empty">${t.err}</p>`; return; }
  syMyCode = r.code;
  const end = Date.now() + r.ttl * 1000;
  body.innerHTML = `<div class="sy-code" aria-label="${r.code.split("").join(" ")}">${r.code.split("").map((c, i) => `<b style="animation-delay:${i * 60}ms">${c}</b>${i === 2 ? "<i></i>" : ""}`).join("")}</div>
    <img class="sy-qr" alt="QR" src="/api/sync/qr?c=${r.code}">
    <div class="sy-bar"><span></span></div><p class="sy-left">${t.expires} <b>10:00</b></p><p class="sy-how">${t.how}</p>`;
  const bar = body.querySelector(".sy-bar span"), left = body.querySelector(".sy-left b");
  const tick = setInterval(() => {
    if (!document.body.contains(body)) { clearInterval(tick); return; }
    const s = Math.max(0, Math.round((end - Date.now()) / 1000));
    left.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; bar.style.width = (s / r.ttl * 100) + "%";
    if (!s) { clearInterval(tick); body.innerHTML = `<p class="ib-empty">${t.expired}</p><button class="btn" type="button">${t.again}</button>`;
      body.querySelector("button").onclick = () => syShow(body); }
  }, 1000);
}
function syEnter(body, code) {
  const t = syT();
  body.innerHTML = `<p class="sy-how">${t.enterHow}</p>
    <div class="sy-boxes">${[0, 1, 2, 3, 4, 5].map(i => `<input maxlength="1" autocomplete="off" autocapitalize="characters" inputmode="text" aria-label="${i + 1}" value="${esc(code[i] || "")}">${i === 2 ? "<i></i>" : ""}`).join("")}</div>
    <p class="sy-warn">${t.warn}</p><button class="btn" type="button" id="sy-go">${t.link}</button><p class="sy-msg"></p>`;
  const boxes = [...body.querySelectorAll(".sy-boxes input")], go = body.querySelector("#sy-go"), msg = body.querySelector(".sy-msg");
  const clean = (v) => v.toUpperCase().replace(/[^A-HJ-NP-Z2-9]/g, "");
  boxes.forEach((b, i) => {
    b.oninput = () => { const v = clean(b.value);
      if (v.length > 1) { v.split("").slice(0, 6 - i).forEach((c, k) => boxes[i + k].value = c); boxes[Math.min(5, i + v.length)].focus(); return; }
      b.value = v; if (v && i < 5) boxes[i + 1].focus(); };
    b.onkeydown = (e) => { if (e.key === "Backspace" && !b.value && i) boxes[i - 1].focus(); if (e.key === "Enter") go.click(); };
  });
  (boxes.find(b => !b.value) || go).focus();
  go.onclick = async () => {
    const c = boxes.map(b => b.value).join("");
    if (c.length < 6) { (boxes.find(b => !b.value) || boxes[0]).focus(); return; }
    if (c === syMyCode) { msg.textContent = t.same; return; }
    go.disabled = true;
    let r; try { r = await post("/api/sync/claim", { code: c }); } catch (e) { r = { error: "net" }; }
    if (!r.token || !/^[0-9a-f]{64}$/.test(r.token)) { msg.textContent = r.error === "code" ? t.bad : t.err; go.disabled = false; return; }
    if (r.token !== token) {
      store("bb_token", r.token);
      score.sid = 0; score.pend = 0; saveScore();          // this device's points join the other one's at the next load
    }
    msg.textContent = t.ok;
    history.replaceState(null, "", location.pathname);
    setTimeout(() => location.reload(), 1200);
  };
}

function syncInit() {
  if (!score.sid) { score.pend = (score.pend || 0) + score.points; score.sid = 1; saveScore(); }   // first sync: all the points so far
  setTimeout(syncNow, 1200);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) syncSoon(); });
  setInterval(() => { if (!document.hidden) syncNow(); }, 90000);
  const m = /#sync=([A-Za-z0-9]{6})/.exec(location.hash);       // opened from the QR on the other device
  if (m) { store("bb_daily_seen", ibDay()); setTimeout(() => { ibOpen(); syncPanel("enter", m[1].toUpperCase()); }, 600); }
  else if ((ibMeta().days || []).length >= 2) {
    const t = syT(); inboxAdd({ kind: "new", key: "sync-intro", title: t.introT, body: t.introB, tpl: { k: "sync" }, act: { type: "sync" } });
  }
}
