"""The tablet without a cable. Its app (android/, Link.java) calls this Mac on port 8790 over Wi-Fi and everything runs inside
that: the face page, the bridge, and BetterCast's stream. TLS with a certificate of our own; whoever calls must first send the
secret key, which the app got once over the USB cable (/pair in usb.py). Anyone else is hung up on.
Bluetooth (Blue.java) is the same thing for when only the Mac can be on Wi-Fi: deskbuddy.app --bluetooth pipes the channel to
127.0.0.1:8791, where both sides prove they know the key and all connections share it as compressed frames. Too slow for BetterCast.
Kinds of connection: 8080 / 8765 (piped to the page server / the bridge), control (we ask, the app answers), relay (BetterCast)."""
import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import socket
import ssl
import struct
import subprocess
import threading
import time
import zlib

PORT = 8790
BLUE_PORT = 8791
APP = os.path.expanduser("~/Applications/deskbuddy.app")
OPEN, DATA, CLOSE = 1, 2, 3
RECEIVER_PORT = 51820


class Stream:
    """One connection inside the Bluetooth channel, with the bits of asyncio's StreamWriter that are used here."""

    def __init__(self, link, sid):
        self.link, self.sid, self.reader, self.open = link, sid, asyncio.StreamReader(limit=1 << 20), True

    def write(self, data):
        for i in range(0, len(data), 16384):
            self.link.frame(DATA, self.sid, data[i:i + 16384])

    async def drain(self):
        await self.link.out.drain()

    def close(self):
        if self.open:
            self.open = False
            self.link.streams.pop(self.sid, None)
            self.link.frame(CLOSE, self.sid, b"")

    def get_extra_info(self, _):
        return None


class Blue:
    """The Mac's end of Blue.java over (r, w)."""

    def __init__(self, r, w, token, accept):
        self.r, self.out, self.token, self.accept, self.streams, self.tasks = r, w, token.encode(), accept, {}, set()
        self.squeeze = zlib.compressobj(6)

    def sign(self, who, nonce):
        return hmac.new(self.token, who + nonce, hashlib.sha256).digest()

    def frame(self, kind, sid, data):
        if not self.out.is_closing():
            self.out.write(self.squeeze.compress(struct.pack(">BHI", kind, sid, len(data)) + data) + self.squeeze.flush(zlib.Z_SYNC_FLUSH))

    async def run(self):
        theirs, mine = await asyncio.wait_for(self.r.readexactly(16), 15), secrets.token_bytes(16)
        self.out.write(self.sign(b"mac", theirs) + mine)
        if not hmac.compare_digest(await asyncio.wait_for(self.r.readexactly(32), 15), self.sign(b"tablet", mine)):
            return
        grow, buf = zlib.decompressobj(), b""
        try:
            while data := await self.r.read(1 << 16):
                buf += grow.decompress(data)
                while len(buf) >= 7:
                    kind, sid, n = struct.unpack(">BHI", buf[:7])
                    if n > 1 << 20:
                        return
                    if len(buf) < 7 + n:
                        break
                    body, buf = buf[7:7 + n], buf[7 + n:]
                    if kind == OPEN:
                        s = self.streams[sid] = Stream(self, sid)
                        t = asyncio.create_task(self.accept(body.decode("ascii", "replace"), s.reader, s))
                        self.tasks.add(t)
                        t.add_done_callback(self.tasks.discard)
                    elif s := self.streams.get(sid):
                        if kind == DATA:
                            s.reader.feed_data(body)
                        else:
                            s.open = False
                            self.streams.pop(sid)
                            s.reader.feed_eof()
        finally:
            for s in list(self.streams.values()):
                s.open = False
                s.reader.feed_eof()


