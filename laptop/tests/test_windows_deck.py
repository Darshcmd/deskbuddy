#!/usr/bin/env python3
"""The Deck, the cable link and the wireless roads on Windows (win_tools.py, usb.py, wifi.py).
On any OS first: struct sizes, PNG, the app list's rules, spoken commands, no adb, a missing openssl, the page server's Host rule.
Then on Windows for real, put back afterwards: apps and icons, Notepad started and closed, volume, keep awake, dark mode, a
screenshot, and the certificate Windows makes. Never locks, never turns the screen off.
Run: python -I laptop/tests/test_windows_deck.py   (exit 0 = passed, 1 = a check failed, 77 = not Windows, the portable part passed)"""
import asyncio
import ctypes
import http.client
import json
import os
import shutil
import socket
import ssl
import struct
import sys
import tempfile
import threading
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # laptop/
import platforms  # noqa: E402
import usb  # noqa: E402
import wifi  # noqa: E402
import win_tools  # noqa: E402
from win_tools import WinTools  # noqa: E402

IS_WIN = sys.platform == "win32"
checks = []


def check(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), **({"detail": str(detail)[:600]} if detail != "" and not ok else {})})
    return ok


def step(f, *args):
    """One part of the test: an exception in it is a failed check, not the end."""
    try:
        f(*args)
    except Exception as e:  # noqa: BLE001
        check(f"{f.__name__} runs", False, f"{type(e).__name__}: {e} (line {e.__traceback__.tb_next.tb_lineno if e.__traceback__.tb_next else '?'})")


def png_size(data):
    """(width, height) when data is a whole PNG, else None."""
    if not data or data[:8] != b"\x89PNG\r\n\x1a\n" or data[-8:-4] != b"IEND":
        return None
    w, h, _, kind = struct.unpack(">IIBB", data[16:26])
    n = struct.unpack(">I", data[33:37])[0]
    return (w, h) if len(zlib.decompress(data[41:41 + n])) == h * (1 + w * (4 if kind == 6 else 3)) else None


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def until(test, seconds):
    end = time.monotonic() + seconds
    while not (got := test()) and time.monotonic() < end:
        time.sleep(0.5)
    return got


# ---------------------------------------------------------------- on any OS

def structs():
    if ctypes.sizeof(ctypes.c_void_p) == 8:
        for s, size in ((win_tools.BITMAP, 32), (win_tools.PROPVARIANT, 24), (win_tools.SIZE, 8), (wifi._BtSearch, 40), (wifi._BtDevice, 560)):
            check(f"{s.__name__} is {size} bytes", ctypes.sizeof(s) == size, ctypes.sizeof(s))
    address = wifi.rfcomm_address(0x112233445566)
    check("SOCKADDR_BTH is 30 packed bytes", len(address) == 30 and address[:10] == b"\x20\x00\x66\x55\x44\x33\x22\x11\x00\x00", address)


def pictures():
    raw = b"\x03\x02\x01\xff" * 5 + b"\x40\x20\x10\x80"
    check("BGRA becomes RGBA, without the alpha in the colours", win_tools.from_bgra(raw, True) == b"\x01\x02\x03\xff" * 5 + b"\x1f\x3f\x7f\x80")
    check("BGRA becomes RGB", win_tools.from_bgra(raw, False) == b"\x01\x02\x03" * 5 + b"\x10\x20\x40")
    check("PNGs are whole", png_size(win_tools.png(3, 2, win_tools.from_bgra(raw, True))) == (3, 2) and png_size(win_tools.png(3, 2, win_tools.from_bgra(raw, False))) == (3, 2))


