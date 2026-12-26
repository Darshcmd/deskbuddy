#!/usr/bin/env python3
"""Windows sound, screen and graphics checks: the volume and mute (set, read back, put back), what the PC plays (a quiet
one-second tone, heard again through the loopback), silence and stopping without hanging, the pointer, the screens, the
graphics load, and a song's cover read through winrt. The converter, the spectrum and the struct sizes are checked first,
on any system.
Run: python -I -X utf8 laptop/tests/test_windows_av.py
Exit status: 0 passed, 1 a check failed, 77 the rest passed but this isn't Windows, or it has no sound output."""
import array
import asyncio
import ctypes
import json
import math
import os
import random
import struct
import sys
import tempfile
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # laptop/
from platforms import windows  # noqa: E402

RATE = 22050
checks, skipped = [], []


def check(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), **({"detail": detail} if not ok else {})})
    return ok


def report(code=0):
    bad = [c for c in checks if not c["ok"]]
    for s in skipped:
        print("skipped:", s)
    print(json.dumps({"passed": len(checks) - len(bad), "failed": bad}, indent=1))
    return 1 if bad else code


def wave_format(tag, bits, channels, rate, extensible=True):
    """The bytes of a WAVEFORMATEXTENSIBLE (or a plain WAVEFORMATEX)."""
    frame = channels * bits // 8
    head = struct.pack("<HHIIHHH", 0xFFFE if extensible else tag, channels, rate, rate * frame, frame, bits, 22 if extensible else 0)
    return head + (struct.pack("<HIH", bits, 0, tag) + bytes.fromhex("000000001000800000aa00389b71") if extensible else b"")


def tone(code, channels, rate, hz=440, seconds=1.0):
    top = {"f": 0.5, "h": 16384, "i": 2**30}[code]
    kind = float if code == "f" else int
    return array.array(code, [kind(top * math.sin(2 * math.pi * hz * i / rate)) for i in range(int(rate * seconds)) for _ in range(channels)]).tobytes()


def loudest_hz(samples, n=2048):
    mags = windows.spectrum(n)([s / 32768 for s in samples[-n:]])
    return mags.index(max(mags)) * RATE / n


def convert(fmt, data):
    """data through Mono in parcels of uneven sizes, as they come."""
    mono, out, i = windows.Mono(fmt, RATE), b"", 0
    frame = struct.unpack_from("<H", fmt, 12)[0]
    while i < len(data):
        size = random.choice([0, 1, 7, 441, 480, 1056]) * frame
        out += mono.feed(data[i:i + size])
        i += size
    return array.array("h", out)


