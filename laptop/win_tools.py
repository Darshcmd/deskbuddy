"""Controlling this Windows PC from the tablet: MacTools' Deck, sliders, spoken commands and modes (mac_tools.py) on Windows 10/11.
Apps are the ones in the Start menu, started, watched and closed by name from that list only: nothing the page sends reaches a
command line. PowerShell takes a second to start, so it only makes the app list and works the screen's brightness, and both are kept.
Imports cleanly on every OS; the calls only work on Windows."""
import contextlib
import ctypes
import json
import os
import re
import struct
import threading
import time
import uuid
import zlib
from ctypes import POINTER, byref, c_int, c_long, c_size_t, c_ssize_t, c_uint32, c_void_p, c_wchar_p

import platforms
from mac_tools import ACTIONS, MacTools
from platforms import proc, windows

APPS_FOLDER = "shell:AppsFolder\\"
EXPLORER = "Microsoft.Windows.Explorer"
# the first tiles, by app id: names depend on Windows' language. In each group the first one installed is used
DEFAULT_APPS = ((EXPLORER,), ("MSEdge",), ("Microsoft.ZuneMusic_8wekyb3d8bbwe!Microsoft.ZuneMusic",),
                ("Microsoft.WindowsNotepad_8wekyb3d8bbwe!App", "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\notepad.exe"),
                ("Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",),
                ("windows.immersivecontrolpanel_cw5n1h2txyewy!microsoft.windows.immersivecontrolpanel",))
NOT_APPS = re.compile(r"^https?:|\.(txt|chm|html?|pdf|rtf|url)$", re.I)  # what installers also put in the Start menu
APPS_PS = r"""$ErrorActionPreference='SilentlyContinue'
$a=@(Get-StartApps | ForEach-Object { @{n=[string]$_.Name; i=[string]$_.AppID} })
$w=New-Object -ComObject WScript.Shell
$l=@(Get-ChildItem -LiteralPath ([Environment]::GetFolderPath('CommonPrograms')),([Environment]::GetFolderPath('Programs')) -Recurse -Filter *.lnk | ForEach-Object {
  $s=$w.CreateShortcut($_.FullName); @{n=$_.BaseName; p=$_.FullName; t=[string]$s.TargetPath; a=[string]$s.Arguments} })
@{apps=$a; links=$l} | ConvertTo-Json -Compress -Depth 3"""
BRIGHT_PS = "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness -ErrorAction Stop | Select-Object -First 1).CurrentBrightness"
SET_BRIGHT_PS = ("Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods -ErrorAction Stop | ForEach-Object { "
                 "Invoke-CimMethod -InputObject $_ -MethodName WmiSetBrightness -Arguments @{Timeout=[uint32]1; Brightness=[byte]%d} }")
THEME = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
WIN, TAB, KEY_D, MEDIA_NEXT, MEDIA_PREVIOUS, MEDIA_PLAY = 0x5B, 0x09, 0x44, 0xB0, 0xB1, 0xB3  # virtual keys
AWAKE_SECONDS = 4 * 3600


def powershell(script, timeout=30):
    """What one of this program's own scripts prints, "" when it fails. Never pass it text from the page."""
    exe = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    return proc.run(exe, "-NoProfile", "-NonInteractive", "-Command",
                    "[Console]::OutputEncoding=New-Object Text.UTF8Encoding $false\n" + script, timeout=timeout).lstrip("\ufeff")


# ---------------------------------------------------------------- Windows' own functions

class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_int32), ("cy", ctypes.c_int32)]


class BITMAP(ctypes.Structure):
    _fields_ = [("bmType", ctypes.c_int32), ("bmWidth", ctypes.c_int32), ("bmHeight", ctypes.c_int32), ("bmWidthBytes", ctypes.c_int32),
                ("bmPlanes", ctypes.c_uint16), ("bmBitsPixel", ctypes.c_uint16), ("bmBits", c_void_p)]


class PROPVARIANT(ctypes.Structure):  # 24 bytes on 64-bit
    _fields_ = [("vt", ctypes.c_uint16), ("reserved", ctypes.c_uint16 * 3), ("value", c_void_p), ("more", c_void_p)]


