"""Finding a file or folder by what was said ("open my resume", "open the physics notes pdf", "open the downloads folder")
and opening it with its usual app. Only the user's own folders are searched (Desktop, Documents, Downloads, Music,
Pictures, Videos, and their OneDrive copies on Windows), a few levels deep and with a cap on how much is looked at,
so a big Downloads folder can't make a spoken command hang. Programs and scripts are never opened: a misheard
word must not run anything."""
import difflib
import os
import re
import subprocess
import sys
import time

FOLDERS = ("Desktop", "Documents", "Downloads", "Music", "Pictures", "Videos", "Movies")
DEPTH = 4            # folders below a user folder
MAX_ENTRIES = 30000  # names looked at per search
MAX_SECONDS = 3.0
SKIP_DIRS = {"node_modules", ".git", "__pycache__", "appdata", "library", ".cache", ".venv", "venv", "site-packages", "$recycle.bin"}
# opened by the OS, these run code: never from a spoken command (and files with no extension may be programs too)
NEVER = {".exe", ".bat", ".cmd", ".com", ".msi", ".msix", ".appx", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh",
         ".scr", ".pif", ".lnk", ".url", ".hta", ".cpl", ".msc", ".jar", ".reg", ".inf", ".appref-ms", ".application", ".app",
         ".command", ".tool", ".sh", ".bash", ".zsh", ".py", ".pyw", ".pl", ".rb", ".php", ".scpt", ".workflow", ".terminal",
         ".pkg", ".mpkg", ".dmg", ".apk", ".desktop", ".run", ".bin", ".elf", ".so", ".dll", ".dylib", ".sys", ".drv"}
