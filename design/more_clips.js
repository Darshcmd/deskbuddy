// The second batch: props worn on the head, more particles, more clips and more emotions. Used by deskbuddy_clips.js.
module.exports = ({ keys, cycle, both, rise, fall, R, sin, PI }) => {
  const r3 = (n) => Math.round(n * 1000) / 1000;
  const eyes = (list) => both(list), mouth = (list) => ({ mouth: { frame: list } }), blush = { blush: { opacity: [[0, 1]] } };
  const wear = (frame, from = 0, to = 99, y = [[0, 0]]) => ({ prop: { frame: [[0, frame]], y, opacity: [[0, from ? 0 : 1], ...(from ? [[from, 1]] : []), ...(to < 99 ? [[to, 0]] : [])] } });
  const drop = (from, h = 40) => [[0, -h], [r3(from), -h], [r3(from + 0.08), R(-h * 0.7)], [r3(from + 0.17), R(-h * 0.35)], [r3(from + 0.25), 3], [r3(from + 0.33), 0]];
  const sway = (dur, amp, per) => keys(dur, (t) => (t > dur - 0.2 ? 0 : R(amp * sin(t * 2 * PI / per))));
  const hops = (dur, amp, per) => keys(dur, (t) => (t > dur - 0.2 ? 0 : -R(amp * Math.abs(sin(t * PI / per)))));
  const buzz = (dur, amp) => keys(dur, (t) => (t > dur - 0.15 ? 0 : (R(t * 12) % 2 ? amp : -amp)));
  const breathe = (dur, amp, per) => keys(dur, (t) => (t > dur - 0.2 ? 0 : R(amp * (1 - Math.cos(t * 2 * PI / per)) / 2)), 2);
  // food comes up to the mouth and shrinks bite by bite
  const eat = (a, b, c) => ({ dur: 3.2, tracks: { ...eyes([[0, "wide"], [0.7, "happy"]]), ...mouth([[0, "o"], [0.6, "grin"], [0.8, "flat"], [1, "o"], [1.2, "flat"], [1.5, "o"], [1.7, "flat"], [2, "o"], [2.2, "flat"], [2.5, "happy"]]),
    ...blush, head: { y: keys(3.2, (t) => (t > 0.6 && t < 2.5 && R(t * 6) % 2 ? 2 : 0)) },
    fx4: { frame: [[0, a], [0.8, b], [1.5, c]], x: [[0, 160]], y: [[0, 124], [0.08, 118], [0.17, 112], [0.25, 106], [0.33, 102]], opacity: [[0, 1], [2.2, 0]] },
    fx1: rise("crumb", 150, 104, 0.8, 0.5, -16), fx2: rise("crumb", 186, 104, 1.5, 0.5, -16) }, events: [[0.8, "sfx:munch"], [1.5, "sfx:munch"], [2.2, "sfx:munch"]] });
  const tears = { fx1: fall("tear", 134, 0, 1), fx2: fall("tear", 200, 0.3, 1) };
  for (const k of ["fx1", "fx2"]) { const t0 = k === "fx1" ? 0 : 0.3; tears[k] = { frame: [[0, "tear"]], x: [[0, k === "fx1" ? 134 : 200]], y: keys(3, (t) => 82 + (R(((t + t0) % 1) * 12) / 12) * 34), opacity: [[0, 1], [2.8, 0]] }; }
  const pour = (frame, n = 3, dur = 3) => Object.fromEntries([0, 1, 2, 3, 4].slice(0, n).map((i) => ["fx" + (i + 1), {
    frame: [[0, frame]], x: [[0, [98, 236, 122, 214, 168][i]]], y: keys(dur, (t) => 24 + (((t * 60 + i * 37) % 100) | 0), 1), opacity: [[0, 1], [dur - 0.2, 0]] }]));
  const drift = (frame, n = 4, dur = 4) => Object.fromEntries([0, 1, 2, 3, 4].slice(0, n).map((i) => ["fx" + (i + 1), {
    frame: [[0, frame]], x: keys(dur, (t) => [100, 234, 126, 210, 168][i] + R(6 * sin(t * 2 + i)), 2), y: keys(dur, (t) => 22 + (((t * 26 + i * 29) % 100) | 0), 2), opacity: [[0, 1], [dur - 0.2, 0]] }]));
  const confetti = (dur) => Object.fromEntries([1, 2, 3, 4, 5].map((n) => ["fx" + n, { frame: cycle(dur, 0.25, [["confA", "confB"], ["confB", "confC"], ["confC", "confA"], ["confA", "confC"], ["confB", "confA"]][n - 1]),
    x: keys(dur, (t) => [100, 232, 124, 212, 168][n - 1] + R(5 * sin(t * 5 + n)), 2), y: keys(dur, (t) => 20 + (((t * 50 + n * 23) % 100) | 0), 1), opacity: [[0, 1], [dur - 0.3, 0]] }]));

  const clips = {
    // happy
    laugh: { dur: 2.4, tracks: { head: { y: hops(2.4, 4, 0.33) }, ...eyes([[0, "happy"]]), ...mouth(cycle(2.3, 0.17, ["grin", "o"])), ...blush, fx1: rise("tear", 118, 70, 0.6, 0.8, 12), fx2: rise("tear", 214, 70, 1.1, 0.8, 12) }, events: [[0, "sfx:giggle"], [0.8, "sfx:giggle"], [1.6, "sfx:giggle"]] },
    cheer: { dur: 3.2, tracks: { head: { y: hops(3.2, 6, 0.42) }, ...eyes([[0, "happy"]]), ...mouth([[0, "grin"]]), ...blush, ...confetti(3.2) }, events: [[0, "sfx:done"]] },
    kiss: { dur: 2, tracks: { head: { y: [[0, 0], [0.5, 2], [0.7, -3], [1, 0]] }, eyeL: { frame: [[0, "open"], [0.5, "happy"]] }, eyeR: { frame: [[0, "open"]] }, ...mouth([[0, "neutral"], [0.3, "small"], [0.6, "whistle"], [1, "happy"]]), ...blush, fx1: rise("heart", 184, 90, 0.7, 1.2, 46) }, events: [[0.6, "sfx:kiss"]] },
    heartbeat: { dur: 2.6, tracks: { head: { y: keys(2.6, (t) => (t % 0.85 < 0.09 ? -3 : t % 0.85 < 0.18 ? 0 : t % 0.85 < 0.27 ? -2 : 0)) }, ...eyes(cycle(2.55, 0.42, ["heart", "heart2"])), ...mouth([[0, "happy"]]), ...blush, fx1: rise("heart", 100, 96, 0, 1.4, 50), fx2: rise("heart", 234, 92, 0.5, 1.4, 50), fx3: rise("heart", 168, 40, 1, 1.2, 14) }, events: [[0, "sfx:purr"]] },
    sing: { dur: 3.6, tracks: { head: { x: sway(3.6, 5, 1.2) }, ...eyes([[0, "happy"]]), ...mouth(cycle(3.5, 0.3, ["talkA", "o", "talkB", "grin"])), fx1: rise("note", 104, 96, 0, 1.4), fx2: rise("clef", 230, 92, 0.6, 1.4), fx3: rise("note", 236, 98, 1.6, 1.4) }, events: [[0, "sfx:sing"]] },
    headbang: { dur: 2.8, tracks: { head: { y: keys(2.8, (t) => (t > 2.6 ? 0 : [0, 8, 12, 6][R(t * 12) % 4])) }, ...eyes([[0, "shut"], [2.4, "star"]]), ...mouth([[0, "grin"]]), fx1: rise("bolt", 102, 90, 0.2), fx2: rise("bolt", 232, 90, 0.9) }, events: [[0, "sfx:rock"], [1.2, "sfx:rock"]] },
    moonwalk: { dur: 3.4, tracks: { head: { x: keys(3.4, (t) => (t < 1.5 ? R(18 * t / 1.5) : t < 3.1 ? R(18 - 18 * (t - 1.5) / 1.6) : 0)), y: keys(3.4, (t) => (t > 3.1 ? 0 : R(t * 6) % 2 ? -2 : 0)) }, ...eyes([[0, "squint"]]), ...mouth([[0, "hmm"]]), ...wear("fedora"), fx1: rise("note", 100, 92, 0.4), fx2: rise("note", 100, 92, 1.8) }, events: [[0, "sfx:whistle"]] },
    twirl: { dur: 1.8, tracks: { head: { rot: [[0, 0], [0.17, 90], [0.33, 180], [0.5, 270], [0.67, 0], [0.83, 90], [1, 180], [1.17, 270], [1.33, 0]] }, ...eyes([[0, "happy"]]), ...mouth([[0, "grin"]]), fx1: rise("star", 100, 84, 0.2), fx2: rise("star", 234, 84, 0.6) }, events: [[0, "sfx:whistle"]] },
    swing: { dur: 3, tracks: { head: { rot: keys(3, (t) => (t > 2.8 ? 0 : R(12 * sin(t * 2 * PI / 1.4)))) }, ...eyes([[0, "happy"]]), ...mouth([[0, "happy"]]), ...blush }, events: [[0, "sfx:whistle"]] },
    zoomies: { dur: 2.4, tracks: { head: { x: keys(2.4, (t) => (t < 0.3 ? -4 : t < 0.7 ? R((t - 0.3) * 420) : t < 1.1 ? R(-170 + (t - 0.7) * 850) : t < 1.6 ? R(170 - (t - 1.1) * 340) : 0)) }, ...eyes([[0, "focus"], [1.6, "wide"], [2, "happy"]]), ...mouth([[0, "flat"], [0.3, "grin"]]) }, events: [[0.3, "sfx:zoom"], [1.1, "sfx:zoom"]] },
    vibrate: { dur: 1.6, tracks: { head: { x: buzz(1.6, 2) }, ...eyes([[0, "wide"]]), ...mouth([[0, "grin"]]) }, events: [[0, "sfx:purr"]] },
    // sad
    cry: { dur: 3, tracks: { head: { y: breathe(3, 3, 0.6) }, ...eyes([[0, "sad"], [1.6, "shut"], [2.2, "sad"]]), ...mouth([[0, "sad"], [1, "frown"], [2, "sad"]]), fx1: tears.fx1, fx2: tears.fx2 }, events: [[0, "sfx:sad"]] },
    sob: { dur: 3, tracks: { head: { y: keys(3, (t) => (t > 2.8 ? 0 : 4 + (R(t * 12) % 4 < 2 ? 2 : 0))) }, ...eyes([[0, "shut"]]), ...mouth(cycle(2.9, 0.25, ["yawn", "sad"])), fx1: tears.fx1, fx2: tears.fx2, fx3: rise("tear", 112, 78, 0.4, 0.9, 20), fx4: rise("tear", 222, 78, 1, 0.9, 20) }, events: [[0, "sfx:sad"], [1.4, "sfx:sad"]] },
    heartbreak: { dur: 2.8, tracks: { ...eyes([[0, "heart"], [0.8, "wide"], [1.2, "sad"]]), ...mouth([[0, "happy"], [0.8, "o"], [1.2, "sad"]]), fx3: { frame: [[0, "heartBig"], [0.8, "heartBroken"]], x: [[0, 214]], y: [[0, 44], [1.4, 48], [1.6, 58], [1.8, 74], [2, 96]], opacity: [[0, 1], [2.2, 0]] } }, events: [[0.8, "sfx:crack"]] },
    rainCloud: { dur: 3.6, tracks: { ...eyes([[0, "sad"]]), ...mouth([[0, "frown"]]), head: { y: [[0, 3], [3.4, 0]] }, fx5: { frame: [[0, "cloud"]], x: [[0, 156]], y: [[0, 34]], opacity: [[0, 1], [3.4, 0]] }, fx1: { frame: [[0, "tear"]], x: [[0, 150]], y: keys(3.4, (t) => 42 + ((R(t * 48)) % 34)), opacity: [[0, 1], [3.4, 0]] }, fx2: { frame: [[0, "tear"]], x: [[0, 172]], y: keys(3.4, (t) => 42 + ((R(t * 48) + 17) % 34)), opacity: [[0, 1], [3.4, 0]] } }, events: [[0, "sfx:sad"]] },
    pout: { dur: 2.4, tracks: { head: { x: [[0, 0], [0.4, -5], [2, 0]] }, ...eyes([[0, "angry"], [0.4, "shut"], [1.8, "suspicious"]]), ...mouth([[0, "frown"]]), ...blush }, events: [[0.3, "sfx:hmph"]] },
    // angry
    rage: { dur: 2.6, tracks: { head: { x: buzz(2.6, 3) }, ...eyes([[0, "angry"]]), ...mouth(cycle(2.5, 0.25, ["frown", "yawn"])), fx1: { frame: cycle(2.5, 0.17, ["fire", "fire2"]), x: [[0, 134]], y: [[0, 38]], opacity: [[0, 1], [2.4, 0]] }, fx2: { frame: cycle(2.5, 0.17, ["fire2", "fire"]), x: [[0, 168]], y: [[0, 34]], opacity: [[0, 1], [2.4, 0]] }, fx3: { frame: cycle(2.5, 0.17, ["fire", "fire2"]), x: [[0, 202]], y: [[0, 38]], opacity: [[0, 1], [2.4, 0]] } }, events: [[0, "sfx:alert"], [1, "sfx:alert"]] },
    steam: { dur: 2.4, tracks: { head: { y: [[0, 0], [0.5, 2], [0.8, 4], [1, -3], [1.3, 0]] }, ...eyes([[0, "strain"], [1, "angry"]]), ...mouth([[0, "flat"], [1, "frown"]]), fx1: { frame: [[0, "puff"]], x: [[0, 104], [1, 100], [1.2, 96], [1.4, 92]], y: [[0, 66], [1.2, 62], [1.4, 58]], opacity: [[0, 0], [1, 1], [1.7, 0]] }, fx2: { frame: [[0, "puff"]], x: [[0, 230], [1, 234], [1.2, 238], [1.4, 242]], y: [[0, 66], [1.2, 62], [1.4, 58]], opacity: [[0, 0], [1, 1], [1.7, 0]] } }, events: [[1, "sfx:hiss"]] },
    grumble: { dur: 2.4, tracks: { head: { x: keys(2.4, (t) => (t > 2.2 ? 0 : [0, 1, 0, -1][R(t * 8) % 4])) }, ...eyes([[0, "bored"], [1, "angry"], [1.8, "bored"]]), ...mouth(cycle(2.3, 0.2, ["flat", "worried", "hmm"])), fx1: { frame: [[0, "scribble"]], x: [[0, 220]], y: [[0, 40], [0.6, 38], [1.2, 40]], opacity: [[0, 1], [2.2, 0]] } }, events: [[0, "sfx:grr"]] },
    // scared, surprised
    tremble: { dur: 2.4, tracks: { head: { x: buzz(2.4, 1), y: [[0, 6], [2.2, 0]] }, ...eyes([[0, "small"]]), ...mouth([[0, "worried"]]), sweat: { opacity: [[0, 1], [2.2, 0]], y: breathe(2.4, 6, 1.2) } }, events: [[0, "sfx:shiver"]] },
    gasp: { dur: 1.8, tracks: { head: { y: [[0, 0], [0.08, -6], [0.25, -4], [0.5, 0]] }, ...eyes([[0, "wide"], [1.4, "open"]]), ...mouth([[0, "o"], [1.4, "worried"]]), fx1: { frame: [[0, "bang"]], x: [[0, 226]], y: [[0, 42], [0.17, 36], [0.33, 40]], opacity: [[0, 1], [1.3, 0]] } }, events: [[0, "sfx:gasp"]] },
    faint: { dur: 3, tracks: { head: { rot: [[0, 0], [0.5, -6], [0.7, 8], [0.9, 30], [1, 60], [1.08, 90], [2.4, 45], [2.5, 0]], y: [[0, 0], [0.9, 6], [1, 14], [1.08, 20], [2.4, 8], [2.5, 0]] }, ...eyes([[0, "spiral"], [1.08, "shut"], [2.4, "wide"]]), ...mouth([[0, "dizzy"], [1.08, "asleep"], [2.4, "o"]]), fx1: rise("star", 140, 50, 1.2, 1, 10), fx2: rise("star", 196, 50, 1.4, 1, 10) }, events: [[0, "sfx:dizzy"], [1.08, "sfx:thud"]] },
    hide: { dur: 3, tracks: { head: { y: [[0, 0], [0.25, 20], [0.33, 45], [0.42, 62], [1.2, 56], [2, 40], [2.4, 20], [2.5, 0]] }, ...eyes([[0, "wide"], [0.42, "shut"], [1.2, "small"], [2.4, "worried"]]), ...mouth([[0, "o"], [1.2, "small"]]) }, events: [[0, "sfx:gasp"]] },
    question: { dur: 2.2, tracks: { head: { rot: [[0, 0], [0.17, 5], [0.33, 9], [1.9, 4], [2, 0]] }, eyeL: { frame: [[0, "small"]] }, eyeR: { frame: [[0, "wide"]] }, ...mouth([[0, "hmm"]]), fx1: { frame: [[0, "ask"]], x: [[0, 228]], y: [[0, 46], [0.17, 40], [0.33, 36], [0.5, 38]], opacity: [[0, 1], [1.9, 0]] } }, events: [[0, "sfx:huh"]] },
    idea: undefined,
    lightbulb: { dur: 2.2, tracks: { head: { y: [[0, 0], [0.6, -5], [0.8, 0]] }, ...eyes([[0, "think"], [0.6, "wide"], [1.1, "happy"]]), ...mouth([[0, "hmm"], [0.6, "o"], [1.1, "grin"]]), fx1: { frame: [[0, "bulb"], [0.6, "bulbOn"]], x: [[0, 164]], y: [[0, 34]], opacity: [[0, 1], [2, 0]] } }, events: [[0.6, "sfx:done"]] },
    // dress up
    coolShades: { dur: 3, tracks: { ...wear("shades", 0, 2.8, drop(0.3, 60)), ...eyes([[0, "open"]]), ...mouth([[0, "o"], [0.6, "flat"], [0.9, "hmm"]]), head: { y: [[0, 0], [0.55, 3], [0.7, 0], [1.4, 2], [1.6, 0], [2, 2], [2.2, 0]] }, fx1: { frame: [[0, "star"]], x: [[0, 214]], y: [[0, 52]], opacity: [[0, 0], [0.9, 1], [1.3, 0]] } }, events: [[0.55, "sfx:thud"], [0.9, "sfx:whistle"]] },
    crowned: { dur: 3, tracks: { ...wear("crown", 0, 2.8, drop(0.2)), ...eyes([[0, "open"], [0.5, "wide"], [1, "happy"]]), ...mouth([[0, "neutral"], [0.5, "o"], [1, "grin"]]), ...blush, fx1: rise("star", 104, 74, 0.8), fx2: rise("star", 232, 74, 1.2) }, events: [[0.5, "sfx:fanfare"]] },
    wizard: { dur: 3.2, tracks: { ...wear("wizard", 0, 3, drop(0.1)), ...eyes([[0, "open"], [0.6, "shut"], [1.6, "star"]]), ...mouth([[0, "neutral"], [0.6, "talkA"], [0.9, "talkB"], [1.2, "talkA"], [1.6, "grin"]]), fx1: rise("star", 100, 100, 1.6, 1.2, 60), fx2: rise("star", 236, 100, 1.7, 1.2, 60), fx3: rise("bolt", 120, 60, 1.8, 1, 30) }, events: [[0.6, "sfx:magic"], [1.6, "sfx:done"]] },
    party: { dur: 3.4, tracks: { ...wear("party"), head: { y: hops(3.4, 3, 0.4) }, ...eyes([[0, "happy"]]), ...mouth(cycle(3.3, 0.4, ["grin", "whistle"])), ...blush, ...confetti(3.4) }, events: [[0, "sfx:fanfare"]] },
    angel: { dur: 3, tracks: { ...wear("halo", 0, 2.8, breathe(3, 2, 1)), head: { y: keys(3, (t) => (t > 2.8 ? 0 : -R(2 + 2 * sin(t * 3))), 2) }, ...eyes([[0, "happy"]]), ...mouth([[0, "small"]]), ...blush, fx1: rise("star", 102, 90, 0.2), fx2: rise("star", 234, 90, 0.8) }, events: [[0, "sfx:magic"]] },
    devil: { dur: 2.8, tracks: { ...wear("horns", 0, 2.6), ...eyes([[0, "suspicious"], [1, "angry"]]), ...mouth([[0, "hmm"], [1, "grin"]]), head: { x: keys(2.8, (t) => (t > 1 && t < 2.4 ? [0, 2, 0, -2][R(t * 12) % 4] : 0)) }, fx1: { frame: cycle(2.6, 0.17, ["fire", "fire2"]), x: [[0, 100]], y: [[0, 104]], opacity: [[0, 0], [1, 1], [2.5, 0]] }, fx2: { frame: cycle(2.6, 0.17, ["fire2", "fire"]), x: [[0, 236]], y: [[0, 104]], opacity: [[0, 0], [1, 1], [2.5, 0]] } }, events: [[1, "sfx:evil"]] },
    detective: { dur: 3.2, tracks: { ...wear("fedora"), head: { x: [[0, 0], [0.5, -8], [1.5, 8], [2.6, 0]] }, eyeL: { frame: [[0, "suspicious"]] }, eyeR: { frame: [[0, "suspicious"], [1.5, "wide"], [2.6, "suspicious"]] }, ...mouth([[0, "hmm"], [2.6, "small"]]), fx1: { frame: [[0, "ask"]], x: [[0, 232]], y: [[0, 44]], opacity: [[0, 0], [2, 1], [3, 0]] } }, events: [[0, "sfx:huh"]] },
    chefKiss: { dur: 2.6, tracks: { ...wear("chef"), ...eyes([[0, "open"], [0.6, "shut"], [1.2, "happy"]]), ...mouth([[0, "neutral"], [0.6, "whistle"], [1.2, "grin"]]), ...blush, fx1: rise("heart", 190, 88, 1.1, 1.2, 40) }, events: [[1.1, "sfx:kiss"]] },
    // food
    eatApple: eat("apple", "apple2", "apple3"), eatPizza: eat("pizza", "pizza2", "pizza3"), eatCake: eat("cake", "cake2", "cake3"), eatCookie: eat("cookie", "cookie2", "cookie3"),
    sipTea: { dur: 3.4, tracks: { ...eyes([[0, "open"], [0.7, "shut"], [2.4, "happy"]]), ...mouth([[0, "neutral"], [0.7, "small"], [2.4, "happy"]]), ...blush, fx4: { frame: [[0, "tea"]], x: [[0, 160]], y: [[0, 122], [0.17, 114], [0.4, 106], [2.2, 114], [2.4, 124]], opacity: [[0, 1], [2.6, 0]] }, fx1: rise("steamy", 160, 96, 0.2, 1.4, 20), fx2: rise("steamy", 174, 96, 0.9, 1.4, 20) }, events: [[0.7, "sfx:sip"], [1.4, "sfx:sip"]] },
    // weather
    snowDay: { dur: 4, tracks: { ...drift("snow", 5), ...wear("beanie"), ...eyes([[0, "wide"], [1, "happy"]]), ...mouth([[0, "o"], [1, "happy"]]), ...blush }, events: [[0, "sfx:magic"]] },
    rainyDay: { dur: 3.6, tracks: { ...pour("tear", 5, 3.6), ...eyes([[0, "open"], [1.2, "happy"]]), ...mouth([[0, "neutral"], [1.2, "whistle"]]), head: { x: sway(3.6, 3, 1.8) } }, events: [[0, "sfx:hiss"]] },
    autumn: { dur: 4, tracks: { ...drift("leaf", 5), ...eyes([[0, "open"], [1, "happy"]]), ...mouth([[0, "small"]]) }, events: [[0, "sfx:whistle"]] },
    thunder: { dur: 2.4, tracks: { fx5: { frame: [[0, "cloud"]], x: [[0, 156]], y: [[0, 34]], opacity: [[0, 1], [2.2, 0]] }, fx1: { frame: [[0, "bolt"]], x: [[0, 168]], y: [[0, 48]], opacity: [[0, 0], [0.6, 1], [0.75, 0], [0.9, 1], [1.1, 0]] }, head: { y: [[0, 0], [0.6, 6], [1, 4], [1.4, 0]], x: [[0, 0], [0.6, 2], [0.7, -2], [0.8, 2], [0.9, -2], [1, 0]] }, ...eyes([[0, "suspicious"], [0.6, "glitch"], [0.8, "wide"], [1.4, "worried"]]), ...mouth([[0, "hmm"], [0.6, "o"], [1.4, "worried"]]) }, events: [[0.6, "sfx:zap"]] },
    // sleepy
    bigYawn: { dur: 3, tracks: { head: { y: [[0, 0], [0.4, -2], [0.7, -5], [1.8, -2], [2, 2], [2.6, 0]] }, ...eyes([[0, "drowsy"], [0.5, "shut"], [2, "drowsy"]]), ...mouth([[0, "small"], [0.4, "o"], [0.7, "yawn"], [1.9, "small"]]), fx1: rise("tear", 212, 76, 1.3, 0.8, -14) }, events: [[0.4, "sfx:yawn"]] },
    snore: { dur: 4, tracks: { head: { y: breathe(4, 5, 2) }, ...eyes([[0, "shut"]]), ...mouth(cycle(3.9, 1, ["asleep", "o"])), fx1: rise("zed", 206, 60, 0, 1.6, 26), fx2: rise("zed", 216, 58, 1, 1.6, 28), fx3: rise("zed", 208, 60, 2, 1.6, 26) }, events: [[0, "sfx:snore"], [2, "sfx:snore"]] },
    wakeUp: { dur: 2.6, tracks: { head: { y: [[0, 8], [0.9, 4], [1.2, -6], [1.4, 0]] }, ...eyes([[0, "shut"], [0.5, "sleepy"], [0.9, "drowsy"], [1.2, "wide"], [1.8, "happy"]]), ...mouth([[0, "asleep"], [0.9, "yawn"], [1.4, "o"], [1.8, "grin"]]) }, events: [[1.2, "sfx:boop"]] },
    // odd ones
    robot: { dur: 3, tracks: { head: { x: keys(3, (t) => (t > 2.8 ? 0 : [0, 0, 6, 6, 6, 0, -6, -6, -6][R(t * 6) % 9])), y: keys(3, (t) => (t > 2.8 ? 0 : R(t * 3) % 2 ? -3 : 0)) }, ...eyes(cycle(2.9, 0.5, ["half", "open"])), ...mouth(cycle(2.9, 0.25, ["flat", "talkA"])), fx1: { frame: [[0, "gear"]], x: [[0, 104]], y: [[0, 40]], opacity: [[0, 1], [2.8, 0]] } }, events: [[0, "sfx:robot"], [1, "sfx:robot"], [2, "sfx:robot"]] },
    hypno: { dur: 3, tracks: { ...eyes([[0, "spiral"]]), eyeL: { frame: [[0, "spiral"]], rot: cycle(2.9, 0.17, [0, 90, 180, 270]).concat([[2.9, 0]]) }, eyeR: { frame: [[0, "spiral"]], rot: cycle(2.9, 0.17, [0, 270, 180, 90]).concat([[2.9, 0]]) }, ...mouth([[0, "o"], [1.4, "dizzy"]]), head: { x: sway(3, 4, 1.5) } }, events: [[0, "sfx:magic"]] },
    rocket: { dur: 3, tracks: { head: { x: keys(0.9, (t) => (R(t * 12) % 2 ? 1 : -1)).concat([[0.92, 0]]), y: [[0, 0], [0.4, 4], [0.9, -8], [1, -30], [1.08, -70], [1.17, -130], [1.9, -120], [2, -70], [2.08, -30], [2.17, 6], [2.25, 3], [2.4, 0]] }, ...eyes([[0, "strain"], [0.9, "wide"], [2.17, "spiral"], [2.7, "happy"]]), ...mouth([[0, "flat"], [0.9, "yawn"], [2.17, "dizzy"], [2.7, "grin"]]), fx1: { frame: cycle(1.2, 0.08, ["fire", "fire2"]), x: [[0, 150]], y: [[0, 116], [1, 100], [1.08, 60], [1.17, 10]], opacity: [[0, 1], [1.17, 0]] }, fx2: { frame: cycle(1.2, 0.08, ["fire2", "fire"]), x: [[0, 184]], y: [[0, 116], [1, 100], [1.08, 60], [1.17, 10]], opacity: [[0, 1], [1.17, 0]] } }, events: [[0, "sfx:hiss"], [0.9, "sfx:zoom"], [2.17, "sfx:thud"]] },
    ghosted: { dur: 3, tracks: { head: { opacity: keys(3, (t) => (t > 2.7 ? 1 : r3(0.55 + 0.35 * sin(t * 4))), 2), y: keys(3, (t) => (t > 2.8 ? 0 : -R(3 + 3 * sin(t * 3))), 2) }, ...eyes([[0, "wide"]]), ...mouth(cycle(2.9, 0.6, ["o", "grin"])), fx1: { frame: [[0, "ghost"]], x: keys(3, (t) => R(96 + 4 * sin(t * 3)), 2), y: keys(3, (t) => R(60 - t * 8), 2), opacity: [[0, 0.8], [2.7, 0]] } }, events: [[0, "sfx:spooky"]] },
    money: { dur: 3, tracks: { ...drift("coin", 5, 3), ...eyes([[0, "star"]]), ...mouth([[0, "grin"]]), ...blush }, events: [[0, "sfx:coin"], [0.4, "sfx:coin"], [0.8, "sfx:coin"]] },
    camera: { dur: 2, tracks: { ...eyes([[0, "open"], [0.8, "glitch"], [1, "shut"], [1.3, "happy"]]), ...mouth([[0, "happy"], [0.6, "grin"]]), fx4: { frame: [[0, "camera"]], x: [[0, 158]], y: [[0, 104]], opacity: [[0, 1], [1.6, 0]] }, fx1: { frame: [[0, "flash"]], x: [[0, 184]], y: [[0, 96]], opacity: [[0, 0], [0.8, 1], [1, 0]] } }, events: [[0.8, "sfx:click"]] },
    gaming: { dur: 3.2, tracks: { ...eyes(cycle(3, 0.6, ["focus", "wide"]).concat([[3, "star"]])), ...mouth(cycle(3, 0.5, ["flat", "o", "grin"])), head: { x: keys(3.2, (t) => (t > 3 ? 0 : [0, 3, 0, -3][R(t * 4) % 4])) }, fx4: { frame: [[0, "pad"]], x: keys(3.2, (t) => 154 + (R(t * 8) % 2)), y: [[0, 104]], opacity: [[0, 1], [3, 0]] } }, events: [[0, "sfx:game"], [1.4, "sfx:game"]] },
    reading: { dur: 3.6, tracks: { ...eyes([[0, "half"], [1.4, "think"], [2.6, "happy"]]), ...mouth([[0, "small"], [2.6, "happy"]]), eyeR: { frame: [[0, "half"], [1.4, "think"], [2.6, "happy"]] }, fx4: { frame: [[0, "book"], [1.4, "book2"], [1.55, "book"]], x: [[0, 153]], y: [[0, 104]], opacity: [[0, 1], [3.4, 0]] } }, events: [[1.4, "sfx:hiss"]] },
    pushUps: { dur: 3.4, tracks: { head: { y: keys(3.4, (t) => (t > 3.2 ? 0 : R(10 - 10 * Math.cos(t * 2 * PI / 0.8))), 1) }, ...eyes(cycle(3.2, 0.4, ["strain", "focus"]).concat([[3.2, "happy"]])), ...mouth(cycle(3.2, 0.4, ["flat", "o"]).concat([[3.2, "grin"]])), ...wear("band"), sweat: { opacity: [[0, 0], [1, 1], [3.2, 0]] } }, events: [[0, "sfx:grr"], [1.6, "sfx:grr"]] },
    // quiet loops behind the emotions
    emoCry: { dur: 3, loop: true, tracks: { fx1: { ...tears.fx1, opacity: [[0, 1]] }, fx2: { ...tears.fx2, opacity: [[0, 1]] } } },
    emoFire: { dur: 0.34, loop: true, tracks: { fx1: { frame: [[0, "fire"], [0.17, "fire2"]], x: [[0, 134]], y: [[0, 38]], opacity: [[0, 1]] }, fx2: { frame: [[0, "fire2"], [0.17, "fire"]], x: [[0, 202]], y: [[0, 38]], opacity: [[0, 1]] } } },
    emoShiver: { dur: 0.17, loop: true, tracks: { head: { x: [[0, 1], [0.08, -1]] } } },
    emoGlitch: { dur: 1, loop: true, tracks: { head: { x: [[0, 0], [0.17, -6], [0.25, 5], [0.33, 0], [0.67, 8], [0.75, 0]] }, eyeL: { frame: [[0, "glitch"], [0.33, "half"], [0.67, "wide"]] }, eyeR: { frame: [[0, "wide"], [0.33, "glitch"], [0.67, "half"]] }, mouth: { frame: [[0, "flat"], [0.33, "dizzy"], [0.67, "o"]] } } },
    emoCloud: { dur: 1, loop: true, tracks: { fx5: { frame: [[0, "cloud"]], x: [[0, 156]], y: [[0, 34]], opacity: [[0, 1]] }, fx1: { frame: [[0, "tear"]], x: [[0, 152]], y: keys(1, (t) => 42 + R(t * 34)), opacity: [[0, 1]] }, fx2: { frame: [[0, "tear"]], x: [[0, 174]], y: keys(1, (t) => 42 + (R(t * 34) + 17) % 34), opacity: [[0, 1]] } } },
    emoBob: { dur: 1, loop: true, tracks: { head: { y: [[0, 0], [0.17, -2], [0.33, -4], [0.5, -4], [0.67, -2], [0.83, 0]] } } },
    emoAsk: { dur: 2, loop: true, tracks: { fx1: { frame: [[0, "ask"]], x: [[0, 228]], y: [[0, 40], [0.5, 38], [1, 36], [1.5, 38]], opacity: [[0, 1]] } } },
    emoHearts: { dur: 1.7, loop: true, tracks: { eyeL: { frame: [[0, "heart"], [0.42, "heart2"], [0.84, "heart"], [1.25, "heart2"]] }, eyeR: { frame: [[0, "heart"], [0.42, "heart2"], [0.84, "heart"], [1.25, "heart2"]] }, fx1: rise("heart", 102, 92, 0, 1.6, 50), fx2: { ...rise("heart", 234, 80, 0, 1.6, 44) } } },
    emoZed: { dur: 1.7, loop: true, tracks: { fx1: rise("zed", 208, 60, 0, 1.6, 28) } },
    emoSick: { dur: 2, loop: true, tracks: { head: { x: keys(2, (t) => R(2 * sin(t * PI)), 2) }, fx1: rise("bubbleG", 214, 90, 0, 1.8, 40) } },
  };
  delete clips.idea;

  const px = (s) => s.trim().split("\n").map((l) => l.trim());
  const fx = {
    heart: px(`.rr..rr.
      rrrrrrrr
      rwrrrrrr
      rrrrrrrr
      .rrrrrr.
      ..rrrr..
      ...rr...`),
    heartBig: px(`..rrr...rrr..
      .rrrrr.rrrrr.
      rrwwrrrrrrrrr
      rrwrrrrrrrrrr
      rrrrrrrrrrrrr
      .rrrrrrrrrrr.
      ..rrrrrrrrr..
      ...rrrrrrr...
      ....rrrrr....
      .....rrr.....
      ......r......`),
    heartBroken: px(`..rrr...rrr..
      .rrrr..rrrrr.
      rrrrrr..rrrrr
      rrrrr..rrrrrr
      rrrrrr..rrrrr
      .rrrr..rrrrr.
      ..rrrr..rrr..
      ...rr..rrr...
      ....rr..r....
      .....r.r.....
      ......r......`),
    tear: px(`..b..
      ..b..
      .bbb.
      .bwb.
      .bbb.`),
    fire: px(`....o....
      ...oo....
      ..ooo.o..
      ..oyoooo.
      .ooyyooo.
      .oyyyyoo.
      .oywwyo..
      ..oyyo...`),
    fire2: px(`.....o...
      ....oo...
      ..o.ooo..
      .ooooyo..
      .oooyyoo.
      .ooyyyyo.
      ..oywwyo.
      ...oyyo..`),
    cloud: px(`.....ssss.......
      ...ssssssss.....
      ..ssssssssssss..
      .sssssssssssssss
      ssssssssssssssss
      .ssssssssssssss.`),
    snow: px(`...w...
      .w.w.w.
      ..www..
      wwwwwww
      ..www..
      .w.w.w.
      ...w...`),
    leaf: px(`....oo.
      ..oooo.
      .ooyoo.
      .oyooo.
      .oooo..
      n......`),
    coin: px(`..yyy..
      .yyyyy.
      yywooyy
      yywyoyy
      yywooyy
      .yyyyy.
      ..yyy..`),
    confA: ["rrr", "rrr"], confB: ["yy", "yy", "yy"], confC: ["bbb", "bbb"],
    crumb: ["nn", "nn"], zed: ["wwwwww", "....ww", "...ww.", "..ww..", ".ww...", "wwwwww"],
    puff: ["..ww...", ".wwwww.", "wwwwwww", ".wwwww."], steamy: ["..w", ".w.", "w..", ".w.", "..w"],
    bang: px(`rrr
      rrr
      rrr
      rrr
      .r.
      ...
      rrr
      rrr`),
    ask: px(`.yyyy.
      yy..yy
      ....yy
      ...yy.
      ..yy..
      ......
      ..yy..
      ..yy..`),
    scribble: px(`..s.s.s..
      .s.s.s.s.
      s.s.s.s.s
      .s.s.s.s.
      s.s.s.s.s
      .s.s.s.s.`),
    bulb: px(`..sss..
      .s...s.
      s.....s
      s.....s
      .s...s.
      ..sss..
      ..sss..`),
    bulbOn: px(`..yyy..
      .yywyy.
      yywyyyy
      yyyyyyy
      .yyyyy.
      ..sss..
      ..sss..`),
    apple: px(`....n...
      ...ng...
      .rrrrrr.
      rrwrrrrr
      rrrrrrrr
      rrrrrrrr
      .rrrrrr.
      ..rr.rr.`),
    apple2: px(`....n...
      ...ng...
      .rrrr...
      rrwrr...
      rrrrw...
      rrrrr...
      .rrrrrr.
      ..rr.rr.`),
    apple3: px(`....n...
      ...ng...
      ..www...
      ...w....
      ...w....
      ...w....
      ..www...
      ..r.r...`),
    pizza: px(`nnnnnnnnnnn
      yyyyyyyyyyy
      .yrryyyrry.
      .yrryyyrry.
      ..yyyryyy..
      ...yrrry...
      ....yyy....
      .....y.....`),
    pizza2: px(`nnnnnnnnnnn
      yyyyyyyyyyy
      .yrryyyrry.
      .yrryyyrry.
      ..yyy.yy...`),
    pizza3: px(`nnnnnnnnnnn
      yy.yyy.yyyy`),
    cake: px(`.....o.....
      .....y.....
      .ppppppppp.
      pppppppppppp
      yyyyyyyyyyyy
      nnnnnnnnnnnn
      yyyyyyyyyyyy
      nnnnnnnnnnnn`).map((s) => s.padEnd(12, ".")),
    cake2: px(`............
      ............
      .ppppppp....
      pppppppp....
      yyyyyyyy....
      nnnnnnnn....
      yyyyyyyy....
      nnnnnnnn....`),
    cake3: px(`............
      ............
      ............
      ............
      yyy.........
      nnnn........
      yyyy........
      nnnn........`),
    cookie: px(`..nnnn..
      .nnknnn.
      nnnnnnkn
      nknnnnnn
      nnnnknnn
      nnknnnnn
      .nnnnkn.
      ..nnnn..`),
    cookie2: px(`..nn....
      .nnkn...
      nnnnnn..
      nknnnnnn
      nnnnknnn
      nnknnnnn
      .nnnnkn.
      ..nnnn..`),
    cookie3: px(`........
      ........
      ........
      nk......
      nnnn....
      nnknnn..
      .nnnnkn.
      ..nnnn..`),
    tea: px(`bbbbbbbbbb..
      bnnnnnnnnbb.
      bbbbbbbbbb.b
      bbbbbbbbbb.b
      bbbbbbbbbbb.
      .bbbbbbbb...
      ..bbbbbb....`),
    gear: px(`...ss...
      .ssssss.
      .ss..ss.
      ss....ss
      ss....ss
      .ss..ss.
      .ssssss.
      ...ss...`),
    ghost: px(`..wwww..
      .wwwwww.
      wwkwwkww
      wwkwwkww
      wwwwwwww
      wwwwwwww
      wwwwwwww
      w.ww.ww.`),
    camera: px(`...ssss.......
      ssssssssssssss
      ssssskkkksssrs
      sssskbbbbkssss
      sssskbwbbkssss
      sssskbbbbkssss
      ssssskkkksssss
      ssssssssssssss`),
    flash: px(`....w....
      .w..w..w.
      ..wwwww..
      ..wwwww..
      wwwwwwwww
      ..wwwww..
      ..wwwww..
      .w..w..w.
      ....w....`),
    pad: px(`..ssssssssssssss..
      .ssssssssssssssss.
      sssksssssssssrsss
      sskkksssssssbssgss
      sssksssssssssyssss
      ssssssssssssssssss
      ssss..........ssss
      .ss............ss.`).map((s) => s.padEnd(18, "s")),
    book: px(`wwwwwwwwwkwwwwwwwww
      wkkkkkkkwkwkkkkkkkw
      wwwwwwwwwkwwwwwwwww
      wkkkkkkwwkwkkkkkkww
      wwwwwwwwwkwwwwwwwww
      wkkkkkkkwkwkkkkkkkw
      wwwwwwwwwkwwwwwwwww
      rrrrrrrrrrrrrrrrrrr`),
    book2: px(`wwwwwwwwwkw........
      wkkkkkkkwkww.......
      wwwwwwwwwkwww......
      wkkkkkkwwkwww......
      wwwwwwwwwkwww......
      wkkkkkkkwkwww......
      wwwwwwwwwkwwwwwwwww
      rrrrrrrrrrrrrrrrrrr`),
    bubbleG: ["..ggg..", ".g...g.", "g.w...g", "g.....g", "g.....g", ".g...g.", "..ggg.."],
  };

  for (const k of Object.keys(fx)) if (!["crumb", "steamy", "tear", "heartBig", "heartBroken"].includes(k)) fx[k] = fx[k].flatMap((row) => { const d = row.replace(/./g, "$&$&"); return [d, d]; });   // big enough to read from across a desk

  // worn on the head: 96 wide, 60 high, the head's centre at [48, 48]
  const W = 96, H = 60, art = (draw) => { const g = Array.from({ length: H }, () => Array(W).fill(".")); draw((x, y, w, h, c) => { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) if (g[j] && i >= 0 && i < W) g[j][i] = c; }); return g.map((l) => l.join("")); };
  const props = {
    shades: art((b) => { b(0, 24, 96, 5, "k"); for (const x of [0, 62]) { b(x, 24, 34, 26, "k"); b(x + 2, 50, 30, 5, "k"); b(x + 5, 55, 24, 3, "k"); b(x + 6, 29, 8, 3, "w"); b(x + 8, 32, 5, 3, "w"); } }),
    glasses: art((b) => { for (const x of [1, 63]) { b(x, 28, 32, 2, "s"); b(x, 54, 32, 2, "s"); b(x, 28, 2, 28, "s"); b(x + 30, 28, 2, 28, "s"); } b(33, 40, 30, 2, "s"); }),
    crown: art((b) => { b(28, 14, 40, 8, "y"); for (const x of [28, 45, 62]) { b(x, 6, 6, 8, "y"); b(x + 2, 3, 2, 3, "y"); } b(34, 11, 11, 3, "y"); b(51, 11, 11, 3, "y"); b(33, 16, 4, 4, "r"); b(46, 16, 4, 4, "b"); b(59, 16, 4, 4, "g"); }),
    party: art((b) => { for (let i = 0; i < 18; i++) b(48 - Math.ceil(i * 0.6), 4 + i, Math.ceil(i * 0.6) * 2 + 1, 1, i % 6 < 3 ? "p" : "b"); b(46, 1, 5, 4, "y"); }),
    wizard: art((b) => { for (let i = 0; i < 17; i++) b(48 - Math.ceil(i * 0.85), 1 + i, Math.ceil(i * 0.85) * 2 + 1, 1, "v"); b(24, 18, 49, 4, "v"); b(34, 15, 29, 2, "y"); b(46, 8, 3, 3, "y"); }),
    halo: art((b) => { b(32, 4, 32, 2, "y"); b(32, 10, 32, 2, "y"); b(28, 6, 4, 4, "y"); b(64, 6, 4, 4, "y"); }),
    horns: art((b) => { for (const [x, d] of [[18, 1], [72, -1]]) { b(x, 14, 8, 8, "r"); b(x + (d > 0 ? 0 : 3), 8, 5, 6, "r"); b(x + (d > 0 ? 0 : 5), 3, 3, 5, "r"); } }),
    fedora: art((b) => { b(16, 17, 64, 4, "n"); b(30, 5, 36, 12, "n"); b(30, 13, 36, 3, "k"); b(44, 4, 8, 2, "."); }),
    chef: art((b) => { b(32, 13, 32, 9, "w"); b(27, 4, 42, 9, "w"); b(33, 1, 12, 4, "w"); b(50, 1, 12, 4, "w"); b(32, 13, 32, 1, "s"); }),
    beanie: art((b) => { b(24, 15, 48, 7, "r"); b(28, 7, 40, 8, "b"); b(34, 5, 28, 2, "b"); b(44, 0, 8, 6, "w"); for (let x = 26; x < 72; x += 6) b(x, 15, 2, 7, "w"); }),
    band: art((b) => { b(4, 17, 88, 5, "r"); b(4, 19, 88, 1, "w"); }),
    bow: art((b) => { for (const x of [58, 74]) { b(x, 6, 10, 12, "p"); b(x + 2, 8, 6, 8, "r"); } b(68, 9, 6, 6, "p"); }),
    flower: art((b) => { b(70, 3, 6, 18, "p"); b(64, 9, 18, 6, "p"); b(67, 6, 12, 12, "p"); b(70, 9, 6, 6, "y"); }),
    tophat: art((b) => { b(22, 18, 52, 4, "s"); b(32, 1, 32, 17, "s"); b(32, 13, 32, 4, "r"); }),
    santa: art((b) => { b(26, 16, 44, 6, "w"); for (let i = 0; i < 13; i++) b(32 + i, 15 - i, 34 - i * 2 + 4, 1, "r"); b(62, 2, 14, 4, "r"); b(74, 4, 7, 7, "w"); }),
    eyepatch: art((b) => { b(0, 26, 96, 2, "k"); b(0, 26, 34, 24, "k"); b(2, 50, 30, 5, "k"); b(5, 55, 24, 3, "k"); }),
  };

  const E = (l, r, m, more = {}) => ({ eyeL: l, eyeR: r, mouth: m, ...more }), B = ["blush"], P = ["prop"];
  const moods = {
    excited: E("star", "star", "grin", { show: B, loop: "emoBob" }), silly: E("wide", "happy", "grin", { loop: "emoBob" }),
    shy: E("half", "half", "small", { show: B }), embarrassed: E("shut", "shut", "worried", { show: [...B, "sweat"], loop: "moodSweat" }),
    smug: E("squint", "squint", "grin"), proud: E("shut", "shut", "grin", { show: [...B, "prop"], prop: "crown" }),
    crying: E("sad", "sad", "frown", { loop: "emoCry" }), heartbroken: E("shut", "shut", "sad", { loop: "emoCry" }), gloomy: E("bored", "bored", "frown", { loop: "emoCloud" }),
    lonely: E("sad", "sad", "small"), furious: E("angry", "angry", "yawn", { loop: "emoFire" }), grumpy: E("bored", "bored", "frown"),
    scared: E("small", "small", "worried", { show: ["sweat"], loop: "emoShiver" }), shocked: E("wide", "wide", "yawn"), nervous: E("worried", "worried", "flat", { show: ["sweat"], loop: "moodSweat" }),
    confused: E("small", "wide", "hmm", { loop: "emoAsk" }), sick: E("sleepy", "sleepy", "dizzy", { loop: "emoSick" }), cold: E("shut", "shut", "worried", { show: P, prop: "beanie", loop: "emoShiver" }),
    hungry: E("wide", "wide", "yawn"), cool: E("open", "open", "hmm", { show: P, prop: "shades" }), evil: E("suspicious", "suspicious", "grin", { show: P, prop: "horns" }),
    angelic: E("happy", "happy", "small", { show: [...B, "prop"], prop: "halo" }), party: E("happy", "happy", "grin", { show: [...B, "prop"], prop: "party", loop: "emoBob" }),
    lovestruck: E("heart", "heart", "grin", { show: B, loop: "emoHearts" }), relaxed: E("half", "half", "happy"), calm: E("shut", "shut", "happy", { show: B }), snoozing: E("shut", "shut", "asleep", { loop: "emoZed" }),
    determined: E("angry", "angry", "flat", { show: P, prop: "band" }), nerdy: E("open", "open", "grin", { show: P, prop: "glasses" }), hypnotized: E("spiral", "spiral", "o", { loop: "moodDizzy" }),
    glitched: E("glitch", "glitch", "flat", { loop: "emoGlitch" }),
  };
  return { clips, fx, props, moods,
    palette: { fxRed: "#ff4d5e", fxOrange: "#ff8a3d", fxYellow: "#ffd84d", fxBlue: "#5ab4ff", fxGreen: "#5fd068", fxBrown: "#b8763c", fxWhite: "#ffffff", fxSteel: "#8fa3b0", fxInk: "#1c2a33", fxViolet: "#7c4dff" },
    keys: { r: "fxRed", o: "fxOrange", y: "fxYellow", b: "fxBlue", g: "fxGreen", n: "fxBrown", w: "fxWhite", s: "fxSteel", k: "fxInk", v: "fxViolet", p: "pink" } };
};
