"""Controlling this Mac from the tablet: the Deck (a grid of buttons the user arranges), its sliders, spoken commands and what
the Mac can send to the tablet. Actions are a fixed list; apps and Shortcuts are started by name, only if they are installed."""
import ctypes
import difflib
import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from urllib.parse import quote_plus

import files
from platforms import proc

APP = os.path.expanduser("~/Applications/deskbuddy.app")
APP_DIRS = ("/Applications", "/Applications/Utilities", "/System/Applications", "/System/Applications/Utilities", os.path.expanduser("~/Applications"))
ACTIONS = {  # id: label (the page has the pictures)
    "playPause": "Play / pause", "next": "Next track", "previous": "Previous track", "louder": "Louder", "quieter": "Quieter", "mute": "Mute",
    "brighter": "Brighter", "dimmer": "Dimmer", "dark": "Dark mode", "awake": "Keep awake", "lock": "Lock Mac", "displayOff": "Screen off",
    "screenshot": "Screenshot", "mission": "Mission Control", "desktop": "Show desktop", "find": "Find my Mac", "cast": "Second screen"}
DEFAULT = [{"do": k} for k in ("playPause", "previous", "next", "mute")] + [{"app": a} for a in ("Finder", "Safari", "Music", "Notes", "Calendar", "System Settings")] + \
    [{"do": k} for k in ("cast", "mission", "screenshot", "dark", "awake", "lock")]
MAX_TILES = 48


def private(name):
    return ctypes.CDLL(f"/System/Library/PrivateFrameworks/{name}.framework/{name}")


def jxa(script, *args):
    return proc.run("osascript", "-l", "JavaScript", "-e", 'ObjC.import("AppKit");' + script, *args) or ""