FUNCTIONS = {  # dll: {function: (result, arguments)}
    "user32": {
        "LockWorkStation": (c_int, []), "PostMessageW": (c_int, [c_void_p, c_uint32, c_size_t, c_ssize_t]),
        "SendMessageTimeoutW": (c_ssize_t, [c_void_p, c_uint32, c_size_t, c_wchar_p, c_uint32, c_uint32, POINTER(c_size_t)]),
        "EnumWindows": (c_int, [c_void_p, c_ssize_t]), "IsWindowVisible": (c_int, [c_void_p]), "GetWindow": (c_void_p, [c_void_p, c_uint32]),
        "GetWindowLongW": (c_long, [c_void_p, c_int]), "GetWindowTextLengthW": (c_int, [c_void_p]),
        "GetClassNameW": (c_int, [c_void_p, c_wchar_p, c_int]), "GetWindowThreadProcessId": (c_uint32, [c_void_p, POINTER(c_uint32)]),
        "GetSystemMetrics": (c_int, [c_int]), "GetDC": (c_void_p, [c_void_p]), "ReleaseDC": (c_int, [c_void_p, c_void_p]),
        "SetThreadDpiAwarenessContext": (c_void_p, [c_void_p])},
    "kernel32": {
        "SetThreadExecutionState": (c_uint32, [c_uint32]), "OpenProcess": (c_void_p, [c_uint32, c_int, c_uint32]), "CloseHandle": (c_int, [c_void_p]),
        "QueryFullProcessImageNameW": (c_int, [c_void_p, c_uint32, c_wchar_p, POINTER(c_uint32)]),
        "GetApplicationUserModelId": (c_long, [c_void_p, POINTER(c_uint32), c_wchar_p])},
    "gdi32": {
        "CreateCompatibleDC": (c_void_p, [c_void_p]), "CreateCompatibleBitmap": (c_void_p, [c_void_p, c_int, c_int]),
        "SelectObject": (c_void_p, [c_void_p, c_void_p]), "DeleteObject": (c_int, [c_void_p]), "DeleteDC": (c_int, [c_void_p]),
        "BitBlt": (c_int, [c_void_p, c_int, c_int, c_int, c_int, c_void_p, c_int, c_int, c_uint32]),
        "GetDIBits": (c_int, [c_void_p, c_void_p, c_uint32, c_uint32, c_void_p, c_void_p, c_uint32]),
        "GetObjectW": (c_int, [c_void_p, c_int, c_void_p])},
    "shell32": {
        "SHCreateItemFromParsingName": (c_long, [c_wchar_p, c_void_p, c_void_p, POINTER(c_void_p)]),
        "SHGetPropertyStoreForWindow": (c_long, [c_void_p, c_void_p, POINTER(c_void_p)]),
        "SHGetKnownFolderPath": (c_long, [c_void_p, c_uint32, c_void_p, POINTER(c_void_p)])},
    "ole32": {
        "CoInitializeEx": (c_long, [c_void_p, c_uint32]), "CoUninitialize": (None, []), "CoTaskMemFree": (None, [c_void_p]),
        "PropVariantClear": (c_long, [c_void_p])},
    "dwmapi": {"DwmGetWindowAttribute": (c_long, [c_void_p, c_uint32, c_void_p, c_uint32])}}
_loaded = {}


def dll(name):
    """A Windows library with the types above set (without them 64-bit handles are cut in half). Our own copy: others set their own."""
    if name not in _loaded:
        lib = ctypes.WinDLL(name, use_last_error=True)
        for f, (result, args) in FUNCTIONS[name].items():
            getattr(lib, f).restype, getattr(lib, f).argtypes = result, args
        _loaded[name] = lib
    return _loaded[name]


def guid(text):
    return ctypes.create_string_buffer(uuid.UUID(text).bytes_le, 16)


@contextlib.contextmanager
def com():
    """Every request comes on its own thread, and COM wants to know each."""
    ole = dll("ole32")
    ok = ole.CoInitializeEx(None, 2) >= 0  # COINIT_APARTMENTTHREADED
    try:
        yield
    finally:
        if ok:
            ole.CoUninitialize()


