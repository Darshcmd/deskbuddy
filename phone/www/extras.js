// The Play panel: the Deck (controls the Mac), voice, animations, emotions, wardrobe, games and tools. Opened from the corner button or the drawer.
// Everything here works offline. Written for Chrome 79 (no ?. or ??). Uses window.Buddy (buddy.js) and window.Chip (chip.js).
(() => {
  "use strict";
  const B = window.Buddy, $ = (s) => document.querySelector(s), app = $("#app"), panel = $("#play"), body = $("#play-body"), tabs = $("#play-tabs");
  const { store, sfx, say, pick, C } = B, esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const rnd = (n) => Math.floor(Math.random() * n), btn = (attrs, label, on) => `<button ${attrs}${on ? ' class="on"' : ""}>${label}</button>`;
  const h3 = (t) => `<h3>${t}</h3>`, grid = (inner, cls = "") => `<div class="grid ${cls}">${inner}</div>`;

  // ---------------------------------------------------------------- playing animations
  const ANIMS = {
    Happy: { laugh: "Laugh", cheer: "Cheer", happyBlip: "Smile", bounce: "Bounce", hop: "Hop", wiggle: "Wiggle", starStruck: "Star eyes", hearts: "Hearts", heartbeat: "Heartbeat", kiss: "Kiss", wink: "Wink", sparkle: "Petals" },
    Music: { dance: "Dance", disco: "Disco", sing: "Sing", headbang: "Headbang", moonwalk: "Moonwalk", twirl: "Twirl", swing: "Swing", whistle: "Whistle", notes: "Notes" },
    Sad: { cry: "Cry", sob: "Sob", heartbreak: "Heartbreak", rainCloud: "Rain cloud", pout: "Pout" },
    Angry: { rage: "Rage", steam: "Steam", grumble: "Grumble", shake: "Shake" },
    Surprised: { gasp: "Gasp", tremble: "Tremble", hide: "Hide", faint: "Faint", peekaboo: "Peekaboo", question: "Question", lightbulb: "Idea", curious: "Curious", suspicious: "Suspicious", tiltHead: "Tilt" },
    "Dress up": { coolShades: "Shades", crowned: "Crown", wizard: "Wizard", party: "Party", angel: "Angel", devil: "Devil", detective: "Detective", chefKiss: "Chef" },
    Food: { eatApple: "Apple", eatPizza: "Pizza", eatCake: "Cake", eatCookie: "Cookie", sipTea: "Tea" },
    Weather: { snowDay: "Snow", rainyDay: "Rain", autumn: "Leaves", thunder: "Thunder" },
    Sleepy: { bigYawn: "Yawn", snore: "Snore", wakeUp: "Wake up", nod: "Nod off", stretch: "Stretch", bored: "Bored" },
    Wild: { rocket: "Rocket", robot: "Robot", glitchOut: "Glitch", ghosted: "Ghost", hypno: "Hypno", money: "Money", zoomies: "Zoomies", vibrate: "Buzz", spin: "Spin", dizzy: "Dizzy", sneeze: "Sneeze", hiccup: "Hiccup", float: "Float", peek: "Peek" },
    Busy: { gaming: "Gaming", reading: "Reading", camera: "Photo", pushUps: "Workout" },
    Originals: { blink: "Blink", look: "Look around", smirkBlip: "Smirk", yawn: "Little yawn", notice: "Notice", bob: "Head bob", talk: "Talk", moodLove: "Love", moodStar: "Starry", moodDizzy: "Woozy", moodSweat: "Sweat", moodListen: "Listen", moodThink: "Think", moodZzz: "Zzz", faceIn: "Arrive" },
  };
  // the original desk scenes (states of the pack), shown for 20 seconds
  const SCENES = { boot: "Start up", type: "Typing", stuck: "Stuck", idea: "Got it!", done: "Done", switch: "Moonrise", deep: "Deep focus", flow: "In the flow", release: "Finish" };
  const clips = () => (window.Chip ? window.Chip.pack.clips : {});
  const NAMES = {};
  for (const g of Object.keys(ANIMS)) for (const k of Object.keys(ANIMS[g])) if (ANIMS[g][k]) NAMES[k] = ANIMS[g][k];
  let loop = "", timer = 0, idleEdit = false;
  function play(clip) {
    const c = clips()[clip];
    if (!c) return 0;
    if (B.screen() !== 0) B.go(0);
    B.wakeFor(Math.max(15000, c.dur * 1000 + 8000)); B.audio();
    window.Chip.show("", 0); window.Chip.player.halt(); window.Chip.player.play(clip);
    clearTimeout(play.t);
    const ms = c.dur * 1000 * (c.loop ? Math.ceil(3 / c.dur) : 1);
    if (c.loop) play.t = setTimeout(() => window.Chip.player.halt(), ms);
    return ms;
  }
  function stopLoop() { loop = ""; clearTimeout(timer); }
  function cycle(clip) {  // loop: a clip's name plays it over and over, "*" plays random ones
    clearTimeout(timer);
    if (!loop) return;
    const ms = play(clip === "*" ? pick(Object.keys(NAMES).filter((k) => clips()[k])) : clip);
    timer = setTimeout(() => cycle(loop), Math.max(300, ms) + (loop === "*" ? 700 : 80));
  }

  // ---------------------------------------------------------------- the pages of the panel
  const EMOTIONS = { "": ["🔄", "Automatic"], happy: ["😊", "Happy"], joy: ["😄", "Joyful"], excited: ["🤩", "Excited"], silly: ["🤪", "Silly"], love: ["😍", "In love"], lovestruck: ["💘", "Lovestruck"], proud: ["👑", "Proud"], party: ["🥳", "Party"], cool: ["😎", "Cool"],
    relaxed: ["😌", "Relaxed"], calm: ["🧘", "Calm"], angelic: ["😇", "Angelic"], shy: ["☺️", "Shy"], embarrassed: ["😳", "Embarrassed"], smug: ["😏", "Smug"], evil: ["😈", "Evil"], nerdy: ["🤓", "Nerdy"], determined: ["💪", "Determined"], focus: ["🎯", "Focused"],
    curious: ["🧐", "Curious"], confused: ["😕", "Confused"], suspicious: ["🤨", "Suspicious"], surprised: ["😮", "Surprised"], shocked: ["😱", "Shocked"], scared: ["😨", "Scared"], nervous: ["😰", "Nervous"], worried: ["😟", "Worried"],
    sad: ["😢", "Sad"], crying: ["😭", "Crying"], heartbroken: ["💔", "Heartbroken"], lonely: ["🥺", "Lonely"], gloomy: ["🌧️", "Gloomy"], bored: ["😑", "Bored"], grumpy: ["😒", "Grumpy"], angry: ["😠", "Angry"], furious: ["🤬", "Furious"],
    sick: ["🤢", "Sick"], cold: ["🥶", "Cold"], hungry: ["😋", "Hungry"], sleepy: ["🥱", "Sleepy"], snoozing: ["😴", "Snoozing"], dizzy: ["😵", "Dizzy"], hypnotized: ["🌀", "Hypnotized"], glitched: ["👾", "Glitched"] };
  const WEAR = { "": "Nothing", shades: "Shades", glasses: "Glasses", eyepatch: "Eyepatch", crown: "Crown", tophat: "Top hat", fedora: "Fedora", party: "Party hat", wizard: "Wizard hat", chef: "Chef hat", beanie: "Beanie", santa: "Santa hat", band: "Headband", halo: "Halo", horns: "Horns", bow: "Bow", flower: "Flower" };
  const wear = (id) => { store.set("wear", id); if (window.Chip) window.Chip.player.setWear(id); };

  const PAGES = {
    deck: ["Deck", () => deckPage()],
    anims: ["Moves", () => {
      const idle = window.Chip ? window.Chip.pack.personality.idle.map((i) => i.clip) : [], off = B.prefs.idleOff;
      const top = grid(btn('data-do="surprise"', "🎲 Surprise me") + btn('data-do="shuffle"', "🎉 Non-stop", loop === "*") + btn('data-do="loop"', "🔁 Repeat", loop && loop !== "*") + btn('data-do="idle"', "✏️ Choose idle moves", idleEdit), "wide");
      if (idleEdit) return top + `<p>Lit moves are the ones he does by himself.</p>` + grid(idle.map((k) => btn(`data-idle="${k}"`, esc(NAMES[k] || (k === "look" ? "Look around" : k === "smirkBlip" ? "Smirk" : k)), !off.includes(k))).join(""));
      return top + Object.keys(ANIMS).map((g) => h3(g) + grid(Object.keys(ANIMS[g]).filter((k) => ANIMS[g][k] && clips()[k]).map((k) => btn(`data-clip="${k}"`, ANIMS[g][k], loop === k)).join(""))).join("") + h3("Original scenes") + grid(Object.keys(SCENES).map((k) => btn(`data-scene="${k}"`, SCENES[k])).join(""));
    }],
    moods: ["Moods", () => `<p>He keeps this face until you pick Automatic.</p>` + grid(Object.keys(EMOTIONS).map((k) => btn(`data-mood="${k}"`, `<i>${EMOTIONS[k][0]}</i>${EMOTIONS[k][1]}`, B.emotion() === k)).join(""), "tiles3")],
    wear: ["Wear", () => { const w = store.get("wear", ""); return grid(Object.keys(WEAR).map((k) => btn(`data-wear="${k}"`, (k ? `<canvas width="96" height="60" data-prop="${k}"></canvas>` : "") + WEAR[k], w === k)).join(""), "tiles3"); }],
    pets: ["Pets", () => B.words(window.Pet.page())],
    games: ["Games", () => gamePage()],
    day: ["Day", () => window.Desk.dayPage()],
    tools: ["Tools", () => toolPage()],
  };
  let page = "deck";
  function draw(keep) {
    panel.className = app.dataset.page = page;
    if (page === "deck" && !keep) deckLoad();
    const y = body.scrollTop;
    tabs.innerHTML = Object.keys(PAGES).map((k) => btn(`data-page="${k}"`, PAGES[k][0], k === page)).join("") + btn('data-page="close" aria-label="Close"', "✕");
    body.innerHTML = PAGES[page][1]();
    body.scrollTop = keep ? y : 0;
    if (page === "pets") window.Pet.drawPage(body);
    body.querySelectorAll("[data-prop]").forEach((cv) => {
      const sp = window.Chip && window.Chip.pack.sprites.prop, g = cv.getContext("2d");
      if (!sp) return;
      sp.frames[cv.dataset.prop].forEach((row, y0) => { for (let x = 0; x < row.length; x++) if (row[x] !== ".") { const c = window.Chip.pack.palette[sp.keys[row[x]]]; g.fillStyle = row[x] === "k" ? "#5c7685" : (c && c.fixed) || "#fff"; g.fillRect(x, y0, 1, 1); } });
    });
  }
  function open(p) { page = p || page; B.go(0); B.wakeFor(120000); app.classList.add("playing"); panel.setAttribute("aria-hidden", "false"); draw(); }
  function close() { endGame(); stopBreath(); app.classList.remove("playing"); panel.setAttribute("aria-hidden", "true"); if (document.activeElement) document.activeElement.blur(); }
  $("#playbtn").addEventListener("click", () => open());
  tabs.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    sfx.click(); B.wakeFor(60000);
    if (b.dataset.page === "close") return close();
    endGame(); stopBreath(); idleEdit = false; page = b.dataset.page; draw();
  });

  // ---------------------------------------------------------------- the Deck: buttons that control the Mac (laptop/mac_tools.py)
  const PIC = { playPause: "⏯️", next: "⏭️", previous: "⏮️", louder: "🔊", quieter: "🔉", mute: "🔇", brighter: "🔆", dimmer: "🔅", dark: "🌗", awake: "☕", lock: "🔒", displayOff: "🌙", screenshot: "📸", mission: "🗂️", desktop: "🖥️", find: "📍", cast: "📺" };
  let deck = store.get("deck", null), lib = null, edit = false, adding = "";
  const mac = (path, d) => fetch(C.laptop + path, d === undefined ? { cache: "no-store" } : { method: "POST", body: typeof d === "string" || d instanceof Blob ? d : JSON.stringify(d) }).then((r) => r.json()).catch(() => null);
  const deckOpen = () => page === "deck" && app.classList.contains("playing");
  async function deckLoad() {
    const d = await mac("/deck");
    if (d && d.tiles) { deck = d; store.set("deck", d); if (!lib) lib = await mac("/deck/library"); }
    else if (deck) deck.offline = true;
    if (deckOpen() && !deckLoad.hold && !(document.activeElement && document.activeElement.tagName === "INPUT")) draw(true);
  }
  setInterval(() => { if (deckOpen() && !edit) deckLoad(); }, 8000);
  const tile = (t, attrs) => {
    const st = (deck && deck.state) || {}, on = { mute: st.muted, dark: st.dark, awake: st.awake }[t.do] || (t.app && deck.running && deck.running.includes(t.app));
    const pic = t.do ? `<i>${PIC[t.do]}</i>` : t.app ? `<img src="${C.laptop}/deck/icon?app=${encodeURIComponent(t.app)}" alt="">` : `<i>${t.url ? "🌐" : "⚡"}</i>`;
    return btn(attrs, pic + esc(t.do ? (lib && lib.actions && lib.actions[t.do]) || t.do : t.app || t.label || t.shortcut || t.url.replace(/^https?:..(www.)?/, "")), on);
  };
  function deckPage() {
    if (!deck) return window.Desk.modeRow() + B.words("<p>Looking for the Mac…</p>");
    if (adding) {
      const L = lib || { actions: {}, apps: [], shortcuts: [] }, list = { do: Object.keys(L.actions).map((k) => ({ do: k })), app: L.apps.map((a) => ({ app: a })), shortcut: L.shortcuts.map((a) => ({ shortcut: a })) }[adding] || [];
      return grid(["do", "app", "shortcut", "url"].filter((k) => k !== "shortcut" || !B.pc()).map((k) => btn(`data-add="${k}"`, { do: "Actions", app: "Apps", shortcut: "Shortcuts", url: "Website" }[k], adding === k)).join("")) + grid(btn('data-do="deckEdit"', "✓ Done"), "wide") +
        (adding === "url" ? '<form data-form="url"><input name="t" placeholder="example.com" autocomplete="off" inputmode="url"><button>Add</button></form>' : grid(list.map((t) => tile(t, `data-new='${esc(JSON.stringify(t)).replace(/'/g, "&#39;")}'`)).join(""), "deck"));
    }
    const st = deck.state || {}, slide = (k, pic) => (st[k] == null ? "" : `<label class="slide">${pic}<input type="range" min="0" max="100" value="${st[k]}" data-level="${k}"></label>`);
    return (deck.offline ? B.words("<p>The Mac isn't answering.</p>") : "") + (edit ? "" : window.Desk.modeRow()) + grid(deck.tiles.map((t, i) => tile(t, `data-tile="${i}"`)).join("") + (edit ? btn('data-add="do"', "<i>➕</i>Add") : ""), "deck" + (edit ? " editing" : "")) +
      (edit ? "<p>Tap a button to remove it.</p>" : slide("volume", "🔊") + slide("brightness", "🔆")) + grid((edit ? "" : btn('data-do="talk"', "🎙️ Speak")) + btn('data-do="deckEdit"', edit ? "✓ Done" : "✏️ Edit"), "wide");
  }
  async function deckRun(t) {
    if (t.do === "cast") { close(); return B.castStart(); }
    sfx.click(); B.native && B.native.buzz(15);
    const r = await mac("/deck/run", t);
    if (!r) return say("I can't reach the Mac", 2500);
    if (!r.ok) return say("That didn't work", 2500);
    if (r.state) { deck.state = r.state; if (deckOpen()) draw(true); }
  }
  const saveDeck = () => { store.set("deck", deck); mac("/deck/tiles", { tiles: deck.tiles }); draw(true); };
  body.addEventListener("input", (e) => { const k = e.target.dataset.level; if (!k) return; deckLoad.hold = true; clearTimeout(deckRun.t); deckRun.t = setTimeout(() => { mac("/deck/level", { [k]: Number(e.target.value) }); deck.state[k] = Number(e.target.value); deckLoad.hold = false; }, 120); });

  // ---------------------------------------------------------------- voice: "hey buddy, open Safari". The Mac turns speech into text, offline.
  let ear = "", always = store.get("wakeWord", false), convo = 0;
  const timers = store.get("timers", []);
  const talkBack = (t, ms) => { say(t, ms || 4000, true); if (ear === "always") { B.native.deaf(); setTimeout(hearAgain, 1200 + t.length * 75); } };
  function hearAgain() { if (always && B.native && B.native.micAllowed() && !document.hidden) { ear = "always"; B.native.listen(true); } else ear = ""; }
  function listen() {
    if (!B.native || !B.native.listen) return listenPhone();
    if (!B.native.micAllowed()) { B.native.askMic(); return say("Allow the microphone, then tap again", 4000); }
    ear = "once"; B.wakeFor(20000); sfx.boop(); B.express("listen", 7000); say("Listening…", 6000); B.native.listen(false);
  }
  // Without the tablet app (Chrome and Termux, the Chip way) the phone's own dictation records (phone/dictation.py) and the
  // engine chosen on the dashboard turns it into text, offline with the phone or laptop engine. Tap Speak, talk, tap again.
  const phoneEar = { on: false, t: 0 };
  async function listenPhone() {
    if (phoneEar.on) return hearPhone();
    if (B.state.phone && B.state.phone.usb) return say("Voice needs the tablet app", 3000);  // a tablet on the cable has no Termux
    const r = await fetch("/api/dictate/start", { method: "POST" }).then((x) => x.json()).catch(() => null);
    if (!r || !r.ok) return say(r && r.error === "busy" ? "I'm still on the last one" : "The mic isn't available right now", 3000);
    phoneEar.on = true; B.wakeFor(20000); sfx.boop(); B.express("listen", 9000); say("Listening… tap Speak again when you're done", 9000);
    phoneEar.t = setTimeout(hearPhone, 9000);
  }
  async function hearPhone() {
    clearTimeout(phoneEar.t);
    if (!phoneEar.on) return;
    phoneEar.on = false;
    const p = B.prefs, engine = ["phone", "laptop", "cloud"].indexOf(p.dictEngine) >= 0 ? p.dictEngine : "laptop";
    B.express("think", 9000); say("…", 8000);
    const r = await fetch(`/api/dictate/stop?on=${engine}&lang=${encodeURIComponent(p.dictLang)}${p.fastDictation ? "&fast=1" : ""}`, { method: "POST" }).then((x) => x.json()).catch(() => null);
    const text = ((r && r.text) || "").trim();
    if (!text) return say(!r ? "The mic isn't available right now" : r.error === "silence" || r.error === "too_short" ? "I didn't hear anything" : r.error === "offline" ? "I can't reach the speech engine" : "I didn't catch that", 3500);
    await ask(text);
  }
  window.onHearing = () => { if (ear === "once") B.express("listen", 12000); };
  window.onHeard = async (b64) => {
    const mode = ear;
    if (mode === "once") { ear = ""; if (!b64) { say("I didn't hear anything", 2000); return hearAgain(); } B.express("think", 9000); say("…", 8000); }
    if (!b64) return;
    const raw = atob(b64), bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    const r = await mac("/deck/voice", new Blob([bytes])), text = ((r && r.text) || "").trim();
    if (mode === "always") {
      const m = text.match(/^(?:hey|hi|hello|ok|okay|a|hay)?[\s,]*(?:desk ?)?(?:buddy|body|buddie|bodhi)\b[\s,.!]*(.*)$/i);
      if (!m && Date.now() > convo) return;
      if (m && !m[1]) { convo = Date.now() + 8000; B.wakeFor(15000); sfx.boop(); B.express("listen", 7000); return say("Yes?", 3000); }
      convo = 0; await ask(m ? m[1] : text); return;
    }
    if (!text) say((r && r.error) || (r ? "I didn't catch that" : "I can't reach the Mac"), 4000); else await ask(text);
    hearAgain();
  };
  const find = (said, names) => Object.keys(names).find((k) => k && (names[k].toLowerCase() === said || k.toLowerCase() === said.replace(/ /g, "")));
  const NUM = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, fifteen: 15, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, half: 0.5 };
  async function ask(text) {
    B.wakeFor(25000);
    const s = text.toLowerCase().replace(/[^\w\s.:'-]/g, "").replace(/[.]$/, "").replace(/^(?:hey |ok |okay )?(?:desk ?)?buddy /, "").replace(/^(please|can you|could you) /, "").replace(/ please$/, "").trim(); let m;
    const time = new Date(), hhmm = (d) => d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    if (/\b(second screen|second display|extend)\b/.test(s)) { close(); return B.castStart(); }
    if (/\b(visuali[sz]er|visuali[sz]e|show (?:me )?the music)\b/.test(s)) { close(); return B.visualizer(); }
    if (/\bwhat('?s| is) the time\b|\bwhat time\b/.test(s)) return talkBack(`It's ${hhmm(time)}`);
    if (/\b(what day|what('?s| is) the date|today's date)\b/.test(s)) return talkBack(time.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" }));
    if (/\b(weather|temperature|umbrella|rain|hot|cold)\b/.test(s) && !/\b(mood|be|play|do)\b/.test(s)) { const w = B.weatherNow(); return talkBack(w ? `${w.text}, ${w.temp} degrees. High ${w.max}, low ${w.min}.` : "I have no forecast yet", 6000); }
    if (/\bbattery\b/.test(s)) { const L = B.state.laptop, b = L && L.battery; const n = b && typeof b === "object" ? b.percent : b; return talkBack(n == null ? "I don't know the Mac's battery" : `The Mac has ${Math.round(n)} percent`); }
    if ((m = s.match(/(?:timer|remind me|alarm|wake me).*?\b(\d+|[a-z]+) (second|minute|hour)s?\b(?: (?:to|that|for) (.+))?/)) && (Number(m[1]) || NUM[m[1]])) {
      const n = Number(m[1]) || NUM[m[1]], what = m[3] || (s.match(/remind me to (.+?) in /) || [])[1] || "";
      timers.push({ at: Date.now() + n * { second: 1, minute: 60, hour: 3600 }[m[2]] * 1000, what }); store.set("timers", timers);
      return talkBack(`${what ? "I'll remind you to " + what : "Timer set"}, ${m[1]} ${m[2]}${n > 1 ? "s" : ""}`);
    }
    if (/\b(cancel|stop|clear)\b.*\b(timer|timers|alarm|reminder|reminders)\b/.test(s)) { timers.length = 0; store.set("timers", timers); return talkBack("Timers cleared"); }
    if ((m = s.match(/^(?:add|put) (.+?) (?:to|on|in) (?:my |the )?(?:to ?-?do|list|to ?-?do list|todo list)$/))) { todo.push({ t: m[1], done: false }); store.set("todo", todo); return talkBack(`Added ${m[1]}`); }
    if (/\b(my|the) (to ?-?do|list)|what do i have to do\b/.test(s)) { const l = todo.filter((t) => !t.done).map((t) => t.t); return talkBack(l.length ? l.slice(0, 5).join(", ") : "Your list is empty", 6000); }
    if ((m = s.match(/^(study|movie|meeting|music|sleep) mode(?: on)?$/))) return window.Desk.setMode(m[1]);
    if (/^(normal mode|(stop|end|exit|turn off) (the )?(study|movie|meeting|music|sleep)? ?mode)$/.test(s)) return window.Desk.mode() ? window.Desk.setMode(window.Desk.mode()) : undefined;
    if (/\b(next (meeting|event|class)|my (calendar|schedule|day))\b/.test(s)) return talkBack(window.Desk.nextLine().replace("📅 ", "") || "Nothing coming up", 6000);
    if ((m = s.match(/^(?:note|make a note|take a note|stick a note|write down)(?: that| to| saying)? (.+)$/))) { window.Desk.addNote(m[1]); return talkBack("Noted"); }
    if (/\b(big clock|screensaver|ambient)\b/.test(s)) return window.Desk.ambient();
    if (/\bjoke\b/.test(s)) { talkBack(pick(JOKES), 6000); return void setTimeout(() => play("laugh"), 3500); }
    if (/\bfact\b/.test(s)) return talkBack(pick(FACTS), 6000);
    if (/\b(flip|toss)\b.*\bcoin\b/.test(s)) { play("money"); return talkBack(Math.random() < 0.5 ? "Heads!" : "Tails!"); }
    if (/\b(roll|throw)\b.*\b(dice|die)\b/.test(s)) { play("spin"); return talkBack(`You got ${1 + rnd(6)}`); }
    if (/\b(breathe|breathing)\b/.test(s)) { open("tools"); return breathe(); }
    if (/\b(lamp|light) on\b|\bturn on the (lamp|light)\b/.test(s)) return lamp("#ffffff");
    if (/\b(lamp|light) off\b|\bturn off the (lamp|light)\b/.test(s)) return lamp("");
    if ((m = s.match(/^(?:wear|put on) (?:a |an |the |your )?(.+)$/)) && find(m[1], WEAR)) { wear(find(m[1], WEAR)); return talkBack("How do I look?"); }
    if (/^take (it|that|the hat) off$/.test(s)) return wear("");
    if ((m = s.match(/^(?:be|look|feel|act) (.+)$/))) { const names = {}; for (const k of Object.keys(EMOTIONS)) names[k] = EMOTIONS[k][1]; if (/normal|automatic|yourself/.test(m[1])) return B.setEmotion(""); const k = find(m[1], names); if (k) { B.setEmotion(k); return say(names[k], 1500); } }
    const move = find(s.replace(/^(?:do|play|show|do a|do the|show me|show me a|play a|play the) /, "").replace(/^(a|the|some) /, ""), NAMES);
    if (move) return void play(move);
    if (/^(hi|hello|hey|good (morning|evening|afternoon|night))\b/.test(s)) { play("cheer"); return talkBack("Hello!"); }
    if (/\bthank/.test(s)) { play("hearts"); return talkBack("Any time!"); }
    if (/\b(i love you|good (boy|girl|job)|well done)\b/.test(s)) return void play("heartbeat");
    const r = await mac("/deck/ask", { text: s });
    if (r && r.reply) { B.express("happy", 2500); return talkBack(r.reply); }
    play("question"); talkBack(r ? `I can't do "${text}" yet` : "I can't reach the Mac");
  }
  setInterval(() => {
    const now = Date.now(), due = timers.filter((t) => t.at <= now);
    if (!due.length) return;
    due.forEach((t) => timers.splice(timers.indexOf(t), 1)); store.set("timers", timers);
    B.wakeFor(30000); play("vibrate"); for (let i = 0; i < 4; i++) setTimeout(() => sfx.alert(), i * 900);
    say(due[0].what ? `Time to ${due[0].what}!` : "Time's up!", 15000, true);
  }, 500);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && phoneEar.on) { phoneEar.on = false; clearTimeout(phoneEar.t); fetch("/api/dictate/cancel", { method: "POST" }).catch(() => null); }
    if (document.hidden) { if (ear) B.native.deaf(); ear = ""; } else hearAgain();
  });
  setTimeout(hearAgain, 3000);
  $("#micbtn").addEventListener("click", listen);

  // ---------------------------------------------------------------- games
  const best = (k, v, low) => { const b = store.get("best." + k, null); if (v != null && (b == null || (low ? v < b : v > b))) { store.set("best." + k, v); return v; } return b; };
  let game = null;
  function endGame() { if (game && game.stop) game.stop(); game = null; }
  function gamePage() {
    if (game) return `<div id="game">${game.html()}</div>` + grid(btn('data-do="gamesBack"', "← All games"), "wide");
    const b = (k, unit) => { const v = best(k); return v == null ? "" : `<small>best ${v}${unit}</small>`; };
    return grid(btn('data-game="catch"', `<i>⭐</i>Catch the star${b("catch", "")}`) + btn('data-game="react"', `<i>⚡</i>Reaction${b("react", " ms")}`) + btn('data-game="simon"', `<i>🎵</i>Copy me${b("simon", "")}`) +
      btn('data-game="ttt"', "<i>❌</i>Tic-tac-toe") + btn('data-game="rps"', "<i>✂️</i>Rock paper scissors") + btn('data-game="guess"', "<i>🔢</i>Guess my number") + btn('data-game="memory"', `<i>🃏</i>Pairs${b("memory", " turns")}`), "tiles3") +
      h3("Let me decide") + grid(btn('data-do="coin"', "💰 Flip a coin") + btn('data-do="dice"', "🎲 Roll dice") + btn('data-do="ball"', "🎱 Magic ball") + btn('data-do="joke"', "😂 Joke") + btn('data-do="fact"', "🧠 Fact") + btn('data-do="nice"', "💖 Say something nice")) +
      `<form data-form="choose"><input name="t" placeholder="pizza, burger, salad" autocomplete="off"><button>Pick one</button></form>`;
  }
  const win = (t) => { play(pick(["cheer", "party", "crowned", "starStruck"])); say(t, 3000); };
  const lose = (t) => { play(pick(["pout", "cry", "gasp", "laugh"])); say(t, 2500); };
  const GAMES = {
    catch() {
      let score = 0, left = 20, x = 45, y = 40, t = 0, hop = 0, over = false;
      const move = () => { x = rnd(82); y = rnd(74); };
      const jump = () => { move(); clearTimeout(hop); hop = setTimeout(() => { jump(); draw(true); }, Math.max(550, 1300 - score * 40)); };
      t = setInterval(() => { if (--left <= 0) { clearInterval(t); clearTimeout(hop); over = true; best("catch", score); win(`${score} stars!`); } draw(true); }, 1000); jump();
      return { html: () => (over ? `<h2>${score} ⭐</h2><p>Best ${best("catch")}</p>` + grid(btn('data-game="catch"', "Again"), "wide") : `<p>${score} ⭐ · ${left} s</p><div class="field"><button data-g="hit" style="left:${x}%;top:${y}%">⭐</button></div>`),
        on: () => { if (!over) { score++; sfx.coin(); jump(); } }, stop: () => { clearInterval(t); clearTimeout(hop); } };
    },
    react() {
      let phase = "wait", at = 0, ms = 0, t = 0;
      const arm = () => { phase = "wait"; t = setTimeout(() => { phase = "go"; at = performance.now(); draw(true); }, 1500 + rnd(3500)); };
      arm();
      return { html: () => `<button class="big ${phase}" data-g="tap">${{ wait: "Wait for green…", go: "TAP!", early: "Too early! Tap to retry", done: `${ms} ms<br><small>best ${best("react")} ms · tap to retry</small>` }[phase]}</button>`,
        on: () => { if (phase === "go") { ms = Math.round(performance.now() - at); phase = "done"; best("react", ms, true); ms < 350 ? win(`${ms} ms. Fast!`) : say(`${ms} ms`, 2000); } else if (phase === "wait") { clearTimeout(t); phase = "early"; sfx.alert(); } else arm(); }, stop: () => clearTimeout(t) };
    },
    simon() {
      const COL = ["#ff4d5e", "#5fd068", "#5ab4ff", "#ffd84d"], F = [330, 415, 523, 659];
      let seq = [], pos = 0, lit = -1, busy = true, over = false, ts = [];
      const at = (f, ms) => ts.push(setTimeout(f, ms)), flash = (i) => { lit = i; B.chirp(F[i], F[i], 0.25, "triangle", 0.12); draw(true); at(() => { lit = -1; draw(true); }, 280); };
      const next = () => { seq.push(rnd(4)); pos = 0; busy = true; seq.forEach((c, i) => at(() => flash(c), 600 + i * 480)); at(() => { busy = false; draw(true); }, 600 + seq.length * 480); };
      next();
      return { html: () => (over ? `<h2>${seq.length - 1} in a row</h2><p>Best ${best("simon")}</p>` + grid(btn('data-game="simon"', "Again"), "wide") : `<p>${busy ? "Watch…" : "Your turn"} · round ${seq.length}</p><div class="simon">${COL.map((c, i) => `<button data-g="${i}" style="background:${c};opacity:${lit === i ? 1 : 0.35}"></button>`).join("")}</div>`),
        on: (v) => { if (busy || over) return; const i = Number(v); flash(i); if (seq[pos] !== i) { over = true; best("simon", seq.length - 1); lose("Oops! Not that one"); } else if (++pos === seq.length) next(); }, stop: () => ts.forEach(clearTimeout) };
    },
    ttt() {
      const L = [[0, 1, 2], [3, 4, 5], [6, 7, 8], [0, 3, 6], [1, 4, 7], [2, 5, 8], [0, 4, 8], [2, 4, 6]];
      let c = Array(9).fill(""), end = "";
      const won = (p) => L.some((l) => l.every((i) => c[i] === p)), free = () => c.map((v, i) => (v ? -1 : i)).filter((i) => i >= 0), fin = (p) => { for (const i of free()) { c[i] = p; const w = won(p); c[i] = ""; if (w) return i; } return -1; };
      return { html: () => `<p>${end || "You are ❌"}</p><div class="ttt">${c.map((v, i) => `<button data-g="${i}">${v}</button>`).join("")}</div>` + (end ? grid(btn('data-game="ttt"', "Again"), "wide") : ""),
        on: (v) => {
          if (end || c[v]) return;
          c[v] = "❌"; sfx.click();
          if (won("❌")) { end = "You win!"; return win("You beat me!"); }
          if (!free().length) { end = "Draw"; return say("A draw!", 2000); }
          let m = fin("⭕"); if (m < 0) m = fin("❌"); if (m < 0) m = !c[4] && Math.random() < 0.7 ? 4 : pick(free());
          c[m] = "⭕";
          if (won("⭕")) { end = "I win!"; play("laugh"); say("I win! Again?", 2500); } else if (!free().length) end = "Draw";
        } };
    },
    rps() {
      const I = ["✊", "✋", "✌️"]; let you = 0, me = 0, last = "";
      return { html: () => `<h2>You ${you} : ${me} Me</h2><p>${last || "Pick one. First to 5."}</p>` + grid(I.map((x, i) => btn(`data-g="${i}"`, `<i>${x}</i>`)).join(""), "tiles3"),
        on: (v) => { const m = rnd(3), d = (Number(v) - m + 3) % 3; last = `${I[v]} vs ${I[m]} · ${d === 0 ? "draw" : d === 1 ? "you win" : "I win"}`; if (d === 1) { you++; sfx.coin(); play("pout"); } else if (d === 2) { me++; play("laugh"); } else play("question");
          if (you === 5) { win("You win the match!"); you = me = 0; } else if (me === 5) { say("I win the match!", 2500); you = me = 0; } } };
    },
    guess() {
      let n = 1 + rnd(100), lo = 1, hi = 100, tries = 0, msg = "I'm thinking of 1 to 100", cur = 50;
      return { html: () => `<p>${msg}</p><h2>${cur}</h2>` + grid(btn('data-g="-10"', "−10") + btn('data-g="-1"', "−1") + btn('data-g="1"', "+1") + btn('data-g="10"', "+10")) + grid(btn('data-g="ok"', "Guess"), "wide"),
        on: (v) => { if (v !== "ok") { cur = Math.max(1, Math.min(100, cur + Number(v))); return; } tries++;
          if (cur === n) { win(`Yes, ${n}! ${tries} tries`); n = 1 + rnd(100); lo = 1; hi = 100; tries = 0; msg = "New number! 1 to 100"; } else if (cur < n) { lo = Math.max(lo, cur + 1); msg = `Higher! ${lo} to ${hi}`; play("nod"); } else { hi = Math.min(hi, cur - 1); msg = `Lower! ${lo} to ${hi}`; play("shake"); } } };
    },
    memory() {
      const deck = ["🍎", "🚀", "🐸", "🎃", "👾", "🌙"], c = deck.concat(deck).map((v) => [Math.random(), v]).sort((a, b) => a[0] - b[0]).map((v) => v[1]);
      let up = [], done = [], turns = 0, t = 0;
      return { html: () => `<p>${turns} turns</p><div class="cards">${c.map((v, i) => `<button data-g="${i}" class="${done.includes(i) || up.includes(i) ? "up" : ""}">${done.includes(i) || up.includes(i) ? v : ""}</button>`).join("")}</div>` + (done.length === 12 ? grid(btn('data-game="memory"', "Again"), "wide") : ""),
        on: (v) => { const i = Number(v); if (up.length === 2 || up.includes(i) || done.includes(i)) return; up.push(i); sfx.click(); if (up.length < 2) return; turns++;
          if (c[up[0]] === c[up[1]]) { done = done.concat(up); up = []; sfx.coin(); if (done.length === 12) { best("memory", turns, true); win(`All pairs in ${turns} turns!`); } } else t = setTimeout(() => { up = []; draw(true); }, 800); }, stop: () => clearTimeout(t) };
    },
  };
  const JOKES = ["Why did the robot go on holiday? To recharge.", "I told my Mac a joke. It said: not responding.", "Why was the computer cold? It left its Windows open.", "What do you call a sleeping dinosaur? A dino-snore.", "I'm reading a book on anti-gravity. Can't put it down.", "Why don't skeletons fight? They don't have the guts.", "Parallel lines have so much in common. Shame they'll never meet.", "There are 10 kinds of people: those who know binary and those who don't.", "What's a frog's favourite drink? Croak-a-cola.", "Why did the pixel break up? It needed more space."];
  const FACTS = ["Octopuses have three hearts.", "Honey found in ancient tombs was still edible.", "A day on Venus is longer than its year.", "Bananas are berries. Strawberries aren't.", "Wombats make cube-shaped poo.", "Sharks are older than trees.", "A group of flamingos is a flamboyance.", "Axolotls can regrow their legs.", "The first computer bug was a real moth.", "Sound travels about four times faster in water than in air."];
  const NICE = ["You're doing better than you think.", "I like having you around.", "Your ideas are good ones.", "One small step still counts.", "You fixed harder things than this.", "I'd pick you as my human again.", "Rest is part of the work.", "You make this desk a nice place."];
  const BALL = ["Yes.", "Definitely!", "No.", "Not today.", "Ask again later.", "Looks good to me.", "I doubt it.", "Without a doubt.", "Hmm… maybe.", "Go for it!"];

  // ---------------------------------------------------------------- tools
  const todo = store.get("todo", []), diary = store.get("diary", {}), remind = Object.assign({ water: 0, eyes: 0, posture: 0 }, store.get("remind", {})), last = { water: Date.now(), eyes: Date.now(), posture: Date.now() };
  const day = (d = new Date()) => `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`;
  const REMIND = { water: ["💧 Drink water", [0, 30, 60, 90], "sipTea", "Water break! 💧"], eyes: ["👀 Rest your eyes", [0, 20, 40], "bigYawn", "Look far away for 20 seconds 👀"], posture: ["🧍 Sit up straight", [0, 30, 60], "pushUps", "Shoulders back, sit up straight!"] };
  let breath = null;
  function toolPage() {
    if (breath) return `<div class="breath"><div class="orb" id="orb"></div><h2 id="breath-t">Get ready</h2></div>` + grid(btn('data-do="breatheStop"', "Stop"), "wide");
    const d = Array.from({ length: 10 }, (_, i) => new Date(Date.now() - (9 - i) * 864e5));
    return grid(btn('data-do="cast"', "🖥️ Second screen") + btn('data-do="viz"', "🎵 Visualizer") + btn('data-do="ambient"', "🕰️ Big clock") + btn('data-do="saver"', `💤 Screensaver<small>${window.Desk.saver() ? `after ${window.Desk.saver()} min` : "off"}</small>`, window.Desk.saver() > 0) + btn('data-do="breathe"', "🌬️ Breathe") + btn('data-do="talk"', "🎙️ Speak") + btn('data-do="wake"', `👂 "Hey buddy"<small>${always ? "always listening" : "off"}</small>`, always) + (B.native && B.native.hasTorch() ? btn('data-do="torch"', "🔦 Torch", B.state.flashlight) : "")) +
      h3("Lamp") + grid([["#ffffff", "White"], ["#ffc27a", "Warm"], ["#ff3b30", "Red"], ["#5ab4ff", "Blue"], ["party", "Party"]].map((c) => btn(`data-lamp="${c[0]}"`, c[1])).join("")) +
      h3("To-do") + `<form data-form="todo"><input name="t" placeholder="Add something" maxlength="80" autocomplete="off"><button>Add</button></form>` +
      todo.map((t, i) => `<div class="todo${t.done ? " done" : ""}"><button data-todo="${i}">${t.done ? "☑" : "☐"} ${esc(t.t)}</button><button data-del="${i}" aria-label="Delete">✕</button></div>`).join("") +
      h3("Remind me") + grid(Object.keys(REMIND).map((k) => btn(`data-remind="${k}"`, `${REMIND[k][0]}<small>${remind[k] ? `every ${remind[k]} min` : "off"}</small>`, remind[k] > 0)).join(""), "tiles3") +
      h3("How are you today?") + grid(["😄", "🙂", "😐", "😔", "😤", "😴"].map((m) => btn(`data-diary="${m}"`, `<i>${m}</i>`, diary[day()] === m)).join(""), "six") +
      `<div class="days">${d.map((x) => `<span>${diary[day(x)] || "·"}<small>${"SMTWTFS"[x.getDay()]}</small></span>`).join("")}</div>`;
  }
  function stopBreath() { if (breath) clearTimeout(breath.t); breath = null; }
  function breathe() {
    breath = { t: 0, n: 0 }; draw(); B.setEmotion && B.express("calm", 90000);
    const STEPS = [["Breathe in", 4, 1], ["Hold", 4, 1], ["Breathe out", 6, 0.45]];
    const step = () => {
      if (!breath) return;
      if (breath.n >= 15) { stopBreath(); draw(); B.express("happy", 3000); return say("Nice. Feeling calmer?", 3000); }
      const s = STEPS[breath.n++ % 3], o = $("#orb");
      if (o) { o.style.transition = `transform ${s[1]}s ease-in-out`; o.style.transform = `scale(${s[2]})`; $("#breath-t").textContent = s[0]; }
      breath.t = setTimeout(step, s[1] * 1000);
    };
    breath.t = setTimeout(step, 1200); B.wakeFor(80000);
  }
  function lamp(c) {
    const l = $("#lamp");
    l.className = c === "party" ? "on party" : c ? "on" : ""; l.style.background = c && c !== "party" ? c : "";
    B.phone.brightness(c ? 100 : B.native ? 0 : B.brightnessNow(), true);
  }
  $("#lamp").addEventListener("click", () => lamp(""));

  // ---------------------------------------------------------------- one handler for every button of the panel
  body.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || b.closest("form")) return;
    const D = b.dataset; B.audio(); B.wakeFor(60000); B.state.lastTouch = Date.now();
    if (D.clip) { if (loop) { loop = D.clip; cycle(loop); return draw(true); } play(D.clip); return; }
    if (D.tile) { if (!edit) return deckRun(deck.tiles[D.tile]); deck.tiles.splice(Number(D.tile), 1); return saveDeck(); }
    if (D.add) { adding = D.add; return draw(); }
    if (D.new) { deck.tiles.push(JSON.parse(D.new)); sfx.coin(); b.classList.add("on"); store.set("deck", deck); return void mac("/deck/tiles", { tiles: deck.tiles }); }
    if (D.scene) { stopLoop(); B.wakeFor(30000); window.Chip.player.halt(); window.Chip.show(D.scene, 20); return draw(true); }
    if (D.idle) { const o = B.prefs.idleOff; B.setPrefs({ idleOff: o.includes(D.idle) ? o.filter((k) => k !== D.idle) : o.concat(D.idle) }); return draw(true); }
    if (D.mood !== undefined) { B.setEmotion(D.mood); window.Chip && window.Chip.player.halt(); sfx.boop(); return draw(true); }
    if (D.wear !== undefined) { wear(D.wear); sfx.boop(); return draw(true); }
    if (D.game) { endGame(); game = GAMES[D.game](); return draw(); }
    if (D.g !== undefined && game) { game.on(D.g); return draw(true); }
    if (D.desk) return window.Desk.tap(D);
    if (D.lamp) return lamp(D.lamp);
    if (D.todo) { const t = todo[D.todo]; t.done = !t.done; store.set("todo", todo); if (t.done) { if (todo.every((x) => x.done)) win("All done!"); else { sfx.coin(); play("bounce"); } } return draw(true); }
    if (D.del) { todo.splice(Number(D.del), 1); store.set("todo", todo); return draw(true); }
    if (D.remind) { const o = REMIND[D.remind][1]; remind[D.remind] = o[(o.indexOf(remind[D.remind]) + 1) % o.length]; last[D.remind] = Date.now(); store.set("remind", remind); return draw(true); }
    if (D.diary) { diary[day()] = D.diary; store.set("diary", diary); play({ "😄": "cheer", "🙂": "bounce", "😐": "nod", "😔": "hearts", "😤": "steam", "😴": "bigYawn" }[D.diary]); if (D.diary === "😔") say("I'm here with you.", 3000); return draw(true); }
    const DO = {
      surprise: () => { stopLoop(); play(pick(Object.keys(NAMES))); draw(true); },
      shuffle: () => { if (loop === "*") stopLoop(); else { loop = "*"; cycle("*"); } draw(true); },
      loop: () => { if (loop && loop !== "*") stopLoop(); else { loop = "dance"; cycle(loop); say("Tap a move to repeat it", 2000); } draw(true); },
      deckEdit: () => { if (adding) adding = ""; else edit = !edit; draw(true); }, talk: listen,
      wake: () => { if (!always && !(B.native && B.native.listen)) return say("Voice needs the tablet app", 3000); if (!always && !B.native.micAllowed()) { B.native.askMic(); return say("Allow the microphone, then tap again", 4000); }
        always = !always; store.set("wakeWord", always); if (always) hearAgain(); else { B.native.deaf(); ear = ""; } draw(true); },
      idle: () => { idleEdit = !idleEdit; draw(); }, gamesBack: () => { endGame(); draw(); },
      coin: () => { play("money"); setTimeout(() => say(Math.random() < 0.5 ? "Heads!" : "Tails!", 3000, true), 900); },
      dice: () => { const a = 1 + rnd(6), c = 1 + rnd(6); play("spin"); setTimeout(() => say(`🎲 ${a} + ${c} = ${a + c}`, 3500), 900); },
      ball: () => { play("hypno"); setTimeout(() => say(`🎱 ${pick(BALL)}`, 3500), 1500); },
      joke: () => { say(pick(JOKES), 6000, true); setTimeout(() => play("laugh"), 3500); }, fact: () => { play("reading"); say(pick(FACTS), 6000, true); }, nice: () => { play("hearts"); say(pick(NICE), 5000, true); },
      cast: () => { close(); B.castStart(); }, viz: () => { close(); B.visualizer(); }, ambient: window.Desk.ambient, saver: window.Desk.nextSaver, breathe, breatheStop: () => { stopBreath(); B.express("neutral", 10); draw(); },
      torch: () => { B.state.flashlight = !B.state.flashlight; B.native.torch(B.state.flashlight); draw(true); },
    }[D.do];
    if (DO) DO();
    if (D.pet !== undefined) { window.Pet.choose(D.pet); draw(true); }
  });
  body.addEventListener("submit", (e) => {
    e.preventDefault();
    const t = e.target.t.value.trim();
    if (!t) return;
    if (e.target.dataset.form === "url") { const u = /^https?:/.test(t) ? t : "https://" + t; deck.tiles.push({ url: u, label: u.replace(/^https?:..(www.)?/, "").split("/")[0].slice(0, 30) }); adding = ""; document.activeElement.blur(); return saveDeck(); }
    if (e.target.dataset.form === "note") { document.activeElement.blur(); play("nod"); return window.Desk.addNote(t); }
    if (e.target.dataset.form === "todo") { todo.push({ t, done: false }); store.set("todo", todo); document.activeElement.blur(); play("nod"); return draw(true); }
    const o = t.split(/,| or /).map((x) => x.trim()).filter(Boolean);
    document.activeElement.blur(); play("wizard"); setTimeout(() => say(`${pick(o)}!`, 4000, true), 1600);
  });

  // ---------------------------------------------------------------- by himself: reminders, messages from the Mac
  setInterval(() => {
    const t = Date.now(), L = B.state.laptop, here = L && !L.locked && (L.idle_ms || 0) < 5 * 60000;
    for (const k of Object.keys(REMIND)) {
      if (!remind[k] || t - last[k] < remind[k] * 60000) continue;
      last[k] = t;
      if (!B.night() && here) { play(REMIND[k][2]); say(REMIND[k][3], 6000, true); return; }
    }
  }, 30000);
  let seen = store.get("remoteSeen", 0);
  setInterval(() => {  // {say, clip, mood, wear} sent from the Mac: buddy.js polls /stats, this only looks at the answer
    const r = B.state.laptop && B.state.laptop.remote;
    if (!r || r.id <= seen) return;
    seen = r.id; store.set("remoteSeen", seen);
    B.wakeFor(20000);
    if (r.mood !== undefined) B.setEmotion(r.mood === "auto" ? "" : r.mood);
    if (r.wear !== undefined) wear(r.wear === "none" ? "" : r.wear);
    if (r.clip) play(r.clip === "random" ? pick(Object.keys(NAMES)) : r.clip);
    if (r.say) say(r.say, 7000, true);
    if (r.note) { window.Desk.addNote(r.note); say(`📌 ${r.note}`, 7000, true); }
    if (r.ask) ask(r.ask);
  }, 700);
  const dress = () => wear(store.get("wear", ""));
  if (window.Chip) dress(); else document.addEventListener("chip:ready", dress);
  document.addEventListener("visibilitychange", () => { if (document.hidden) stopLoop(); });
  window.Extras = { hearAgain, open, close, play, redraw: () => { if (app.classList.contains("playing") && !(document.activeElement && document.activeElement.tagName === "INPUT")) draw(true); }, ask, listen, SCENES, NAMES, EMOTIONS, WEAR, GAMES };
})();
