// The top of the page: a Kling video of the jade "function mountain".
// First visit of the day: a full-screen intro (matte jade dots fly in and build the mountain), then the calm loop.
// The loop stops when it is not on screen; phones get smaller files; "reduce motion" gets a still picture.
(function () {
  const box = document.getElementById("hero-bg");
  const loop = document.getElementById("hero-loop");
  const intro = document.getElementById("intro");
  const introVid = document.getElementById("intro-video");
  if (!box || !loop) return;

  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const saveData = navigator.connection && navigator.connection.saveData;
  const small = innerWidth < 760 || saveData;
  const src = name => `/static/hero/${name}${small ? "-sm" : ""}.mp4${name === "intro" ? "?v=4" : ""}`;   // v=4: the 6 s intro, matte jade dots build the mountain on cream
  const title = document.querySelector(".hero-title");
  const showTitle = () => title && title.classList.add("show");

  // the loop: play only while it is seen and the tab is open
  let onScreen = true, wantLoop = !still && !saveData;
  function update() {
    if (!wantLoop) return;
    if (onScreen && !document.hidden) loop.play().catch(() => {});
    else loop.pause();
  }
  if (wantLoop) {
    loop.src = src("loop");
    new IntersectionObserver(es => { onScreen = es[0].isIntersecting; update(); }).observe(box);
    document.addEventListener("visibilitychange", update);
  }

  // the intro: on every visit, skippable with a click, Escape or the » button
  if (!intro || still || saveData) { intro && intro.remove(); showTitle(); update(); return; }

  let done = false;
  function finish() {
    if (done) return;
    done = true;
    loop.currentTime = 0; update();
    intro.classList.add("out");
    document.documentElement.classList.remove("intro-on");
    setTimeout(() => intro.remove(), 1000);
    showTitle();
    removeEventListener("keydown", onKey);
  }
  const onKey = e => { if (e.key === "Escape" || e.key === "Enter" || e.key === " ") finish(); };
  intro.classList.remove("hidden");
  document.documentElement.classList.add("intro-on");
  intro.addEventListener("click", finish);
  addEventListener("keydown", onKey);
  introVid.src = src("intro");
  introVid.addEventListener("ended", finish);
  introVid.addEventListener("error", finish);
  introVid.play().catch(finish);              // autoplay blocked (e.g. battery saver): go straight to the page
  setTimeout(() => { if (introVid.readyState < 2) finish(); }, 5000);   // a very slow connection: do not make anyone wait
})();