class WifiLink:
    name = "wifi"

    def __init__(self, folder, targets, relay_port):
        self.key_file, self.cert_file = os.path.join(folder, "wifi-key.pem"), os.path.join(folder, "wifi-cert.pem")
        self.token_file = os.path.join(folder, "wifi-token")
        self.targets, self.relay_port = targets, relay_port   # {"8080": port here, ...}; where BetterCast's Relay connects
        self.battery, self.model = {}, ""
        self.ctl = self.loop = self.relay_server = None       # ctl: (reader, writer) of the app's control connection
        self.waiting, self.asked, self.blue = None, 0, False   # blue: the control connection is the Bluetooth one
        self.name_file, self.caller = os.path.join(folder, "bluetooth-name"), None
        self.prepare(folder)

    def prepare(self, folder):
        os.makedirs(folder, exist_ok=True)
        if not (os.path.exists(self.key_file) and os.path.exists(self.cert_file)):
            old = os.umask(0o077)
            try:
                subprocess.run(["/usr/bin/openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650", "-subj", "/CN=deskbuddy",
                                "-keyout", self.key_file, "-out", self.cert_file], check=True, capture_output=True, timeout=30)
            finally:
                os.umask(old)
        if not os.path.exists(self.token_file):
            with open(os.open(self.token_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                f.write(secrets.token_hex(32))
        with open(self.token_file) as f:
            self.token = f.read().strip()
        with open(self.cert_file) as f:
            self.cert = base64.b64encode(hashlib.sha256(ssl.PEM_cert_to_DER_cert(f.read())).digest()).decode()

    def pair(self, bluetooth=""):
        """What the app keeps after one visit over the cable; we keep the tablet's Bluetooth name."""
        if bluetooth and bluetooth != self.bluetooth_name():
            with open(self.name_file, "w", encoding="utf-8") as f:
                f.write(bluetooth[:100])
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("192.0.2.1", 9))  # sends nothing: only asks which address this Mac uses
            hosts = [s.getsockname()[0]]
        except OSError:
            hosts = []
        finally:
            s.close()
        return {"key": self.token, "cert": self.cert, "hosts": hosts}

    def bluetooth_name(self):
        try:
            with open(self.name_file, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""

    # ---- Bluetooth: macOS lets only an app with a window server identity use it, so deskbuddy.app makes the call
    def call_tablet(self, cable):
        """On its own thread: while neither cable nor Wi-Fi reaches the tablet, try Bluetooth if it is paired with this Mac."""
        pause = 10
        while True:
            time.sleep(pause)
            name = self.bluetooth_name()
            if cable() or self.here() or not name or not os.path.isdir(APP):
                pause = 10
                continue
            pause = min(pause * 2, 120)  # each try costs something: ask less and less often while the tablet is away
            try:
                known = subprocess.run(["system_profiler", "-json", "SPBluetoothDataType"], capture_output=True, text=True, timeout=20).stdout
                if json.dumps(name)[1:-1] not in known and name not in known:
                    continue
                subprocess.run(["open", "-W", "-n", "-g", APP, "--args", "--bluetooth", name, str(BLUE_PORT)], timeout=None, capture_output=True)
            except (OSError, subprocess.SubprocessError) as e:
                print("bluetooth:", type(e).__name__, flush=True)
            time.sleep(10)

    async def accept_blue(self, r, w):
        try:
            await Blue(r, w, self.token, self.blue_stream).run()
        except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, zlib.error):
            pass
        finally:
            w.close()

    async def blue_stream(self, kind, r, s):
        try:
            if kind in self.targets:
                await self.join(r, s, *await asyncio.open_connection("127.0.0.1", self.targets[kind]))
            elif kind == "control":
                await self.control(r, s, True)
        except (OSError, asyncio.TimeoutError, ValueError):
            pass
        finally:
            s.close()

    # ---- the server, on its own thread
    def run(self):
        while True:
            try:
                asyncio.run(self.main())
            except OSError as e:
                print("wifi:", e, flush=True)
            time.sleep(5)

    async def main(self):
        self.loop = asyncio.get_running_loop()
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.minimum_version = ssl.TLSVersion.TLSv1_2
        tls.load_cert_chain(self.cert_file, self.key_file)
        server = await asyncio.start_server(self.accept, "0.0.0.0", PORT, ssl=tls, ssl_handshake_timeout=6)
        blue = await asyncio.start_server(self.accept_blue, "127.0.0.1", BLUE_PORT)
        async with server, blue:
            await server.serve_forever()

    async def accept(self, r, w):
        try:
            line = (await asyncio.wait_for(r.readline(), 5)).decode("ascii", "replace").strip()
            key, _, kind = line.partition(" ")
            if not hmac.compare_digest(key.encode(), self.token.encode()):
                return
            if kind in self.targets:
                await self.join(r, w, *await asyncio.open_connection("127.0.0.1", self.targets[kind]))
            elif kind == "control":
                await self.control(r, w)
            elif kind == "relay" and self.waiting and not self.waiting.done():
                done = self.loop.create_future()
                self.waiting.set_result((r, w, done))
                await done
        except (OSError, asyncio.TimeoutError, ValueError, asyncio.LimitOverrunError):
            pass
        finally:
            w.close()

    @staticmethod
    async def pump(r, w):
        try:
            while data := await r.read(1 << 17):
                w.write(data)
                await w.drain()
        except (OSError, ssl.SSLError):
            pass

    async def join(self, r1, w1, r2, w2):
        for w in (w1, w2):
            if sock := w.get_extra_info("socket"):
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        a, b = asyncio.create_task(self.pump(r1, w2)), asyncio.create_task(self.pump(r2, w1))
        try:
            await asyncio.wait((a, b), return_when=asyncio.FIRST_COMPLETED)
        finally:
            a.cancel(), b.cancel()
            w1.close(), w2.close()

    async def control(self, r, w, blue=False):
        if blue and self.ctl and not self.blue:
            return  # Wi-Fi is better
        self.ctl, self.ask_lock, self.blue = (r, w), asyncio.Lock(), blue
        way = "bluetooth" if blue else "wifi"
        print(f"{way}: tablet connected", flush=True)
        try:
            while self.ctl == (r, w):
                a = await self.ask_now({"do": "status"})
                self.model = a.get("model", "")
                self.battery = {k: a[k] for k in ("battery", "charging", "temp") if k in a}
                await asyncio.sleep(10)
        finally:
            if self.ctl == (r, w):
                self.ctl, self.battery = None, {}
                print(f"{way}: tablet gone", flush=True)

    async def ask_now(self, q):
        if not self.ctl:
            raise OSError("no tablet")
        r, w = self.ctl
        async with self.ask_lock:
            self.asked += 1
            w.write((json.dumps(dict(q, id=self.asked)) + "\n").encode())
            await w.drain()
            while True:
                line = await asyncio.wait_for(r.readline(), 8)
                if not line:
                    raise OSError("tablet hung up")
                a = json.loads(line)
                if a.get("id") == self.asked:
                    return a

    def call(self, coro, timeout=10):
        """Runs coro on the server's thread for another thread; None when it fails."""
        if not self.loop:
            coro.close()
            return None
        f = asyncio.run_coroutine_threadsafe(coro, self.loop)
        try:
            return f.result(timeout)
        except Exception:  # hung up, too slow, bad answer: all mean "no"
            f.cancel()
            return None

    def ask(self, **q):
        return self.call(self.ask_now(q)) or {}

    # ---- what SecondScreen needs from a link (UsbLink has the same)
    def here(self):
        return self.ctl is not None

    def fast(self):
        return self.here() and not self.blue

    def launch(self, what):
        return bool(self.ask(do="open", what=what).get("ok"))

    def receiver_ports(self):
        return self.ask(do="tcp").get("tcp", "")

    def forward(self):
        return self.call(self.listen()) is True

    async def listen(self):
        await self.unlisten()
        self.relay_server = await asyncio.start_server(self.relay, "127.0.0.1", self.relay_port)
        return True

    async def unlisten(self):
        if self.relay_server:
            self.relay_server.close()
            self.relay_server = None

    def unforward(self):
        self.call(self.unlisten())

    def forwarded(self):
        return self.relay_server is not None and self.here()

    async def relay(self, r, w):  # BetterCast (through usb.Relay) wants the receiver app: have the tablet call back for it
        try:
            self.waiting = self.loop.create_future()
            await self.ask_now({"do": "relay"})
            r2, w2, done = await asyncio.wait_for(self.waiting, 6)
            try:
                await self.join(r, w, r2, w2)
            finally:
                done.set_result(None)
        except (OSError, asyncio.TimeoutError, ValueError):
            pass
        finally:
            w.close()

    def receiver_in_front(self):
        return False  # the tablet's app can't see which app is in front

    def tuck(self):
        """BetterCast shrinks into a floating window when left mid-stream. With the stream closed, opening it and coming back clears that."""
        self.launch("receiver")
        time.sleep(0.6)
        self.launch("deskbuddy")
        return True

    def cut(self):
        pass  # every wireless session runs through relay(), so closing the Relay ends it
