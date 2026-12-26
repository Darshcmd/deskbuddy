"""The tablet on a USB cable (this copy's addition): needs `adb` and USB debugging, no Termux. Without the cable: wifi.py.
- UsbLink keeps `adb reverse` open. The tablet app (android/) listens on 127.0.0.1:8765 (the bridge) and 127.0.0.1:8080 (the
  face page, which PageServer serves from phone/www) and passes both on to 18765 and 18080, the cable's ends.
- SecondScreen makes the tablet an extra display of this Mac with BetterCast. BetterCast has no command line, but it takes
  "stream to me" requests on a local port (its receivers use it) and trusts the ones from this Mac itself.
- SpaceDesk does that on Windows with spacedesk (BetterCast's releases there only start by hand), over the cable."""
import ctypes
import glob
import json
import os
import re
import shutil
import socket
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, unquote, urlsplit

import link
import platforms
from platforms import proc

HERE = os.path.dirname(os.path.abspath(__file__))
WWW = os.path.realpath(os.path.join(HERE, "..", "phone", "www"))
CABLE_END = 10000      # added to a port: the cable's end of it on the tablet
TABLET_PAGE = 8080     # the face page's port on the tablet
MAC_PAGE = 8780        # PageServer's port here (8080 is too popular on a Mac)
RECEIVER = "com.bettercast.receiver"
APP = "org.deskbuddy.app"  # android/
INVITE_PORT = 51822    # BetterCast on the Mac: "stream to me" requests
FORWARD_PORT = 51823   # where BetterCast dials a tablet on a cable: Relay listens there during a session
CABLE_PORT = 51825     # adb's end of the cable, behind the Relay
RECEIVER_PORT = 51820  # the receiver app, on the tablet
VIEWER = "ph.spacedesk.beta"  # spacedesk's app in the Play Store
SPACEDESK_PORT = 28252  # its driver on the PC listens here
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".txt": "text/plain; charset=utf-8", ".woff2": "font/woff2", ".png": "image/png", ".json": "application/json",
         ".webmanifest": "application/manifest+json"}
APPS = {"browser": "-a android.intent.action.MAIN -c android.intent.category.APP_BROWSER",
        "settings": "-a android.settings.SETTINGS",
        "home": "-a android.intent.action.MAIN -c android.intent.category.HOME"}


def adb_path():
    if os.name == "nt":  # PATH, Android Studio's, `winget install Google.PlatformTools` (a running bridge doesn't see the new PATH)
        local = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        places = [os.path.join(local, "Android", "Sdk", "platform-tools", "adb.exe"), os.path.join(local, "Microsoft", "WinGet", "Links", "adb.exe")]
        places += glob.glob(os.path.join(glob.escape(local), "Microsoft", "WinGet", "Packages", "Google.PlatformTools_*", "platform-tools", "adb.exe"))
        return shutil.which("adb") or next((p for p in places if os.path.isfile(p)), None)
    return shutil.which("adb") or shutil.which("adb", path="/opt/homebrew/bin:/usr/local/bin")


def adb(*args, timeout=6):
    """(ok, output) of an adb command."""
    exe = adb_path()
    if not exe:
        return False, "adb not found"
    try:
        r = proc.complete([exe, *args], timeout=timeout)
    except (OSError, proc.SubprocessError) as e:
        return False, type(e).__name__
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def usb_serial():
    """The Android on the cable: not an emulator, not adb over Wi-Fi (host:port). None without one, or before it's allowed."""
    if os.environ.get("DESKBUDDY_NO_CABLE"):  # to test the Wi-Fi way with the cable in
        return None
    for line in adb("devices")[1].splitlines():
        m = re.fullmatch(r"(\S+)\tdevice", line.strip())
        if m and ":" not in m.group(1) and not m.group(1).startswith("emulator-"):
            return m.group(1)
    return None


