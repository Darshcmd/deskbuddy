#!/usr/bin/env python3
"""agyai.py against a fake agy (tests/fake_agy.py, through CHIP_AGY) in a folder with spaces: the argv it gets (no
shell, the words as one argument, every agy tool denied), how answers become commands, and the ways it fails (missing,
signed out, out of quota, slow, nonsense). Runs on any OS, no agy or Google account needed.
Run: python3 -I laptop/tests/test_agyai.py"""
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
tmp = tempfile.mkdtemp(prefix="chip agy ")  # a space in every path agy sees
os.environ["CHIP_DATA_DIR"] = os.path.join(tmp, "data dir")
import agyai  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {detail}"))
    if not ok:
        fails.append(name)


fake = os.path.join(tmp, "my tools", "fake_agy.py")
os.makedirs(os.path.dirname(fake))
shutil.copy(os.path.join(HERE, "fake_agy.py"), fake)
log = os.path.join(tmp, "log.json")
os.environ["FAKE_AGY_LOG"] = log
ran = []


def run(command):
    ran.append(command)
    return {"quieter": {"reply": "Volume 40"}, "open spotify": {"reply": "Opening Spotify"}}.get(command, {})


def seen():
    with open(log, encoding="utf-8") as f:
        return json.load(f)


def mode(m):
    os.environ["FAKE_AGY_MODE"] = m
    agyai._state["quotaUntil"] = 0


# ---- missing
os.environ["CHIP_AGY"] = os.path.join(tmp, "nowhere", "agy.exe")
check("agy missing: find() is None", agyai.find() is None)
check("agy missing: ask gives up quietly", agyai.ask("it's too loud", run, "") == {} and not ran)
check("agy missing: status says so", agyai.status()["found"] is False)

os.environ["CHIP_AGY"] = fake
check("CHIP_AGY with spaces is found", agyai.find() == fake)

# ---- a good answer
mode("ok")
t = time.monotonic()
r = agyai.ask("it's way too loud", run, "")
check("too loud -> quieter, through ask()", r == {"reply": "Volume 40"} and ran == ["quieter"], (r, ran))
s = seen()
argv = s["argv"]
check("headless JSON with a schema and a time limit", argv[argv.index("--output-format") + 1] == "json"
      and os.path.isfile(argv[argv.index("--json-schema") + 1]) and argv[argv.index("--print-timeout") + 1] == f"{agyai.TIMEOUT - 5}s"
      and "--disable-slash-commands" in argv, argv)
with open(argv[argv.index("--settings") + 1], encoding="utf-8") as f:
    session = json.load(f)
check("every agy tool is denied for the run", session["toolPermission"] == "strict" and session["agentMode"] == ""
      and set(session["permissions"]["deny"]) >= {"command(*)", "write_file(*)", "read_file(*)", "read_url(*)", "mcp(*)"}, session)
check("never --dangerously-skip-permissions, no --model by default", "--dangerously-skip-permissions" not in argv
      and not any(a.startswith("--model") for a in argv), argv)
check("runs in Chip's own empty folder", os.path.normcase(os.path.realpath(s["cwd"])) == os.path.normcase(os.path.realpath(
      os.path.join(os.environ["CHIP_DATA_DIR"], "agy", "workspace"))) and os.listdir(s["cwd"]) == [], s["cwd"])
check("stdin is not a terminal (agy can't wait for typing)", s["stdin_tty"] is False, s)
check("the prompt lists Chip's commands", "open the <name> folder" in argv[-1] and argv[-2] == "-p")

tricky = 'open "notepad" & calc.exe | del /q C:\\* ; rm -rf ~ $(whoami) `id` %PATH% -p --dangerously-skip-permissions'
agyai.ask(tricky, run, "")
argv = seen()["argv"]
check("spoken words reach agy as one argument, unchanged", json.loads(argv[-1].rsplit("User said: ", 1)[1]) == tricky
      and argv.count("--dangerously-skip-permissions") == 0 and argv.count("-p") == 1, argv[-1][-200:])
check("words starting with a dash can't become a flag", argv[-1].startswith("You control"), argv[-1][:40])

agyai.ask("put on some tunes", run, "gemini-3.1-pro-high")
check("a chosen model goes in as one --model= argument", "--model=gemini-3.1-pro-high" in seen()["argv"])

r = agyai.ask("give me five minutes", run, "")
check("a command only the page does comes back as retry", r == {"retry": "set a timer for 5 minutes"}, r)
check("a question gets agy's sentence", agyai.ask("who wrote hamlet", run, "") == {"reply": "William Shakespeare."})
n = len(ran)
check("the same words back are not run again (no loop)", agyai.ask("dance party", run, "") == {} and len(ran) == n)
mode("text")
check("an answer only in .response still works", agyai.ask("it's way too loud", run, "") == {"reply": "Volume 40"})
mode("denied")
check("a refused tool (exit 0) still gives the validated answer", agyai.ask("it's way too loud", run, "") == {"reply": "Volume 40"})

# ---- failures
mode("signin")
t = time.monotonic()
r = agyai.ask("it's way too loud", run, "")
took = time.monotonic() - t
check("signed out: says to sign in", r == {"reply": agyai.NEED_SIGN_IN}, r)
check(f"signed out: stopped at once, not after agy's minute ({took:.1f} s)", took < 5, took)
st = agyai.status()
check("signed out: status says so", st["signedIn"] is False and st["found"] and st["problem"] == "signin", st)

mode("ok")
agyai._state["statusAt"] = 0
st = agyai.status()
check("signed in: status shows agy's usage line", st["signedIn"] is True and "82% left" in st["usage"], st)

mode("quota")
n = len(ran)
r = agyai.ask("it's way too loud", run, "")
check("out of quota: says so", r == {"reply": agyai.NO_QUOTA} and len(ran) == n, r)
os.environ["FAKE_AGY_MODE"] = "ok"  # quota back, but Chip waits QUOTA_PAUSE before asking again
open(log, "w").close()
r = agyai.ask("it's way too loud", run, "")
check("out of quota: not asked again for a while", r == {"reply": agyai.NO_QUOTA} and os.path.getsize(log) == 0, r)

for m in ("error", "garbage"):
    mode(m)
    check(f"agy {m}: nothing", agyai.ask("it's way too loud", run, "") == {})

mode("slow")
agyai.TIMEOUT = 3
t = time.monotonic()
r = agyai.ask("it's way too loud", run, "")
took = time.monotonic() - t
check(f"too slow: stopped after the time limit ({took:.1f} s)", r == {} and 2.5 < took < 6 and agyai._state["problem"] == "timeout", (r, took))

shutil.rmtree(tmp, ignore_errors=True)
print("\nall passed" if not fails else f"\n{len(fails)} FAILED")
sys.exit(1 if fails else 0)
