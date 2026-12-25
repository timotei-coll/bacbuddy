// Soft sounds, made in the browser (Web Audio): wood and paper, very quiet. No files to load.
// Sound.play("ok" | "no" | "level" | "named" | "fly" | "open" | "drop" | "boom" | "leave").
// A small 🔊 / 🔇 button next to the inbox turns them off; the choice is kept (bb_sound).
const Sound = (() => {
  let ctx = null, master = null, noiseBuf = null, woken = false;
  const on = () => localStorage.getItem("bb_sound") !== "off";
  const quiet = () => matchMedia("(prefers-reduced-motion: reduce)").matches;   // calm settings: calmer sounds

  function audio() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain(); master.gain.value = 0.32;
      const comp = ctx.createDynamicsCompressor();        // nothing ever gets loud
      master.connect(comp); comp.connect(ctx.destination);
      noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
      const d = noiseBuf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    return ctx;
  }
  // the browser lets sound start only after a click or a key: wake it up then
  ["pointerdown", "keydown"].forEach(ev => addEventListener(ev, () => { woken = true; if (on()) audio(); }, { once: true, capture: true }));

  // a wooden bar (marimba-like): a sine with a quick knock, and a little of its overtones
  function wood(freq, at = 0, vol = 1, len = 0.9) {
    const t = ctx.currentTime + at;
    [[1, 1], [3.9, 0.18], [9.2, 0.05]].forEach(([mult, v]) => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = "sine"; o.frequency.value = freq * mult;
      const l = len / (mult > 1 ? mult * 0.7 : 1);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.5 * vol * v, t + 0.004);
      g.gain.exponentialRampToValueAtTime(0.0001, t + l);
      o.connect(g); g.connect(master); o.start(t); o.stop(t + l + 0.05);
    });
  }
  // paper: filtered noise; from/to = the band moving (a swish), len in seconds
  function paper(at = 0, len = 0.4, vol = 1, from = 1800, to = 4200, q = 0.9) {
    const t = ctx.currentTime + at, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noiseBuf; s.playbackRate.value = 0.8 + Math.random() * 0.4;
    f.type = "bandpass"; f.Q.value = q; f.frequency.setValueAtTime(from, t); f.frequency.exponentialRampToValueAtTime(to, t + len);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.35 * vol, t + len * 0.3);
    g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    s.connect(f); f.connect(g); g.connect(master); s.start(t, Math.random()); s.stop(t + len + 0.05);
  }
  // a deep, soft thump (the Profesor's ring landing)
  function thump(at = 0, vol = 1) {
    const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = "sine"; o.frequency.setValueAtTime(120, t); o.frequency.exponentialRampToValueAtTime(38, t + 0.9);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.9 * vol, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + 1.3);
    o.connect(g); g.connect(master); o.start(t); o.stop(t + 1.4);
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), n = ctx.createGain();   // the air of it
    s.buffer = noiseBuf; f.type = "lowpass"; f.frequency.setValueAtTime(900, t); f.frequency.exponentialRampToValueAtTime(80, t + 0.8);
    n.gain.setValueAtTime(0.5 * vol, t); n.gain.exponentialRampToValueAtTime(0.0001, t + 0.9);
    s.connect(f); f.connect(n); n.connect(master); s.start(t); s.stop(t + 1);
  }
  // wind rising (or falling): noise through a moving low-pass
  function whoosh(at, len, from, to, vol = 1) {
    const t = ctx.currentTime + at, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noiseBuf; s.loop = true;
    f.type = "lowpass"; f.Q.value = 2; f.frequency.setValueAtTime(from, t); f.frequency.exponentialRampToValueAtTime(to, t + len);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.28 * vol, t + len * 0.85); g.gain.linearRampToValueAtTime(0, t + len);
    s.connect(f); f.connect(g); g.connect(master); s.start(t); s.stop(t + len + 0.05);
  }

  const C5 = 523.25, note = (n) => C5 * Math.pow(2, n / 12);   // n semitones from C5
  const SOUNDS = {
    ok() { wood(note(7), 0, 0.9); wood(note(12), 0.09, 1); },          // G5 → C6: a little "ding-dong" of wood
    no() { wood(note(-17), 0, 0.8, 0.35); paper(0, 0.08, 0.4, 600, 500, 2); },   // a low, soft knock
    level() {                                                          // the tree grows: notes climbing with it
      [0, 4, 7, 12, 16, 19].forEach((n, k) => wood(note(n - 12), 0.15 + k * 0.32, 0.55 + k * 0.08, 1.4));
      whoosh(0, 2.2, 200, 1400, 0.35);
    },
    named() { [0, 4, 7, 12].forEach(n => wood(note(n), 0, 0.45, 2.2)); wood(note(24), 0.06, 0.3, 1.6); },   // the name: a chord
    fly() { paper(0, 0.55, 0.8, 900, 3600); paper(0.9, 0.25, 0.5, 2600, 1600); },   // a letter swishing to the inbox
    open() { paper(0, 0.18, 0.7, 2400, 3200, 1.4); paper(0.28, 0.35, 0.9, 1400, 3800); paper(0.7, 0.3, 0.6, 3000, 2000); },   // flap, then the paper
    drop() { whoosh(0, 1.6, 120, 2600, 0.9); },                         // the ring coming down from the sky
    boom() { thump(0, 1); wood(note(-24), 0.02, 0.5, 2); },
    leave() { whoosh(0, 0.8, 2400, 150, 0.6); wood(note(-5), 0.05, 0.3, 0.6); },
  };

  function play(name) {
    if (!woken || !on() || !SOUNDS[name] || !audio()) return;   // before any click: silence (not queued)
    if (quiet() && ["drop", "boom", "level"].includes(name)) return;
    try { SOUNDS[name](); } catch (e) {}
  }

  function button() {                      // 🔊 / 🔇 next to the inbox
    let b = document.getElementById("sound-btn");
    if (!b) {
      b = document.createElement("button"); b.id = "sound-btn"; b.type = "button";
      b.onclick = () => { localStorage.setItem("bb_sound", on() ? "off" : "on"); button(); if (on()) play("ok"); };
      document.body.appendChild(b);
    }
    const ro = typeof lang === "undefined" || lang !== "en";
    b.textContent = on() ? "🔊" : "🔇";
    b.title = b.ariaLabel = on() ? (ro ? "Oprește sunetele" : "Turn sounds off") : (ro ? "Pornește sunetele" : "Turn sounds on");
  }
  return { play, button };
})();
function sfx(name) { try { Sound.play(name); } catch (e) {} }
