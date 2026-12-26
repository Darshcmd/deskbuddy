"""macOS backend: PC stats (psutil), the network for the phone link, idle time and the lock state (CoreGraphics), the
mouse pointer for Chip's eyes (CGEvent, needs no permission), and typing into the focused window (CGEvent keyboard
events with a Unicode string). ctypes + psutil only, no PyObjC.
Imports cleanly on every OS; the frameworks are loaded on first use, and only on macOS.
Typing needs Accessibility for the Python that runs the bridge (System Settings → Privacy & Security → Accessibility):
macOS gives it to that Python, so any background program run by the same Python could post keys too."""
import ctypes
import math
import os
import platform
import re
import socket
import sys
import threading
import time

from . import base, macsense, psstats
from .base import *  # noqa: F401,F403
from .base import TypingError, caps as _none, interface
from .proc import run
from textclean import typable, utf16_units  # noqa: F401  laptop/textclean.py (every entry point has laptop/ on sys.path)

IS_MAC = sys.platform == "darwin"
APP = os.path.expanduser("~/Applications/deskbuddy.app")

NAME = "macos"
LAUNCH_AGENT = "org.deskbuddy.bridge"  # ~/Library/LaunchAgents/<label>.plist, made by install.py (doctor checks it)
ACCESSIBILITY_PANE = "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
ACCESSIBILITY_HELP = "Allow Python in System Settings → Privacy & Security → Accessibility, then try again"


# ---------------------------------------------------------------- the network (S2)

def _summary(iface):
    return run("ipconfig", "getsummary", iface, timeout=6) if iface else ""


def is_wireless(iface):
    if re.search(r"InterfaceType\s*:\s*WiFi", _summary(iface)):
        return True
    ports = run("networksetup", "-listallhardwareports", timeout=6)
    return bool(iface) and bool(re.search(r"Hardware Port: (Wi-Fi|AirPort)\s*\nDevice: " + re.escape(iface) + r"\s*$",
                                          ports, re.M))


def wifi_ssid(iface):
    """(SSID, security) from `ipconfig getsummary`; macOS 14+ shows <redacted> unless the app may use Location
    Services: then (None, None). security: "" for an open network, "unknown" when not listed."""
    out = _summary(iface)
    m = re.search(r"^\s*SSID\s*:\s*(.+?)\s*$", out, re.M)
    if not m or m.group(1).lower() in ("<redacted>", "<private>"):
        return None, None
    sec = re.search(r"^\s*Security\s*:\s*(.+?)\s*$", out, re.M)
    sec = sec.group(1) if sec else "unknown"
    return m.group(1), "" if sec.lower() in ("none", "open") else sec


# ---------------------------------------------------------------- stats (psutil, platforms/psstats.py)

class Sampler(psstats.Sampler):
    """psutil plus the load average. The disk is the Data volume (where your files are; "/" is the sealed system)."""
    disk_root = "/System/Volumes/Data" if os.path.isdir("/System/Volumes/Data") else "/"
    load = True

    def sample(self):
        out, mac = super().sample(), sense()
        if mac:
            temps = psstats.attempt(mac.temps) or out["temps"]
            out.update(gpu=psstats.attempt(mac.gpu), temps=temps, temp=temps["cpu"])
            if out["battery"] is not None:
                out["bat"] = dict(out["bat"], **psstats.attempt(mac.battery, {}))
            dbm = playing.get().get("dbm")
            playing.look()
            out["wifi"] = {"iface": "Wi-Fi", "dbm": dbm} if dbm else None
        return out


# ---------------------------------------------------------------- what macsense.py reads: volume, media, key counts

_sense, playing = [], macsense.Playing()


def sense():
    """The one macsense.Mac, or None (not macOS, or a framework changed)."""
    if not _sense:
        _sense.append(psstats.attempt(macsense.Mac) if IS_MAC else None)
    return _sense[0]


def volume():
    return psstats.attempt(sense().volume, (None, None)) if sense() else (None, None)


def volume_control(action):
    mac = sense()
    if not mac:
        return
    level, muted = mac.volume()
    if action == "mute":
        mac.set_muted(not muted)
    elif level is not None:
        mac.set_volume(level + (5 if action == "up" else -5))


