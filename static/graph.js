// Graphs the Profesor draws: a [[graph:<expression>|<from>|<to>]] tag in a reply becomes an SVG plot.
// The expression is read by a small parser of our own (numbers, x, + - * / ^, sqrt, ln, log, exp, sin,
// cos, tan, abs, pi, e): nothing is ever run as code, so an AI reply cannot put a script in the page.
const GRAPH_FN = { sqrt: Math.sqrt, ln: Math.log, log: Math.log10, exp: Math.exp, sin: Math.sin, cos: Math.cos,
                   tan: Math.tan, abs: Math.abs, arctg: Math.atan, atan: Math.atan, arcsin: Math.asin, arccos: Math.acos };

function graphParse(src) {           // -> a function of x, or null if it is not a plain formula
  const toks = String(src).replace(/\s+/g, "").replace(/\*\*/g, "^").match(/\d+(?:[.,]\d+)?|[a-z]+|[-+*/^()]/gi);
  if (!toks || toks.join("").length !== String(src).replace(/\s+/g, "").replace(/\*\*/g, "^").length) return null;
  let i = 0;
  const peek = () => toks[i], next = () => toks[i++];
  function primary() {
    const t = next();
    if (t === undefined) throw 0;
    if (/^\d/.test(t)) { const v = parseFloat(t.replace(",", ".")); return () => v; }
    if (t === "(") { const e = add(); if (next() !== ")") throw 0; return e; }
    if (t === "-") { const e = power(); return (x) => -e(x); }
    if (t === "+") return power();
    const w = t.toLowerCase();
    if (w === "x") return (x) => x;
    if (w === "pi") return () => Math.PI;
    if (w === "e") return () => Math.E;
    if (GRAPH_FN[w]) { const f = GRAPH_FN[w], a = primary(); return (x) => f(a(x)); }
    throw 0;
  }
  function implicit() {               // 2x, 3(x+1), x sin(x): a product without the sign
    let e = primary();
    while (peek() !== undefined && /^(\d|[a-z(])/i.test(peek())) { const a = e, b = primary(); e = (x) => a(x) * b(x); }
    return e;
  }
  function power() {
    const b = implicit();
    if (peek() === "^") { next(); const p = unary(); return (x) => Math.pow(b(x), p(x)); }
    return b;
  }
  function unary() { if (peek() === "-") { next(); const e = unary(); return (x) => -e(x); } return power(); }
  function mul() {
    let e = unary();
    while (peek() === "*" || peek() === "/") { const op = next(), a = e, b = unary(); e = op === "*" ? (x) => a(x) * b(x) : (x) => a(x) / b(x); }
    return e;
  }
  function add() {
    let e = mul();
    while (peek() === "+" || peek() === "-") { const op = next(), a = e, b = mul(); e = op === "+" ? (x) => a(x) + b(x) : (x) => a(x) - b(x); }
    return e;
  }
  try { const f = add(); return i === toks.length ? f : null; } catch (err) { return null; }
}

function graphSvg(expr, a, b) {
  const f = graphParse(expr);
  a = parseFloat(a); b = parseFloat(b);
  if (!f || !isFinite(a) || !isFinite(b) || a >= b || b - a > 1e4) return "";
  const N = 320, W = 360, H = 220, P = 26, pts = [];
  for (let k = 0; k <= N; k++) { const x = a + (b - a) * k / N, y = f(x); pts.push([x, isFinite(y) ? y : NaN]); }
  const ys = pts.map(p => p[1]).filter(isFinite).sort((u, v) => u - v);
  if (ys.length < 5) return "";
  let lo = ys[Math.floor(ys.length * 0.03)], hi = ys[Math.ceil(ys.length * 0.97) - 1];   // ignore the spikes near asymptotes
  if (hi - lo < 1e-9) { lo -= 1; hi += 1; }
  const pad = (hi - lo) * 0.12; lo -= pad; hi += pad;
  const X = (x) => P + (x - a) / (b - a) * (W - 2 * P), Y = (y) => H - P - (y - lo) / (hi - lo) * (H - 2 * P);
  let d = "", pen = false;
  for (const [x, y] of pts) {
    if (!isFinite(y) || y < lo - (hi - lo) || y > hi + (hi - lo)) { pen = false; continue; }
    d += (pen ? "L" : "M") + X(x).toFixed(1) + " " + Y(Math.max(lo, Math.min(hi, y))).toFixed(1); pen = true;
  }
  const ax = [];
  if (lo < 0 && hi > 0) ax.push(`<line x1="${P}" x2="${W - P}" y1="${Y(0)}" y2="${Y(0)}" class="gax"/>`);
  if (a < 0 && b > 0) ax.push(`<line x1="${X(0)}" x2="${X(0)}" y1="${P}" y2="${H - P}" class="gax"/>`);
  const fmt = (v) => Math.abs(v) >= 100 ? v.toFixed(0) : +v.toFixed(2);
  return `<figure class="graph"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="f(x) = ${esc(expr)}">
    <rect x="${P}" y="${P}" width="${W - 2 * P}" height="${H - 2 * P}" class="gbox"/>${ax.join("")}
    <path d="${d}" class="gline"/>
    <text x="${P}" y="${H - 8}" class="gt">${fmt(a)}</text><text x="${W - P}" y="${H - 8}" class="gt" text-anchor="end">${fmt(b)}</text>
    <text x="${P - 4}" y="${P + 4}" class="gt" text-anchor="end">${fmt(hi)}</text><text x="${P - 4}" y="${H - P}" class="gt" text-anchor="end">${fmt(lo)}</text>
  </svg><figcaption>f(x) = ${esc(expr)}</figcaption></figure>`;
}

// in rendered HTML: every [[graph:...]] tag becomes its plot (an unreadable formula is just removed)
function graphFill(html) {
  return String(html).replace(/\[\[graph:([^|\]]{1,120})\|([^|\]]{1,12})\|([^|\]]{1,12})\]\]/g, (m, e, a, b) => {
    const plain = e.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
    return graphSvg(plain, a, b);
  });
}