def portable():
    big = ctypes.sizeof(ctypes.c_void_p) == 8
    for name, size, want in (("MONITORINFO", ctypes.sizeof(windows.MONITORINFO), 40), ("POINT", ctypes.sizeof(windows.POINT), 8),
                             ("PDH_ITEM", ctypes.sizeof(windows.PDH_ITEM), 24), ("GUID", len(windows.guid("1CB9AD4C-DBFA-4C32-B178-C2F568A703B2")), 16)):
        check(f"{name} is {want} bytes", size == want or (name == "PDH_ITEM" and not big), size)
    check("GUIDs are laid out as Windows wants them", windows.guid("1CB9AD4C-DBFA-4C32-B178-C2F568A703B2").raw.hex() == "4cadb91cfadb324cb178c2f568a703b2")

    for tag, bits, code, channels, rate, ext in ((3, 32, "f", 2, 48000, True), (3, 32, "f", 8, 48000, True), (1, 16, "h", 2, 44100, False),
                                                 (1, 32, "i", 2, 96000, True), (3, 32, "f", 1, 16000, False), (3, 32, "f", 2, 192000, True)):
        name = f"{rate} Hz, {channels} channels, {code}"
        fmt = wave_format(tag, bits, channels, rate, ext)
        check(f"{name}: the format is read", windows.sound_format(fmt)[::2] == (code, channels) and windows.sound_format(fmt)[3] == rate)
        out = convert(fmt, tone(code, channels, rate))
        check(f"{name}: a second stays a second", abs(len(out) - RATE) <= 2, len(out))
        check(f"{name}: 440 Hz stays 440 Hz", abs(loudest_hz(out) - 440) < 12, loudest_hz(out))
        check(f"{name}: as loud as before", 15500 < max(out) <= 16400, max(out))
    check("too loud is cut off, not wrapped", set(convert(wave_format(3, 32, 2, 48000), array.array("f", [3.0] * 960).tobytes())) == {32767})
    check("broken samples don't stop it", len(windows.Mono(wave_format(3, 32, 2, 48000), RATE).feed(array.array("f", [math.nan, math.inf] * 480).tobytes())) > 0)
    try:
        windows.sound_format(wave_format(1, 24, 2, 48000))
        check("an unknown format is an OSError", False)
    except OSError:
        check("an unknown format is an OSError", True)

    mono, second = windows.Mono(wave_format(3, 32, 2, 48000), RATE), tone("f", 2, 48000)
    start = time.process_time()
    for i in range(0, len(second), 7680):  # 20 ms parcels
        mono.feed(second[i:i + 7680])
    spent = time.process_time() - start
    print(f"converter: {spent * 1000:.1f} ms of work per second of 48 kHz stereo")
    check("the converter costs little", spent < 0.15, spent)

    n = 2048
    x = [random.random() - 0.5 for _ in range(n)]
    quick, mags = windows.spectrum(n), None
    start = time.process_time()
    for _ in range(25):
        mags = quick(x)
    print(f"spectrum: {(time.process_time() - start) * 1000:.1f} ms of work per second (25 frames)")
    slow = [abs(sum(v * complex(math.cos(2 * math.pi * k * i / n), -math.sin(2 * math.pi * k * i / n)) for i, v in enumerate(x))) for k in (0, 1, 50, 511, 1023)]
    check("spectrum is the Fourier transform", len(mags) == n // 2 and all(abs(mags[k] - v) < 1e-6 for k, v in zip((0, 1, 50, 511, 1023), slow)))

    ear = object.__new__(windows.Loopback)  # without a device
    ear.waiting, ear.checked, ear.mono = b"", time.monotonic() + 60, windows.Mono(wave_format(1, 16, 1, RATE, False), RATE)
    parcels = [b"ab", b"cdef", b""]
    ear.packets = lambda: parcels.pop(0) if parcels else b""
    start = time.monotonic()
    check("sound arrives in order, silence when none does", (ear.read(4), ear.read(4)) == (b"abcd", bytes(4)))
    check("silence comes after about half a second", 0.4 < time.monotonic() - start < 2, time.monotonic() - start)

    def gone():
        raise OSError("AUDCLNT_E_DEVICE_INVALIDATED")
    ear.packets, ear.waiting = gone, b""
    check("the end when the device goes away", ear.read(4) == b"")

    check("graphics load: processes add up per engine, the busiest engine counts", windows.busiest(
        [("pid_1_luid_0x0_0x1_phys_0_eng_0_engtype_3D", 20.4), ("pid_2_luid_0x0_0x1_phys_0_eng_0_engtype_3D", 30.4),
         ("pid_1_luid_0x0_0x1_phys_0_eng_1_engtype_Copy", 40)]) == 51 and windows.busiest([]) is None)


def screen():
    monitors, pointer = windows.gaze_monitors(), windows.gaze_pointer()
    if monitors:
        check("one primary screen, at the origin", [(m["x"], m["y"]) for m in monitors if m["primary"]] == [(0, 0)], monitors)
        check("screens are whole numbers, with a size", all(type(m[k]) is int for m in monitors for k in "xywh")
              and all(m["w"] > 0 and m["h"] > 0 for m in monitors), monitors)
    else:
        skipped.append("screens: this session has none")
    if pointer:
        check("the pointer is two whole numbers", len(pointer) == 2 and all(type(v) is int for v in pointer), pointer)
    else:
        skipped.append("pointer: Windows doesn't say where it is here")
    watch = windows.GazeWatch(lambda x, y: None)
    alive = watch.alive()
    watch.stop()
    check("GazeWatch runs until stop()", alive and not watch.alive())

    start = time.monotonic()
    load = windows._gpu.load()
    print(f"graphics load: {load} (first look {time.monotonic() - start:.2f} s)")
    if load is None:
        skipped.append("graphics load: no GPU Engine counters here")
    else:
        time.sleep(1.1)
        start = time.monotonic()
        load = windows._gpu.load()
        print(f"graphics load: {load} (another look {(time.monotonic() - start) * 1000:.0f} ms)")
        check("the graphics load is 0-100", type(load) is int and 0 <= load <= 100, load)
    check("stats carry the graphics load", "gpu" in windows.Sampler().sample())


def cover():
    if windows._winrt_media() is None:
        skipped.append("cover: winrt isn't installed")
        return
    from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream, RandomAccessStreamReference
    picture = b"\xff\xd8\xff" + bytes(range(256)) * 300

    async def there_and_back():
        stream = InMemoryRandomAccessStream()
        writer = DataWriter(stream.get_output_stream_at(0))
        writer.write_bytes(picture)
        await writer.store_async()
        return await windows._cover(RandomAccessStreamReference.create_from_stream(stream))
    try:
        got = asyncio.run(there_and_back())
        check("a cover comes back whole, with its type", got and got[0] == picture and got[1].startswith("image/"), got and (len(got[0]), got[1]))
    except Exception as e:  # noqa: BLE001
        check("a cover comes back whole, with its type", False, f"{type(e).__name__}: {e}")
    song = windows.media_status()
    art = windows.media_art()
    check("what is playing carries its cover's name", song is None or isinstance(song["art"], str), song)
    check("media_art is bytes and a type, or None", art is None or (isinstance(art[0], bytes) and art[1].startswith("image/")))


def loudness():
    level, muted = windows.volume()
    check("volume is 0-100, muted a bool", type(level) is int and 0 <= level <= 100 and type(muted) is bool, [level, muted])
    try:
        for want in (20, 35):
            windows.set_volume(want)
            check(f"volume set to {want}", abs(windows.volume()[0] - want) <= 1, windows.volume())
        windows.volume_control("up")
        check("volume up is 5 more", abs(windows.volume()[0] - 40) <= 2, windows.volume())
        windows.volume_control("down")
        check("volume down is 5 less", abs(windows.volume()[0] - 35) <= 2, windows.volume())
        windows.volume_control("mute")
        check("mute switches", windows.volume()[1] is not muted, windows.volume())
        windows.volume_control("mute")
        check("and back", windows.volume()[1] is muted, windows.volume())
    finally:
        windows.set_volume(level)
        windows.set_muted(muted)
    check("the volume is as it was", abs(windows.volume()[0] - level) <= 1 and windows.volume()[1] is muted, [windows.volume(), level, muted])


def listening():
    proc = windows.audio_monitor(RATE)
    if not check("the visualizer's sound source starts", proc is not None):
        return
    hop, slowest = RATE // 25 * 2, 0
    import winsound
    path = os.path.join(tempfile.mkdtemp(), "tone.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(array.array("h", [int(1000 * math.sin(2 * math.pi * 440 * i / 44100)) for i in range(88200)]).tobytes())
    try:
        for _ in range(3):
            start = time.monotonic()
            data = proc.stdout.read(hop)
            slowest = max(slowest, time.monotonic() - start)
            check("a parcel is the size asked for, playing or not", len(data) == hop, len(data))
        try:
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError as e:
            skipped.append(f"hearing a tone: Windows won't play one ({e})")
        else:
            heard, end, busy = b"", time.monotonic() + 1.5, time.process_time()
            while time.monotonic() < end:
                start = time.monotonic()
                heard += proc.stdout.read(hop)
                slowest = max(slowest, time.monotonic() - start)
            print(f"listening: {(time.process_time() - busy) / 1.5 * 100:.1f} % of one core")
            winsound.PlaySound(None, 0)
            samples = array.array("h", heard)
            if any(samples):
                check("the tone that played is what was heard", abs(loudest_hz(samples) - 440) < 25, loudest_hz(samples))
            else:
                check("the tone that played is what was heard", False, "only silence")
        check("no read takes long", slowest < 1.5, slowest)
    finally:
        start = time.monotonic()
        proc.kill()
        proc.wait()
        check("it stops at once", time.monotonic() - start < 3)
        proc.kill()  # a second time does no harm
        os.remove(path)
        os.rmdir(os.path.dirname(path))


def main():
    portable()
    if not windows.IS_WIN:
        skipped.append("everything that needs Windows")
        return report(77)
    screen()
    cover()
    caps = windows.caps()
    print("caps:", json.dumps(caps))
    try:
        with windows._held(windows._output()):
            pass
    except OSError as e:
        skipped.append(f"volume and listening: no sound output ({e})")
        check("no sound output: no volume, no sound source, no caps for them", windows.volume() == (None, None)
              and windows.audio_monitor(RATE) is None and not caps["volume"] and not caps["visualizer"], caps)
        windows.volume_control("up")  # does nothing, quietly
        return report(77)
    check("caps volume and visualizer", caps["volume"] and caps["visualizer"], caps)
    loudness()
    listening()
    return report()


if __name__ == "__main__":
    sys.exit(main())
