#!/usr/bin/env python3
"""macOS backend checks that need no permissions (CI's macos job): the frameworks load through ctypes, keyboard
events carry exactly the text's UTF-16 units (set, then read back with CGEventKeyboardGetUnicodeString) in runs of
at most 20 without splitting a surrogate pair or carrying a modifier, idle_ms is a number, locked a bool, the
caps and stats are there, the pointer is on a screen and its watcher reports moves, and without Accessibility type_text refuses with the message the phone shows.
Nothing is posted: real typing needs Accessibility, which only a person can give (the friend test).
Run: python3 -I laptop/tests/test_macos.py   (exit 0 = passed, 1 = a check failed, 77 = not macOS)"""
import json
import math
import os
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # laptop/
from platforms import macos  # noqa: E402
from textclean import typable, utf16_units  # noqa: E402

MODIFIERS = 0x00FF0000  # caps lock, shift, control, option, command, help, fn
checks = []


def check(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), **({"detail": detail} if not ok else {})})
    return ok


def read_back(text):
    """[(down units, up units, down flags)] for the key events type_text would post for text."""
    cg = macos._libs()[0]
    events = macos.key_events(utf16_units(text))
    try:
        return [(macos.unicode_of(d), macos.unicode_of(u), cg.CGEventGetFlags(d) | cg.CGEventGetFlags(u))
                for d, u in events]
    finally:
        macos.release_events(events)


def watched_moves():
    """What GazeWatch reports while the pointer goes through these places (a stand-in: the real one is left alone)."""
    places = [(10, 10), (10, 10), (11, 11), None, (40, 10), (40, 12), (-300, 500)]  # < 3 px and "unknown" aren't moves
    seen, real = [], macos.gaze_pointer
    macos.gaze_pointer = lambda: places.pop(0) if len(places) > 1 else places[0]
    try:
        watch = macos.GazeWatch(lambda x, y: seen.append((x, y)))
        end = time.monotonic() + 5
        while (len(places) > 1 or len(seen) < 2) and time.monotonic() < end:
            time.sleep(0.02)
        was_alive = watch.alive()
        watch.stop()
        return seen, was_alive, watch.alive()
    finally:
        macos.gaze_pointer = real


