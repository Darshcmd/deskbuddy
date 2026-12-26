#!/usr/bin/env python3
"""Tells the desk buddy that an AI agent needs you: the phone's torch blinks and Chip says who.

Agent hooks run it with the hook's JSON on stdin:
    attention.py codex          (Codex: PermissionRequest and Stop hooks, ~/.codex/hooks.json)
    attention.py claude-code    (Claude Code: Notification and Stop hooks, ~/.claude/settings.json)
    attention.py gemini         (Gemini CLI: Notification and AfterAgent hooks, ~/.gemini/settings.json)
Claude Code's UserPromptSubmit and PostToolUse hooks only tell the bridge it is working (POST /agent),
so Chip types along and the pet on the tablet works too; Stop and Notification end that before they alert. Each carries the session's id, so the bridge
tracks sessions apart (one finishing doesn't stop Chip while another still works).
Only the event type, the alert's short message and the project folder's name are passed on, never prompts
or replies. It never fails or slows down the agent: errors are ignored and the bridge gets 2 s at most.
"""
import json
import os
import socket
import sys

BRIDGE, AGENT = "/attention", "/agent"  # on 127.0.0.1:8765
WORKING = {"claude-code": ("UserPromptSubmit", "PreToolUse", "PostToolUse")}
DONE = {"claude-code": ("Stop", "Notification")}


def event(source, hook):
    """(name, kind, text) for a hook's input, or None if it isn't worth a blink."""
    name = hook.get("hook_event_name", "")
    if source == "codex":
        if name == "PermissionRequest":
            return "Codex", "ask", "needs your approval"
        if name == "Stop" and not hook.get("stop_hook_active"):
            return "Codex", "done", "finished, waiting for you"
        return None
    message = str(hook.get("message") or "").strip()
    if source == "claude-code":
        if name == "Stop":
            return "Claude Code", "done", "finished, waiting for you"
        if name == "Notification":
            kind = hook.get("notification_type", "")
            if kind in ("idle_prompt", "auth_success"):  # idle: the buddy keeps reminding you itself
                return None
            return "Claude Code", "ask", message or "needs your input"
    if source == "gemini":
        if name == "AfterAgent" and not hook.get("stop_hook_active"):
            return "Gemini CLI", "done", "finished, waiting for you"
        if name == "Notification":
            return "Gemini CLI", "ask", message or "needs your permission"
    return None


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else ""
    if source in ("codex", "gemini"):
        print("{}")  # No hook decision or model context
    try:
        hook = json.load(sys.stdin)
        found = event(source, hook)
    except (ValueError, AttributeError):
        return
    name = hook.get("hook_event_name", "") if isinstance(hook, dict) else ""
    if name in WORKING.get(source, ()) or name in DONE.get(source, ()):
        post(AGENT, {"working": name in WORKING[source], "session": str(hook.get("session_id") or "")[:64],
                     "state": "working" if name in WORKING[source] else found[1] if found else ""})
    if not found:
        return
    name, kind, text = found
    project = "" if source == "codex" else os.path.basename(os.path.normpath(str(hook.get("cwd") or "")))
    post(BRIDGE, {"source": name, "kind": kind, "text": text[:120], "project": project})


def post(url, payload):
    body = json.dumps(payload).encode()
    try:  # by hand: urllib alone would triple what every step of the agent costs
        with socket.create_connection(("127.0.0.1", 8765), 2) as s:
            s.sendall(f"POST {url} HTTP/1.0\r\nHost: 127.0.0.1:8765\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body)
            s.recv(1024)
    except OSError:
        pass  # bridge not running


if __name__ == "__main__":
    main()