def app_rules(folder):
    t = WinTools(folder)
    t.found, t.ids, t.programs = t.sort_apps(
        [{"n": "Explorer", "i": "Microsoft.Windows.Explorer"}, {"n": "Notepad", "i": "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\notepad.exe"},
         {"n": "Discord", "i": "com.squirrel.Discord.Discord"}, {"n": "Uninstall Thing", "i": "x"}, {"n": "Thing website", "i": "https://thing.example/"}],
        [{"n": "Paint 9", "p": "C:\\m\\Paint 9.lnk", "t": "C:\\Apps\\Paint.exe", "a": ""}, {"n": "Paint help", "p": "C:\\m\\h.lnk", "t": "C:\\Apps\\help.chm", "a": ""},
         {"n": "Discord", "p": "C:\\m\\Discord.lnk", "t": "C:\\d\\Update.exe", "a": "--processStart Discord.exe"}])
    t.found_at = time.monotonic()
    check("the app list has apps only", sorted(t.found) == ["Discord", "Explorer", "Notepad", "Paint 9"], t.found)
    check("windows find their app", [t.name_of(("",), "C:\\Windows\\System32\\notepad.exe"), t.name_of(("",), "c:\\apps\\PAINT.exe"), t.name_of(("", ""), "C:\\d\\app-1\\Discord.exe"),
                                     t.name_of(("microsoft.windows.explorer",), ""), t.name_of(("",), "C:\\x\\other.exe")] == ["Notepad", "Paint 9", "Discord", "Explorer", None])
    opened = []
    t.open = lambda what: opened.append(what) or True
    for bad in ("calc", "notepad.exe", "C:\\Windows\\System32\\cmd.exe", "..\\Notepad", "Notepad & calc", ""):
        check(f"app {bad!r} refused", t.run({"app": bad}) is False)
    for bad in ({"url": "file:///C:/Windows"}, {"url": "shell:AppsFolder"}, {"do": "format"}, {"shortcut": "x"}, {}, None):
        check(f"{bad} refused", t.run(bad) is False)
    check("nothing refused was opened", opened == [], opened)
    check("a listed app opens by what the Start menu says", t.run({"app": "Notepad"}) and opened == ["shell:AppsFolder\\{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\notepad.exe"], opened)
    check("the first tiles are installed apps and known actions", [x["app"] for x in t.default_tiles() if "app" in x] == ["Explorer", "Notepad"]
          and all(x["do"] in t.ACTIONS for x in t.default_tiles() if "do" in x))
    check("the second screen isn't offered, the PC is called a PC", "cast" not in t.ACTIONS and not any("Mac" in v for v in t.ACTIONS.values()), t.ACTIONS)
    done = []
    t.do = lambda a: done.append(a) or True
    replies = [t.ask(q).get("reply") for q in ("open notepad", "open the gimp", "find my PC", "task view", "take a screenshot", "blah")]
    check("spoken commands", replies == ["Opening Notepad", "I can't find gimp on the PC", "Listen!", "Here are your windows", "Screenshot saved", None]
          and done == ["find", "mission", "screenshot"], (replies, done))


def no_adb():
    real, said = usb.adb_path, []
    usb.adb_path = lambda: None
    try:
        cable, start = usb.UsbLink(8765), time.monotonic()
        usb.print = lambda *a, **k: said.append(a)
        for _ in range(3):
            cable.tick()
        check("without adb the cable link is quiet and quick", not said and not cable.here() and time.monotonic() - start < 1, said)
    finally:
        usb.adb_path = real
        del usb.print


def no_openssl(folder):
    real, said = wifi.subprocess.run, []

    def missing(*a, **k):
        raise FileNotFoundError(2, "no such file")
    wifi.subprocess.run, wifi.print = missing, lambda *a, **k: said.append(a)
    was, win_tools.powershell = win_tools.powershell, lambda *a: ""
    try:
        w = wifi.WifiLink(folder, {}, 0)
        check("no tool for certificates: the bridge still starts", w.cert == "" and w.token)
        w.pair(), w.pair()
        check("then a tablet isn't paired, and the log says why once", w.pair() == {"error": "no certificate"} and len(said) == 1, said)
        check("and no half of a key is left", not os.path.exists(w.key_file) and not os.path.exists(w.cert_file))
    finally:
        wifi.subprocess.run, win_tools.powershell = real, was
        del wifi.print


