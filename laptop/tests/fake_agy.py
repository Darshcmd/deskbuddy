"""A stand-in for Google's agy CLI (test_agyai.py points CHIP_AGY at it). FAKE_AGY_MODE picks how it behaves, the way
the real agy 1.6.4 does: ok, signin (the real one's first stderr line, then a minute's wait), quota, slow, denied
(a refused tool: stderr notice, exit 0), error, garbage, text (no structured_output). It writes its argv, cwd and
stdin's state to FAKE_AGY_LOG."""
import json
import os
import sys
import time

mode = os.environ.get("FAKE_AGY_MODE", "ok")
args = sys.argv[1:]
with open(os.environ["FAKE_AGY_LOG"], "w", encoding="utf-8") as f:
    json.dump({"argv": args, "cwd": os.getcwd(), "stdin_tty": sys.stdin.isatty() if sys.stdin else None}, f)


def envelope(status="SUCCESS", **kw):
    return json.dumps({"conversation_id": "c1", "status": status, "response": "", "duration_seconds": 1.2, "num_turns": 1,
                       "usage": {"total_tokens": 10}, **kw})


if args[:1] == ["usage"]:
    if mode == "signin":
        print("Error: Please sign in to view account usage. Launch the CLI without arguments to sign in.", file=sys.stderr)
        sys.exit(1)
    print("Gemini 4 Neon: 82% left, resets in 3h")
    sys.exit(0)

prompt = args[args.index("-p") + 1]
said = json.loads(prompt.rsplit("User said: ", 1)[1])
answers = {"it's way too loud": {"command": "quieter", "reply": ""}, "give me five minutes": {"command": "set a timer for 5 minutes", "reply": ""},
           "who wrote hamlet": {"command": "", "reply": "William Shakespeare."},
           "dance party": {"command": "Dance Party!", "reply": ""}}
answer = answers.get(said, {"command": "open " + said, "reply": ""})
if mode == "signin":
    print("Authentication required. Please visit the URL to log in:", file=sys.stderr, flush=True)
    print("  https://accounts.google.com/o/oauth2/auth?...", file=sys.stderr, flush=True)
    time.sleep(60)
elif mode == "quota":
    print("Error: Individual quota reached. Resets in 51h29m.", file=sys.stderr)
    print(envelope("ERROR", error="Individual quota reached. Resets in 51h29m."))
    sys.exit(1)
elif mode == "slow":
    time.sleep(60)
elif mode == "denied":
    print("Tool run_command was not approved (print mode). To allow it, add a permissions.allow rule.", file=sys.stderr)
    print(envelope(response=json.dumps(answer), structured_output=answer))
elif mode == "error":
    print(envelope("ERROR", error="something broke"))
    sys.exit(1)
elif mode == "garbage":
    print("not json at all")
elif mode == "text":
    print(envelope(response=json.dumps(answer)))
else:
    print(envelope(response=json.dumps(answer), structured_output=answer))
