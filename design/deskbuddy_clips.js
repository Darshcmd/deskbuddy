#!/usr/bin/env node
// deskbuddy's extra animations, as a pack delta. Usage: node design/deskbuddy_clips.js | node laptop/merge_pack.js /dev/stdin
const F = 1 / 12, r = (n) => Math.round(n * 1000) / 1000;
const keys = (dur, fn, every = 1) => {   // one key per `every` steps, repeats dropped, ending at rest
  const out = [];
  for (let i = 0; i * F < dur - 1e-6; i += every) { const v = fn(r(i * F)); if (!out.length || out[out.length - 1][1] !== v) out.push([r(i * F), v]); }
  return out;
};
const cycle = (dur, step, list) => { const o = []; for (let i = 0; i * step < dur - 1e-6; i++) o.push([r(i * step), list[i % list.length]]); return o; };
const both = (frame) => ({ eyeL: { frame }, eyeR: { frame } });
const rise = (frame, x, y, t0, dur = 1.2, h = 34) => ({ frame: [[0, frame]], x: [[0, x]],
  y: keys(t0 + dur, (t) => (t < t0 ? y : Math.round(y - h * (t - t0) / dur)), 2),
  opacity: [[0, 0], [r(t0 + 0.001), 1], [r(t0 + dur * 0.7), 0.6], [r(t0 + dur), 0]] });
const fall = (frame, x, t0, dur = 1.6) => ({ frame: [[0, frame]], x: keys(t0 + dur, (t) => x + Math.round(4 * Math.sin(t * 6)), 2),
  y: keys(t0 + dur, (t) => (t < t0 ? 12 : Math.round(12 + 120 * (t - t0) / dur)), 2), opacity: [[0, 0], [r(t0 + 0.001), 1], [r(t0 + dur), 0]] });
