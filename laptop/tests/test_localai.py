#!/usr/bin/env python3
"""localai.py against a fake Ollama on 127.0.0.1 (a random port through OLLAMA_HOST): what it asks the model, how the
answer becomes a command, and that it never loops or leaves this machine. Runs on any OS, no Ollama needed.
Run: python3 -I laptop/tests/test_localai.py"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import localai  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {detail}"))
    if not ok:
        fails.append(name)


answer, asked = {}, []


class FakeOllama(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply({"models": [{"name": "llama3.2:3b"}, {"name": "qwen2.5:7b"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        asked.append(body)
        self.reply({"message": {"role": "assistant", "content": answer["content"]}})


srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
threading.Thread(target=srv.serve_forever, daemon=True).start()

# ---- only this machine
for host, want in (("", "http://127.0.0.1:11434"), ("127.0.0.1:9999", "http://127.0.0.1:9999"), ("localhost", "http://localhost:11434"),
                   ("http://[::1]:5000", "http://[::1]:5000"), ("0.0.0.0", "http://127.0.0.1:11434"), ("evil.example:11434", "http://127.0.0.1:11434"),
                   ("https://127.0.0.1:1", "http://127.0.0.1:11434"), ("http://10.0.0.5:11434", "http://127.0.0.1:11434")):
    os.environ["OLLAMA_HOST"] = host
    check(f"OLLAMA_HOST={host!r} -> {want}", localai.base_url() == want, localai.base_url())

os.environ["OLLAMA_HOST"] = "127.0.0.1:1"  # nothing listens there
check("Ollama not running: no models", localai.models() is None)
check("Ollama not running: ask gives up quietly", localai.ask("it's too loud", lambda c: {"reply": "x"}, "") == {})
check("status when not running", localai.status("") == {"running": False, "models": [], "model": ""})

os.environ["OLLAMA_HOST"] = f"127.0.0.1:{srv.server_address[1]}"
check("models", localai.models() == ["llama3.2:3b", "qwen2.5:7b"])
check("status picks the first model", localai.status("") == {"running": True, "models": ["llama3.2:3b", "qwen2.5:7b"], "model": "llama3.2:3b"})

ran = []


def run(command):
    ran.append(command)
    return {"quieter": {"reply": "Volume 40"}, "open spotify": {"reply": "Opening Spotify"}}.get(command, {})


answer["content"] = json.dumps({"command": "quieter", "reply": ""})
r = localai.ask("it's way too loud in here", run, "")
check("too loud -> quieter, through ask()", r == {"reply": "Volume 40"} and ran == ["quieter"], (r, ran))
q = asked[-1]
check("asks the first model, no streaming, JSON schema, temperature 0",
      q["model"] == "llama3.2:3b" and q["stream"] is False and q["format"] == localai.SCHEMA and q["options"]["temperature"] == 0, q)
check("the system prompt lists the commands", "open the <name> folder" in q["messages"][0]["content"] and q["messages"][1]["content"] == "it's way too loud in here")

answer["content"] = json.dumps({"command": "open spotify", "reply": ""})
localai.ask("put on some tunes", run, "qwen2.5:7b")
check("the chosen model is used", asked[-1]["model"] == "qwen2.5:7b")

answer["content"] = json.dumps({"command": "set a timer for 5 minutes", "reply": ""})
r = localai.ask("give me five minutes", run, "")
check("a command only the page does comes back as retry", r == {"retry": "set a timer for 5 minutes"}, r)

answer["content"] = json.dumps({"command": "", "reply": "A group of crows is called a murder."})
check("a question gets the model's sentence", localai.ask("what is a group of crows called", run, "") == {"reply": "A group of crows is called a murder."})

answer["content"] = json.dumps({"command": "Dance Party!", "reply": ""})
n = len(ran)
check("the same words back are not run again (no loop)", localai.ask("dance party", run, "") == {} and len(ran) == n)

answer["content"] = "not json"
check("nonsense from the model: nothing", localai.ask("hmm", run, "") == {})
answer["content"] = json.dumps({"command": "x" * 1000, "reply": ""})
localai.ask("long", run, "")
check("commands are cut to 200 characters", len(ran[-1]) == 200)

srv.shutdown()
print("\nall passed" if not fails else f"\n{len(fails)} FAILED")
sys.exit(1 if fails else 0)
