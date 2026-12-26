#!/usr/bin/env python3
"""Dictation from the tablet app: which engine turns the clip into text, and a whole minute of sound through the
Bluetooth channel's framing (both ends in this process, no radio).
Run: python3 -I laptop/tests/test_dictation.py   (exit 0 = passed)"""
import asyncio
import hashlib
import hmac
import io
import os
import struct
import sys
import wave
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # laptop/
import stt  # noqa: E402
import wifi  # noqa: E402

failed = []


def check(name, ok, detail=""):
    print("ok  " if ok else "FAIL", name, "" if ok else detail)
    if not ok:
        failed.append(name)


def clip(seconds, loud=8000):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", ""))
        noise = bytearray(os.urandom(int(seconds * 16000) * 2))
        w.writeframes(bytes(noise) if loud else bytes(len(noise)))
    return out.getvalue()


def error(*args):
    try:
        stt.transcribe(*args)
    except stt.SttError as e:
        return e.code
    return None


def engines():
    heard = []
    whisper, mac, run = stt.has_whisper, stt.mac_speech, stt.run_laptop
    try:
        stt.has_whisper = lambda: False
        stt.mac_speech = lambda wav, hints=True: heard.append(hints) or {"text": " hello there "}
        r = stt.transcribe(clip(1), "laptop", "hinglish", {})
        check("a Mac without whisper uses its own speech recognition", (r["text"], heard) == ("hello there", [False]), r)
        check("a language it doesn't know is refused, not guessed", error(clip(1), "laptop", "hi", {}) == "lang_unsupported")
        check("status offers what works", stt.status({})["engines"]["laptop"]["available"] and "hi" not in stt.status({})["engines"]["laptop"]["languages"])
        check("silence and a slip of the finger never reach it", (error(clip(1, 0), "laptop", "en", {}), error(clip(.2), "laptop", "en", {}), len(heard)) == ("silence", "too_short", 1))
        stt.mac_speech = lambda wav, hints=True: {"error": "not allowed"}
        check("its own error reaches the page", error(clip(1), "laptop", "en", {}) == "provider_error")
        stt.has_whisper, stt.run_laptop = lambda: True, lambda *a: "from whisper"
        check("whisper wins when it is installed", stt.transcribe(clip(1), "laptop", "hi", {})["text"] == "from whisper")
    finally:
        stt.has_whisper, stt.mac_speech, stt.run_laptop = whisper, mac, run


async def bluetooth():
    token, body, got = "secret", clip(60), asyncio.Queue()

    async def accept(kind, reader, stream):
        got.put_nowait((kind, await reader.readexactly(len(body))))
        stream.write(b"typed")
        await stream.drain()
        stream.close()

    async def mac(r, w):
        await wifi.Blue(r, w, token, accept).run()
        w.close()

    server = await asyncio.start_server(mac, "127.0.0.1", 0)
    async with server:
        r, w = await asyncio.open_connection(*server.sockets[0].getsockname())
        sign = lambda who, nonce: hmac.new(token.encode(), who + nonce, hashlib.sha256).digest()  # noqa: E731
        w.write(bytes(16))
        check("the Mac proves it has the key", await r.readexactly(32) == sign(b"mac", bytes(16)))
        w.write(sign(b"tablet", await r.readexactly(16)))
        squeeze, grow, back = zlib.compressobj(6), zlib.decompressobj(), b""

        def frame(kind, data):
            w.write(squeeze.compress(struct.pack(">BHI", kind, 7, len(data)) + data) + squeeze.flush(zlib.Z_SYNC_FLUSH))
        frame(wifi.OPEN, b"bridge")
        for i in range(0, len(body), 16384):
            frame(wifi.DATA, body[i:i + 16384])
            await w.drain()
        kind, data = await asyncio.wait_for(got.get(), 20)
        check("a minute of sound arrives whole over Bluetooth", kind == "bridge" and data == body, (kind, len(data)))
        while b"typed" not in back:
            back += grow.decompress(await asyncio.wait_for(r.read(4096), 5))
        check("the answer comes back", True)
        w.close()


engines()
asyncio.run(asyncio.wait_for(bluetooth(), 40))
sys.exit(1 if failed else 0)
