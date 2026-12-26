"""What can go wrong while install.py sets Chip up, on throwaway folders and ports: python -I laptop/tests/test_setup.py
Needs the internet once (pip fetches psutil)."""
import contextlib
import http.client
import io
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading

TOP = tempfile.mkdtemp(prefix="chip setup ")
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    PORT = probe.getsockname()[1]
os.environ.update(CHIP_PORT=str(PORT), CHIP_DATA_DIR=os.path.join(TOP, "data é"), CHIP_CONFIG_DIR=os.path.join(TOP, "config"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hooks  # noqa: E402
import install  # noqa: E402
import platforms  # noqa: E402
import sshlink  # noqa: E402
import supervise  # noqa: E402

bad = []


def check(name, ok, seen=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f": {seen}"), flush=True)
    if not ok:
        bad.append(name)


def told(f, *args):
    """(what it printed, True if it stopped setup)"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            f(*args)
            return out.getvalue(), False
        except SystemExit:
            return out.getvalue(), True


@contextlib.contextmanager
def stranger(answer):
    """Another program on Chip's port."""
    s = socket.socket()
    platforms.prepare_listener(s)
    s.bind(("127.0.0.1", PORT))
    s.listen()

    def serve():
        with contextlib.suppress(OSError):
            while True:
                c, _ = s.accept()
                with c, contextlib.suppress(OSError):
                    c.recv(4096)
                    c.sendall(answer)
    threading.Thread(target=serve, daemon=True).start()
    try:
        yield
    finally:
        s.close()


def main():
    check("nobody on the port", not supervise.chip_answers() and told(install.check_port) == ("", False))
    for name, answer in (("not HTTP", b"SSH-2.0-x\r\n"), ("a number", b"HTTP/1.0 200 OK\r\n\r\n5"), ("nothing", b"")):
        with stranger(answer):
            text, stopped = told(install.check_port)
            check(f"another program on the port ({name})", not supervise.chip_answers() and stopped and "another program uses port" in text, text)

    check("this Python is accepted", install.version_of(sys.executable) == sys.version_info[:2], install.version_of(sys.executable))
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", install.VENV], check=True)
    text, stopped = told(install.make_venv, sys.executable)
    r = subprocess.run([install.VENV_PY, "-I", "-c", "import psutil"], capture_output=True, text=True)
    check("a half-made venv is made again", not stopped and "broken" in text and r.returncode == 0, text + r.stderr)

    def late(*a, **k):
        raise subprocess.TimeoutExpired("x", 1)
    real, install.proc.complete = install.proc.complete, late
    text, stopped = told(install.make_venv, sys.executable)
    check("pip that takes too long is a message", stopped and "TimeoutExpired" in text, text)
    missing, sshlink.missing = sshlink.missing, lambda: []
    text, stopped = told(install.make_key, "")
    check("no ssh key doesn't stop setup", not stopped and "no ssh key for now" in text, text)
    install.proc.complete, sshlink.missing = real, missing

    def cut(*a, **k):
        raise http.client.IncompleteRead(b"half")
    import urllib.request
    node, platforms.node = platforms.node, lambda: None
    urlopen, urllib.request.urlopen = urllib.request.urlopen, cut
    note = install.get_node()
    urllib.request.urlopen, platforms.node = urlopen, node
    check("a cut-off Node.js download is skipped", note.startswith("skipped (IncompleteRead"), note)

    path = os.path.join(TOP, "settings.json")
    with open(path, "w", encoding="utf-16") as f:
        f.write("{}")
    try:
        hooks._read(path)
        check("a UTF-16 settings file", False, "read")
    except hooks.HookError as e:
        check("a UTF-16 settings file", "UTF-8" in str(e), e)


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(TOP, ignore_errors=True)
    sys.exit(1 if bad else 0)
