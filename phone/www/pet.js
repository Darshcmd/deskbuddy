// The pets: one of ten small animals lives on the tablet (Play > Pets). It types while Claude Code works on the Mac, waves when Claude needs you and cheers
// when it is done. The rest of the time it naps, strolls, plays and dances to your music. No care needed.
// Two small pictures per pose, drawn once; between its little acts nothing moves at all, and it never asks the Mac for anything itself.
(() => {
  "use strict";
  const B = window.Buddy, $ = (s) => document.querySelector(s), app = $("#app"), cat = $("#pet"), { sfx, say, state, C } = B;
  const W = 30, H = 26, INK = { O: "#ffab6b", o: "#ee8547", W: "#fff4e4", K: "#4a2331", E: "#2b1a3a", S: "#ffffff", P: "#ff93a9", p: "#ffc0c9", N: "#e8607c",
    L: "#a9c9da", l: "#6f95aa", G: "#5dffa8", R: "#ff5d7e", Y: "#ffd84d", B: "#7cc8ff", b: "#4c8fd0", Q: "#ffa53a", q: "#e87f1e", x: "#1d1830", mouth: "#4a2331" };

  // ---------------------------------------------------------------- who
  // inks: O coat, o its shade, W face and tummy, A ears, D arms, F hands, T feet; the rest says which parts an animal has
  const KINDS = {
    cat: { name: "Kitten", tail: "cat", ears: "point", stripes: 1 },
    shadow: { name: "Shadow", tail: "cat", ears: "point", pupil: 1, ink: { O: "#4a4468", o: "#6b6390", W: "#5d5680", K: "#8f88b5", E: "#ffd84d", N: "#ff93a9", F: "#8a83ad", T: "#8a83ad", mouth: "#e8e4ff" } },
    shiba: { name: "Shiba", tail: "curl", ears: "small", brows: 1, tongue: 1, ink: { O: "#f0b45c", o: "#d8923a", N: "#3a2430" } },
    bunny: { name: "Bunny", tail: "puff", ears: "lop", teeth: 1, ink: { O: "#f4e6ee", o: "#dcc4d4", W: "#ffffff", K: "#6b4a66", A: "#e6cfdd" } },
    panda: { name: "Panda", tail: "", ears: "round", patches: 1, ink: { O: "#f7f5f2", o: "#3d384c", W: "#ffffff", K: "#6a647c", E: "#17131f", A: "#3d384c", D: "#3d384c", F: "#3d384c", T: "#3d384c", N: "#3d384c" } },
    fox: { name: "Fox", tail: "brush", ears: "point", cheeks: 1, ink: { O: "#f2703a", o: "#c94f24", N: "#2b1a3a", F: "#5a2c26", T: "#5a2c26", A: "#a83f22" } },
    penguin: { name: "Penguin", tail: "", ears: "", mask: 1, beak: 1, ink: { O: "#4c62a8", o: "#38498a", W: "#ffffff", K: "#93a5e0", F: "#4c62a8", T: "#ffa53a" } },
    chick: { name: "Chick", tail: "", ears: "tuft", beak: 1, ink: { O: "#ffdf5e", o: "#f2bb35", W: "#ffefa6", K: "#8a5a1e", F: "#f2bb35", T: "#ff9a3a" } },
    frog: { name: "Frog", tail: "", ears: "bumps", wide: 1, eyeY: -3, ink: { O: "#7fd66a", o: "#54ab48", W: "#e6f9c8", K: "#235233", F: "#a5e88d", T: "#a5e88d" } },
    axolotl: { name: "Axolotl", tail: "fin", ears: "gills", wide: 1, ink: { O: "#ffb3cd", o: "#f082ab", W: "#ffdce8", K: "#7a3558", F: "#ffdce8", T: "#ffdce8", A: "#e8558c" } } };
  const store = B.store;
  let kind = store.get("pet", "cat");
  if (kind && !KINDS[kind]) kind = "cat";

  // ---------------------------------------------------------------- drawing
  // one picture: {eyes, mouth, tail, up (left, right arm), dy, lie, prop, dx}
  function picture(o, who) {
    const k0 = KINDS[who], ink = Object.assign({}, INK, k0.ink), A = { A: ink.A || ink.O, D: ink.D || ink.O, F: ink.F || ink.W, T: ink.T || ink.W };
    Object.assign(ink, A);
    const px = Array.from({ length: H }, () => Array(W).fill("")), dx = o.dx || 0, dy = o.dy || 0;
    const set = (x, y, c) => { if (x >= 0 && y >= 0 && x < W && y < H) px[y][x] = c; };
    const dot = (x, y, c) => set(x + dx, y + dy, ink[c]);
    const oval = (cx, cy, rx, ry, c) => { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1) dot(x, y, c); };
    const cx = 13.5, hy = o.lie ? 15.5 : 10.5;  // the head
    // tail
    const w = o.tail ? 1 : 0, T = k0.tail;
    if (T === "cat") (w ? [[21, 21], [22, 20], [23, 19], [23, 18], [22, 17]] : [[21, 22], [22, 22], [23, 21], [24, 20], [24, 19]]).forEach(([x, y], n) => { for (const [a, b] of [[0, 0], [1, 0], [0, 1]]) dot(x + a, y + b, n > 3 ? "W" : "o"); });
    else if (T === "brush") { oval(22, 21 - w, 3, 2.4, "O"); oval(24, 18.5 - w, 2.4, 2.8, "O"); oval(24.3, 16.5 - w, 1.5, 1.5, "W"); }
    else if (T === "curl") { oval(21.5, 19 - w, 2.6, 2.6, "O"); oval(21.5, 19 - w, 1.2, 1.2, "W"); }
    else if (T === "puff") oval(20.8, 22 - w, 2, 1.8, "W");
    else if (T === "fin") { oval(22, 21.5 - w, 3.4, 1.8, "O"); oval(23.5, 20 - w, 1.8, 1.8, "o"); }
    // body, white tummy, feet
    if (o.lie) { oval(15, 21.5, 9, 3.4, "O"); oval(9, 23.4, 2.4, 1.4, "T"); oval(17, 23.4, 2.4, 1.4, "T"); } else {
      oval(cx, 20.5, 6, 4.2, "O"); oval(cx, 21, 3, 3.1, "W");
      oval(cx - 3.5, 23.6 - (o.step === 1 ? 1 : 0), 2, 1.2, "T"); oval(cx + 3.5, 23.6 - (o.step === 2 ? 1 : 0), 2, 1.2, "T");
    }
    // ears, or what this animal has there
    const R = k0.ears;
    for (const q of [-1, 1]) {
      if (R === "point" || R === "small") for (let k = R === "small" ? 1 : 0; k < 6; k++) for (let j = 0; j <= k; j++) dot(Math.round(cx + q * (8.5 - j)), Math.round(hy - 9 + k), k > 2 && j > 0 && j < k ? "P" : k < 3 ? "A" : "O");
      else if (R === "round") oval(cx + q * 7.5, hy - 6, 3, 2.8, "A");
      else if (R === "bumps") oval(cx + q * 5.5, hy - 5, 4, 3.6, "O");
      else if (R === "gills") for (const [y, l] of [[-5, 3], [-1, 4], [3, 3]]) for (let j = 0; j < l; j++) { dot(Math.round(cx + q * (9 + j)), Math.round(hy + y - j / 2), "A"); dot(Math.round(cx + q * (9 + j)), Math.round(hy + y + 1 - j / 2), "o"); }
    }
    if (R === "tuft") for (const [x, y] of [[13, -9], [14, -9], [12, -10], [15, -10], [13, -8], [14, -8]]) dot(x, Math.round(hy + y), "o");
    // head, markings, light muzzle
    oval(cx, hy, 10.4, 7.6, "O");
    if (k0.stripes) for (const x of [11, 13, 14, 16]) { dot(x, (hy - 7.5) | 0, "o"); dot(x, (hy - 6.5) | 0, "o"); }
    if (k0.mask) { oval(cx - 4.7, hy + 0.5, 4.6, 5, "W"); oval(cx + 4.7, hy + 0.5, 4.6, 5, "W"); oval(cx, hy + 3.5, 7, 3.6, "W"); }
    if (k0.cheeks) { oval(cx - 6, hy + 4, 4, 2.8, "W"); oval(cx + 6, hy + 4, 4, 2.8, "W"); }
    if (k0.patches) { oval(cx - 5.2, hy + 0.3, 4, 3.9, "o"); oval(cx + 5.2, hy + 0.3, 4, 3.9, "o"); }
    if (k0.brows) for (const x of [8, 18]) { dot(x, Math.round(hy) - 5, "W"); dot(x + 1, Math.round(hy) - 5, "W"); }
    oval(cx, hy + 4.4, k0.wide ? 6 : 4.6, 2.9, "W");
    if (R === "lop") for (const q of [-1, 1]) { oval(cx + q * 9, hy - 3.5, 2.6, 3.2, "A"); oval(cx + q * 10.6, hy + 2, 2.3, 5.6, "A"); oval(cx + q * 10.6, hy + 3, 1.1, 3.4, "P"); }
    const f = o.look || 0, yy0 = Math.round(hy), y = yy0;
    // eyes: big and shiny, or shut in a few ways
    const e = y + (k0.eyeY || 0), line = k0.patches ? "W" : "E";
    for (const x of [6, 17]) {
      if (o.eyes === "shut") for (let k = 0; k < 5; k++) dot(x + k, e + (k % 4 ? 2 : 1), line);
      else if (o.eyes === "happy") for (let k = 0; k < 5; k++) dot(x + k, e + (k === 2 ? 0 : k % 4 ? 1 : 2) - 1, line);
      else {
        const big = o.eyes === "wide" ? 1 : 0;
        for (let r = -2 - big; r <= 2; r++) for (let k = 0; k < 5; k++) if (!((r === -2 - big || r === 2) && (k === 0 || k === 4))) dot(x + k, e + r, "E");
        if (k0.pupil) for (let r = -1 - big; r <= 1; r++) { dot(x + 2 + f, e + r, "x"); dot(x + 3, e + r, "x"); }
        dot(x + 1 + f, e - 1 - big, "S"); dot(x + 2 + f, e - 1 - big, "S"); dot(x + 1 + f, e - big, "S"); dot(x + 2 + f, e - big, "S"); dot(x + 3, e + 1, "B");
      }
    }
    for (const x of [4, 5, 22, 23]) dot(x, y + 3, "P");  // blush
    if (k0.beak) {
      for (let x = 12; x < 16; x++) dot(x, y + 2, "Q");
      if (o.mouth === "open") { dot(13, y + 3, "R"); dot(14, y + 3, "R"); dot(13, y + 4, "q"); dot(14, y + 4, "q"); } else { dot(13, y + 3, "q"); dot(14, y + 3, "q"); }
    } else {
      if (!k0.wide) { dot(13, y + 2, "N"); dot(14, y + 2, "N"); }
      if (o.mouth === "open") { for (let k = 12; k < 16; k++) dot(k, y + 4, "R"); dot(13, y + 5, "p"); dot(14, y + 5, "p"); }
      else if (k0.wide) for (const [a, b] of [[10, 2], [11, 3], [12, 4], [13, 4], [14, 4], [15, 4], [16, 3], [17, 2]]) dot(a, y + b, "mouth");
      else {
        for (const [a, b] of [[11, 3], [12, 4], [13, 3], [14, 3], [15, 4], [16, 3]]) dot(a, y + b, "mouth");  // a cat smile
        if (k0.tongue) for (const [a, b] of [[13, 4], [14, 4], [13, 5], [14, 5]]) dot(a, y + b, "R");
        if (k0.teeth) for (const [a, b] of [[13, 4], [14, 4]]) dot(a, y + b, "S");
      }
    }
    // arms: up beside the head, at the mouth, or down on the tummy
    const arm = (s, how) => {
      if (how === "up") { oval(cx + s * 9.5, 15.5, 1.6, 2.6, "D"); oval(cx + s * 10.5, 13, 1.7, 1.6, "F"); } else if (how === "mouth") oval(cx + s * 3, hy + 5, 2, 1.7, "F");
      else if (how === "out") { oval(cx + s * 7, 19, 2.4, 1.4, "D"); oval(cx + s * 9, 19.3, 1.5, 1.4, "F"); } else if (!o.lie) oval(cx + s * 4.6, 19.2, 1.4, 1.8, "F");
    };
    const arms = o.arms || [];
    // a dark line around the kitten, then what is in front of it
    const outline = () => { const c = px.map((r) => r.slice()); for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) if (!c[j][i] && [[0, 1], [1, 0], [0, -1], [-1, 0]].some(([a, b]) => c[j + b] && c[j + b][i + a])) px[j][i] = ink.K; };
    arm(-1, arms[0]); arm(1, arms[1]);
    outline();
    const art = (rows, x, yy) => rows.forEach((r, j) => [...r].forEach((c, i) => { if (c !== ".") set(x + i, yy + j, INK[c]); }));
    if (o.laptop) {  // its back to us, with a heart on the lid; the paws show on both sides
      art(["KKKKKKKKKKKKKK", "KLLLLLLLLLLLLK", "KLLLLRLRLLLLLK", "KLLLLRRRLLLLLK", "KLLLLLRLLLLLLK", "KKKKKKKKKKKKKK"].map((r) => r), 7, 20);
      const [a, b] = o.laptop === 1 ? [18, 19] : [19, 18];
      for (const [x, y] of [[4, a], [20, b]]) for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) if (r || c % 3) set(x + c, y + r, r && c % 3 ? ink.F : ink.K);
    }
    if (o.prop) art(...o.prop);
    return px;
  }
  const HEART = ["R.R", "RRR", ".R."], BIG = ["RR.RR", "RpRRR", "RRRRR", ".RRR.", "..R.."], NOTE = ["..GG", "..G.", "GGG.", "GGG."], BANG = ["YY", "YY", "YY", "..", "YY"], ZED = ["BBB", "..B", ".B.", "BBB"], z = ["bb", "b.", "bb"];
  const YARN = ["..bbb.", ".bBBBb", "bBbBBb", "bBBbBb", ".bbbb."], CUP = [".S.S...", "KKKKK..", "KBRBKKK", "KBBBK.K", "KBBBKK.", ".KKK..."], FLY = [["Y...Y", "YYKYY", "Y.K.Y"], [".Y.Y.", "..K..", ".YKY."]];
  const POSES = {  // two pictures each; [the pictures, seconds for both (0 = still)]
    sit: [[{}, {}], 0], blink: [[{ eyes: "shut" }, {}], 1.2], wag: [[{}, { tail: 1 }], 0.8],
    sleep: [[{ lie: 1, eyes: "shut", prop: [ZED, 26, 6] }, { lie: 1, eyes: "shut", prop: [z, 27, 11] }], 2.4],
    nap: [[{ lie: 1, eyes: "shut" }, { lie: 1, eyes: "shut" }], 0],
    walk: [[{ step: 1, tail: 1 }, { step: 2, dy: -1 }], 0.4], wash: [[{ eyes: "shut", arms: [0, "mouth"] }, { eyes: "shut", arms: [0, "out"], tail: 1 }], 0.6],
    yarn: [[{ look: 1, arms: [0, "out"], prop: [YARN, 24, 20] }, { look: 1, tail: 1, prop: [YARN, 24, 17] }], 0.5],
    butterfly: [[{ look: 1, prop: [FLY[0], 24, 2] }, { look: 1, arms: [0, "up"], prop: [FLY[1], 25, 5] }], 0.6],
    dance: [[{ eyes: "happy", dx: -1, arms: ["up", 0], prop: [NOTE, 25, 3] }, { eyes: "happy", dx: 1, arms: [0, "up"], tail: 1, prop: [NOTE, 0, 5] }], 0.7],
    yawn: [[{ eyes: "shut", mouth: "open" }, { eyes: "shut", mouth: "open", dy: 1 }], 1.4],
    work: [[{ laptop: 1 }, { laptop: 2, tail: 1 }], 0.5], sip: [[{ eyes: "happy", arms: [0, "mouth"], prop: [CUP, 15, 15] }, { eyes: "happy", arms: [0, "mouth"], prop: [CUP, 15, 14] }], 1.4],
    ask: [[{ eyes: "wide", mouth: "open", arms: [0, "up"], prop: [BANG, 27, 1] }, { eyes: "wide", mouth: "open", arms: [0, "out"], tail: 1, prop: [BANG, 27, 1] }], 0.7],
    done: [[{ eyes: "happy", mouth: "open", arms: ["up", "up"], dy: 0 }, { eyes: "happy", mouth: "open", arms: ["up", "up"], tail: 1, prop: [HEART, 26, 2] }], 0.8],
    proud: [[{ eyes: "happy" }, { eyes: "happy" }], 0], love: [[{ eyes: "happy", prop: [HEART, 26, 4] }, { eyes: "happy", tail: 1, prop: [BIG, 25, 1] }], 0.7] };
  const names = Object.keys(POSES), sheet = document.createElement("canvas"), i = cat.firstChild, label = cat.lastChild;
  sheet.width = W * 2; sheet.height = H * names.length;
  const g = sheet.getContext("2d");
  const paint = (g, o, who, left, top) => picture(o, who).forEach((r, y) => r.forEach((c, x) => { if (c) { g.fillStyle = c; g.fillRect(left + x, top + y, 1, 1); } }));
  function dress() {
    if (!kind) return;
    g.clearRect(0, 0, sheet.width, sheet.height);
    names.forEach((n, row) => POSES[n][0].forEach((o, col) => paint(g, o, kind, col * W, row * H)));
    i.style.backgroundImage = `url(${sheet.toDataURL()})`;
  }
  dress();
  i.style.backgroundSize = `200% ${names.length * 100}%`;

  // ---------------------------------------------------------------- behaviour
  let act = "", until = 0, timer = 0, was = "", touched = Date.now(), trick = 0, walked = 0, beat = 0;
  const claude = () => (state.laptopOnline && state.laptop && state.laptop.pet) || null;
  const music = () => { const m = state.laptopOnline && state.laptop && state.laptop.media; return !!m && m.status === "Playing"; };
  const long = (s) => (s < 60 ? "" : s < 3600 ? ` ${Math.floor(s / 60)} min` : ` ${Math.floor(s / 3600)} h`);
  const ambient = () => app.classList.contains("ambient"), tucked = () => app.classList.contains("playing");
  const roomy = () => !ambient() && !tucked() && (B.screen() === 0 || (B.screen() === 1 && innerWidth > innerHeight));  // somewhere to stroll
  function pose(name) {
    if (act === name) return;
    act = name;
    const secs = POSES[name][1];
    i.style.backgroundPositionY = `${(names.indexOf(name) / (names.length - 1)) * 100}%`;
    clearInterval(beat);  // two pictures by a timer: a CSS animation has the browser look 60 times a second for them
    let second = false;
    i.style.backgroundPositionX = "0%";
    if (secs) beat = setInterval(() => { if (!cat.hidden) i.style.backgroundPositionX = (second = !second) ? "100%" : "0%"; }, secs * 500);
    cat.dataset.act = name;
  }
  const RESTING = { ask: "ask", working: "work", done: "proud" };
  function rest() {  // what it does between acts
    const p = claude();
    pose(p ? RESTING[p.state] : B.night() || Date.now() - touched > 20 * 60000 ? "nap" : "sit");
  }
  function perform(name, ms) {
    clearTimeout(timer);
    pose(name); until = Date.now() + ms;
    timer = setTimeout(() => { until = 0; if (walked && name !== "walk") return stroll(0); rest(); plan(); }, ms);
  }
  function stroll(to) {
    const far = Math.abs(to - walked), ms = Math.max(500, far * 70);
    cat.style.transition = `transform ${ms}ms linear`;
    cat.style.setProperty("--walk", `${-to}vmin`);
    i.style.transform = to < walked ? "none" : "scaleX(-1)";
    walked = to;
    perform("walk", ms);
  }
  function plan() {  // the next small act, half a minute to a minute and a half from now
    clearTimeout(timer);
    timer = setTimeout(() => {
      const p = claude();
      if (cat.hidden || document.hidden || (p && p.state === "ask")) return plan();
      if (p && p.state === "working") return perform(B.pick(["sip", "wag", "yawn"]), 3500);
      if (B.night() || act === "nap") return perform("sleep", 5000);
      if (music()) return perform("dance", 9000);
      const n = B.pick(["blink", "wag", "wash", "yarn", "butterfly", "yawn"].concat(roomy() ? ["walk", "walk"] : []));
      if (n === "walk") return stroll(12 + Math.random() * 26);
      perform(n, n === "blink" ? 1200 : n === "yawn" ? 2800 : 6000);
    }, 30000 + Math.random() * 60000);
  }

  function place() {  // on top of the card of this page, or in its corner
    if (cat.hidden) return;
    const s = B.screen(), spot = ambient() || tucked() ? null : [$("#strip"), $("#c-panel"), $("#s-laptop .media"), null, null][s], r = spot && spot.getBoundingClientRect();
    const inside = s === 2 || (s === 1 && innerHeight > innerWidth);
    cat.classList.toggle("inside", inside);
    label.hidden = s === 2;  // the music card's buttons are there
    const left = !(r && r.width) && !(s === 4 && !ambient());
    cat.classList.toggle("left", left);
    const h = cat.offsetHeight, w = cat.offsetWidth;
    cat.style.right = r && r.width ? `${Math.round(innerWidth - r.right + innerWidth * 0.02)}px` : s === 4 && !ambient() ? "2vmin" : `${innerWidth - w - 14}px`;  // the visualizer has its names on the left
    cat.style.top = r && r.width ? `${Math.round(s === 2 ? r.bottom - h - 6 : inside ? r.top + 8 : r.top - h + 2)}px` : ambient() ? `${innerHeight - h - 12}px` : "2vmin";
  }
  function home() { if (walked) { walked = 0; cat.style.transition = "none"; cat.style.setProperty("--walk", "0vmin"); i.style.transform = "none"; } }
  function show() {
    const p = claude(), now = p ? p.state : "";
    cat.hidden = !kind || !p && (ambient() || tucked() || B.screen() > 2);  // with nothing to tell, it stays off the timer, the visualizer and the screensaver
    const text = p ? { working: `working${long(p.for)}`, ask: "needs you!", done: "all done" }[now] + (p.n > 1 ? ` ×${p.n}` : "") : "";
    if (!roomy()) home();
    if (label.textContent !== text) label.textContent = text;
    if (cat.dataset.state !== now) cat.dataset.state = now;
    if (now !== was) {
      const before = was;
      was = now; touched = Date.now();
      home(); until = 0;
      if (now === "done" && before) perform("done", 6000); else { rest(); plan(); }
    } else if (!until) rest();
    place();
  }

  cat.addEventListener("click", () => {
    const p = claude();
    touched = Date.now();
    if (p && p.state === "ask") { sfx.boop(); return say("Claude is waiting for your answer on the Mac", 3500); }
    const t = ["love", "yarn", "butterfly", "dance"][trick++ % 4];
    if (t === "love" && /cat|shadow/.test(kind)) sfx.purr(); else sfx.giggle();
    if (p && p.state === "working") say(`Claude has been working${long(p.for) || " for a moment"}`, 3500);
    if (p && p.state === "done") { state.laptop.pet = null; was = ""; show(); fetch(C.laptop + "/agent/seen", { method: "POST", body: "{}" }).catch(() => {}); }
    perform(t, 3500);
  });
  document.addEventListener("buddy:stats", show);
  document.addEventListener("buddy:screen", () => { cat.style.visibility = "hidden"; setTimeout(() => { show(); cat.style.visibility = ""; }, 280); });  // once the page stopped sliding
  window.addEventListener("resize", () => [300, 1200].forEach((ms) => setTimeout(place, ms)));  // the bar may wrap a moment later
  let looked = "";
  new MutationObserver(() => { const now = `${ambient()}${tucked()}${B.night()}`; if (now !== looked) { looked = now; show(); } }).observe(app, { attributes: true, attributeFilter: ["class"] });
  setTimeout(() => { show(); plan(); }, 600);
  // Play > Pets
  const page = () => `<p>Who keeps you company? It also shows what Claude is doing on the Mac.</p><div class="grid tiles3">${Object.keys(KINDS).map((k) => `<button data-pet="${k}"${k === kind ? ' class="on"' : ""}><canvas width="${W}" height="${H}"></canvas>${KINDS[k].name}</button>`).join("")}<button data-pet=""${kind ? "" : ' class="on"'}>No pet</button></div>`;
  const drawPage = (el) => el.querySelectorAll("[data-pet] canvas").forEach((c) => paint(c.getContext("2d"), {}, c.parentNode.dataset.pet, 0, 0));
  function choose(k) { kind = k; store.set("pet", k); dress(); touched = Date.now(); show(); if (k) { sfx.giggle(); perform("love", 4000); } }
  window.Pet = { page, drawPage, choose, kinds: Object.keys(KINDS), kind: () => kind, sheet: () => sheet.toDataURL(), perform, stroll, poses: names, act: () => act };
})();
