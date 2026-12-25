// The hidden sheet under the site: where the page is only background (the beige margins, the gaps
// between cards), the mouse leaves a soft shadow that lets you glimpse a sheet full of math
// formulas (Math) or C/C++ code (CS) for a moment, then it fades. Only scattered pieces, turned
// and cut, never a whole formula: nothing to copy. On a phone a touch shows it briefly.
"use strict";

(function () {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  const MATH = ["∫₀¹ f(x) dx", "lim x→∞", "x₁,₂ =", "Δ = b² −", "det(A)", "Σ k=1", "f′(x) =", "ln x", "√(x+1)", "eˣ",
    "C(n,k)", "Aₙᵏ", "sin²x + cos²x", "log₂ 8", "a·b", "x ∈ ℝ", "(1 + 1/n)ⁿ", "∀ x > 0", "A⁻¹", "z = a + bi", "|z|",
    "f ∘ g", "x ↦ x²", "∂", "dx", "= 0", "≤ 2", "n!", "π/4", "tg x", "⟹", "M(2, 3)", "AB ⊥ CD", "x⁴ − 5x² + 4", "∞",
    "∫ eˣ", "lim n→∞", "aₙ₊₁ = aₙ + r", "q ≠ 1", "(fg)′", "2ˣ = 8", "⌊x⌋", "mod 3", "x ∗ y", "e ∈", "G = (ℤ, +)"];
  const CODE = ["for(i=1;i<=n;i++)", "cin>>n;", "a[i][j]", "while(x)", "x%10", "int main()", "if(n%2==0)", "return 0;",
    "x/=10;", "s+=a[i];", "cout<<", "#include", "void f(int &x)", "do{", "}while(", "char s[101];", "strlen(s)",
    "a[i]>a[j]", "swap(", "int v[1001];", "fin>>x", "ofstream", "k++;", "if(x>max)", "bool ok=1;", "n/=2;",
    "for(j=i+1;", "%2==1", "x=x*10+c;", "p=p*i;", "unsigned", "!=0", "else", "break;", "strcpy(", "s[i]-'0'"];

  const wrap = document.querySelector(".wrap");
  const c = document.createElement("canvas");
  c.id = "sheet-c"; c.setAttribute("aria-hidden", "true");
  // under the content (.wrap is z-index 1), over the page background
  c.style.cssText = "position:fixed;inset:0;width:100%;height:100%;z-index:0;pointer-events:none";
  document.body.insertBefore(c, wrap);
  const g = c.getContext("2d");
  const sheet = document.createElement("canvas"), sg = sheet.getContext("2d");
  let W = 0, H = 0, dpr = 1, kind = "", ink = "", raf = 0, pattern = null;
  const trail = [];                 // {x, y, t, r}
  const LIFE = 900;

  const subject = () => (document.getElementById("quiz-subject")?.value === "informatica" ? "code" : "math");
  // the ink is the colour of the student's level (set by applyTheme in index.html); gold in Profesor
  const inkColor = () => {
    if (document.body.classList.contains("prof")) return "236,206,128";
    const h = getComputedStyle(document.documentElement).getPropertyValue("--lv-ink").trim();
    const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(h);
    return m ? [1, 2, 3].map(i => parseInt(m[i], 16)).join(",") : "31,58,46";
  };

  // one tile of the sheet, the size of the window; it scrolls with the page (a little slower)
  function build() {
    dpr = Math.min(1.5, devicePixelRatio || 1);
    W = innerWidth; H = innerHeight;
    c.width = sheet.width = Math.round(W * dpr); c.height = sheet.height = Math.round(H * dpr);
    kind = subject(); ink = inkColor(); pattern = null;
    const words = kind === "code" ? CODE : MATH;
    sg.setTransform(dpr, 0, 0, dpr, 0, 0);
    sg.clearRect(0, 0, W, H);
    sg.textBaseline = "middle";
    let seed = 7;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const n = Math.round(W * H / 5200);
    for (let k = 0; k < n; k++) {
      let txt = words[Math.floor(rnd() * words.length)];
      // only a piece of it: cut at the start or the end, so a whole formula never shows
      if (txt.length > 6 && rnd() < 0.55) {
        const cut = 2 + Math.floor(rnd() * (txt.length - 4));
        txt = rnd() < 0.5 ? txt.slice(0, cut) : txt.slice(cut);
      }
      const size = 12 + rnd() * 14;
      sg.font = kind === "code" ? `${size * 0.86}px ui-monospace, Consolas, monospace` : `italic ${size}px "Cambria Math", Cambria, Georgia, serif`;
      sg.fillStyle = `rgba(${ink},${(0.45 + rnd() * 0.55).toFixed(2)})`;
      sg.save();
      sg.translate(rnd() * W, rnd() * H);
      sg.rotate((rnd() - 0.5) * 0.5);
      sg.fillText(txt, 0, 0);
      sg.restore();
    }
  }

  // only where the page shows its own background (not on a card, the video or a button)
  function bare(el, y) {
    if (!el || !(el === document.body || el === document.documentElement || el === wrap)) return false;
    const hero = document.getElementById("hero-bg");
    if (hero && hero.offsetParent !== null) {
      const r = hero.getBoundingClientRect();
      if (y < r.bottom - r.height * 0.2) return false;       // the video at the top of the page
    }
    return true;
  }

  function add(x, y, r) {
    trail.push({ x, y, t: performance.now(), r });
    if (trail.length > 60) trail.shift();
    if (!raf) raf = requestAnimationFrame(frame);
  }

  let lastX = -1, lastY = -1;
  addEventListener("pointermove", (e) => {
    if (e.pointerType === "touch") return;
    if (!bare(e.target, e.clientY)) return;
    if (Math.hypot(e.clientX - lastX, e.clientY - lastY) < 6) return;
    lastX = e.clientX; lastY = e.clientY;
    add(e.clientX, e.clientY, 70);
  }, { passive: true });
  // on a phone: a short glimpse where the finger touched the background
  addEventListener("pointerdown", (e) => {
    if (e.pointerType !== "touch" || !bare(e.target, e.clientY)) return;
    for (let k = 0; k < 5; k++) add(e.clientX + (Math.random() - 0.5) * 50, e.clientY + (Math.random() - 0.5) * 50, 60);
  }, { passive: true });

  function frame(now) {
    raf = 0;
    while (trail.length && now - trail[0].t > LIFE) trail.shift();
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, c.width, c.height);
    if (!trail.length) return;
    if (kind !== subject() || ink !== inkColor() || W !== innerWidth || H !== innerHeight) build();
    // 1) the shadow: soft circles that fade with time
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.globalCompositeOperation = "source-over";
    for (const p of trail) {
      const life = 1 - (now - p.t) / LIFE, a = 0.36 * life * life;
      const grd = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r);
      grd.addColorStop(0, `rgba(0,0,0,${a.toFixed(3)})`);
      grd.addColorStop(1, "rgba(0,0,0,0)");
      g.fillStyle = grd;
      g.fillRect(p.x - p.r, p.y - p.r, p.r * 2, p.r * 2);
    }
    // 2) the sheet only inside the shadow; it moves with the page, a bit slower (depth)
    g.globalCompositeOperation = "source-in";
    g.setTransform(1, 0, 0, 1, 0, 0);
    // one fill with the sheet repeated (two drawImage calls would wipe each other out in source-in)
    if (!pattern) pattern = g.createPattern(sheet, "repeat");
    pattern.setTransform(new DOMMatrix([1, 0, 0, 1, 0, -(scrollY * 0.6 * dpr) % sheet.height]));
    g.fillStyle = pattern;
    g.fillRect(0, 0, c.width, c.height);
    g.globalCompositeOperation = "source-over";
    raf = requestAnimationFrame(frame);
  }

  addEventListener("resize", () => { W = 0; });
  build();
})();