class UsbLink:
    name = "usb"
    viewer = RECEIVER  # the app that shows the second screen

    def __init__(self, bridge_port):
        self.ports = {CABLE_END + bridge_port: bridge_port, CABLE_END + TABLET_PAGE: MAC_PAGE}
        self.serial, self.battery, self.battery_at = None, {}, 0.0
        self.deaf, self.boot_check, self.fresh = 0, True, False
        self.changed = threading.Event()

    def shell(self, command, timeout=6):
        return adb("-s", self.serial, "shell", command, timeout=timeout) if self.serial else (False, "no cable")

    def tick(self):
        serial = usb_serial()
        if serial != self.serial:
            print(f"usb: {'tablet connected' if serial else 'tablet unplugged'}", flush=True)
            self.serial, self.battery, self.battery_at, self.boot_check = serial, {}, 0.0, True
            self.fresh = False
        if not serial:
            return
        if self.shell("echo", timeout=3)[1] == "TimeoutExpired":  # after a cable glitch adb can list the tablet but not reach it
            self.deaf += 1
            if self.deaf >= 2:
                self.deaf = 0
                print("usb: tablet not answering, reconnecting", flush=True)
                adb("-s", serial, "reconnect")
            return
        self.deaf = 0
        if self.boot_check:
            self.after_boot()
        if not self.fresh:
            self.fresh = self.update_app()
        have = adb("-s", serial, "reverse", "--list")[1]
        for port in (8765, TABLET_PAGE):  # held by an older version of this file: the app listens there now
            if f" tcp:{port} tcp:" in have:
                adb("-s", serial, "reverse", "--remove", f"tcp:{port}")
        for tablet, mac in self.ports.items():
            if f"tcp:{tablet} tcp:{mac}" not in have:
                ok, out = adb("-s", serial, "reverse", f"tcp:{tablet}", f"tcp:{mac}")
                if not ok:
                    print(f"usb: port {tablet}: {out[:120]}", flush=True)
        if time.monotonic() - self.battery_at > 60:
            self.battery_at = time.monotonic()
            found = dict(re.findall(r"^\s*(level|status|temperature): (\d+)", self.shell("dumpsys battery")[1], re.M))
            if "level" in found:
                self.battery = {"battery": int(found["level"]), "charging": found.get("status") in ("2", "5"),
                                "temp": int(found.get("temperature", 0)) / 10}

    def update_app(self):
        """The tablet app was rebuilt while the tablet was away: install it. Only over the app already there, never a first install."""
        try:
            with open(os.path.join(HERE, "..", "android", "AndroidManifest.xml"), encoding="utf-8") as f:
                want = int(re.search(r'versionCode="(\d+)"', f.read())[1])
        except (OSError, TypeError):
            return True
        have = re.search(r"versionCode=(\d+)", self.shell(f"dumpsys package {APP}")[1])
        apk = os.path.join(HERE, "..", "android", "deskbuddy.apk")
        if not have or int(have[1]) >= want or not os.path.exists(apk):
            return True
        ok, out = adb("-s", self.serial, "install", "-r", apk, timeout=90)
        print(f"usb: app {have[1]} -> {want}: {'installed' if ok else out[-120:]}", flush=True)
        if ok:
            self.shell(f"am start -n {APP}/.MainActivity")
        return ok

    def after_boot(self):
        """The app opens itself when the tablet starts, but Android's own USB prompt lands on top of it: come back in front, once."""
        up = float((self.shell("cat /proc/uptime")[1].split() or ["999"])[0])
        if up > 300:
            self.boot_check = False
        elif "USBConnection" in self.shell("dumpsys window | grep mCurrentFocus")[1] and self.shell(f"pidof {APP}")[1]:
            self.shell(f"am start -n {APP}/.MainActivity")
            self.boot_check = False

    # ---- what SecondScreen needs from a link (WifiLink has the same)
    def here(self):
        return bool(self.serial)

    fast = here

    def launch(self, what):
        intent = {"receiver": f"-n {RECEIVER}/.MainActivity", "deskbuddy": f"-n {APP}/.MainActivity", **APPS}.get(what)
        ok, out = self.shell("am start " + intent) if intent else (False, "")
        return ok and "Error" not in out

    def receiver_ports(self):
        return self.shell("cat /proc/net/tcp /proc/net/tcp6")[1]

    def forward(self):
        return adb("-s", self.serial, "forward", f"tcp:{CABLE_PORT}", f"tcp:{RECEIVER_PORT}")[0]

    def unforward(self):
        adb("forward", "--remove", f"tcp:{CABLE_PORT}")

    def forwarded(self):
        return f"tcp:{CABLE_PORT}" in adb("forward", "--list")[1]

    @property
    def model(self):
        return self.shell('echo "$(getprop ro.product.manufacturer) $(getprop ro.product.model)"')[1]

    def cut(self):
        self.shell(f"am force-stop {self.viewer}")

    def receiver_in_front(self):
        return f" {self.viewer}/" in self.shell("dumpsys window | grep mCurrentFocus")[1]

    def tuck(self):
        """The receiver app shrinks into a floating window when you leave it mid-stream: slide it behind the face page."""
        stack = pinned = behind = None
        for line in self.shell("am stack list")[1].splitlines():
            if m := re.match(r"Stack id=(\d+)", line):
                stack = m.group(1)
            elif m := re.match(r"\s+taskId=(\d+): (\S+)/.*visible=true", line):
                if m.group(2) == RECEIVER:
                    pinned = pinned or (m.group(1), stack)
                elif behind is None:
                    behind = stack
        if pinned and behind and pinned[1] != behind:
            self.shell(f"am stack move-task {pinned[0]} {behind} false")
            return True
        return False

    def loop(self):
        threading.Thread(target=self.track, daemon=True).start()
        while True:
            self.changed.clear()
            try:
                self.tick()
            except Exception as e:  # a bad answer from adb must not end the link
                print("usb:", type(e).__name__, e, flush=True)
            settling = self.serial and (self.deaf or self.boot_check or not self.fresh)
            self.changed.wait(3 if settling else 60)  # track() wakes this at once for a cable plugged in or out

    def track(self):
        """adb tells when a cable comes or goes, so nothing has to keep looking."""
        while True:
            if exe := adb_path():
                try:
                    p = proc.popen([exe, "track-devices"], stdin=proc.DEVNULL, stdout=proc.PIPE, stderr=proc.DEVNULL)
                    while os.read(p.stdout.fileno(), 4096):
                        self.changed.set()
                    p.wait()
                except (OSError, proc.SubprocessError):
                    pass
            time.sleep(10)


