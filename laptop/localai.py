"""A local AI for the spoken commands Chip doesn't know ("put on some music", "it's too loud", "make the screen darker"):
a model running in Ollama on this laptop turns them into one of the plain commands MacTools.ask understands, or
answers a question in a sentence. Off unless switched on in the dashboard (Dictation > Commands Chip doesn't know).

Nothing leaves the laptop: only Ollama on 127.0.0.1 is asked (OLLAMA_HOST may move the port, never off this
machine). The model never acts by itself: its command goes through the same ask() as a spoken one, once."""
import json
import os
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit

DEFAULT_URL = "http://127.0.0.1:11434"
TIMEOUT = 25  # s: a small model on a laptop CPU
COMMANDS = """open <app or website>
close <app>
open <file name> <pdf, document, photo, song, video, slides or sheet>
open the <name> folder
search for <words>
play
pause
next
previous
mute
unmute
louder
quieter
volume <0 to 100>
brighter
dimmer
brightness <0 to 100>
dark mode
light mode
lock
screen off
take a screenshot
show the desktop
show all windows
keep awake
set a timer for <n> minutes
remind me to <thing> in <n> minutes
add <thing> to my list
note <text>
study mode
movie mode
meeting mode
music mode
sleep mode"""
EXAMPLES = (("it's too loud", "quieter", ""), ("I can't hear anything", "louder", ""), ("put on some spotify", "open spotify", ""),
            ("skip this song", "next", ""), ("give me ten minutes", "set a timer for 10 minutes", ""),
            ("I need to focus", "study mode", ""), ("who wrote hamlet", "", "William Shakespeare."))
SYSTEM = ("You control a desk buddy. Turn what the user said into ONE command from this list, filling in the <...> part:\n" + COMMANDS +
          "\n\nAnswer only with JSON like {\"command\": \"...\", \"reply\": \"\"}. Examples:\n" +
          "\n".join(f'"{said}" -> {{"command": "{c}", "reply": "{r}"}}' for said, c, r in EXAMPLES) +
          "\nIf it is a question or small talk, the command is \"\" and the reply is one short, friendly sentence. "
          "Never make up apps, files or commands that are not in the list.")
SCHEMA = {"type": "object", "properties": {"command": {"type": "string"}, "reply": {"type": "string"}}, "required": ["command", "reply"]}


def base_url():
    """Ollama's address: OLLAMA_HOST if it points at this machine, else the default."""
    host = os.environ.get("OLLAMA_HOST", "").strip()
    if not host:
        return DEFAULT_URL
    url = host if "://" in host else "http://" + host
    parts = urlsplit(url)
    if parts.scheme != "http" or parts.hostname not in ("127.0.0.1", "localhost", "::1"):
        return DEFAULT_URL
    return f"http://{'[::1]' if parts.hostname == '::1' else parts.hostname}:{parts.port or 11434}"


def _call(path, body=None, timeout=5):
    req = urllib.request.Request(base_url() + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read(2_000_000) or b"{}")


def models():
    """Names of the models Ollama has, or None when Ollama isn't running."""
    try:
        return [m["name"] for m in _call("/api/tags").get("models", []) if isinstance(m, dict) and isinstance(m.get("name"), str)]
    except (OSError, ValueError, AttributeError):
        return None


def status(model):
    have = models()
    return {"running": have is not None, "models": have or [], "model": model or (have[0] if have else "")}


def interpret(text, model):
    """{"command": str, "reply": str} from the model, or None when Ollama can't be asked or answers nonsense."""
    if not model:
        have = models()
        if not have:
            return None
        model = have[0]
    try:
        r = _call("/api/chat", {"model": model, "stream": False, "format": SCHEMA, "options": {"temperature": 0},
                                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text[:300]}]}, TIMEOUT)
        out = json.loads(r["message"]["content"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return tidy(out)


def tidy(out):
    """A model's {"command", "reply"} made safe to use (agyai.py shares it), or None when it holds nothing usable."""
    if not isinstance(out, dict):
        return None
    command = " ".join(str(out.get("command") or "").split())[:200]
    if re.search(r"[|<>]", command):  # the list itself, or a blank left unfilled: not a command
        command = ""
    reply = " ".join(str(out.get("reply") or "").split())[:200]
    return {"command": command, "reply": reply} if command or reply else None


def ask(text, run, model):
    """For a command `run` (MacTools.ask) didn't know: {reply} after doing the model's command; {retry: command} when it
    is one only the phone's page does (timers, notes, modes: the page asks itself once more, without the model); the
    model's sentence; or {} if nothing helped. The model's command never comes back here: no loops."""
    return carry_out(text, interpret(text, model), run)


def carry_out(text, out, run):
    """What ask() does with a tidy()'d answer (agyai.py shares it): the command through run() once, else the sentence."""
    if not out:
        return {}
    if out["command"] and re.sub(r"\W", "", out["command"].lower()) != re.sub(r"\W", "", text.lower()):
        done = run(out["command"])
        return done or {"retry": out["command"]}
    return {"reply": out["reply"]} if out["reply"] else {}
