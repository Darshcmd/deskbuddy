"""What macOS tells anyone who asks, with no permission: graphics load, temperatures, battery health, the output volume, how many
keys were pressed (never which) and what is playing. Private calls are looked up one by one: a missing one is just None."""
import base64
import hashlib
import ctypes
import json
import os
import subprocess
import threading
import time
from ctypes import POINTER, byref, c_bool, c_char_p, c_double, c_float, c_int32, c_int64, c_long, c_uint32, c_void_p

HERE = os.path.dirname(os.path.abspath(__file__))
F = "/System/Library/Frameworks/"
UTF8 = 0x08000100


def four(s):
    return int.from_bytes(s.encode(), "big")


class Address(ctypes.Structure):
    _fields_ = [("selector", c_uint32), ("scope", c_uint32), ("element", c_uint32)]


class Mac:
    def __init__(self):
        self.lock = threading.Lock()
        self.cf, self.io, self.audio, self.cg = (ctypes.CDLL(F + f"{n}.framework/{n}") for n in ("CoreFoundation", "IOKit", "CoreAudio", "CoreGraphics"))
        for lib, name, args, res in (
                (self.cf, "CFStringCreateWithCString", [c_void_p, c_char_p, c_uint32], c_void_p),
                (self.cf, "CFStringGetCString", [c_void_p, c_char_p, c_long, c_uint32], c_bool),
                (self.cf, "CFNumberCreate", [c_void_p, c_long, c_void_p], c_void_p),
                (self.cf, "CFNumberGetValue", [c_void_p, c_long, c_void_p], c_bool),
                (self.cf, "CFGetTypeID", [c_void_p], c_long), (self.cf, "CFNumberGetTypeID", [], c_long),
                (self.cf, "CFDictionaryGetValue", [c_void_p, c_void_p], c_void_p),
                (self.cf, "CFDictionaryCreate", [c_void_p, POINTER(c_void_p), POINTER(c_void_p), c_long, c_void_p, c_void_p], c_void_p),
                (self.cf, "CFArrayGetCount", [c_void_p], c_long), (self.cf, "CFArrayGetValueAtIndex", [c_void_p, c_long], c_void_p),
                (self.cf, "CFRelease", [c_void_p], None),
                (self.io, "IOServiceMatching", [c_char_p], c_void_p), (self.io, "IOServiceGetMatchingService", [c_uint32, c_void_p], c_uint32),
                (self.io, "IORegistryEntryCreateCFProperty", [c_uint32, c_void_p, c_void_p, c_uint32], c_void_p),
                (self.io, "IOHIDEventSystemClientCreate", [c_void_p], c_void_p), (self.io, "IOHIDEventSystemClientSetMatching", [c_void_p, c_void_p], c_int32),
                (self.io, "IOHIDEventSystemClientCopyServices", [c_void_p], c_void_p), (self.io, "IOHIDServiceClientCopyProperty", [c_void_p, c_void_p], c_void_p),
                (self.io, "IOHIDServiceClientCopyEvent", [c_void_p, c_int64, c_int32, c_int64], c_void_p), (self.io, "IOHIDEventGetFloatValue", [c_void_p, c_int32], c_double),
                (self.audio, "AudioObjectGetPropertyData", [c_uint32, c_void_p, c_uint32, c_void_p, c_void_p, c_void_p], c_int32),
                (self.audio, "AudioObjectSetPropertyData", [c_uint32, c_void_p, c_uint32, c_void_p, c_uint32, c_void_p], c_int32),
                (self.cg, "CGEventSourceCounterForEventType", [c_int32, c_uint32], c_uint32)):
            fn = getattr(lib, name)
            fn.argtypes, fn.restype = args, res
        self.names, self.services, self.thermal = {}, {}, None

    def name(self, s):  # CFStrings kept for good: there are about twenty
        if s not in self.names:
            self.names[s] = self.cf.CFStringCreateWithCString(None, s.encode(), UTF8)
        return self.names[s]

    def number(self, ref):
        v = c_int64()
        if not ref or self.cf.CFGetTypeID(ref) != self.cf.CFNumberGetTypeID() or not self.cf.CFNumberGetValue(ref, 4, byref(v)):
            return None
        return v.value

    # ---- the registry
    def prop(self, service, key, inner=None):
        """A number of an IOKit service, or of the dictionary under key."""
        with self.lock:
            if service not in self.services:
                self.services[service] = self.io.IOServiceGetMatchingService(0, self.io.IOServiceMatching(service.encode()))
            if not self.services[service]:
                return None
            ref = self.io.IORegistryEntryCreateCFProperty(self.services[service], self.name(key), None, 0)
            if not ref:
                return None
            try:
                return self.number(self.cf.CFDictionaryGetValue(ref, self.name(inner)) if inner else ref)
            finally:
                self.cf.CFRelease(ref)

    def gpu(self):
        return self.prop("IOAccelerator", "PerformanceStatistics", "Device Utilization %")

    def battery(self):
        get = lambda k: self.prop("AppleSmartBattery", k)
        amps, volts, full, design = get("InstantAmperage"), get("Voltage"), get("NominalChargeCapacity"), get("DesignCapacity")
        out = {"cycles": get("CycleCount"), "watts": round(abs(amps) * volts / 1e6, 1) if amps is not None and volts else None,
               "health": min(100, round(100 * full / design)) if full and design else None}
        return {k: v for k, v in out.items() if v is not None}

    # ---- temperatures (Apple silicon)
    def sensors(self):
        """[(name, service)]: the first call finds them; the list doesn't change while the Mac runs."""
        if self.thermal is None:
            self.thermal = []
            five, page = c_int32(5), c_int32(0xFF00)
            keys = (c_void_p * 2)(self.name("PrimaryUsagePage"), self.name("PrimaryUsage"))
            vals = (c_void_p * 2)(self.cf.CFNumberCreate(None, 3, byref(page)), self.cf.CFNumberCreate(None, 3, byref(five)))
            call = lambda n: ctypes.addressof(ctypes.c_char.in_dll(self.cf, n))
            match = self.cf.CFDictionaryCreate(None, keys, vals, 2, call("kCFTypeDictionaryKeyCallBacks"), call("kCFTypeDictionaryValueCallBacks"))
            client = self.io.IOHIDEventSystemClientCreate(None)
            self.io.IOHIDEventSystemClientSetMatching(client, match)
            found = self.io.IOHIDEventSystemClientCopyServices(client)
            for i in range(self.cf.CFArrayGetCount(found) if found else 0):
                s = self.cf.CFArrayGetValueAtIndex(found, i)
                product, buf = self.io.IOHIDServiceClientCopyProperty(s, self.name("Product")), ctypes.create_string_buffer(100)
                if product:
                    self.cf.CFStringGetCString(product, buf, 100, UTF8)
                    self.cf.CFRelease(product)
                    self.thermal.append((buf.value.decode("utf-8", "replace"), s))
        return self.thermal

    def temps(self):
        """{cpu, ssd, board} in degrees: the hottest chip sensor, the drive's and the battery's."""
        got = {}
        with self.lock:
            for name, s in self.sensors():
                low = name.lower()
                part = "cpu" if "tdie" in low else "ssd" if "nand" in low else "board" if "battery" in low else None
                e = part and self.io.IOHIDServiceClientCopyEvent(s, 15, 0, 0)
                if e:
                    v = self.io.IOHIDEventGetFloatValue(e, 15 << 16)
                    self.cf.CFRelease(e)
                    if 0 < v < 130:
                        got[part] = max(got.get(part, 0), round(v))
        return {k: got.get(k) for k in ("cpu", "gpu", "ssd", "board")}

    # ---- the output volume
    def audio_get(self, obj, selector, kind, scope="outp", element=0):
        a, v = Address(four(selector), four(scope), element), kind()
        size = c_uint32(ctypes.sizeof(v))
        return v.value if self.audio.AudioObjectGetPropertyData(obj, byref(a), 0, None, byref(size), byref(v)) == 0 else None

    def audio_set(self, obj, selector, value, element=0):
        a = Address(four(selector), four("outp"), element)
        return self.audio.AudioObjectSetPropertyData(obj, byref(a), 0, None, ctypes.sizeof(value), byref(value)) == 0

    def output(self):
        return self.audio_get(1, "dOut", c_uint32, "glob")

    def volume(self):
        """(0-100, muted); (None, None) for an output without a volume, such as HDMI."""
        dev = self.output()
        if not dev:
            return None, None
        level = self.audio_get(dev, "vmvc", c_float)
        if level is None:
            level = next((v for v in (self.audio_get(dev, "volm", c_float, element=e) for e in (0, 1)) if v is not None), None)
        muted = self.audio_get(dev, "mute", c_uint32)
        return None if level is None else round(level * 100), None if muted is None else bool(muted)

    def set_volume(self, level):
        dev, v = self.output(), c_float(max(0, min(100, level)) / 100)
        if dev and not self.audio_set(dev, "vmvc", v) and not self.audio_set(dev, "volm", v):
            for e in (1, 2):
                self.audio_set(dev, "volm", v, e)

    def set_muted(self, on):
        dev = self.output()
        if dev:
            self.audio_set(dev, "mute", c_uint32(1 if on else 0))

    def keys(self):
        """Key presses plus releases since the Mac started: a count, never which keys."""
        return self.cg.CGEventSourceCounterForEventType(1, 10) + self.cg.CGEventSourceCounterForEventType(1, 11)