const sin = Math.sin, PI = Math.PI, R = Math.round;
const clips = {
  dance: { dur: 3.2, tracks: { head: { x: keys(3.2, (t) => (t > 3 ? 0 : R(9 * sin(t * 2 * PI / 0.8)))), y: keys(3.2, (t) => (t > 3 ? 0 : -R(6 * Math.abs(sin(t * 2 * PI / 0.8))))) },
    ...both([[0, "happy"]]), mouth: { frame: cycle(3.2, 0.4, ["grin", "o"]) }, blush: { opacity: [[0, 1]] },
    fx1: rise("clef", 104, 96, 0), fx2: rise("note", 226, 92, 0.6), fx3: rise("clef", 236, 100, 1.6) }, events: [[0, "sfx:giggle"]] },
  bounce: { dur: 1.9, tracks: { head: { y: keys(1.9, (t) => { const k = t < 0.8 ? [t / 0.8, 16, 10] : t < 1.4 ? [(t - 0.8) / 0.6, 10, 5] : [(t - 1.4) / 0.5, 5, 0]; return R(k[2] - 4 * k[1] * k[0] * (1 - k[0])); }) },
    ...both([[0, "wide"], [0.4, "happy"]]), mouth: { frame: [[0, "o"], [0.4, "grin"]] } }, events: [[0, "sfx:boop"], [0.8, "sfx:boop"]] },
  starStruck: { dur: 2.4, tracks: { ...both(cycle(2.4, 0.25, ["star", "star2"])), mouth: { frame: [[0, "o"], [0.8, "grin"]] }, blush: { opacity: [[0, 1]] },
    fx1: rise("star", 100, 80, 0), fx2: rise("star", 232, 72, 0.4), fx3: rise("star", 168, 40, 0.9, 1.2, 22) }, events: [[0, "sfx:done"]] },
  peekaboo: { dur: 2.8, tracks: { head: { y: [[0, 0], [0.4, 12], [0.5, 34], [0.58, 60], [0.67, 90], [1.3, 60], [1.4, 48], [1.9, 20], [2, -6], [2.1, -3], [2.2, 0]] },
    ...both([[0, "shut"], [1.3, "suspicious"], [1.9, "wide"], [2.2, "happy"]]), mouth: { frame: [[0, "neutral"], [1.9, "o"], [2.2, "grin"]] } }, events: [[1.9, "sfx:giggle"]] },
  glitchOut: { dur: 1.3, tracks: { head: { x: keys(1.1, (t) => [0, -7, 5, 0, 9, -4, 2][R(t * 12) % 7]) .concat([[1.1, 0]]) },
    ...both(cycle(1.1, 0.17, ["glitch", "open", "glitch", "wide"]).concat([[1.1, "open"]])), mouth: { frame: cycle(1.1, 0.25, ["flat", "dizzy"]).concat([[1.1, "hmm"]]) } }, events: [[0, "sfx:dizzy"]] },
  float: { dur: 4, tracks: { head: { y: keys(4, (t) => Math.max(-6, R(-8 * sin(t * PI / 4) + 3 * sin(t * PI))), 2), x: keys(4, (t) => R(4 * sin(t * PI / 2)), 3) },
    ...both([[0, "happy"]]), mouth: { frame: [[0, "small"]] }, fx1: rise("bubble", 110, 116, 0.2, 2.4, 70), fx2: rise("bubble", 224, 120, 0.9, 2.4, 80) }, events: [] },
  sparkle: { dur: 2.4, tracks: { ...both([[0, "happy"]]), mouth: { frame: [[0, "happy"]] }, blush: { opacity: [[0, 1]] },
    fx1: fall("petal", 104, 0), fx2: fall("petal", 230, 0.4), fx3: fall("petal", 196, 0.7) }, events: [[0, "sfx:whistle"]] },
  hiccup: { dur: 2.4, tracks: { head: { y: [[0, -5], [0.08, -3], [0.17, 0], [0.9, -5], [0.98, -3], [1.07, 0], [1.7, -6], [1.78, -4], [1.87, 0]] },
    ...both([[0, "wide"], [0.3, "open"], [0.9, "wide"], [1.2, "worried"], [1.7, "wide"], [2, "happy"]]), mouth: { frame: [[0, "o"], [0.3, "flat"], [0.9, "o"], [1.2, "worried"], [1.7, "o"], [2, "grin"]] },
    fx1: rise("bubble", 188, 92, 1.7, 0.6, 24) }, events: [[0, "sfx:boop"], [0.9, "sfx:boop"], [1.7, "sfx:boop"]] },
  disco: { dur: 3.2, tracks: { head: { y: keys(3.2, (t) => (R(t * 12) % 5 < 2 ? -4 : 0)) }, ...both(cycle(3, 0.4, ["star", "heart", "star2", "heart2"]).concat([[3, "happy"]])),
    mouth: { frame: [[0, "grin"]] }, fx1: fall("bolt", 98, 0), fx2: fall("star", 238, 0.5), fx3: fall("clef", 214, 1.2) }, events: [[0, "sfx:done"]] },
  tiltHead: { dur: 2.2, tracks: { eyeL: { frame: [[0, "open"]], y: [[0, 3], [0.08, 6], [1.1, -3], [1.18, -6], [2, 0]] }, eyeR: { frame: [[0, "open"]], y: [[0, -3], [0.08, -6], [1.1, 3], [1.18, 6], [2, 0]] },
    mouth: { frame: [[0, "hmm"]], x: [[0, -3], [1.1, 3], [2, 0]] } }, events: [] },
  castOut: { dur: 1.4, tracks: { head: { x: [[0, -6], [0.17, -10], [0.33, 10], [0.42, 40], [0.5, 90], [0.58, 160], [0.67, 260]], y: [[0, 2], [0.33, -2]] },
    ...both([[0, "focus"], [0.33, "happy"]]), mouth: { frame: [[0, "flat"], [0.33, "grin"]] }, fx1: { frame: [[0, "screen"]], x: [[0, 250]], y: [[0, 70]], opacity: [[0, 1], [0.7, 0]] } }, events: [[0.33, "sfx:whistle"]] },
  castIn: { dur: 1.5, tracks: { head: { x: [[0, 260], [0.08, 160], [0.17, 90], [0.25, 40], [0.33, -8], [0.42, -4], [0.5, 0]], y: [[0.5, -4], [0.58, -6], [0.67, -3], [0.75, 0]] },
    ...both([[0, "wide"], [0.5, "happy"]]), mouth: { frame: [[0, "o"], [0.5, "grin"]] } }, events: [[0.5, "sfx:giggle"]] },
};
const more = require("./more_clips.js")({ keys, cycle, both, rise, fall, R, sin, PI });
Object.assign(clips, more.clips);
const sprites = { fx: { keys: { "#": "main", "+": "light", "*": "hi", p: "pink", ...more.keys }, anchor: [5, 5], glow: 0.5, frames: { ...more.fx,
  star: ["....#....", "....#....", "...###...", "#########", ".#######.", "..#####..", "..##.##..", ".##...##."],
  clef: ["..#######", "..#######", "..#.....#", "..#.....#", "..#.....#", "###...###", "###...###", ".#.....#."],
  note: ["....##.", "....###", "....#.#", "....#..", ".####..", "#####..", ".###..."],
  bubble: ["..+++..", ".+...+.", "+.*...+", "+.....+", "+.....+", ".+...+.", "..+++.."],
  petal: [".pp.pp.", "ppppppp", "pp***pp", ".p***p.", "pp***pp", "ppppppp", ".pp.pp."],
  bolt: ["....###", "...###.", "..###..", ".######", "...###.", "..###..", ".##....", "##....."],
  screen: ["##################", "#++++++++++++++++#", "#+*++++++++++++++#", "#++++++++++++++++#", "#++++++++++++++++#", "#++++++++++++++++#", "#++++++++++++++++#", "##################", "........##........", ".....########....."],
} }, prop: { keys: more.keys, anchor: [48, 48], glow: 0, frames: more.props } };
const rigAdd = ["fx1", "fx2", "fx3", "fx4", "fx5"].map((id, i) => ({ id, sprite: "fx", at: [0, 0], hidden: true, after: ["p3", "fx1", "fx2", "fx3", "fx4"][i] }))
  .concat({ id: "prop", sprite: "prop", parent: "head", at: [0, 0], hidden: true, after: "faceTop" });
const old = require("../phone/www/pack.json").personality.idle, fresh = { dance: 2, bounce: 2, starStruck: 1, peekaboo: 2, glitchOut: 1, float: 2, sparkle: 2, hiccup: 1, disco: 1, tiltHead: 3,
  laugh: 1, kiss: 1, sing: 2, moonwalk: 1, swing: 2, coolShades: 1, lightbulb: 1, question: 1, sipTea: 1, eatCookie: 1, robot: 1, gaming: 1, reading: 1, twirl: 1, detective: 1 };
const idle = old.filter((i) => !(i.clip in fresh)).concat(Object.entries(fresh).map(([clip, weight]) => ({ clip, weight })));
process.stdout.write(JSON.stringify({ format: "chip-pack/2", palette: Object.fromEntries(Object.entries(more.palette).map(([k, v]) => [k, { fixed: v }])), moods: more.moods, rigAdd, sprites, clips, personality: { idle },
  reactions: { tap: ["hop", "bounce", "sparkle"], doubleTap: ["hearts", "starStruck"], triple: ["dance", "disco"], castOut: "castOut", castIn: "castIn" } }));
