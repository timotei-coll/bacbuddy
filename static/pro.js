// BacBuddy Pro for the demo: the Profesor (and what lives in it: the mock exam, the personal problem
// of the day, the AI letters) opens with an access code. The server checks the code and gives a pass
// (app/pro.py); the pass is kept only while the page is open (sessionStorage), so a new visit asks again.
const PRO_T = {
  ro: { tag: "PRO", title: "BacBuddy Pro", sub: "Universul Profesorului, pentru cine vrea să tragă tare.",
        items: ["🎓 Profesorul personal, care te cunoaște", "☀️ Problema zilei făcută după greșelile tale, notată pe barem",
                "⏳ Simularea de examen, cu notă ca la Bacalaureat", "✉️ Scrisori scrise de Profesor, doar pentru tine",
                "💡 Sfaturi scurte după fiecare problemă rezolvată"],
        ph: "Codul de acces", go: "Intră în Pro", free: "Deocamdată Pro e gratuit: codul este <b>go</b>.", wrong: "Codul nu e bun. Mai încearcă.", many: "Prea multe încercări. Revino peste câteva minute.",
        net: "Nu am putut verifica codul. Încearcă din nou.", soon: "Pro vine în curând pentru toți elevii. Până atunci, intri cu un cod de acces.",
        notify: "Anunță-mă când apare", notified: "✓ Îți scriem în inbox când apare.", close: "Închide", expired: "Sesiunea Pro s-a încheiat. Scrie codul din nou." },
  en: { tag: "PRO", title: "BacBuddy Pro", sub: "The Profesor's universe, for those who want to push hard.",
        items: ["🎓 A personal Profesor who knows you", "☀️ A problem of the day made from your mistakes, graded on a barem",
                "⏳ The mock exam, marked like the Baccalaureate", "✉️ Letters written by the Profesor, just for you",
                "💡 Short tips after every problem you solve"],
        ph: "Access code", go: "Enter Pro", free: "For now Pro is free: the code is <b>go</b>.", wrong: "That code isn't right. Try again.", many: "Too many tries. Come back in a few minutes.",
        net: "Couldn't check the code. Try again.", soon: "Pro is coming soon for every student. Until then, it opens with an access code.",
        notify: "Tell me when it's out", notified: "✓ We'll write to your inbox when it's out.", close: "Close", expired: "Your Pro session ended. Enter the code again." },
};
const proT = () => PRO_T[typeof lang !== "undefined" && lang === "en" ? "en" : "ro"];
const proKey = () => { try { return sessionStorage.getItem("bb_pro") || ""; } catch (e) { return ""; } };
const isPro = () => !!proKey();

function proForget(say) {                   // the server no longer knows the pass (a restart, 12 hours)
  if (!proKey()) return;                     // nothing to forget: a free visitor just met a Pro feature
  try { sessionStorage.removeItem("bb_pro"); } catch (e) {}
  proTags();
  if (say && typeof toast === "function") toast(proT().expired);
  if (document.body.classList.contains("prof") && typeof closeTutor === "function") closeTutor();
}

// the PRO tag (with a small lock while it is locked) on what opens the Pro world
function proTags() {
  const b = document.getElementById("tutor-btn"); if (!b) return;
  let tag = b.querySelector(".pro-tag");
  if (!tag) { tag = document.createElement("span"); tag.className = "pro-tag"; b.appendChild(tag); }
  tag.classList.toggle("open", isPro());
  tag.innerHTML = `${isPro() ? "" : `<svg viewBox="0 0 12 14" aria-hidden="true"><path class="sh" d="M3 6V4a3 3 0 0 1 6 0v2"/><rect x="1.5" y="6" width="9" height="7" rx="1.6"/></svg>`}${proT().tag}`;
}

// proGate(then): Pro already open → then(); otherwise the window with the code, and then() after it opens
function proGate(then) {
  if (isPro()) { then && then(); return; }
  const t = proT();
  document.getElementById("pro-win")?.remove();
  const w = document.createElement("div"); w.id = "pro-win"; w.setAttribute("role", "dialog"); w.setAttribute("aria-modal", "true");
  const told = localStorage.getItem("bb_pro_notify") === "1";
  w.innerHTML = `<div class="pw-card">
      <button class="pw-x" type="button" aria-label="${t.close}">✕</button>
      <div class="pw-lock"><svg viewBox="0 0 48 56" aria-hidden="true"><path class="sh" d="M13 25v-8a11 11 0 0 1 22 0v8"/><rect x="6" y="25" width="36" height="27" rx="7"/><circle cx="24" cy="38" r="3.2" class="f"/></svg></div>
      <div class="pw-tag">${t.tag}</div>
      <h2>${t.title}</h2><p class="pw-sub">${t.sub}</p>
      <ul>${t.items.map(x => `<li>${x}</li>`).join("")}</ul>
      <form class="pw-form"><input id="pw-code" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="${t.ph}" maxlength="40"><button class="btn" type="submit">${t.go}</button></form>
      <p class="pw-free">${t.free}</p>
      <p class="pw-msg" aria-live="polite"></p>
      <div class="pw-soon"><p>${t.soon}</p><button class="pw-notify" type="button" ${told ? "disabled" : ""}>${told ? t.notified : t.notify}</button></div>
    </div>`;
  document.body.appendChild(w);
  const close = () => { w.classList.add("out"); setTimeout(() => w.remove(), 260); };
  w.addEventListener("click", (e) => { if (e.target === w) close(); });
  w.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
  w.querySelector(".pw-x").onclick = close;
  w.querySelector(".pw-notify").onclick = (e) => { localStorage.setItem("bb_pro_notify", "1"); e.target.textContent = t.notified; e.target.disabled = true; };
  const input = w.querySelector("#pw-code"), msg = w.querySelector(".pw-msg"), btn = w.querySelector(".pw-form .btn");
  setTimeout(() => input.focus(), 60);
  w.querySelector(".pw-form").onsubmit = async (e) => {
    e.preventDefault();
    if (!input.value.trim()) { input.focus(); return; }
    btn.disabled = true; msg.textContent = "";
    let r = {};
    try { r = await post("/api/pro/unlock", { code: input.value }); } catch (err) { r = { error: "net" }; }
    btn.disabled = false;
    if (!r.pro) {
      msg.textContent = r.error === "wrong" ? t.wrong : r.error === "too_many" ? t.many : t.net;
      w.querySelector(".pw-card").classList.remove("shake"); void w.offsetWidth; w.querySelector(".pw-card").classList.add("shake");
      input.select(); return;
    }
    try { sessionStorage.setItem("bb_pro", r.pro); } catch (err) {}
    proTags();
    if (typeof sfx === "function") sfx("ok");
    w.classList.add("opened");                       // the lock opens, then the Pro world
    setTimeout(() => { close(); then && then(); }, STILL ? 50 : 750);
  };
}

function proInit() {
  proTags();
  if (isPro()) post("/api/pro/check", { pro: proKey() }).then(r => { if (!r.ok) proForget(false); }).catch(() => {});
}