def media_status():
    p = playing.get() if IS_MAC else {}
    if not p.get("title"):
        return None
    return {"name": p.get("player") or "", "player": p.get("player") or "Mac", "status": "Playing" if p.get("playing") else "Paused",
            "title": p["title"], "artist": p.get("artist") or "", "art": playing.art_id}


def media_control(action):
    ctypes.CDLL("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote").MRMediaRemoteSendCommand(
        {"playpause": 2, "next": 4, "previous": 5}[action], None)


class KeyCounter:
    def count(self):
        return sense().keys() if sense() else None


# ---------------------------------------------------------------- other apps' notifications

def app_name(bundle, known={}):  # noqa: B006  (a cache)
    """"com.tinyspeck.slackmacgap" -> "Slack", from Spotlight."""
    if bundle not in known:
        found = run("mdfind", f'kMDItemCFBundleIdentifier == "{bundle}"', timeout=6).splitlines() if re.fullmatch(r"[\w.-]+", bundle) else []
        known[bundle] = os.path.basename(found[0])[:-4] if found and found[0].endswith(".app") else bundle.rsplit(".", 1)[-1]
    return known[bundle]


def watch_notifications(on_note):
    """Which app each notification came from, out of the system log. What it says isn't in there, and isn't asked for."""
    from .proc import DEVNULL, PIPE, popen
    if not IS_MAC:
        return
    while True:
        # the shell waits on a pipe only the bridge holds, so `log` ends with the bridge however that ends
        p = popen(["/bin/sh", "-c", 'log stream --style compact --predicate "$0" & cat >/dev/null; kill $!',
                   'process == "usernoted" AND category == "application" AND eventMessage BEGINSWITH "Delivering <NotificationRecord"'],
                  stdin=PIPE, stdout=PIPE, stderr=DEVNULL)
        for line in p.stdout:
            m = re.search(r'Delivering <NotificationRecord app:"([\w.-]+)" ident:"([^"]*)"', line)
            if m:
                on_note(app_name(m[1]), m[2], "", False)  # the id stands in for the title: it tells two notifications apart
        p.wait()
        time.sleep(5)


# ---------------------------------------------------------------- sound for the visualizer

class Listener:
    """deskbuddy.app --listen, which macOS lets hear what the Mac plays once you allow it, looking like the Popen the bridge expects."""

    def __init__(self, rate):
        self.stdout, self.link, self.waiting = self, None, b""
        self.server = socket.create_server(("127.0.0.1", 0))
        self.server.settimeout(30)
        run("open", "-n", "-g", "-a", APP, "--args", "--listen", str(self.server.getsockname()[1]), str(rate), timeout=15)

    def read(self, n):
        """n bytes; silence when nothing arrives for half a second; b"" when the app has gone."""
        try:
            if not self.link:
                self.link = self.server.accept()[0]
                self.link.settimeout(0.5)
            while len(self.waiting) < n:
                got = self.link.recv(65536)
                if not got:
                    return b""
                self.waiting += got
        except (TimeoutError, socket.timeout):
            return bytes(n) if self.link else b""
        except OSError:
            return b""
        if len(self.waiting) > 8 * n:  # fell behind: keep to what is playing now
            self.waiting = self.waiting[-2 * n:]
        out, self.waiting = self.waiting[:n], self.waiting[n:]
        return out

    def kill(self):
        for s in (self.link, self.server):
            if s:
                s.close()

    def wait(self):
        time.sleep(1)  # don't start it again and again if it can't run