class MacTools:
    """Also the base of WinTools (win_tools.py), which replaces what talks to the computer."""
    ACTIONS, DEFAULT = ACTIONS, DEFAULT

    def __init__(self, folder):
        self.awake, self.folder, self.file, self.lock = None, folder, os.path.join(folder, "deck.json"), threading.Lock()
        self.found, self.found_at = {}, 0.0
        try:
            with open(self.file, encoding="utf-8") as f:
                self.tiles = self.clean(json.load(f))
        except (OSError, ValueError):
            self.tiles = self.DEFAULT

    # ---- levels and switches
    @staticmethod
    def volume():
        m = re.search(r"output volume:(\d+).*output muted:(true|false)", proc.run("osascript", "-e", "get volume settings") or "")
        return (int(m[1]), m[2] == "true") if m else (None, False)

    @staticmethod
    def set_volume(level):
        proc.run("osascript", "-e", f"set volume output volume {max(0, min(100, int(level)))}")
        if level > 0:
            proc.run("osascript", "-e", "set volume output muted false")

    @staticmethod
    def display():
        return private("DisplayServices"), ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics").CGMainDisplayID()

    def brightness(self):
        try:
            lib, main = self.display()
            v = ctypes.c_float()
            return round(v.value * 100) if lib.DisplayServicesGetBrightness(main, ctypes.byref(v)) == 0 else None
        except (OSError, AttributeError):
            return None

    def set_brightness(self, level):
        try:
            lib, main = self.display()
            lib.DisplayServicesSetBrightness(main, ctypes.c_float(max(5, min(100, int(level))) / 100))
        except (OSError, AttributeError):
            pass

    def state(self):
        level, muted = self.volume()
        try:
            dark = private("SkyLight").SLSGetAppearanceThemeLegacy() & 1 == 1
        except (OSError, AttributeError):
            dark = False
        return {"volume": level, "muted": muted, "brightness": self.brightness(), "dark": dark, "awake": bool(self.awake and self.awake.poll() is None)}

    def level(self, d):
        for key, put in (("volume", self.set_volume), ("brightness", self.set_brightness)):
            if isinstance(d.get(key), (int, float)):
                put(d[key])
        return self.state()

    STEPS = ("play", "pause", "muteOn", "muteOff", "darkOn", "darkOff", "awakeOn", "awakeOff", "displayOff")

    def steps(self, names):
        """A mode of the page (Study, Movie...): the switches in their given order. {before} has the steps that undo them."""
        was = self.state()
        names = [n for n in names if n in self.STEPS][:12] if isinstance(names, list) else []
        for n in names:
            self.do(n)
        undo = {"mute": was["muted"], "dark": was["dark"], "awake": was["awake"]}
        return {"ok": True, "before": [k + ("On" if on else "Off") for k, on in undo.items() if any(n.startswith(k) for n in names)]}

    def do(self, action):
        """Runs one of ACTIONS (cast is the page's own). False: unknown."""
        if action in ("louder", "quieter"):
            level = self.volume()[0]
            if level is not None:
                self.set_volume(level + (10 if action == "louder" else -10))
        elif action in ("muteOn", "muteOff"):
            proc.run("osascript", "-e", f"set volume output muted {'true' if action == 'muteOn' else 'false'}")
        elif action in ("awakeOn", "awakeOff"):
            if (action == "awakeOn") != bool(self.awake and self.awake.poll() is None):
                self.do("awake")
        elif action == "mute":
            proc.run("osascript", "-e", f"set volume output muted {'false' if self.volume()[1] else 'true'}")
        elif action in ("brighter", "dimmer"):
            self.set_brightness((self.brightness() or 50) + (10 if action == "brighter" else -10))
        elif action in ("playPause", "next", "previous", "play", "pause"):
            private("MediaRemote").MRMediaRemoteSendCommand({"play": 0, "pause": 1, "playPause": 2, "next": 4, "previous": 5}[action], None)
        elif action in ("dark", "darkOn", "darkOff"):
            lib = private("SkyLight")
            on = {"darkOn": True, "darkOff": False}.get(action, lib.SLSGetAppearanceThemeLegacy() & 1 == 0)
            lib.SLSSetAppearanceThemeLegacy(ctypes.c_bool(on))
        elif action == "lock":
            private("login").SACLockScreenImmediate()
        elif action == "displayOff":
            proc.run("pmset", "displaysleepnow")
        elif action == "screenshot":
            proc.run("open", "-a", "Screenshot")
        elif action == "mission":
            proc.run("open", "-a", "Mission Control")
        elif action == "desktop":
            proc.run("open", "-a", "Mission Control", "--args", "1")
        elif action == "find":
            threading.Thread(target=lambda: [proc.run("afplay", "/System/Library/Sounds/Glass.aiff") for _ in range(4)], daemon=True).start()
        elif action == "awake":
            if self.awake and self.awake.poll() is None:
                self.awake.terminate()
                self.awake = None
            else:  # at most 4 hours; ends with the bridge (-w)
                self.awake = subprocess.Popen(["caffeinate", "-di", "-t", "14400", "-w", str(os.getpid())])
        else:
            return False
        return True

    # ---- apps and Shortcuts
    def apps(self):
        """{name: path} of what is installed, looked up at most once a minute."""
        if time.monotonic() - self.found_at > 60 or not self.found:
            found = {"Finder": "/System/Library/CoreServices/Finder.app"}
            for d in APP_DIRS:
                try:
                    for f in sorted(os.listdir(d)):
                        if f.endswith(".app"):
                            found.setdefault(f[:-4], os.path.join(d, f))
                        elif os.path.isdir(os.path.join(d, f)) and d == "/Applications":  # one folder deep: suites
                            for g in os.listdir(os.path.join(d, f)):
                                if g.endswith(".app"):
                                    found.setdefault(g[:-4], os.path.join(d, f, g))
                except OSError:
                    pass
            if os.path.isdir("/System/Volumes/Preboot/Cryptexes/App/System/Applications/Safari.app"):
                found.setdefault("Safari", "/Applications/Safari.app")
            self.found, self.found_at = found, time.monotonic()
        return self.found

    @staticmethod
    def shortcuts():
        return [s for s in (proc.run("shortcuts", "list") or "").splitlines() if s.strip()]

    @staticmethod
    def running():
        try:
            return json.loads(jxa("JSON.stringify($.NSWorkspace.sharedWorkspace.runningApplications.js.filter(a=>a.activationPolicy==0).map(a=>a.localizedName.js.replace(/\\u200e/g,'')))"))
        except ValueError:
            return []

    def quit(self, name):
        """Asks the app to quit, as Cmd-Q does: it can still ask about unsaved work."""
        return jxa("function run(a){const l=$.NSWorkspace.sharedWorkspace.runningApplications.js.filter(x=>x.activationPolicy==0&&x.localizedName.js.replace(/\\u200e/g,'')==a[0]);l.forEach(x=>x.terminate);return l.length}", name).strip() not in ("", "0")

    def icon(self, name):
        """A 128 px PNG of an installed app's icon, made once and kept."""
        path = self.apps().get(name)
        if not path:
            return None
        cache = os.path.join(self.folder, "icons", hashlib.sha256(path.encode()).hexdigest()[:20] + ".png")
        with self.lock:
            if not os.path.exists(cache):
                os.makedirs(os.path.dirname(cache), exist_ok=True)
                self.draw_icon(path, cache)
        try:
            with open(cache, "rb") as f:
                return f.read()
        except OSError:
            return None

    @staticmethod
    def draw_icon(path, cache):
        jxa("""function run(a){const i=$.NSWorkspace.sharedWorkspace.iconForFile(a[0]);
                    const r=$.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(null,128,128,8,4,true,false,$.NSCalibratedRGBColorSpace,0,0);
                    $.NSGraphicsContext.saveGraphicsState;$.NSGraphicsContext.setCurrentContext($.NSGraphicsContext.graphicsContextWithBitmapImageRep(r));
                    i.drawInRect($.NSMakeRect(0,0,128,128));$.NSGraphicsContext.restoreGraphicsState;
                    r.representationUsingTypeProperties($.NSBitmapImageFileTypePNG,$()).writeToFileAtomically(a[1],true)}""", path, cache)

    # ---- the Deck
    @staticmethod
    def clean(tiles):
        out = []
        for t in tiles if isinstance(tiles, list) else []:
            if not isinstance(t, dict):
                continue
            if t.get("do") in ACTIONS:
                out.append({"do": t["do"]})
            elif isinstance(t.get("app"), str):
                out.append({"app": t["app"][:80]})
            elif isinstance(t.get("shortcut"), str):
                out.append({"shortcut": t["shortcut"][:80]})
            elif isinstance(t.get("url"), str) and re.fullmatch(r"https?://[^\s\"'<>]{3,300}", t["url"]):
                out.append({"url": t["url"], "label": str(t.get("label") or "")[:30]})
        return out[:MAX_TILES]

    def deck(self):
        return {"tiles": self.tiles, "state": self.state(), "running": self.running()}

    def library(self):
        return {"actions": self.ACTIONS, "apps": sorted(self.apps(), key=str.lower), "shortcuts": self.shortcuts()}

    def save(self, tiles):
        self.tiles = self.clean(tiles)
        with open(self.file + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.tiles, f)
        os.replace(self.file + ".tmp", self.file)
        return {"tiles": self.tiles}

    @staticmethod
    def open(what):
        return proc.complete(["open", what], timeout=10).returncode == 0

    def run(self, t):
        t = (self.clean([t]) or [{}])[0]
        if "do" in t:
            return self.do(t["do"])
        if "app" in t:
            path = self.apps().get(t["app"])
            return bool(path) and self.open(path)
        if "url" in t:
            return self.open(t["url"])
        if "shortcut" in t and t["shortcut"] in self.shortcuts():
            subprocess.Popen(["shortcuts", "run", t["shortcut"]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        return False

    # ---- spoken commands: what the page does not know itself (extras.js) comes here as text
    def match(self, said, names):
        said = said.lower().strip()
        low = {n.lower(): n for n in names}
        if said in low:
            return low[said]
        part = [n for k, n in low.items() if len(said) > 2 and (said in k.split() or k.startswith(said) or k in said)]
        close = difflib.get_close_matches(said, low, 1, 0.75)
        return min(part, key=len) if part else low[close[0]] if close else None

    def ask(self, text):
        """{reply} after doing it, or {} when it is not something this Mac can do."""
        if (r := files.ask(files.tidy(text), self.apps(), lambda what: self.match(what, self.apps()))) is not None:
            return r  # "open my resume pdf", "open the downloads folder"
        s = re.sub(r"[^\w\s.%/:-]", "", text.lower()).strip().rstrip(".")
        s = re.sub(r"^(please|can you|could you|would you)\s+|\s+(please|for me)$", "", s)
        if m := re.fullmatch(r"(?:open|launch|start|switch to|go to|show(?: me)?) (?:the )?(.+?)(?: app)?", s):
            what = m[1]
            if re.fullmatch(r"[\w-]+(\.[\w-]+)+(/\S*)?", what):
                return {"reply": f"Opening {what}"} if self.run({"url": "https://" + what}) else {}
            if app := self.match(what, self.apps()):
                return {"reply": f"Opening {app}"} if self.run({"app": app}) else {"reply": f"{app} didn't open"}
            return {"reply": f"I can't find {what} on the Mac"} if not s.startswith("show") else {}
        if m := re.fullmatch(r"(?:quit|close|exit) (?:the )?(.+?)(?: app)?", s):
            app = self.match(m[1], self.running())
            return {"reply": f"Closing {app}" if app and self.quit(app) else f"{m[1]} isn't open"}
        if m := re.fullmatch(r"(?:search|google|look up|search for|search the web for) (?:for )?(.+)", s):
            self.run({"url": "https://duckduckgo.com/?q=" + quote_plus(m[1])})
            return {"reply": f"Searching for {m[1]}"}
        if m := re.fullmatch(r"run (?:the )?(?:shortcut )?(.+?)(?: shortcut)?", s):
            name = {k.lower(): k for k in self.shortcuts()}.get(m[1])  # exact names only: a Shortcut can do anything
            return {"reply": f"Running {name}"} if name and self.run({"shortcut": name}) else {"reply": f"No shortcut called {m[1]}"}
        words = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "ten": 10, "zero": 0, "half": 50, "max": 100, "full": 100, "maximum": 100}
        n = re.search(r"\b(\d{1,3})\b", s)
        n = int(n[1]) if n else next((v for k, v in words.items() if re.search(rf"\b{k}\b", s)), None)
        down = re.search(r"\b(down|lower|quieter|decrease|reduce|dimmer|dim|less)\b", s)
        if re.search(r"\bunmute\b", s):
            return {"reply": "Sound on"} if not self.volume()[1] or self.do("mute") else {}
        if re.search(r"\bmute\b", s):
            return {"reply": "Muted"} if self.volume()[1] or self.do("mute") else {}
        if re.search(r"\b(volume|louder|quieter|sound)\b", s):
            self.set_volume(n) if n is not None else self.do("quieter" if down else "louder")
            return {"reply": f"Volume {self.volume()[0]}"}
        if re.search(r"\b(brightness|brighter|dimmer|dim)\b", s):
            self.set_brightness(n) if n is not None else self.do("dimmer" if down else "brighter")
            return {"reply": f"Brightness {self.brightness()}"}
        for pattern, action, reply in (
                (r"\b(next|skip)\b", "next", "Next one"), (r"\b(previous|last song|go back)\b", "previous", "Previous one"), (r"\b(pause|stop the music|stop music|stop playing)\b", "pause", "Paused"),
                (r"^(play|resume)( music| the music| song| it)?$", "play", "Playing"), (r"\block\b", "lock", "Locking"), (r"\b(screen|display)\b.*\b(off|sleep)\b|\bturn off the (screen|display)\b", "displayOff", "Screen off"),
                (r"\blight mode\b|\bdark mode off\b", "darkOff", "Light mode"), (r"\bdark mode\b", "darkOn", "Dark mode"), (r"\bscreen ?shot\b", "screenshot", "Ready for a screenshot"),
                (r"\bmission control\b|\ball windows\b", "mission", "Here are your windows"), (r"\bshow (the )?desktop\b", "desktop", "Here's the desktop"), (r"\b(find|where is|wheres) my (mac|laptop|computer)\b", "find", "Listen!")):
            if re.search(pattern, s):
                return {"reply": reply} if self.do(action) else {}
        if re.search(r"\b(keep|stay) (the mac )?awake\b|\bdont sleep\b", s):
            if not self.state()["awake"]:
                self.do("awake")
            return {"reply": "Staying awake for 4 hours"}
        return {}

    def hear(self, wav, hints=True):
        """Speech to text by macOS itself, on this Mac and offline (deskbuddy.app does it: macOS asks once for its permission)."""
        if wav[:4] != b"RIFF" or not os.path.isdir(APP):
            return {"error": "no speech"}
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, "in.wav"), os.path.join(d, "out.json")
            with open(src, "wb") as f:
                f.write(wav)
            hints = list(self.apps())[:90] if hints else []
            try:
                proc.complete(["open", "-W", "-n", "-g", APP, "--args", "--transcribe", src, out, json.dumps(hints)], timeout=60)
                with open(out, encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError, proc.SubprocessError):
                return {"error": "speech recognition didn't answer"}


class Remote:
    """The last thing the Mac asked the buddy to do; the page sees it in /stats and does it once."""
    KEYS = {"say": 200, "clip": 30, "mood": 20, "wear": 20, "ask": 200, "note": 200}

    def __init__(self):
        self.last = None

    def send(self, d):
        msg = {k: d[k][:n] for k, n in self.KEYS.items() if isinstance(d.get(k), str)}
        if not msg:
            return False
        self.last = dict(msg, id=int(time.time() * 1000), at=time.time())
        return True

    def pending(self):
        if not self.last or time.time() - self.last["at"] > 20:
            return None
        return {k: v for k, v in self.last.items() if k != "at"}