def page_server():
    port = usb.MAC_PAGE = free_port()

    class Wifi:
        battery = {}

        def launch(self, _):
            return False
    threading.Thread(target=usb.page_server, args=(usb.UsbLink(8765), Wifi()), daemon=True).start()

    def get(path, host="127.0.0.1:8080", **headers):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            c.request("GET", path, headers={"Host": host, **headers})
            r = c.getresponse()
            return r.status, r.read()
        except OSError as e:
            return 0, str(e)
        finally:
            c.close()
    until(lambda: get("/")[0], 5)
    status, page = get("/")
    check("the page server has the face page", status == 200 and b"<html" in page.lower(), status)
    check("and its scripts", get("/buddy.js")[0] == 200)
    check("it answers the tablet's own page", get("/", Origin="http://127.0.0.1:8080")[0] == 200)
    for host in ("evil.example", f"127.0.0.1:{port}", "127.0.0.1"):
        check(f"Host {host.split(':')[0]}{':port' if ':' in host else ''} refused", get("/", host)[0] == 403)
    check("a foreign Origin refused", get("/", Origin="http://evil.example")[0] == 403)
    for path in ("/../config.json", "/..%2f..%2fREADME.md", "/..%5c..%5cREADME.txt", "/%5C%5Clocalhost%5Cc$%5Cx.png", "/C:/Windows/x.png", "/index.html::$DATA"):
        check(f"{path} refused", get(path)[0] == 404, get(path)[0])
    with socket.socket() as rival:
        rival.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            rival.bind(("127.0.0.1", port))
            taken = True
        except OSError:
            taken = False
    check("nobody else can take its port", not taken)


# ---------------------------------------------------------------- on Windows

def adb_places(folder):
    real = {k: os.environ.get(k) for k in ("LOCALAPPDATA", "PATH")}
    os.environ.update(LOCALAPPDATA=folder, PATH="")
    try:
        check("no adb found where there is none", usb.adb_path() is None, usb.adb_path())
        for place in (("Microsoft", "WinGet", "Packages", "Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe", "platform-tools"), ("Android", "Sdk", "platform-tools")):
            exe = os.path.join(folder, *place, "adb.exe")
            os.makedirs(os.path.dirname(exe))
            open(exe, "w").close()
            check(f"adb found in {place[-2]}", os.path.normcase(usb.adb_path() or "") == os.path.normcase(exe), usb.adb_path())
    finally:
        os.environ.update({k: v for k, v in real.items() if v is not None})
    check("the second screen says why it can't", usb.SecondScreen(usb.UsbLink(8765)).start() == "windows" and "BetterCast" in usb.SecondScreen.ERRORS["windows"])


def certificate(folder):
    """The key and certificate Windows makes really work together, on the road's own server."""
    w = wifi.WifiLink(folder, {}, 0)
    check("no certificate before a tablet asks", w.cert == "" and not os.path.exists(w.key_file))
    paired = w.pair("My tablet")
    if not check("pairing makes one", len(paired.get("cert", "")) == 44 and paired["key"] == w.token, sorted(paired)):
        return
    check("the next start reads the same one", wifi.WifiLink(folder, {}, 0).cert == paired["cert"])

    async def call():
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(w.cert_file, w.key_file)

        async def hello(_, out):
            out.write(b"hi\n")
            await out.drain()
            out.close()
        server = await asyncio.start_server(hello, sock=wifi.listener("127.0.0.1", 0), ssl=tls)
        mine = ssl.create_default_context(cafile=w.cert_file)
        mine.check_hostname, mine.verify_mode = False, ssl.CERT_NONE
        r, out = await asyncio.open_connection("127.0.0.1", server.sockets[0].getsockname()[1], ssl=mine)
        line = await r.readline()
        out.close()
        server.close()
        return line
    check("TLS works with it", asyncio.run(asyncio.wait_for(call(), 20)) == b"hi\n")
    check("no paired tablet called nonsense", wifi.bluetooth_address("deskbuddy test: no such device") is None)


def apps(t):
    start = time.monotonic()
    found = t.apps()
    print(f"{len(found)} apps in {time.monotonic() - start:.1f} s, {len(t.ids)} with an id", file=sys.stderr)
    check("the app list isn't empty", found)
    check("Get-StartApps answered", t.ids)
    start = time.monotonic()
    check("the second look is kept", t.apps() is found and time.monotonic() - start < 0.1)
    check("unknown apps refused", not any(t.run({"app": a}) for a in ("no such app", "cmd.exe", "C:\\Windows\\System32\\calc.exe")))
    icons = {n: png_size(t.icon(n)) for n in sorted(found)[:8]}
    check("icons are PNGs", icons and all(s and s[0] >= 16 for s in icons.values()), icons)
    check("no icon for an unknown app", t.icon("no such app") is None)
    check("the first tiles have apps", any("app" in x for x in t.default_tiles()), sorted(t.ids)[:40])
    deck = t.deck()
    check("the Deck is JSON", json.dumps(deck) and set(deck["state"]) == {"volume", "muted", "brightness", "dark", "awake"}, deck)
    start = time.monotonic()
    t.deck()
    check("and quick once it is known", time.monotonic() - start < 2, time.monotonic() - start)
    actions = t.library()["actions"]
    check("brightness only where the screen has it", ("brighter" in actions) == (t.bright is not None), (actions, t.bright))