KINDS = {  # "open the ... pdf / photo / song ..." narrows the search to these
    "pdf": {".pdf"}, "document": {".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".pages"},
    "doc": {".doc", ".docx", ".odt", ".rtf", ".pages"}, "word": {".doc", ".docx"},
    "presentation": {".ppt", ".pptx", ".odp", ".key"}, "slides": {".ppt", ".pptx", ".odp", ".key", ".pdf"},
    "ppt": {".ppt", ".pptx"}, "spreadsheet": {".xls", ".xlsx", ".csv", ".ods", ".numbers"}, "sheet": {".xls", ".xlsx", ".csv", ".ods", ".numbers"},
    "excel": {".xls", ".xlsx", ".csv"}, "photo": {".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".bmp"},
    "picture": {".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".bmp"}, "image": {".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".bmp", ".svg"},
    "video": {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v"}, "movie": {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v"},
    "song": {".mp3", ".m4a", ".flac", ".wav", ".ogg", ".aac", ".opus"}, "music": {".mp3", ".m4a", ".flac", ".wav", ".ogg", ".aac", ".opus"},
    "text": {".txt", ".md"}, "note": {".txt", ".md"}, "notes": {".txt", ".md", ".pdf", ".docx"}, "zip": {".zip", ".rar", ".7z"}}
FOLDER_NAMES = {"desktop": "Desktop", "documents": "Documents", "document": "Documents", "downloads": "Downloads", "download": "Downloads",
                "music": "Music", "pictures": "Pictures", "photos": "Pictures", "videos": "Videos", "movies": "Movies"}


def home():
    return os.path.expanduser("~")


def roots():
    """The user's folders that exist: the usual ones in the home folder, then their OneDrive copies (Windows backs
    Desktop and Documents up there, and then that is the real one)."""
    bases = [home()] + [os.environ[v] for v in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial") if os.environ.get(v)]
    out = []
    for base in bases:
        for name in FOLDERS:
            path = os.path.join(base, name)
            if os.path.isdir(path) and path not in out:
                out.append(path)
    return out


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def openable(path):
    ext = os.path.splitext(path)[1].lower()
    return bool(ext) and ext not in NEVER


def score(said, name):
    """How well a file or folder name fits what was said: 3 same words, 2 all the words are in it, 1 close, 0 no."""
    stem = os.path.splitext(name)[0] if not name.startswith(".") else name
    want, have = words(said), words(stem)
    if not want or not have:
        return 0
    if want == have or want == words(name):  # "resume" or "resume.pdf"
        return 3
    if all(any(h == w or (len(w) > 3 and h.startswith(w)) for h in have) for w in want):
        return 2
    return 1 if difflib.SequenceMatcher(None, " ".join(want), " ".join(have)).ratio() >= 0.8 else 0


def walk(top, depth=DEPTH):
    """(folder, [subfolders], [files]) like os.walk, without hidden or heavy folders, at most `depth` levels down."""
    stack = [(top, 0)]
    while stack:
        folder, level = stack.pop()
        try:
            with os.scandir(folder) as it:
                entries = list(it)
        except OSError:
            continue
        dirs = [e for e in entries if e.is_dir(follow_symlinks=False) and not e.name.startswith(".") and e.name.lower() not in SKIP_DIRS
                and not e.name.lower().endswith(".app")]
        files = [e for e in entries if e.is_file() and not e.name.startswith(".")]
        yield folder, dirs, files
        if level < depth:
            stack.extend((e.path, level + 1) for e in dirs)


def find(said, kind=None, folders=False, minimum=2):
    """The best match for `said` among the user's files (or folders): the highest score, then the most recently changed.
    kind: one of KINDS. None when nothing fits well enough (minimum score)."""
    exts = KINDS.get(kind) if kind else None
    best, seen, start = None, 0, time.monotonic()
    for top in roots():
        for folder, dirs, files in walk(top):
            for e in (dirs if folders else files):
                seen += 1
                if not folders and (not openable(e.name) or (exts and os.path.splitext(e.name)[1].lower() not in exts)):
                    continue
                s = score(said, e.name)
                if s >= minimum:
                    try:
                        mtime = e.stat().st_mtime
                    except OSError:
                        mtime = 0
                    if best is None or (s, mtime) > best[:2]:
                        best = (s, mtime, e.path)
            if seen > MAX_ENTRIES or time.monotonic() - start > MAX_SECONDS:
                return best and best[2]
    return best and best[2]


def known_folder(said):
    """"downloads", "my documents"... -> that folder, else None."""
    name = FOLDER_NAMES.get(" ".join(w for w in words(said) if w not in ("my", "the")))
    if not name:
        return "home" if words(said) in (["home"], ["my", "home"]) else None
    return next((r for r in roots() if os.path.basename(r) == name), None)


def open_path(path):
    """Opens a file with its usual app, or a folder in Explorer / Finder / the file manager. False if it didn't start."""
    if os.path.isfile(path) and not openable(path):
        return False
    try:
        if os.name == "nt":
            os.startfile(path)
            return True
        cmd = ["open", path] if sys.platform == "darwin" else ["xdg-open", path]
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def tidy(text):
    """What was said, the way MacTools.ask reads it: lower case, no punctuation, no "please"."""
    s = re.sub(r"[^\w\s.%/:-]", "", text.lower()).strip().rstrip(".")
    return re.sub(r"^(please|can you|could you|would you)\s+|\s+(please|for me)$", "", s)


def ask(s, apps=(), is_app=lambda what: None):
    """A spoken command about files, already lower-cased and tidied (MacTools.ask): {reply} after opening, or None when
    it isn't one. apps: the installed apps' names, so "open file explorer" stays the app; is_app(what): MacTools.match,
    so a plain "open <name>" opens a file only when no app fits and a file has exactly that name."""
    opening = re.fullmatch(r"(?:open|launch|start|show(?: me)?) (?:the |my )?(.+?)(?: app)?", s)
    if opening and opening[1] in {a.lower() for a in apps}:
        return None
    if m := re.fullmatch(r"(?:open|show)(?: me)? (?:the |my )?(.+?) (?:folder|directory)", s):
        path = known_folder(m[1])
        path = home() if path == "home" else path or find(m[1], folders=True)
        if not path:
            return {"reply": f"I can't find a folder called {m[1]}"}
        return {"reply": f"Opening {os.path.basename(path) or path}"} if open_path(path) else {"reply": "That folder didn't open"}
    kinds = "|".join(sorted(KINDS, key=len, reverse=True))
    if m := re.fullmatch(rf"(?:open|show)(?: me)? (?:the |my |a )?(?:(file|{kinds})s? (?:called |named |of |from )?(.+)|(.+?) ({kinds}|file))", s):
        kind, what = (m[1], m[2]) if m[2] else (m[4], m[3])
        path = find(what, None if kind == "file" else kind)
        if not path:
            return {"reply": f"I can't find {'a file' if kind == 'file' else 'a ' + kind} called {what}"}
        return {"reply": f"Opening {os.path.basename(path)}"} if open_path(path) else {"reply": "That file didn't open"}
    website = re.fullmatch(r"[\w-]+(\.[\w-]+)*\.(com|org|net|io|in|dev|co|ai|me|gg|tv|edu|gov|uk|xyz)(/\S*)?", opening[1]) if opening else None
    if opening and not website and not s.startswith("show") and not is_app(opening[1]) and (path := find(opening[1], minimum=3)):
        return {"reply": f"Opening {os.path.basename(path)}"} if open_path(path) else {"reply": "That file didn't open"}
    return None