class Relay:
    """BetterCast <-> the receiver app, through here, so a session can end without killing the app (which would show its
    donation popup at every start) and without touching BetterCast on the Mac."""

    def __init__(self):
        self.socks, self.open = [], True
        self.server = socket.create_server(("127.0.0.1", FORWARD_PORT))
        self.socks.append(self.server)
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while self.open:
            try:
                mac, _ = self.server.accept()
                tablet = socket.create_connection(("127.0.0.1", CABLE_PORT), 3)
            except OSError:
                if self.open:
                    time.sleep(0.1)
                continue
            tablet.settimeout(None)
            self.socks += [mac, tablet]
            for a, b in ((mac, tablet), (tablet, mac)):
                a.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                threading.Thread(target=self.pump, args=(a, b), daemon=True).start()

    def pump(self, a, b):
        try:
            while data := a.recv(1 << 18):
                b.sendall(data)
        except OSError:
            pass
        self.shut(a, b)

    @staticmethod
    def shut(*socks):
        for s in socks:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()

    def close(self):
        self.open = False
        self.shut(*self.socks)


class SecondScreen:
    ERRORS = {"slow": "Bluetooth is too slow for a second screen. Use the cable or Wi-Fi",
              "no_cable": "I can't reach the Mac. Same Wi-Fi, or the USB cable", "no_receiver": "BetterCast isn't installed on this tablet",
              "no_sender": "BetterCast didn't open on the Mac", "no_link": "BetterCast didn't connect. Check it on the Mac",
              "forward": "The connection failed. Try again", "busy": "Already on it"}

    def __init__(self, *links):  # the first one that has the tablet is used
        self.links, self.link = links, links[0]
        self.lock, self.active, self.relay, self.last_ok = threading.Lock(), False, None, 0.0

    def home(self):
        """Nothing is streaming: don't leave the tablet on BetterCast's own page."""
        if self.link.here() and self.link.receiver_in_front() and not self.streaming():
            self.link.launch("deskbuddy")

    def loop(self):
        fresh = True  # a session the last bridge left behind when it stopped
        while True:
            time.sleep(3)
            try:
                if fresh and self.link.here() and not self.active and not self.lock.locked():
                    fresh = False
                    self.home()
                self.watch()
            except Exception as e:  # a bad answer from the tablet must not end the watch
                print("second screen:", type(e).__name__, e, flush=True)

    def watch(self):
        """Every 3 s: when the last time the session was up, and forget one that ended in BetterCast itself."""
        if not self.active or self.lock.locked():
            return
        if self.streaming():
            self.last_ok = time.monotonic()
        elif not self.forwarded():  # the cable or the Wi-Fi blinked
            self.resume()
        elif time.monotonic() - self.last_ok > 15:
            self.active = False
            self.drop_relay()
            self.home()

    def forwarded(self):
        return self.link.forwarded()

    def resume(self):
        """The tablet came back: pick up a session it interrupted less than a minute ago (watch tries again until then)."""
        if self.active:
            self.active = time.monotonic() - self.last_ok < 60
            if self.active:
                threading.Thread(target=self.start, args=(True,), daemon=True).start()
            else:
                self.drop_relay()

    def drop_relay(self):
        if self.relay:
            self.relay.close()
            self.relay = None

    def streaming(self):
        """True while the receiver app on the tablet has a connection (state 01) on its port."""
        return bool(re.search(rf":{RECEIVER_PORT:04X} \S+ 01 ", self.link.receiver_ports()))

    def listening(self):
        return bool(re.search(rf":{RECEIVER_PORT:04X} \S+ 0A ", self.link.receiver_ports()))

    @staticmethod
    def wait(test, seconds, every=0.2):
        end = time.monotonic() + seconds
        while not (ok := test()) and time.monotonic() < end:
            time.sleep(every)
        return ok

    @staticmethod
    def invite():
        try:
            return socket.create_connection(("127.0.0.1", INVITE_PORT), 2)
        except OSError:
            return None

    def start(self, resuming=False):
        if not self.lock.acquire(blocking=False):
            return "busy"
        try:
            error = self.connect()
            self.active = error is None or resuming
            if error:
                self.drop_relay()
                self.link.unforward()  # what tells watch to try again
                if not resuming:
                    self.home()
            else:
                self.last_ok = time.monotonic()
            print(f"second screen: {error or 'on'} ({self.link.name})", flush=True)
            return error
        finally:
            self.lock.release()

    def connect(self):
        self.link = next((k for k in self.links if k.fast()), None) or self.links[0]
        if not self.link.fast():
            return "slow" if any(k.here() for k in self.links) else "no_cable"
        if not self.link.launch("receiver"):
            return "no_receiver"
        if self.streaming():
            return None
        self.drop_relay()
        adb("forward", "--remove", f"tcp:{FORWARD_PORT}")  # left by BetterCast's own USB button
        for link in self.links:
            link.unforward()
        if not self.link.forward():
            return "forward"
        try:
            self.relay = Relay()
        except OSError:
            return "forward"
        sock = self.invite()
        cold = not sock
        if cold:
            proc.complete(["open", "-g", "-a", "BetterCast"], timeout=10)
            if not self.wait(lambda: (s := self.invite()) and (s.close() or True), 12, 0.4):
                return "no_sender"
            time.sleep(2)  # it lists the tablet on its first look for USB devices
        self.wait(self.listening, 6)
        names = ["Android (USB)", self.link.model, "Android (USB)"]
        for name in names * (2 if cold else 1):  # just opened it may need longer to list the tablet. The second is what BetterCast calls the tablet when it also sees it over Wi-Fi
            sock = sock or self.invite()
            if not sock:
                return "no_sender"
            with sock:
                hello = json.dumps({"type": 99, "x": 0.0, "y": 0.0, "keyCode": 770, "deltaX": 0.0, "deltaY": 0.0,
                                    "eventId": 1, "deviceName": name[:1].upper() + name[1:]}).encode()
                sock.sendall(struct.pack(">I", len(hello)) + hello)
                if self.wait(self.streaming, 4):
                    return None
            sock = None  # closing it drops the request, so no stray display stays behind
        return "no_link"

    def stop(self):
        """BetterCast takes the extra display away as soon as the stream closes."""
        with self.lock:
            self.active = False
            self.drop_relay()
            if self.link.here() and not self.wait(lambda: not self.streaming(), 2):  # BetterCast went to the tablet itself, past the relay
                self.link.cut()
            if self.link.receiver_in_front():  # stopped from the Mac: don't leave the tablet on BetterCast's own page
                self.link.launch("deskbuddy")
            self.wait(self.link.tuck, 1.5, 0.3)
            self.link.unforward()
            print("second screen: off", flush=True)
            return None

    def state(self):
        return {"active": self.active, "cable": any(k.here() for k in self.links)}