def method(obj, index, *args):
    """A COM object's method by its place in the table: call(obj, ...) -> HRESULT."""
    table = ctypes.cast(obj, POINTER(POINTER(c_void_p))).contents
    return ctypes.WINFUNCTYPE(c_long, c_void_p, *args)(table[index])


def press(*keys):
    """Presses keys together (Win+D). False when Windows didn't take them."""
    events = []
    for up in (0, windows.KEYEVENTF_KEYUP):
        for vk in reversed(keys) if up else keys:
            e = windows.INPUT(type=windows.INPUT_KEYBOARD)
            e.u.ki = windows.KEYBDINPUT(vk, 0, up | (vk == WIN or vk >= MEDIA_NEXT), 0, 0)  # 1 = KEYEVENTF_EXTENDEDKEY
            events.append(e)
    return windows._libs()[0].SendInput(len(events), (windows.INPUT * len(events))(*events), ctypes.sizeof(windows.INPUT)) == len(events)


# ---------------------------------------------------------------- pictures: the screen and the icons, as PNG

def png(width, height, pixels):
    """RGB or RGBA bytes -> a PNG file's bytes."""
    n = len(pixels) // (width * height)
    rows = b"".join(b"\0" + pixels[y * width * n:(y + 1) * width * n] for y in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6 if n == 4 else 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(rows, 4)) + chunk(b"IEND", b"")