def notepad(t):
    name = next((n for i, n in t.ids.items() if i.endswith("\\notepad.exe") or i.startswith("microsoft.windowsnotepad_")), "Notepad")
    if name not in t.apps():
        return print("no Notepad in the Start menu: not started", file=sys.stderr)
    if name in t.running():
        return print("Notepad is already open: left alone", file=sys.stderr)
    check("Notepad starts by its name", t.run({"app": name}))
    seen = until(lambda: name in t.running(), 25)
    check("and is seen running", seen, (t.running(), [(k, win_tools.process_of(h)) for h, k in win_tools.app_windows()]))
    if seen:
        check("it closes by its name", t.quit(name))
        check("and is gone", until(lambda: name not in t.running(), 15), t.running())
    check("closing what isn't open says no", t.quit(name) is False or not seen)


def volume(t):
    level, muted = t.volume()
    if level is None:
        check("without speakers louder says no", t.do("louder") is False)
        return print("no volume here (no speakers, or platforms.volume() is missing)", file=sys.stderr)
    try:
        t.set_volume(40)
        a = t.volume()[0]
        t.do("louder")
        b = t.volume()[0]
        t.do("quieter")
        check("volume steps", abs(a - 40) <= 5 and b > a and t.volume()[0] < b, (a, b, t.volume()))
        t.do("muteOn"), t.do("muteOn")
        on = t.volume()[1]
        t.do("muteOff")
        check("mute on and off", on and not t.volume()[1])
    finally:
        t.set_volume(level)
        t.do("muteOn" if muted else "muteOff")


def switches(t):
    before = t.steps(["awakeOn"])["before"]
    check("keep awake on", t.state()["awake"] and before == ["awakeOff"], before)
    t.do("awake")
    check("and off", not t.state()["awake"])
    import winreg
    names, was = ("AppsUseLightTheme", "SystemUsesLightTheme"), {}
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, win_tools.THEME) as k:
        for n in names:
            try:
                was[n] = winreg.QueryValueEx(k, n)[0]
            except OSError:
                was[n] = None
        dark = t.dark()
        try:
            t.do("dark")
            check("dark mode changes", t.dark() != dark)
            t.do("darkOff" if not dark else "darkOn")
            check("and comes back", t.dark() == dark)
        finally:
            for n in names:
                if was[n] is None:
                    winreg.DeleteValue(k, n)
                else:
                    winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, was[n])


def screenshot(t):
    path = t.screenshot()
    if not check("a screenshot is made", path and os.path.isfile(path), path):
        return
    try:
        with open(path, "rb") as f:
            size = png_size(f.read())
        check("it is a PNG as large as the screen", size and size[0] >= 640 and size[1] >= 480, size)
    finally:
        os.remove(path)


def main():
    tmp = tempfile.mkdtemp(prefix="chip-deck-")

    def folder(name):
        os.makedirs(os.path.join(tmp, name))
        return os.path.join(tmp, name)
    try:
        step(structs), step(pictures), step(app_rules, folder("rules")), step(no_adb), step(no_openssl, folder("ssl")), step(page_server)
        if IS_WIN:
            t = WinTools(folder("deck"))
            step(adb_places, folder("adb")), step(certificate, folder("cert"))
            step(apps, t), step(notepad, t), step(volume, t), step(switches, t), step(screenshot, t)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [c["name"] for c in checks if not c["ok"]]
    print(json.dumps({"ok": not failed, "os": platforms.NAME, "failed": failed, "checks": checks}, indent=1))
    return 1 if failed else 0 if IS_WIN else 77


if __name__ == "__main__":
    sys.exit(main())
