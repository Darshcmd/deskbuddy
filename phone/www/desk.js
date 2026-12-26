// Calendar, sticky notes, modes (Study, Movie...) and the ambient clock. extras.js shows the "Day" page and the mode buttons made here.
// The calendar is the tablet's own (Calendar.java): nothing here needs the internet, and only modes and notes from the Mac need the Mac.
(() => {
  "use strict";
  const B = window.Buddy, $ = (s) => document.querySelector(s), app = $("#app"), { store, sfx, say, state, C } = B;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const btn = (attrs, label, on) => `<button ${attrs}${on ? ' class="on"' : ""}>${label}</button>`;
  const redraw = () => window.Extras && window.Extras.redraw();

  // ---------------------------------------------------------------- calendar
  let events = [], readAt = 0;
  const cal = B.native && B.native.events ? B.native : null, warned = {};
  const allowed = () => !!cal && cal.calendarAllowed();
  function read() {  // every 10 minutes, and when the Day page opens
    if (!allowed()) return;
    readAt = Date.now();
    try { events = JSON.parse(cal.events(48)); } catch (e) { events = []; }
  }
  const clock = (t) => { const d = new Date(t); return `${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, "0")} ${d.getHours() < 12 ? "AM" : "PM"}`; };
  const inWords = (ms) => { const m = Math.ceil(ms / 60000); return m < 1 ? "now" : m < 60 ? `in ${m} min` : m < 24 * 60 ? `in ${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}` : "tomorrow"; };
  // the next event with a time: one that started less than 5 minutes ago still counts
  const next = () => events.find((e) => !e.allDay && e.start > Date.now() - 5 * 60000);
  const nextLine = () => { const e = next(); return e && e.start - Date.now() < 24 * 3600000 ? `📅 ${e.title} ${inWords(e.start - Date.now())}` : ""; };
  function meetings() {
    if (allowed() && Date.now() - readAt > 10 * 60000) read();
    const e = next();
    if (!e || B.night()) return;
    const left = (e.start - Date.now()) / 60000, step = left <= 1 && left > -2 ? 1 : left <= 10 && left > 1 ? 10 : 0, key = `${e.start}/${e.title}/${step}`;
    if (!step || warned[key]) return;
    warned[key] = 1;
    B.wakeFor(20000); sfx.alert(); B.express("surprised", 1500);
    say(step === 1 ? `${e.title} is starting!` : `${e.title} ${inWords(e.start - Date.now())}`, 8000, true);
  }

  // ---------------------------------------------------------------- sticky notes
  const COLOURS = ["#ffe066", "#8df0c0", "#ffb3c7", "#9fd8ff"];
  let notes = store.get("notes", []);
  const keep = () => { store.set("notes", notes); glance(); redraw(); };
  function addNote(t) { notes.unshift({ t: String(t).slice(0, 200), c: (notes.length ? notes[0].c + 1 : 0) % COLOURS.length }); notes = notes.slice(0, 12); keep(); }

  function dayPage() {
    if (allowed()) read();
    const today = new Date().toDateString();
    const list = events.map((e) => `<div class="event${e.start < Date.now() && !e.allDay ? " live" : ""}" style="border-color:${/^#\w{6}$/.test(e.color) ? e.color : "#38e8f4"}"><b>${esc(e.title)}</b><small>${new Date(e.start).toDateString() === today || e.start < Date.now() ? "" : "Tomorrow · "}${e.allDay ? "all day" : `${clock(e.start)} – ${clock(e.end)}`}${e.place ? " · " + esc(e.place) : ""}</small></div>`).join("");
    return "<h3>Calendar</h3>" + (!cal ? "<p>The calendar needs the tablet app.</p>" : !allowed() ? `<div class="grid wide">${btn('data-desk="cal"', "📅 Show my calendar")}</div>` : list || "<p>Nothing today or tomorrow.</p>") +
      '<h3>Sticky notes</h3><form data-form="note"><input name="t" placeholder="Write a note" maxlength="200" autocomplete="off"><button>Stick</button></form>' +
      `<div class="notes">${notes.map((n, i) => `<button data-desk="note" data-i="${i}" style="background:${COLOURS[n.c]}">${esc(n.t)}<small>tap to remove</small></button>`).join("")}</div>`;
  }

  // ---------------------------------------------------------------- modes: a few switches on both devices in one tap; a second tap puts them back
  const quiet = (on) => { state.hush = on; }, dimTo = (n) => B.phone.brightness(n, true);
  const MODES = {
    study: ["📚", "Study", ["pause", "awakeOn"], () => { quiet(true); B.timer.focus(); B.go(3); }, () => B.timer.pause()],
    movie: ["🎬", "Movie", ["darkOn", "awakeOn"], () => { quiet(true); dimTo(5); ambient(true); }],
    meeting: ["💼", "Meeting", ["pause", "awakeOn"], () => { quiet(true); ambient(true); }],
    music: ["🎵", "Music", ["muteOff", "play"], () => B.visualizer(), () => B.go(0)],
    sleep: ["🌙", "Sleep", ["pause", "awakeOff", "displayOff"], () => { quiet(true); dimTo(1); ambient(true); }],
  };
  let mode = "", undo = [];
  const steps = (list) => fetch(C.laptop + "/deck/mode", { method: "POST", body: JSON.stringify({ steps: list }) }).then((r) => r.json()).catch(() => null);
  async function endMode() {
    if (!mode) return;
    const was = mode, back = undo;
    mode = ""; undo = [];
    quiet(false); ambient(false);
    if (was === "movie" || was === "sleep") dimTo(B.native ? 0 : B.brightnessNow());
    if (MODES[was][4]) MODES[was][4]();
    if (back.length) await steps(back);
  }
  async function setMode(m) {
    const again = m === mode;
    await endMode();
    if (again) { say("Back to normal", 2000); return redraw(); }
    mode = m;
    if (window.Extras) window.Extras.close();
    MODES[m][3]();
    const r = await steps(MODES[m][2]);
    if (mode === m) undo = (r && r.before) || [];
    else if (r && r.before && r.before.length) steps(r.before);  // switched off while the Mac was still answering
    if (!r) say("The Mac isn't answering: only the tablet changed", 4000);
  }
  const modeRow = () => `<div class="grid modes">${Object.keys(MODES).map((k) => btn(`data-desk="mode" data-mode-id="${k}"`, `<i>${MODES[k][0]}</i>${MODES[k][1]}`, mode === k)).join("")}</div>`;

  // ---------------------------------------------------------------- ambient clock: redrawn once a minute, and moved a little so it can't burn in
  const pane = $("#ambient");
  let on = false, byItself = false, from = 0;
  function paint() {
    const d = new Date(), w = B.weatherNow(), L = state.laptopOnline && state.laptop, m = L && L.media && L.media.status === "Playing" ? L.media : null, note = notes[0];
    pane.innerHTML = `<div style="transform:translate(${Math.round(Math.sin(d.getMinutes()) * 3)}vmin,${Math.round(Math.cos(d.getMinutes() * 1.7) * 4)}vmin)">` +
      `<b>${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, "0")}</b><span>${d.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" })}${w ? ` · ${w.icon} ${w.temp}°` : ""}</span>` +
      [nextLine(), m ? `♪ ${m.title}${m.artist ? " · " + m.artist : ""}` : "", note ? `📌 ${note.t}` : ""].filter(Boolean).map((t) => `<p>${esc(t)}</p>`).join("") + "</div>";
  }
  function ambient(show, auto) {
    if (show === on) return;
    on = show; byItself = !!auto;
    app.classList.toggle("ambient", on);
    if (on) { from = B.screen(); $("#drawer").classList.remove("open"); B.go(1); paint(); } else { pane.innerHTML = ""; B.go(from); }
  }
  pane.addEventListener("click", () => { state.lastTouch = Date.now(); if (!byItself && ["movie", "meeting", "sleep"].includes(mode)) endMode(); else ambient(false); });

  // ---------------------------------------------------------------- once a minute
  const SAVER = [0, 5, 15, 30];
  let saver = store.get("saver", 15);
  const macIdle = () => { const L = state.laptop; return !state.laptopOnline || !L || L.locked || (L.idle_ms || 0) > 5 * 60000; };
  function glance() {  // the line under the clock
    const t = [nextLine(), notes.length ? "📌 " + notes[0].t : ""].filter(Boolean);
    $("#c-glance").innerHTML = t.map((x) => `<span>${esc(x)}</span>`).join("");
  }
  function minute() {
    meetings(); glance();
    if (on && !byItself) return paint();
    const rest = saver && macIdle() && !B.timer.running() && !app.classList.contains("playing") && Date.now() - state.lastTouch > saver * 60000;
    if (on && !rest) return ambient(false);
    if (on) return paint();
    if (rest) ambient(true, true);
  }
  setTimeout(function beat() { minute(); setTimeout(beat, 60000 - (Date.now() % 60000) + 50); }, 3000);
  document.addEventListener("buddy:back", () => { if (on && byItself) ambient(false); });
  window.onCalendar = () => { read(); glance(); redraw(); };  // the answer to Android's question

  window.Desk = { dayPage, modeRow, addNote, setMode, ambient: () => { if (window.Extras) window.Extras.close(); ambient(true); }, nextLine, MODES, isOn: () => on, mode: () => mode,
    saver: () => saver, nextSaver: () => { saver = SAVER[(SAVER.indexOf(saver) + 1) % SAVER.length]; store.set("saver", saver); redraw(); },
    tap(D) {
      if (D.desk === "cal") cal.askCalendar();
      if (D.desk === "note") { notes.splice(Number(D.i), 1); keep(); }
      if (D.desk === "mode") setMode(D.modeId);
    } };
  if (allowed()) read();
  glance();
})();
