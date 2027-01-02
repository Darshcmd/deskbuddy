#!/usr/bin/env python3
"""files.py and the spoken "open my resume" / "open the downloads folder" commands, in a temporary home folder.
Nothing is opened: open_path is replaced by a recorder. Runs on any OS.
Run: python3 -I laptop/tests/test_files.py"""
import os
import sys
import tempfile
import time
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
tmp = tempfile.mkdtemp(prefix="chip-files-")
os.environ["HOME"] = os.environ["USERPROFILE"] = tmp
os.environ["CHIP_CONFIG_DIR"] = os.path.join(tmp, "cfg")
for v in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
    os.environ.pop(v, None)
import files  # noqa: E402
from mac_tools import MacTools  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {detail}"))
    if not ok:
        fails.append(name)


def make(rel, age=0):
    path = os.path.join(tmp, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").close()
    t = time.time() - age
    os.utime(path, (t, t))
    return path


resume = make("Documents/Jobs/Resume 2026.pdf")
make("Documents/Jobs/old/Resume 2026.pdf", age=86400 * 30)  # older copy: the newer one wins
notes = make("Documents/College/Physics Notes.pdf")
make("Documents/College/Physics Notes.docx", age=3600)
song = make("Music/Bohemian Rhapsody.mp3")
make("Downloads/resume.exe")                                  # a program with the same name: never
make("Downloads/setup")                                       # no extension: never
make("Desktop/node_modules/resume.pdf")                       # inside node_modules: not searched
make("Desktop/.hidden/resume.pdf")
deep = make("Documents/a/b/c/d/e/f/Deep File.txt")             # deeper than DEPTH
os.makedirs(os.path.join(tmp, "Documents", "Projects", "Deskbuddy Stuff"))
os.makedirs(os.path.join(tmp, "Downloads", "Evil.app"))
make("Documents/Readme.md")

check("roots: only the folders that exist", sorted(os.path.basename(r) for r in files.roots()) == ["Desktop", "Documents", "Downloads", "Music"])
check("find: newest of two same names", files.find("resume 2026") == resume, files.find("resume 2026"))
check("find: words in any order, prefixes", files.find("notes physics") in (notes, notes[:-4] + ".docx"))
check("find: kind narrows (pdf)", files.find("physics notes", "pdf") == notes)
check("find: kind narrows (song)", files.find("bohemian rhapsody", "song") == song)
check("find: programs never", files.find("resume", None, minimum=3) is None, files.find("resume", None, minimum=3))
check("find: no extension never", files.find("setup") is None)
check("find: not deeper than DEPTH", files.find("deep file") is None)
check("find: folders", files.find("deskbuddy stuff", folders=True).endswith("Deskbuddy Stuff"))
check("find: .app bundles are not folders to open", files.find("evil", folders=True) is None)
check("known folders", files.known_folder("my downloads").endswith("Downloads") and files.known_folder("pictures") is None)
check("openable", files.openable("a.pdf") and not files.openable("a.EXE") and not files.openable("a.ps1") and not files.openable("Makefile"))
check("open_path refuses a program", files.open_path(make("Desktop/x.bat")) is False)

opened = []
with patch.object(files, "open_path", lambda p: opened.append(p) or True):
    t = MacTools(os.path.join(tmp, "cfg"))
    apps = {"Notes": "/Applications/Notes.app", "Spotify": "/Applications/Spotify.app", "File Explorer": "x"}
    with patch.object(MacTools, "apps", lambda self: apps), patch.object(MacTools, "run", lambda self, t: opened.append(t) or True):
        r = t.ask("Open my resume 2026 PDF.")
        check("open my resume pdf", r == {"reply": "Opening Resume 2026.pdf"} and opened[-1] == resume, (r, opened[-1:]))
        r = t.ask("open the file called physics notes")
        check("open the file called ...", r["reply"].startswith("Opening Physics Notes"), r)
        r = t.ask("open the physics notes pdf")
        check("'notes pdf' is the file, not the Notes app", r == {"reply": "Opening Physics Notes.pdf"}, r)
        r = t.ask("show me the song bohemian rhapsody")
        check("show me the song ...", opened[-1] == song, r)
        r = t.ask("open the downloads folder")
        check("open the downloads folder", r == {"reply": "Opening Downloads"} and opened[-1].endswith("Downloads"), r)
        r = t.ask("open deskbuddy stuff folder")
        check("open a folder by name", opened[-1].endswith("Deskbuddy Stuff"), r)
        r = t.ask("open the tax folder")
        check("missing folder: says so", r == {"reply": "I can't find a folder called tax"}, r)
        r = t.ask("open the pdf called tax return")
        check("missing file: says so", r == {"reply": "I can't find a pdf called tax return"}, r)
        n = len(opened)
        r = t.ask("open file explorer")
        check("'file explorer' is still the app", opened[-1] == {"app": "File Explorer"} and r == {"reply": "Opening File Explorer"}, (r, opened[-1]))
        r = t.ask("open notes")
        check("'open notes' is still the app", opened[-1] == {"app": "Notes"}, opened[-1])
        r = t.ask("open readme.md")
        check("a file name with its extension", opened[-1].endswith("Readme.md"), (r, opened[-1]))
        r = t.ask("open resume 2026")
        check("plain 'open <exact file name>' when no app fits", opened[-1] == resume, (r, opened[-1]))
        r = t.ask("open resume")
        check("plain 'open <name>' never opens the .exe of that name", not (isinstance(opened[-1], str) and opened[-1].endswith(".exe")), opened[-1])
        r = t.ask("open github.com")
        check("websites are not looked for as files", opened[-1] == {"url": "https://github.com"}, opened[-1])

print("\nall passed" if not fails else f"\n{len(fails)} FAILED")
sys.exit(1 if fails else 0)
