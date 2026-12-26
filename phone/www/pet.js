// The pet: a kitten that lives on the tablet. It types while Claude Code works on the Mac, waves when Claude needs you and cheers
// when it is done. The rest of the time it naps, strolls, plays and dances to your music. No care needed.
// Two small pictures per pose, drawn once; between its little acts nothing moves at all, and it never asks the Mac for anything itself.
(() => {
  "use strict";
  const B = window.Buddy, $ = (s) => document.querySelector(s), app = $("#app"), cat = $("#pet"), { sfx, say, state, C } = B;
  const W = 30, H = 26, INK = { O: "#ffab6b", o: "#ee8547", W: "#fff4e4", K: "#4a2331", E: "#2b1a3a", S: "#ffffff", P: "#ff93a9", p: "#ffc0c9", N: "#e8607c",
    L: "#a9c9da", l: "#6f95aa", G: "#5dffa8", R: "#ff5d7e", Y: "#ffd84d", B: "#7cc8ff", b: "#4c8fd0" };

  // ---------------------------------------------------------------- drawing
  // one picture: {eyes, mouth, tail, up (left, right arm), dy, lie, prop, dx}
  function picture(o) {
    const px = Array.from({ length: H }, () => Array(W).fill("")), dx = o.dx || 0, dy = o.dy || 0;
    const set = (x, y, c) => { if (x >= 0 && y >= 0 && x < W && y < H) px[y][x] = c; };
    const dot = (x, y, c) => set(x + dx, y + dy, c);
    const oval = (cx, cy, rx, ry, c) => { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1) dot(x, y, c); };
    const cx = 13.5, hy = o.lie ? 15.5 : 10.5;  // the head
    // tail
    (o.tail ? [[21, 21], [22, 20], [23, 19], [23, 18], [22, 17]] : [[21, 22], [22, 22], [23, 21], [24, 20], [24, 19]]).forEach(([x, y], i) => { for (const [a, b] of [[0, 0], [1, 0], [0, 1]]) dot(x + a, y + b, i > 3 ? "W" : "o"); });
    // body, white tummy, feet
    if (o.lie) { oval(15, 21.5, 9, 3.4, "O"); oval(9, 23.4, 2.4, 1.4, "W"); oval(17, 23.4, 2.4, 1.4, "W"); } else {
      oval(cx, 20.5, 6, 4.2, "O"); oval(cx, 21, 3, 3.1, "W");
      oval(cx - 3.5, 23.6 - (o.step === 1 ? 1 : 0), 2, 1.2, "W"); oval(cx + 3.5, 23.6 - (o.step === 2 ? 1 : 0), 2, 1.2, "W");
    }
    // ears
    for (const s of [-1, 1]) for (let k = 0; k < 6; k++) for (let j = 0; j <= k; j++) dot(Math.round(cx + s * (8.5 - j * 1)), Math.round(hy - 9 + k), k > 2 && j > 0 && j < k ? "P" : "O");
    // head, stripes, white muzzle
    oval(cx, hy, 10.4, 7.6, "O");
    for (const x of [11, 13, 14, 16]) { dot(x, hy - 7.5 | 0, "o"); dot(x, (hy - 6.5) | 0, "o"); }
    oval(cx, hy + 4.4, 4.6, 2.9, "W");
    const y = Math.round(hy), f = o.look || 0;
    // eyes: big and shiny, or shut in a few ways
    for (const x of [6, 17]) {
      if (o.eyes === "shut") for (let k = 0; k < 5; k++) dot(x + k, y + (k % 4 ? 2 : 1), "E");
      else if (o.eyes === "happy") for (let k = 0; k < 5; k++) dot(x + k, y + (k === 2 ? 0 : k % 4 ? 1 : 2) - 1, "E");
      else {
        const big = o.eyes === "wide" ? 1 : 0;
        for (let r = -2 - big; r <= 2; r++) for (let k = 0; k < 5; k++) if (!((r === -2 - big || r === 2) && (k === 0 || k === 4))) dot(x + k, y + r, "E");
        dot(x + 1 + f, y - 1 - big, "S"); dot(x + 2 + f, y - 1 - big, "S"); dot(x + 1 + f, y - big, "S"); dot(x + 2 + f, y - big, "S"); dot(x + 3, y + 1, "B");
      }
    }
    for (const x of [4, 5, 22, 23]) dot(x, y + 3, "P");  // blush
    dot(13, y + 2, "N"); dot(14, y + 2, "N");
    if (o.mouth === "open") { for (let k = 12; k < 16; k++) dot(k, y + 4, "R"); dot(13, y + 5, "p"); dot(14, y + 5, "p"); } else for (const [a, b] of [[11, 3], [12, 4], [13, 3], [14, 3], [15, 4], [16, 3]]) dot(a, y + b, "K");  // a cat smile
    // arms: up beside the head, at the mouth, or down on the tummy
    const arm = (s, how) => {
      if (how === "up") { oval(cx + s * 9.5, 15.5, 1.6, 2.6, "O"); oval(cx + s * 10.5, 13, 1.7, 1.6, "W"); } else if (how === "mouth") oval(cx + s * 3, hy + 5, 2, 1.7, "W");
      else if (how === "out") { oval(cx + s * 7, 19, 2.4, 1.4, "O"); oval(cx + s * 9, 19.3, 1.5, 1.4, "W"); } else if (!o.lie) oval(cx + s * 4.6, 19.2, 1.4, 1.8, "W");
    };
    const arms = o.arms || [];
    // a dark line around the kitten, then what is in front of it
    const outline = () => { const c = px.map((r) => r.slice()); for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) if (!c[j][i] && [[0, 1], [1, 0], [0, -1], [-1, 0]].some(([a, b]) => c[j + b] && c[j + b][i + a])) px[j][i] = "K"; };
    arm(-1, arms[0]); arm(1, arms[1]);
    outline();
    const art = (rows, x, yy) => rows.forEach((r, j) => [...r].forEach((c, i) => { if (c !== ".") set(x + i, yy + j, c); }));
    if (o.laptop) {  // its back to us, with a heart on the lid; the paws show on both sides
      art(["KKKKKKKKKKKKKK", "KLLLLLLLLLLLLK", "KLLLLRLRLLLLLK", "KLLLLRRRLLLLLK", "KLLLLLRLLLLLLK", "KKKKKKKKKKKKKK"].map((r) => r), 7, 20);
      const [a, b] = o.laptop === 1 ? [18, 19] : [19, 18];
      art([".KK.", "KWWK", "KWWK"], 4, a); art([".KK.", "KWWK", "KWWK"], 20, b);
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
  names.forEach((n, row) => POSES[n][0].forEach((o, col) => picture(o).forEach((r, y) => r.forEach((c, x) => { if (c) { g.fillStyle = INK[c]; g.fillRect(col * W + x, row * H + y, 1, 1); } }))));
  i.style.backgroundImage = `url(${sheet.toDataURL()})`;
  i.style.backgroundSize = `200% ${names.length * 100}%`;

  // ---------------------------------------------------------------- behaviour
  let act = "", until = 0, timer = 0, was = "", touched = Date.now(), trick = 0, walked = 0;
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
    i.style.animation = secs ? `pet ${secs}s steps(2) infinite` : "none";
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
    const h = cat.offsetHeight, w = i.offsetWidth;
    cat.style.right = r && r.width ? `${Math.round(innerWidth - r.right + innerWidth * 0.02)}px` : `${innerWidth - w - 14}px`;
    cat.style.top = r && r.width ? `${Math.round(inside ? r.top + 8 : r.top - h + 2)}px` : ambient() ? `${innerHeight - h - 12}px` : "2vmin";
  }
  function home() { if (walked) { walked = 0; cat.style.transition = "none"; cat.style.setProperty("--walk", "0vmin"); i.style.transform = "none"; } }
  function show() {
    const p = claude(), now = p ? p.state : "";
    cat.hidden = !p && (ambient() || tucked() || B.screen() > 2);  // with nothing to tell, it stays off the timer, the visualizer and the screensaver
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
    if (t === "love") sfx.purr(); else sfx.giggle();
    if (p && p.state === "working") say(`Claude has been working${long(p.for) || " for a moment"}`, 3500);
    if (p && p.state === "done") { state.laptop.pet = null; was = ""; show(); fetch(C.laptop + "/agent/seen", { method: "POST", body: "{}" }).catch(() => {}); }
    perform(t, 3500);
  });
  document.addEventListener("buddy:stats", show);
  document.addEventListener("buddy:screen", () => { cat.style.visibility = "hidden"; setTimeout(() => { show(); cat.style.visibility = ""; }, 280); });  // once the page stopped sliding
  window.addEventListener("resize", () => setTimeout(place, 300));
  let looked = "";
  new MutationObserver(() => { const now = `${ambient()}${tucked()}${B.night()}`; if (now !== looked) { looked = now; show(); } }).observe(app, { attributes: true, attributeFilter: ["class"] });
  setTimeout(() => { show(); plan(); }, 600);
  window.Pet = { perform, stroll, poses: names, act: () => act };
})();