class SpaceDesk(SecondScreen):
    """The second screen of a Windows PC: spacedesk's app on the tablet, its driver on the PC. The app connects by itself when it
    opens, to the address in its Settings under Automatic Connect. With 127.0.0.1 there it reaches the PC through the cable: the
    port is open on the tablet only during a session. (Its own ways, USB Cable Android and Wi-Fi, work too if set up.)"""
    ERRORS = dict(SecondScreen.ERRORS, no_cable="The second screen needs the USB cable to the PC", no_receiver="Install spacedesk on this tablet, from the Play Store",
                  no_sender="Install the spacedesk driver on the PC, from spacedesk.net", off="spacedesk isn't running on the PC. Open spacedesk Driver Console there",
                  no_link="Once, in spacedesk on this tablet: Settings, Automatic Connect, 127.0.0.1. On the PC spacedesk must be on. Then try again")

    def __init__(self, *links):
        super().__init__(*links)
        self.link.viewer, self.screens = VIEWER, None  # screens: how many the PC had before

    @staticmethod
    def driver():
        """"running", "stopped"..., or None when spacedesk isn't installed on the PC."""
        import psutil
        try:
            return psutil.win_service_get("spacedeskService").status()
        except psutil.Error:
            return None

    @staticmethod
    def monitors():
        return ctypes.windll.user32.GetSystemMetrics(80)  # SM_CMONITORS

    def streaming(self):
        """The app is connected to the PC's port, or (its own USB way has no port) the PC has a screen more."""
        return bool(re.search(rf":\S+ \S+:{SPACEDESK_PORT:04X} 01 ", self.link.receiver_ports())) or (self.screens is not None and self.monitors() > self.screens)

    def forwarded(self):
        return self.link.here() and f"tcp:{SPACEDESK_PORT} tcp:{SPACEDESK_PORT}" in adb("-s", self.link.serial, "reverse", "--list")[1]

    def drop_relay(self):
        self.screens = None
        if SPACEDESK_PORT in self.link.ports:
            self.link.ports = {k: v for k, v in self.link.ports.items() if k != SPACEDESK_PORT}
            adb("-s", str(self.link.serial), "reverse", "--remove", f"tcp:{SPACEDESK_PORT}")

    def connect(self):
        if not self.link.here():
            return "no_cable"
        app = re.search(rf"^{re.escape(VIEWER)}/[\w.]+$", self.link.shell(f"cmd package resolve-activity --brief {VIEWER}")[1], re.M)
        if not app:
            return "no_receiver"
        driver = self.driver()
        if driver != "running":
            return "off" if driver else "no_sender"
        if self.streaming():
            return None
        self.screens = self.monitors()
        self.link.ports = {**self.link.ports, SPACEDESK_PORT: SPACEDESK_PORT}  # UsbLink opens it again after a cable glitch
        if not adb("-s", self.link.serial, "reverse", f"tcp:{SPACEDESK_PORT}", f"tcp:{SPACEDESK_PORT}")[0]:
            return "forward"
        self.link.cut()  # it connects when it starts
        ok, out = self.link.shell(f"am start -n {app[0]}")
        if not ok or "Error" in out:
            return "no_receiver"
        if self.wait(self.streaming, 15, 0.5):
            time.sleep(1)  # adb takes the call even when nobody answers on the PC, and hangs up at once
            if self.streaming():
                return None
        self.link.launch("deskbuddy")
        self.link.cut()
        return "no_link"

    def stop(self):
        """Ending the app closes its connection, and with that the extra display goes."""
        with self.lock:
            self.active = False
            if self.link.here():
                if self.link.receiver_in_front():
                    self.link.launch("deskbuddy")
                self.link.cut()
            self.drop_relay()
            print("second screen: off", flush=True)