def from_bgra(raw, alpha):
    """Windows' pixels (blue first, colours already multiplied by alpha) -> RGBA, or RGB without alpha."""
    n = 4 if alpha else 3
    out = bytearray(len(raw) // 4 * n)
    out[0::n], out[1::n], out[2::n] = raw[2::4], raw[1::4], raw[0::4]
    if alpha:
        out[3::4] = raw[3::4] if any(raw[3::4]) else b"\xff" * (len(raw) // 4)  # an old icon without alpha
        for i in range(0, len(out), 4):
            a = out[i + 3]
            if 0 < a < 255:
                out[i:i + 3] = bytes(min(255, c * 255 // a) for c in out[i:i + 3])
    return bytes(out)


def bitmap_pixels(dc, bitmap, width, height):
    info = ctypes.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0), 44)  # top row first
    raw = ctypes.create_string_buffer(width * height * 4)
    return raw.raw if dll("gdi32").GetDIBits(dc, bitmap, 0, height, raw, info, 0) else None


def grab_screen():
    """All screens as one PNG, or None (locked, or nobody is signed in)."""
    user, gdi = dll("user32"), dll("gdi32")
    was = user.SetThreadDpiAwarenessContext(-4)  # per monitor v2: real pixels, also on a scaled screen
    try:
        x, y, w, h = (user.GetSystemMetrics(i) for i in (76, 77, 78, 79))  # SM_X/Y/CX/CYVIRTUALSCREEN
        dc = user.GetDC(None)
        if not dc or w <= 0 or h <= 0:
            return None
        mem = gdi.CreateCompatibleDC(dc)
        bitmap = gdi.CreateCompatibleBitmap(dc, w, h)
        old = gdi.SelectObject(mem, bitmap)
        ok = gdi.BitBlt(mem, 0, 0, w, h, dc, x, y, 0x40CC0020)  # SRCCOPY | CAPTUREBLT
        gdi.SelectObject(mem, old)
        raw = bitmap_pixels(dc, bitmap, w, h) if ok else None
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(mem)
        user.ReleaseDC(None, dc)
        return png(w, h, from_bgra(raw, False)) if raw else None
    finally:
        if was:
            user.SetThreadDpiAwarenessContext(was)


def shell_icon(what, size=128):
    """The icon Explorer shows for a file or a shell:AppsFolder app, as PNG, or None."""
    user, gdi = dll("user32"), dll("gdi32")
    with com():
        item, bitmap = c_void_p(), c_void_p()
        if dll("shell32").SHCreateItemFromParsingName(what, None, guid("bcc18b79-ba16-442f-80c4-8a59c30c463b"), byref(item)) < 0:  # IShellItemImageFactory
            return None
        try:
            if method(item, 3, SIZE, c_int, POINTER(c_void_p))(item, SIZE(size, size), 4, byref(bitmap)) < 0:  # GetImage, SIIGBF_ICONONLY
                return None
        finally:
            method(item, 2)(item)  # Release
    try:
        info = BITMAP()
        if not gdi.GetObjectW(bitmap, ctypes.sizeof(info), byref(info)):
            return None
        dc = user.GetDC(None)
        w, h = info.bmWidth, abs(info.bmHeight)
        raw = bitmap_pixels(dc, bitmap, w, h)
        user.ReleaseDC(None, dc)
        return png(w, h, from_bgra(raw, True)) if raw else None
    finally:
        gdi.DeleteObject(bitmap)


def screenshots_folder():
    """Pictures\\Screenshots, wherever Windows has it (OneDrive moves it)."""
    path = c_void_p()
    if dll("shell32").SHGetKnownFolderPath(guid("b7bede81-df94-4682-a7d8-57a52620b86f"), 0x8000, None, byref(path)) < 0:  # KF_FLAG_CREATE
        return os.path.join(os.path.expanduser("~"), "Pictures", "Screenshots")
    try:
        return ctypes.wstring_at(path)
    finally:
        dll("ole32").CoTaskMemFree(path)


# ---------------------------------------------------------------- which app a window belongs to

def window_app_id(hwnd):
    """The app id a window carries (Store apps, browsers), or ""."""
    store, value = c_void_p(), PROPVARIANT()
    if dll("shell32").SHGetPropertyStoreForWindow(hwnd, guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"), byref(store)) < 0:  # IPropertyStore
        return ""
    try:
        key = ctypes.create_string_buffer(uuid.UUID("9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3").bytes_le + struct.pack("<I", 5), 20)  # PKEY_AppUserModel_ID
        if method(store, 5, c_void_p, c_void_p)(store, key, byref(value)) < 0:  # GetValue
            return ""
        text = ctypes.wstring_at(value.value) if value.vt == 31 and value.value else ""  # VT_LPWSTR
        dll("ole32").PropVariantClear(byref(value))
        return text
    finally:
        method(store, 2)(store)


def process_of(hwnd):
    """(app id or "", path of the program) of the process that owns a window."""
    k, pid = dll("kernel32"), c_uint32()
    dll("user32").GetWindowThreadProcessId(hwnd, byref(pid))
    h = k.OpenProcess(0x1000, 0, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return "", ""
    try:
        text, n = ctypes.create_unicode_buffer(1024), c_uint32(1024)
        path = text.value if k.QueryFullProcessImageNameW(h, 0, text, byref(n)) else ""
        text, n = ctypes.create_unicode_buffer(1024), c_uint32(1024)
        return text.value if k.GetApplicationUserModelId(h, byref(n), text) == 0 else "", path
    finally:
        k.CloseHandle(h)


def app_windows():
    """[(hwnd, class)] of the windows the taskbar would show."""
    user, found = dll("user32"), []

    def look(hwnd, _):
        if user.IsWindowVisible(hwnd) and not user.GetWindow(hwnd, 4) and not user.GetWindowLongW(hwnd, -20) & 0x80 and user.GetWindowTextLengthW(hwnd):  # GW_OWNER, WS_EX_TOOLWINDOW
            hidden, name = c_int(), ctypes.create_unicode_buffer(256)
            dll("dwmapi").DwmGetWindowAttribute(hwnd, 14, byref(hidden), 4)  # DWMWA_CLOAKED: a sleeping Store app, another desktop
            user.GetClassNameW(hwnd, name, 256)
            if not hidden.value and name.value not in ("Progman", "WorkerW"):
                found.append((hwnd, name.value))
        return 1
    callback = ctypes.WINFUNCTYPE(c_int, c_void_p, c_ssize_t)(look)
    user.EnumWindows(callback, 0)
    return found


BASIC_TILES = ("playPause", "previous", "next", "mute", "cast", "mission", "screenshot", "dark", "awake", "lock")


class WinTools(MacTools):
    ACTIONS = dict(ACTIONS, lock="Lock PC", mission="Task View", find="Find my PC")
    DEFAULT = None  # default_tiles(), once the apps are known

    def __init__(self, folder):
        self.ids, self.programs, self.finding = {}, {}, threading.Lock()  # {app id: name}, {path or file name of the program: name}
        self.bright, self.bright_until, self.want, self.bright_lock = None, 0.0, None, threading.Lock()
        super().__init__(folder)

    # ---- levels and switches
    @staticmethod
    def volume():
        level, muted = platforms.volume()
        return level, bool(muted)

    def set_volume(self, level):
        level = max(0, min(100, int(level)))
        now, muted = self.volume()
        if now is None:
            return
        if muted and level > 0:
            platforms.volume_control("mute")
        if put := getattr(platforms, "set_volume", None) or getattr(platforms.backend, "set_volume", None):
            return put(level)
        up = level > now
        for _ in range(50):  # steps, until it is there or past it
            if now is None or (now >= level if up else now <= level):
                break
            platforms.volume_control("up" if up else "down")
            was, now = now, self.volume()[0]
            if now == was:
                break

    def read_brightness(self):
        """Asks the screen, at most every 5 minutes (30 without one that can say: most external screens)."""
        with self.bright_lock:
            if time.monotonic() < self.bright_until:
                return
            level = powershell(BRIGHT_PS)
            self.bright = int(level) if level.isdigit() else None
            self.bright_until = time.monotonic() + (1800 if self.bright is None else 300)

    def brightness(self):
        """The last known level: a fresh one comes in the background."""
        if time.monotonic() >= self.bright_until and not self.bright_lock.locked():
            threading.Thread(target=self.read_brightness, daemon=True).start()
        return self.bright

    def set_brightness(self, level):
        if self.bright is None:
            return
        self.bright = self.want = max(5, min(100, int(level)))

        def put():  # a moving slider sends many: only the last one waiting is done
            with self.bright_lock:
                level, self.want = self.want, None
                if level is not None:
                    powershell(SET_BRIGHT_PS % level)
                    self.bright_until = time.monotonic() + 300
        threading.Thread(target=put, daemon=True).start()

    @staticmethod
    def dark():
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME) as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        except OSError:
            return False

    @staticmethod
    def set_dark(on):
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, THEME) as k:
            for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
                winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, 0 if on else 1)
        # tells every open window: HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG
        dll("user32").SendMessageTimeoutW(0xFFFF, 0x1A, 0, "ImmersiveColorSet", 2, 200, byref(c_size_t()))

    def is_awake(self):
        return bool(self.awake and not self.awake.is_set())

    def set_awake(self, on):
        """Windows ties "stay awake" to the thread that asked: this one waits, at most 4 hours, and ends with the bridge."""
        if on == self.is_awake():
            return
        if not on:
            return self.awake.set()
        stop = self.awake = threading.Event()

        def hold():
            k = dll("kernel32")
            k.SetThreadExecutionState(0x80000003)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
            stop.wait(AWAKE_SECONDS)
            k.SetThreadExecutionState(0x80000000)
            stop.set()
        threading.Thread(target=hold, daemon=True).start()

    def state(self):
        level, muted = self.volume()
        return {"volume": level, "muted": muted, "brightness": self.brightness(), "dark": self.dark(), "awake": self.is_awake()}

    @staticmethod
    def media(action):
        """Windows' media controls, or the keyboard's media keys when they know of no player."""
        now = platforms.media_status() if platforms.CAPS.get("media") else None
        if action in ("play", "pause"):
            if now and (now["status"] == "Playing") == (action == "play"):
                return True
            if not now and action == "pause":
                return True  # the key would start something
            action = "playPause"
        if now:
            platforms.media_control(action.lower())
            return True
        return press({"playPause": MEDIA_PLAY, "next": MEDIA_NEXT, "previous": MEDIA_PREVIOUS}[action])

    @staticmethod
    def ring():
        import winsound
        sound = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Media", "Alarm01.wav")
        try:
            winsound.PlaySound(sound, winsound.SND_FILENAME | winsound.SND_NODEFAULT)
        except RuntimeError:  # no such file, or no speakers
            with contextlib.suppress(RuntimeError):
                for _ in range(4):
                    winsound.Beep(1200, 400)

    @staticmethod
    def screenshot():
        """The path of the picture it made, or None."""
        data = grab_screen()
        if not data:
            return None
        path = os.path.join(screenshots_folder(), time.strftime("Screenshot %Y-%m-%d %H%M%S.png"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def do(self, action):
        """Runs one of ACTIONS. False: unknown, or this PC can't."""
        if action in ("louder", "quieter", "mute", "muteOn", "muteOff"):
            level, muted = self.volume()
            if level is None:
                return False
            if action in ("louder", "quieter"):
                self.set_volume(level + (10 if action == "louder" else -10))
            elif action == "mute" or muted != (action == "muteOn"):
                platforms.volume_control("mute")
        elif action in ("brighter", "dimmer"):
            self.read_brightness()
            if self.bright is None:
                return False
            self.set_brightness(self.bright + (10 if action == "brighter" else -10))
        elif action in ("playPause", "next", "previous", "play", "pause"):
            return self.media(action)
        elif action in ("dark", "darkOn", "darkOff"):
            self.set_dark({"darkOn": True, "darkOff": False}.get(action, not self.dark()))
        elif action in ("awake", "awakeOn", "awakeOff"):
            self.set_awake({"awakeOn": True, "awakeOff": False}.get(action, not self.is_awake()))
        elif action == "lock":
            return bool(dll("user32").LockWorkStation())
        elif action == "displayOff":
            return bool(dll("user32").PostMessageW(0xFFFF, 0x0112, 0xF170, 2))  # HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, off
        elif action == "screenshot":
            return bool(self.screenshot())
        elif action == "mission":
            return press(WIN, TAB)
        elif action == "desktop":
            return press(WIN, KEY_D)
        elif action == "find":
            threading.Thread(target=self.ring, daemon=True).start()
        else:
            return False
        return True

    # ---- apps
    def apps(self):
        """{name: what starts it}: everything in the Start menu, looked up again when older than 10 minutes."""
        with self.finding:
            if self.found_at and time.monotonic() - self.found_at < (600 if self.found else 60):
                return self.found
            try:
                got = json.loads(powershell(APPS_PS, 60) or "{}")
            except ValueError:
                got = {}
            self.found, self.ids, self.programs = self.sort_apps(got.get("apps") or [], got.get("links") or self.start_menu())
            self.found_at = time.monotonic()
            return self.found

    @staticmethod
    def start_menu():
        """The shortcuts without PowerShell (a company can lock it down): then without the Store apps."""
        out = []
        for base in ("PROGRAMDATA", "APPDATA"):
            for folder, _, files in os.walk(os.path.join(os.environ.get(base, ""), "Microsoft", "Windows", "Start Menu", "Programs")):
                out += [{"n": f[:-4], "p": os.path.join(folder, f)} for f in files if f.lower().endswith(".lnk")]
        return out

    @staticmethod
    def sort_apps(apps, links):
        """({name: what starts it}, {app id: name}, {path or file name of its program: name}) from APPS_PS's lists."""
        found, ids, programs = {}, {}, {}
        for a in apps:
            name, app_id = a.get("n") or "", a.get("i") or ""
            if name and app_id and not NOT_APPS.search(app_id) and "uninstall" not in name.lower():
                found.setdefault(name, APPS_FOLDER + app_id)
                ids.setdefault(app_id.lower(), name)
                if app_id.lower().endswith(".exe"):  # {folder's id}\...\name.exe
                    programs.setdefault(app_id.lower().replace("/", "\\").split("\\")[-1], name)
        for s in links:
            name, target = s.get("n") or "", (s.get("t") or "").lower()
            if not name or "uninstall" in name.lower() or NOT_APPS.search(target) or (apps and name not in found and not target.endswith(".exe")):
                continue
            found.setdefault(name, s["p"])
            if target.endswith(".exe") and not s.get("a"):
                programs.setdefault(target, name)
        return found, ids, programs

    def name_of(self, app_ids, program):
        """The Start menu's name for a window's app, or None."""
        for i in app_ids:
            if i.lower() in self.ids:
                return self.ids[i.lower()]
        program = program.lower()
        file = program.split("\\")[-1]
        if name := self.programs.get(program) or self.programs.get(file):
            return name
        stem = file[:-4]  # started through a helper (Discord, Slack): discord.exe is Discord
        return next((n for n in self.found if stem and n.lower().replace(" ", "") == stem), None)

    def open_windows(self):
        """[(hwnd, app's name)]"""
        self.apps()
        out = []
        with com():
            for hwnd, kind in app_windows():
                app_id, program = process_of(hwnd)
                if program.lower().endswith("\\explorer.exe"):
                    name = self.ids.get(EXPLORER.lower()) if kind == "CabinetWClass" else None
                else:
                    name = self.name_of((window_app_id(hwnd), app_id), program)
                if name:
                    out.append((hwnd, name))
        return out

    def looked(self, seconds):
        """Has the Start menu been looked through? The first time can take half a minute on a slow PC: waits only this long."""
        if not self.found_at:
            look = threading.Thread(target=self.apps, daemon=True)
            look.start()
            look.join(seconds)
        return bool(self.found_at)

    def running(self):
        if not self.looked(0):
            return []
        return sorted({name for _, name in self.open_windows()}, key=str.lower)

    def quit(self, name):
        """Closes the app's windows, as Alt+F4 does: it can still ask about unsaved work."""
        return any([dll("user32").PostMessageW(hwnd, 0x0010, 0, 0) for hwnd, n in self.open_windows() if n == name])  # WM_CLOSE

    @staticmethod
    def open(what):
        """what: from apps(), or an http(s) address that clean() let through."""
        try:
            with com():
                os.startfile(what)
            return True
        except OSError:
            return False

    @staticmethod
    def shortcuts():
        return []  # Apple's Shortcuts: Windows has none

    @staticmethod
    def draw_icon(path, cache):
        if data := shell_icon(path):
            with open(cache + ".tmp", "wb") as f:
                f.write(data)
            os.replace(cache + ".tmp", cache)

    # ---- the Deck
    def default_tiles(self):
        self.apps()
        names = [next((self.ids[i.lower()] for i in group if i.lower() in self.ids), None) for group in DEFAULT_APPS]
        return [{"do": k} for k in BASIC_TILES[:4]] + [{"app": n} for n in names if n] + [{"do": k} for k in BASIC_TILES[4:]]

    def deck(self):
        if self.tiles is None:
            if not self.looked(4):  # the buttons that need no app list; the apps are there the next time the Deck opens
                return {"tiles": [{"do": k} for k in BASIC_TILES], "state": self.state(), "running": []}
            self.tiles = self.default_tiles()
        return super().deck()

    def library(self):
        out = super().library()
        self.read_brightness()
        if self.bright is None:
            out["actions"] = {k: v for k, v in out["actions"].items() if k not in ("brighter", "dimmer")}
        return out

    # ---- spoken commands
    def ask(self, text):
        text = re.sub(r"\btask view\b", "mission control", re.sub(r"\b(the|my) pc\b", r"\1 mac", text, flags=re.I), flags=re.I)
        reply = super().ask(text).get("reply")
        if not reply:
            return {}
        if reply.endswith(" None"):
            return {"reply": f"I can't change the {reply.split()[0].lower()} on this PC"}
        return {"reply": "Screenshot saved" if reply == "Ready for a screenshot" else reply.replace("on the Mac", "on the PC")}

    def hear(self, wav, hints=True):
        """Speech to text with whisper on this PC, if `install.py --stt` put it there."""
        import stt
        import wave
        if not stt.has_whisper():
            return {"error": "Voice needs whisper on the PC: run install.py --stt there"}
        try:
            return {"text": stt.tidy(stt.run_laptop(wav, "en", "auto", True))}
        except stt.SttError as e:
            return {"error": str(e)}
        except (wave.Error, EOFError):
            return {"error": "no speech"}