def spectrum(n):
    """Apple's vector library: a few microseconds where Python needs milliseconds."""
    try:
        lib = ctypes.CDLL(FRAMEWORKS + "Accelerate.framework/Accelerate")
        lib.vDSP_DFT_zop_CreateSetup.restype = ctypes.c_void_p
        lib.vDSP_DFT_zop_CreateSetup.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int]
        lib.vDSP_DFT_Execute.argtypes = [ctypes.c_void_p] * 5
        lib.vDSP_DFT_Execute.restype = None
        setup = lib.vDSP_DFT_zop_CreateSetup(None, n, 1)
    except (OSError, AttributeError):
        return None
    if not setup:
        return None
    row = ctypes.c_float * n
    zero, re_, im = row(), row(), row()

    def magnitudes(samples):
        lib.vDSP_DFT_Execute(setup, row(*samples), zero, re_, im)
        return [math.hypot(a, b) for a, b in zip(re_[:n // 2], im[:n // 2])]
    return magnitudes


def audio_monitor(rate):
    return Listener(rate) if can_listen() else None


def can_listen():
    v = [int(x) for x in re.findall(r"\d+", platform.mac_ver()[0])[:2]]
    return IS_MAC and v >= [14, 2] and os.path.isdir(APP)


# ---------------------------------------------------------------- CoreGraphics / CoreFoundation / Accessibility

FRAMEWORKS = "/System/Library/Frameworks/"
kCFStringEncodingUTF8 = 0x08000100
kCGEventSourceStateHIDSystemState = 1
kCGAnyInputEventType = 0xFFFFFFFF   # ~0 as a CGEventType (uint32)
kCGHIDEventTap = 0
VK_ANSI_A = 0          # any key code: the Unicode string is what apps read
CHUNK = 20             # UTF-16 units per event: CGEventKeyboardSetUnicodeString keeps no more than 20
CHUNK_PAUSE = 0.008    # s between events, so a slow app keeps up

MAX_DISPLAYS = 16
POINTER_POLL = 0.1     # s between looks at the pointer, and the smallest move reported (px): as the GNOME extension does
POINTER_MIN_MOVE = 3


class CGPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class CGRect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double), ("w", ctypes.c_double), ("h", ctypes.c_double)]


_libs_lock = threading.Lock()
_libs_cache = []


def _libs():
    """(CoreGraphics, CoreFoundation, ApplicationServices) with argument types set, or None (not macOS, or a
    framework missing). Loaded once."""
    with _libs_lock:
        if not _libs_cache:
            _libs_cache.append(_load() if IS_MAC else None)
        return _libs_cache[0]


def _load():
    from ctypes import POINTER, c_bool, c_double, c_long, c_uint16, c_uint32, c_uint64, c_ulong, c_void_p, c_char_p
    try:
        cg = ctypes.CDLL(FRAMEWORKS + "CoreGraphics.framework/CoreGraphics")
        cf = ctypes.CDLL(FRAMEWORKS + "CoreFoundation.framework/CoreFoundation")
        ax = ctypes.CDLL(FRAMEWORKS + "ApplicationServices.framework/ApplicationServices")
        sig = [  # (function, argtypes, restype); ctypes functions can't be dict keys
            (cg.CGEventSourceSecondsSinceLastEventType, [ctypes.c_int32, c_uint32], c_double),
            (cg.CGSessionCopyCurrentDictionary, [], c_void_p),
            (cg.CGEventCreateKeyboardEvent, [c_void_p, c_uint16, c_bool], c_void_p),
            (cg.CGEventKeyboardSetUnicodeString, [c_void_p, c_ulong, POINTER(c_uint16)], None),
            (cg.CGEventKeyboardGetUnicodeString, [c_void_p, c_ulong, POINTER(c_ulong), POINTER(c_uint16)], None),
            (cg.CGEventSetFlags, [c_void_p, c_uint64], None),
            (cg.CGEventGetFlags, [c_void_p], c_uint64),
            (cg.CGEventPost, [c_uint32, c_void_p], None),
            (cg.CGEventCreate, [c_void_p], c_void_p),
            (cg.CGEventGetLocation, [c_void_p], CGPoint),
            (cg.CGGetActiveDisplayList, [c_uint32, POINTER(c_uint32), POINTER(c_uint32)], ctypes.c_int32),
            (cg.CGDisplayBounds, [c_uint32], CGRect),
            (cg.CGMainDisplayID, [], c_uint32),
            (cf.CFStringCreateWithCString, [c_void_p, c_char_p, c_uint32], c_void_p),
            (cf.CFDictionaryGetValue, [c_void_p, c_void_p], c_void_p),
            (cf.CFDictionaryCreate, [c_void_p, POINTER(c_void_p), POINTER(c_void_p), c_long, c_void_p, c_void_p], c_void_p),
            (cf.CFGetTypeID, [c_void_p], c_ulong),
            (cf.CFBooleanGetTypeID, [], c_ulong),
            (cf.CFBooleanGetValue, [c_void_p], c_bool),
            (cf.CFRelease, [c_void_p], None),
            (ax.AXIsProcessTrusted, [], c_bool),
            (ax.AXIsProcessTrustedWithOptions, [c_void_p], c_bool),
        ]
        for fn, args, res in sig:
            fn.argtypes, fn.restype = args, res
        return cg, cf, ax
    except Exception:  # noqa: BLE001  (a framework or symbol missing: no idle, lock, pointer or typing, but the bridge runs)
        return None


def _cf_bool(cf, dictionary, name, default):
    """The CFBoolean under key name in a CFDictionary, default when it isn't there (or isn't a boolean)."""
    key = cf.CFStringCreateWithCString(None, name.encode(), kCFStringEncodingUTF8)
    if not key:
        return default
    try:
        value = cf.CFDictionaryGetValue(dictionary, key)
        if not value or cf.CFGetTypeID(value) != cf.CFBooleanGetTypeID():
            return default
        return bool(cf.CFBooleanGetValue(value))
    finally:
        cf.CFRelease(key)


def idle_ms():
    """Milliseconds since the last keyboard/mouse/trackpad input (CGEventSourceSecondsSinceLastEventType), or None."""
    libs = _libs()
    if not libs:
        return None
    s = libs[0].CGEventSourceSecondsSinceLastEventType(kCGEventSourceStateHIDSystemState, kCGAnyInputEventType)
    return round(s * 1000) if s == s and 0 <= s < 1e9 else None  # NaN / nonsense -> unknown


def locked():
    """True while the screen is locked, the login window is up, or another user has the screen (fast user switching);
    None when there is no window-server session (then nothing is typed)."""
    libs = _libs()
    if not libs:
        return None
    cg, cf, _ = libs
    session = cg.CGSessionCopyCurrentDictionary()
    if not session:
        return None
    try:
        return (_cf_bool(cf, session, "CGSSessionScreenIsLocked", False)
                or not _cf_bool(cf, session, "kCGSSessionOnConsoleKey", True)
                or not _cf_bool(cf, session, "kCGSessionLoginDoneKey", True))
    finally:
        cf.CFRelease(session)


# ---------------------------------------------------------------- gaze (the mouse pointer, for Chip's eyes)

def gaze_pointer():
    """(x, y) of the mouse pointer in points, from the top left of the main display, or None."""
    libs = _libs()
    if not libs:
        return None
    cg, cf, _ = libs
    event = cg.CGEventCreate(None)  # an empty event carries where the pointer is now
    if not event:
        return None
    try:
        p = cg.CGEventGetLocation(event)
        return round(p.x), round(p.y)
    finally:
        cf.CFRelease(event)


def gaze_monitors():
    """[{x, y, w, h, primary}] in the same coordinates as gaze_pointer(), or []."""
    libs = _libs()
    if not libs:
        return []
    cg = libs[0]
    ids, n = (ctypes.c_uint32 * MAX_DISPLAYS)(), ctypes.c_uint32(0)
    if cg.CGGetActiveDisplayList(MAX_DISPLAYS, ids, ctypes.byref(n)) != 0:
        return []
    main, monitors = cg.CGMainDisplayID(), []
    for display in ids[:n.value]:
        r = cg.CGDisplayBounds(display)
        if r.w > 0 and r.h > 0:
            monitors.append({"x": round(r.x), "y": round(r.y), "w": round(r.w), "h": round(r.h), "primary": display == main})
    return monitors


class GazeWatch:
    """Looks at the pointer every POINTER_POLL on its own thread. The bridge only keeps one while the setting is on and
    the Mac is unlocked. Polling, because a global mouse event tap would need a permission."""

    def __init__(self, on_move):
        self.on_move = on_move
        self.stopped = threading.Event()
        self.thread = threading.Thread(target=self.watch, daemon=True)
        self.thread.start()

    def watch(self):
        last = gaze_pointer()
        while not self.stopped.wait(POINTER_POLL):
            now = gaze_pointer()
            if now and (last is None or math.dist(now, last) >= POINTER_MIN_MOVE):
                last = now
                self.on_move(*now)

    def alive(self):
        return self.thread.is_alive()

    def stop(self):
        self.stopped.set()
        self.thread.join()


# ---------------------------------------------------------------- typing

_asked = threading.Event()  # macOS's "allow Accessibility" prompt: once per bridge run, not on every dictation


def trusted(prompt=False):
    """True if this Python may post key events (Accessibility). prompt=True asks macOS to show its dialog, which also
    puts Python in the Accessibility list (switched off)."""
    libs = _libs()
    if not libs:
        return False
    _, cf, ax = libs
    if not prompt:
        return bool(ax.AXIsProcessTrusted())
    keys = (ctypes.c_void_p * 1)(ctypes.c_void_p.in_dll(ax, "kAXTrustedCheckOptionPrompt").value)
    values = (ctypes.c_void_p * 1)(ctypes.c_void_p.in_dll(cf, "kCFBooleanTrue").value)
    options = cf.CFDictionaryCreate(None, keys, values, 1,
                                    ctypes.addressof(ctypes.c_void_p.in_dll(cf, "kCFTypeDictionaryKeyCallBacks")),
                                    ctypes.addressof(ctypes.c_void_p.in_dll(cf, "kCFTypeDictionaryValueCallBacks")))
    if not options:
        return bool(ax.AXIsProcessTrusted())
    try:
        return bool(ax.AXIsProcessTrustedWithOptions(options))
    finally:
        cf.CFRelease(options)


def chunks(units):
    """units in runs of at most CHUNK, never splitting a surrogate pair."""
    i = 0
    while i < len(units):
        j = min(i + CHUNK, len(units))
        if j < len(units) and 0xD800 <= units[j - 1] <= 0xDBFF:
            j -= 1
        yield units[i:j]
        i = j


def key_events(units):
    """[(key down, key up)] CGEvents carrying the UTF-16 units, no modifier flags (a held ⌘ must not turn text into
    shortcuts). Nothing is posted; the caller releases them with release_events()."""
    cg = _libs()[0]
    made = []  # every event created so far, released if anything fails
    try:
        for part in chunks(units):
            buf = (ctypes.c_uint16 * len(part))(*part)
            for down in (True, False):
                e = cg.CGEventCreateKeyboardEvent(None, VK_ANSI_A, down)
                if not e:
                    raise TypingError("blocked", "macOS didn't make the key events")
                made.append(e)
                cg.CGEventSetFlags(e, 0)
                cg.CGEventKeyboardSetUnicodeString(e, len(part), buf)
    except BaseException:
        release_events([made])
        raise
    return list(zip(made[::2], made[1::2]))


def release_events(events):
    cf = _libs()[1]
    for pair in events:
        for e in pair:
            cf.CFRelease(e)


def unicode_of(event):
    """The UTF-16 units a keyboard CGEvent carries (CGEventKeyboardGetUnicodeString), for tests."""
    cg = _libs()[0]
    buf, n = (ctypes.c_uint16 * 64)(), ctypes.c_ulong(0)
    cg.CGEventKeyboardGetUnicodeString(event, 64, ctypes.byref(n), buf)
    return list(buf[:n.value])


def type_text(text):
    """Types text into the focused window and returns what was typed. Never sends Enter (newlines and tabs become
    spaces), refuses while locked or without Accessibility. Up to 20 UTF-16 units go per key down + up, so any
    language and emoji work without touching the clipboard."""
    if not _libs():
        return base.type_text(text)
    text = typable(text)
    if not text:
        return ""
    text += " "  # so back-to-back dictations don't run together
    if locked() is not False:
        raise TypingError("locked", "The laptop is locked")
    first = not _asked.is_set()
    _asked.set()
    if not trusted(prompt=first):
        raise TypingError("accessibility", ACCESSIBILITY_HELP)
    cg = _libs()[0]
    events = key_events(utf16_units(text))
    try:
        for down, up in events:
            cg.CGEventPost(kCGHIDEventTap, down)
            cg.CGEventPost(kCGHIDEventTap, up)
            time.sleep(CHUNK_PAUSE)
    finally:
        release_events(events)
    return text


# ---------------------------------------------------------------- caps

def caps():
    """What this Mac can do. wifiName: macOS shows the Wi-Fi name (or the laptop is wired, where "wired" is the
    network's name). On another OS (the selftest imports this everywhere) only wifiName can be true. typing is true
    without Accessibility too: then the phone shows ACCESSIBILITY_HELP when you dictate."""
    iface = interface()[0]
    out = dict(_none(), wifiName=bool(iface) and (not is_wireless(iface) or wifi_ssid(iface)[0] is not None))
    if _libs():
        ps = psstats.psutil_or_none()
        is_locked = locked()
        out.update(stats=ps is not None, battery=bool(ps) and psstats.attempt(ps.sensors_battery) is not None,
                   idle=idle_ms() is not None, locked=is_locked is not None, typing=is_locked is not None,
                   gaze=gaze_pointer() is not None and bool(gaze_monitors()))
        mac = sense()
        if mac:
            out.update(gpu=psstats.attempt(mac.gpu) is not None, temps=(psstats.attempt(mac.temps) or {}).get("cpu") is not None,
                       volume=mac.output() is not None, media=True, nowPlaying=True, typingRate=True, notifications=True, visualizer=can_listen())
    return out


# ---------------------------------------------------------------- the bridge as a service (chip.py, /bridge/*)
# install.py's LaunchAgent. Start at login off = RunAtLoad and KeepAlive false in the plist (KeepAlive true would
# start it at every load anyway); the loaded job keeps its old settings until it is booted out.

PLIST = os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents", LAUNCH_AGENT + ".plist")
SERVICE = f"LaunchAgent {LAUNCH_AGENT}"
NOT_INSTALLED = "Chip isn't installed here: run python3 laptop/install.py"


def _launchctl(*args):
    from .proc import TimeoutExpired, complete
    try:
        r = complete(["launchctl", *args], timeout=30)
    except (OSError, TimeoutExpired) as e:
        return False, f"launchctl {args[0]}: {e}"
    return r.returncode == 0, (r.stderr or r.stdout).strip()


def _target():
    return f"gui/{os.getuid()}/{LAUNCH_AGENT}"


def _loaded():
    return _launchctl("print", _target())[0]


def service_stop():
    if not _loaded():
        return True, "the LaunchAgent wasn't loaded"
    ok, msg = _launchctl("bootout", _target())
    return ok, "stopped (LaunchAgent booted out)" if ok else f"launchctl bootout: {msg}"


def service_start():
    if not os.path.isfile(PLIST):
        return False, NOT_INSTALLED
    if not _loaded():
        _launchctl("enable", _target())
        ok, msg = _launchctl("bootstrap", f"gui/{os.getuid()}", PLIST)
        if not ok:
            return False, f"launchctl bootstrap: {msg}"
    ok, msg = _launchctl("kickstart", _target())  # RunAtLoad false (start at login off) doesn't run it at bootstrap
    return ok, "started" if ok else f"launchctl kickstart: {msg}"


def service_restart():
    if not _loaded():
        return service_start()
    ok, msg = _launchctl("kickstart", "-k", _target())
    return ok, "restarted" if ok else f"launchctl kickstart -k: {msg}"


def autostart_get():
    import plistlib
    try:
        with open(PLIST, "rb") as f:
            return bool(plistlib.load(f).get("RunAtLoad"))
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None


def autostart_set(on):
    import plistlib
    try:
        with open(PLIST, "rb") as f:
            agent = plistlib.load(f)
        agent["RunAtLoad"] = agent["KeepAlive"] = bool(on)
        with open(PLIST, "wb") as f:
            plistlib.dump(agent, f)
    except FileNotFoundError:
        return False, NOT_INSTALLED
    except (OSError, ValueError, plistlib.InvalidFileException) as e:
        return False, f"{PLIST}: {e}"
    return True, "Chip starts at login" if on else "Chip won't start at login"