def page_server(usb, wifi):
    """The tablet's 127.0.0.1:8080 over the cable. Same Host/Origin rule as phone/server.py."""
    hosts = {f"127.0.0.1:{TABLET_PAGE}", f"localhost:{TABLET_PAGE}"}
    origins = {f"http://{h}" for h in hosts}

    class Page(BaseHTTPRequestHandler):
        def send(self, body, kind="application/json", code=200):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            origin = self.headers.get("Origin")
            if self.headers.get("Host") in hosts and (origin is None or origin in origins):
                return True
            self.send({"error": "forbidden"}, code=403)
            return False

        def do_GET(self):
            if not self.allowed():
                return
            path = urlsplit(self.path).path
            if path == "/api/status":
                return self.send({**(usb.battery or wifi.battery), "flashlight": False, "wifi": None, "usb": True})
            if path == "/pair":  # reached over the cable, or over Wi-Fi by an app that already has the key
                return self.send(wifi.pair(parse_qs(urlsplit(self.path).query).get("bluetooth", [""])[0]))
            if path == "/version.txt":  # any edit in phone/www makes the tablet reload itself
                newest = max(os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(WWW) for f in fs)
                return self.send(str(newest).encode(), TYPES[".txt"])
            name = unquote(path).lstrip("/") or "index.html"
            if "\\" in name or ":" in name:  # Windows: \\server\share would be looked up on the network
                return self.send({"error": "not found"}, code=404)
            file = os.path.realpath(os.path.join(WWW, name))
            kind = TYPES.get(os.path.splitext(file)[1])
            if not kind or not file.startswith(WWW + os.sep) or not os.path.isfile(file):
                return self.send({"error": "not found"}, code=404)
            with open(file, "rb") as f:
                self.send(f.read(), kind)

        def do_POST(self):
            if not self.allowed():
                return
            url = urlsplit(self.path)
            if url.path == "/api/launch":
                app = parse_qs(url.query).get("app", [""])[0]
                return self.send({"ok": (usb if usb.here() else wifi).launch(app)}) if app in APPS else self.send({"error": "unknown app"}, code=404)
            self.send({"error": "not over USB"}, code=501)  # microphone, torch, speech, brightness: Termux only

        def log_message(self, *args):
            pass

    class PageServer(link.QuickServer):
        allow_reuse_address = False  # platforms.prepare_listener sets the right option
        daemon_threads = True

        def server_bind(self):
            platforms.prepare_listener(self.socket)
            super().server_bind()

    told = False
    while True:
        try:
            PageServer(("127.0.0.1", MAC_PAGE), Page).serve_forever()
        except OSError as e:  # another program has the port: try until it is free
            if not told:
                print(f"usb: page server on {MAC_PAGE}: {e}", flush=True)
            told = True
        time.sleep(10)