class Playing:
    """What is playing, and the Wi-Fi strength, from mac/nowplaying.m: only Apple's own programs may ask, so /usr/bin/perl
    loads it. It sleeps until macOS says something changed, and mac/build.sh puts it in deskbuddy.app."""
    LIB = os.path.expanduser("~/Applications/deskbuddy.app/Contents/Resources/nowplaying.dylib")
    LOAD = ('use DynaLoader; my $l = DynaLoader::dl_load_file($ARGV[0]) or exit 1;'
            'DynaLoader::dl_install_xsub("main::go", DynaLoader::dl_find_symbol($l, "deskbuddy_nowplaying")); go();')

    def __init__(self):
        self.now, self.started, self.proc = {}, False, None
        self.art, self.art_id = b"", ""  # the cover (JPEG) and a name that changes with it

    def get(self):
        if not self.started:
            self.started = True
            threading.Thread(target=self.loop, daemon=True).start()
        return self.now

    def look(self):
        """Ask for a fresh line: the Wi-Fi strength changes without any notice."""
        try:
            self.proc.stdin.write("\n")
            self.proc.stdin.flush()
        except (AttributeError, OSError, ValueError):
            pass

    def loop(self):
        while True:
            if os.path.exists(self.LIB):
                try:  # it ends when its input closes, so with the bridge too
                    self.proc = subprocess.Popen(["/usr/bin/perl", "-e", self.LOAD, self.LIB], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                 stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
                    for line in self.proc.stdout:
                        try:
                            now = json.loads(line)
                        except ValueError:
                            continue
                        if isinstance(art := now.pop("art", None), str):
                            self.art = base64.b64decode(art)
                            self.art_id = hashlib.sha256(self.art).hexdigest()[:12] if art else ""
                        self.now = now
                    self.proc.wait()
                except OSError:
                    pass
                self.now = {}
            time.sleep(60)