def main():
    if sys.platform != "darwin":
        print("not macOS: skipped")
        return 77
    if not check("CoreGraphics, CoreFoundation and ApplicationServices load", macos._libs() is not None):
        return report()

    samples = {
        "ascii": "Hello there, Chip",
        "accents + emoji": "héllo wörld 😀 ça va",
        "Hindi": "नमस्ते दुनिया",
        "Japanese": "こんにちは世界",
        "long, emoji on a 20-unit edge": "a" * 19 + "😀" + "b" * 45 + "👍🏽" * 7,
    }
    for name, text in samples.items():
        text = typable(text) + " "
        got = read_back(text)
        units = [u for d, _, _ in got for u in d]
        check(f"{name}: read back equals the text", units == utf16_units(text), [d for d, _, _ in got])
        check(f"{name}: key up carries what key down does", all(d == u for d, u, _ in got))
        check(f"{name}: at most 20 units per event", all(0 < len(d) <= macos.CHUNK for d, _, _ in got),
              [len(d) for d, _, _ in got])
        check(f"{name}: no surrogate pair split", all(not 0xD800 <= d[-1] <= 0xDBFF for d, _, _ in got))
        check(f"{name}: no modifier flags", all(not f & MODIFIERS for _, _, f in got), [hex(f) for _, _, f in got])
    check("never Enter, Tab or control keys", typable("a\nb\tc\r\n\x08d\x1b") == "a b c d")

    idle = macos.idle_ms()
    check("idle_ms is a number", isinstance(idle, int) and idle >= 0, idle)
    is_locked = macos.locked()
    check("locked is a bool", isinstance(is_locked, bool), is_locked)

    monitors, pointer = macos.gaze_monitors(), macos.gaze_pointer()
    check("one primary screen, at the origin", [(m["x"], m["y"]) for m in monitors if m["primary"]] == [(0, 0)], monitors)
    check("screens are whole numbers, with a size", all(type(m[k]) is int for m in monitors for k in "xywh")
          and all(m["w"] > 0 and m["h"] > 0 for m in monitors), monitors)
    check("the pointer is on a screen", pointer and any(m["x"] <= pointer[0] <= m["x"] + m["w"]
          and m["y"] <= pointer[1] <= m["y"] + m["h"] for m in monitors), [pointer, monitors])
    seen, was_alive, still_alive = watched_moves()
    check("GazeWatch reports moves of 3 px or more", seen == [(40, 10), (-300, 500)], seen)
    check("GazeWatch runs until stop()", was_alive and not still_alive, [was_alive, still_alive])

    trusted = macos.trusted()
    check("trusted() answers without a prompt", isinstance(trusted, bool), trusted)
    caps = macos.caps()
    check("caps stats, idle, locked, typing, gaze", all(caps[k] for k in ("stats", "idle", "locked", "typing", "gaze")), caps)
    s = macos.Sampler()
    s.sample()
    st = s.sample()
    check("stats: ram, uptime, disk, load", isinstance(st["ram"], int) and isinstance(st["uptime"], int)
          and isinstance(st["disk"], int) and isinstance(st["load"], list) and len(st["load"]) == 3,
          {k: st[k] for k in ("ram", "uptime", "disk", "load")})

    if not trusted:  # nothing would be typed: the refusal the phone shows (no prompt: it's marked as already asked)
        macos._asked.set()
        try:
            macos.type_text("x")
            check("without Accessibility type_text refuses", False, "it typed")
        except macos.TypingError as e:
            want = "locked" if is_locked else "accessibility"
            check(f"without Accessibility type_text refuses ({want})", e.code == want and str(e), f"{e.code}: {e}")
    mac = macos.sense()
    level, muted = mac.volume()
    import tempfile
    from unittest import mock
    import bridge
    from mac_tools import MacTools
    st = bridge.Stats()
    st.sampler = mock.Mock(sample=mock.Mock(return_value={"cpu": 1}))
    with mock.patch.object(st, "look", mock.Mock(return_value={"volume": 1})):
        check("nobody asking costs nothing", not st.sampler.sample.called)
        for _ in range(5):
            st.snapshot(watched=False)
        check("sensors are read once for five quick looks", st.sampler.sample.call_count == 1)
        st.sampled -= 5
        st.snapshot(watched=False)
        check("the face alone doesn't read them again after 5 s", st.sampler.sample.call_count == 1)
        st.snapshot(watched=True)
        check("the Mac page does", st.sampler.sample.call_count == 2)
    tools = MacTools(tempfile.mkdtemp())
    with mock.patch.object(tools, "do") as did, mock.patch.object(tools, "state", return_value={"muted": True, "dark": False, "awake": False}):
        r = tools.steps(["muteOff", "darkOn", "play", "lock", 7, "rm"])
        check("a mode only runs its own switches", [c.args[0] for c in did.call_args_list] == ["muteOff", "darkOn", "play"])
        check("and says how to put them back", r["before"] == ["muteOn", "darkOff"], r)
    check("key count goes up only", 0 <= mac.keys() <= mac.keys())
    check("volume is 0-100 or unknown", level is None or 0 <= level <= 100, level)
    check("temperatures are sane or unknown", all(v is None or 0 < v < 130 for v in mac.temps().values()), mac.temps())
    quick, wave = macos.spectrum(1024), [math.sin(2 * math.pi * 50 * i / 1024) for i in range(1024)]
    mags = quick(wave)
    check("spectrum finds the tone", mags.index(max(mags)) == 50 and abs(mags[50] - 512) < 1, max(mags))
    ear = object.__new__(macos.Listener)  # without starting the app
    ear.waiting, (ear.link, far) = b"", socket.socketpair()
    ear.link.settimeout(0.1)
    far.sendall(b"abcdef")
    check("sound arrives in order, silence when none does, the end when it hangs up", (ear.read(4), ear.read(4), far.close(), ear.read(4)) == (b"abcd", bytes(4), None, b""))
    ear.link.close()
    return report(idle=idle, locked=is_locked, trusted=trusted, caps=caps)


def report(**info):
    failed = [c["name"] for c in checks if not c["ok"]]
    print(json.dumps({"ok": not failed, **info, "failed": failed, "checks": checks}, indent=1, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
