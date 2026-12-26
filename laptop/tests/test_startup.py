"""The bridge has to start and answer whatever is missing or broken around it: python3 -I laptop/tests/test_startup.py
Each case is a real bridge on a free port, started from a copy in a folder with spaces and accents in its name."""
import concurrent.futures
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILES = ["settings.json", "weather.json", "deck.json", "apps.json", "phones.json", "update.json", "gaze.json", "secrets.json", "state.json", "wifi-token", "wifi-cert.pem", "wifi-key.pem", "bluetooth-name"]
PAGES = ["/stats", "/settings", "/update", "/stt/status", "/phone", "/link", "/link/phones", "/skins"]
# no program can be started at all, as on a PC without openssl, adb, node, ssh and git
NO_PROGRAMS = """import runpy, subprocess, sys
def missing(*a, **k): raise FileNotFoundError(2, "The system cannot find the file specified")
subprocess.Popen.__init__ = missing
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name="__main__")"""
CASES = {"first start": None, "no other programs": None, "empty files": b"", "binary garbage": b"\xff\xfe\x00garbage\x80", "half a file": b'{"a": [1, ',
         "a list": b"[1, 2]", "null": b"null", "wrong types": b'{"tiles": 5, "values": 5, "rev": "x", "apps": 5, "claude": 5, "phones": 5, "place": 5, "latest": 5, "checked": "x"}'}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def get(port, path):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=20) as r:
        return json.load(r)


def case(name, content, root, home):
    config = os.path.join(home, name)
    os.makedirs(config)
    if content is not None:
        for f in FILES:
            with open(os.path.join(config, f), "wb") as out:
                out.write(content)
    port, log = free_port(), os.path.join(home, name + ".log")
    bridge = os.path.join(root, "laptop", "bridge.py")
    start = ["-c", NO_PROGRAMS, bridge] if name == "no other programs" else [bridge]
    env = dict(os.environ, CHIP_PORT=str(port), CHIP_PAIR_PORT=str(free_port()), CHIP_CONFIG_DIR=config,
               CHIP_DATA_DIR=os.path.join(config, "data"), CHIP_UPDATE_URL="off")
    with open(log, "wb") as out:
        p = subprocess.Popen([sys.executable, "-I", "-X", "utf8", *start], env=env, stdout=out, stderr=out, stdin=subprocess.DEVNULL)
    error, end = "did not answer in 60 s", time.time() + 60
    try:
        while error and time.time() < end and p.poll() is None:
            try:
                get(port, "/caps")
                error = ""
            except OSError:
                time.sleep(0.3)
        if p.poll() is not None:
            error = f"stopped with {p.returncode}"
        for path in () if error else PAGES + (["/deck", "/second-screen"] if sys.platform in ("darwin", "win32") else []):
            try:
                get(port, path)
            except (OSError, ValueError) as e:
                error += f"{path}: {e} "
        with open(os.path.join(config, "wifi-token"), encoding="utf-8", errors="replace") as f:
            if len(f.read().strip()) != 64:
                error += "a damaged key was kept"
    except OSError as e:
        error = error or str(e)
    finally:
        p.kill()
        p.wait()
    with open(log, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if "Traceback" in text.replace("crashed, starting it again in 30 s:\nTraceback", ""):  # caught, and the rest goes on
        error += " an error in the log"
    return name, error, text[-1800:]


def main():
    top = tempfile.mkdtemp(prefix="chip start ")
    try:
        root = os.path.join(top, "Tosh Vids é", "deskbuddy-main (1)")
        for part in ("laptop", "phone", "characters"):
            shutil.copytree(os.path.join(REPO, part), os.path.join(root, part), ignore=shutil.ignore_patterns("__pycache__", "*.gif", "node_modules"))
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            done = list(pool.map(lambda c: case(c[0], c[1], root, top), CASES.items()))
    finally:
        shutil.rmtree(top, ignore_errors=True)
    for name, error, text in done:
        print(f"{'FAIL' if error else 'ok  '} {name}{': ' + error if error else ''}")
        if error:
            print("    " + text.replace("\n", "\n    "))
    return 1 if any(error for _, error, _ in done) else 0


if __name__ == "__main__":
    sys.exit(main())
