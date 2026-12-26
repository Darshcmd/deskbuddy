"""Draws characters/*.json: every character is a stack of shapes, lit from the upper left at four times the size, reduced to
three or four tones per material and then to pixels, with an ink line around each shape. Needs numpy, scipy and Pillow:
uv run --with numpy --with scipy --with pillow python design/make_characters.py [id ...]"""
import colorsys
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "characters")
W, H, AX, AY, SS = 128, 90, 64, 45, 4      # the picture, the head's centre in it, and how much bigger it is drawn first
OLD = json.load(open(os.path.join(OUT, "mochi.json"), encoding="utf-8"))["sprites"]   # hearts, stars, spirals and mouths are shared


def rgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def tone(h, by):
    """Lighter tones lean to yellow and darker ones to blue, as in good pixel art."""
    hue, l, s = colorsys.rgb_to_hls(*rgb(h))
    goal = 0.14 if by > 0 else 0.68
    d = ((goal - hue + 0.5) % 1) - 0.5
    if s > 0.05:
        hue = (hue + max(-0.035, min(0.035, d * 0.2))) % 1
    return "#%02x%02x%02x" % tuple(round(255 * v) for v in colorsys.hls_to_rgb(hue, max(0.03, min(0.97, l + by)), s))


# ---- shapes, in pixels from the head's centre
def ell(cx, cy, rx, ry, rot=0):
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot))
    x, y = rx * np.cos(a), ry * np.sin(a)
    return list(zip(cx + x * c - y * s, cy + x * s + y * c))


def sup(cx, cy, rx, ry, n=3.0):
    """A box with very round corners (n = 2 is an ellipse, more is squarer)."""
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    return list(zip(cx + rx * np.sign(np.cos(a)) * abs(np.cos(a)) ** (2 / n), cy + ry * np.sign(np.sin(a)) * abs(np.sin(a)) ** (2 / n)))


def curvy(*pts, n=3):
    for _ in range(n):
        q = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            q += [(x0 * .75 + x1 * .25, y0 * .75 + y1 * .25), (x0 * .25 + x1 * .75, y0 * .25 + y1 * .75)]
        pts = tuple(q)
    return list(pts)


def limb(*pts, w=5, end=None):
    """A bent tube through the points, w thick at the start and end at the end."""
    end = w if end is None else end
    t = np.linspace(0, len(pts) - 1, 30)
    x, y = (np.interp(t, range(len(pts)), [p[i] for p in pts]) for i in (0, 1))
    x, y = ndimage.gaussian_filter1d(x, 2, mode="nearest"), ndimage.gaussian_filter1d(y, 2, mode="nearest")
    dx, dy = np.gradient(x), np.gradient(y)
    n = np.hypot(dx, dy) + 1e-6
    r = np.linspace(w, end, 30) / 2
    return list(zip(x - dy / n * r, y + dx / n * r)) + list(zip(x + dy / n * r, y - dx / n * r))[::-1]


def flip(pts):
    return [(-x, y) for x, y in pts]


def mask(pts, w=W, h=H, ax=AX, ay=AY):
    im = Image.new("L", (w * SS, h * SS))
    ImageDraw.Draw(im).polygon([((x + ax + .5) * SS, (y + ay + .5) * SS) for x, y in pts], fill=1)
    return np.array(im, bool)


class Art:
    """Layers of (material, shape). Materials A, B and C are shaded; a colour name is flat."""
    def __init__(self, w=W, h=H, ax=AX, ay=AY, light=(-.42, -.72, .55)):
        self.size, self.light = (w, h, ax, ay), np.array(light) / np.linalg.norm(light)
        self.lab = np.zeros((h * SS, w * SS), np.uint8)
        self.names = [""]

    def id(self, name):
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def add(self, mat, *shapes, both=False, ink=True, dome=14, on=False, lift=0.0):
        """both: also mirrored. dome: how far the rounding reaches in. on: only where something is already drawn."""
        for s in [q for p in shapes for q in ((p, flip(p)) if both else (p,))]:
            m = mask(s, *self.size)
            if on:
                m &= self.lab > 0
            if not m.any():
                continue
            if mat in "ABC":
                d = ndimage.distance_transform_edt(m)
                e = np.minimum(d / (min(dome * SS, d.max() + 1)), 1)
                z = ndimage.gaussian_filter(np.sqrt(1 - (1 - e) ** 2) * dome * SS * .8, SS * .9)
                gy, gx = np.gradient(z)
                lit = (-gx * self.light[0] - gy * self.light[1] + self.light[2]) / np.sqrt(gx ** 2 + gy ** 2 + 1) + lift
                t = np.where(lit > .82, 0, np.where(lit > .36, 1, np.where(lit > .06, 2, 3)))
                for k in range(4):
                    self.lab[m & (t == k)] = self.id(mat + str(k if mat == "A" or k < 3 else 2))
            else:
                self.lab[m] = self.id(mat)
            if ink:
                edge = m & ~ndimage.binary_erosion(m, iterations=SS + 1)
                self.lab[edge] = self.id("ink")
        return self

    def rows(self):
        w, h = self.size[:2]
        b = self.lab.reshape(h, SS, w, SS).transpose(0, 2, 1, 3).reshape(h, w, SS * SS)
        n = np.stack([(b == i).sum(2) for i in range(len(self.names))], 2).astype(float)
        n[:, :, 0] *= .9
        if "ink" in self.names:
            n[:, :, self.names.index("ink")] *= 1.35     # thin lines survive
        return n.argmax(2)


# ---- eyes: 37 by 35, the anchor in the middle
EW, EH, EX, EY = 37, 35, 18, 17


def eye_shape(kind, grow=1.0):
    g = grow
    return {"round": ell(0, 0, 14 * g, 15 * g), "big": ell(0, 0, 15.5 * g, 16 * g), "square": sup(0, 0, 13 * g, 14 * g, 5), "wideround": ell(0, 1, 16 * g, 12.5 * g),
            "lens": curvy((-17 * g, -9 * g), (-4 * g, -13 * g), (12 * g, -5 * g), (17 * g, 5 * g), (12 * g, 13 * g), (-3 * g, 14 * g), (-14 * g, 6 * g)),
            "fierce": curvy((-17 * g, -13 * g), (2 * g, -9 * g), (17 * g, 0), (15 * g, 11 * g), (0, 14 * g), (-14 * g, 8 * g))}[kind]


def eyes(kind):
    yy, xx = np.mgrid[0:EH, 0:EW]
    small = lambda pts: mask(pts, EW, EH, EX, EY).reshape(EH, SS, EW, SS).mean((1, 3)) >= .5
    full, wide = small(eye_shape(kind)), small(eye_shape(kind, 1.09))
    cut = {"open": np.zeros_like(full), "wide": np.zeros_like(full), "half": yy < 15, "sleepy": yy < 19,
           "angry": yy < 7 + (xx - 4) * .33, "sad": yy < 15 - (xx - 4) * .33}     # the left eye; its nose side is on the right
    frames, masks = {}, {}
    for name, c in cut.items():
        base = wide if name == "wide" else full
        m = base & ~c
        inner = ndimage.binary_erosion(m, structure=np.ones((3, 3)))
        lid = m & (ndimage.binary_dilation(c, iterations=2) if c.any() else np.zeros_like(m))
        top = min(np.where(m.any(1))[0])
        shadow = inner & ~ndimage.shift(inner.astype(float), (3, 1), order=0).astype(bool) if not c.any() else inner & ndimage.binary_dilation(c, iterations=4)
        g = np.full(m.shape, ".")
        g[m] = "e"; g[shadow] = "f"; g[m & ~inner] = "k"; g[lid] = "k"
        low = inner & ~ndimage.shift(inner.astype(float), (-2, 0), order=0).astype(bool) & (yy > top + 6)
        g[low] = "f"
        frames[name], masks[name] = ["".join(r) for r in g], m
    for name in ("shut", "happy", "spiral", "heart", "heart2", "star", "star2"):
        frames[name] = OLD["eyeL"]["frames"][name]
    return frames, masks


def pupils(kind):
    """Three sizes on a 13 by 13 grid and a low one for half-shut eyes, each with a glint."""
    yy, xx = np.mgrid[-6:7, -6:7]
    out = {}
    for name, r in (("S", 3.4), ("M", 4.9), ("L", 6.3)):
        m = (xx / (r * .55 if kind == "slit" else r)) ** 2 + (yy / r) ** 2 <= 1.02
        g = np.where(m, "o", ".")
        n = 1 if kind == "slit" else 2 if name != "L" else 3
        for y in range(n):
            for x in range(n):
                gy, gx = 6 - int(r * .5) + y, 6 + (0 if kind == "slit" else int(r * .2)) + x
                if m[gy, gx]:
                    g[gy, gx] = "g"
        out[name] = ["".join(r) for r in g]
    yy, xx = np.mgrid[0:13, -6:7]
    m = ((xx / (2.4 if kind == "slit" else 4.6)) ** 2 + ((yy - 5) / 4.6) ** 2 <= 1.02) & (yy >= 2) & (yy < 10)
    g = np.where(m, "o", "."); g[4, 7 if kind != "slit" else 6] = "g"; g[3, 7 if kind != "slit" else 6] = "g"
    out["low"] = ["".join(r) for r in g]
    return out


def box(shape, blob, ax, ay, reach):
    """The biggest box in which the pupil's anchor can move and stay on the eye."""
    pts = [(x - ax, y - ay) for y, r in enumerate(blob) for x, c in enumerate(r) if c != "."]
    fits = lambda x, y: all(0 <= y + b < EH and 0 <= x + a < EW and shape[y + b, x + a] for a, b in pts)
    best = None
    for cy in range(EH):
        for cx in range(8, 29):
            if not fits(cx, cy):
                continue
            for dx in range(reach[0], -1, -1):
                for dy in range(reach[1], -1, -1):
                    if all(fits(cx + a, cy + b) for a in (-dx - 1, 0, dx + 1) for b in (-dy, 0, dy)):
                        score = (dx * 2 + dy * 2) - .55 * abs(cx - 18) - .45 * abs(cy - 17)
                        if best is None or score > best[0]:
                            best = (score, [cx - dx, cy - dy, cx + dx, cy + dy])
    return best and best[1]


# ---- the cast
def feet(a, mat, x=20, y=39, rx=12, ry=6):
    a.add(mat, ell(-x, y, rx, ry), ell(x, y, rx, ry), dome=6)


def mochi(a):
    a.add("A", limb((40, 30), (58, 26), (60, 8), (54, 0), w=9, end=7), dome=5); a.add("B", limb((60, 8), (54, 0), w=7, end=7), dome=4, ink=False)
    a.add("A", curvy((-54, -8), (-51, -44), (-38, -44), (-14, -26), n=2), both=True); a.add("pink", curvy((-47, -18), (-46, -35), (-26, -24), n=2), both=True, ink=False)
    a.add("A", curvy((-50, -22), (-24, -33), (24, -33), (50, -22), (60, 6), (50, 34), (20, 40), (-20, 40), (-50, 34), (-60, 6)), dome=20)
    a.add("B", curvy((-4, -34), (4, -34), (2, -16), (-2, -16), n=2), curvy((-15, -34), (-9, -34), (-8, -20), (-10, -20), n=2), curvy((9, -34), (15, -34), (10, -20), (8, -20), n=2), ink=False, dome=4, on=True)
    a.add("B", curvy((-58, 4), (-48, 6), (-58, 10), n=1), curvy((-57, 15), (-46, 15), (-55, 20), n=1), both=True, ink=False, dome=4, on=True)
    a.add("C", ell(-10, 21, 14, 11), ell(10, 21, 14, 11), ell(0, 27, 14, 10), ink=False, dome=9)
    a.add("pink", curvy((-6, 12), (6, 12), (0, 19), n=2)); a.add("C", ell(-24, 39, 12, 6), ell(24, 39, 12, 6), dome=6)
    a.add("ink", limb((-24, 20), (-44, 17), w=1.4), limb((-24, 25), (-43, 27), w=1.4), both=True, ink=False)


def bao(a):
    a.add("B", ell(-42, -30, 15, 14), ell(42, -30, 15, 14), dome=9); a.add("B", ell(-44, 30, 13, 11), ell(44, 30, 13, 11), dome=8)
    a.add("A", curvy((-46, -26), (-20, -38), (20, -38), (46, -26), (58, 4), (48, 32), (18, 41), (-18, 41), (-48, 32), (-58, 4)), dome=22)
    a.add("B", ell(-34, -4, 19, 23, 18), ink=False, both=True, dome=12)
    a.add("ink", curvy((-7, 11), (7, 11), (3, 18), (-3, 18), n=2), ink=False)
    a.add("C", limb((28, 42), (50, 18), w=6), dome=4); a.add("C", curvy((48, 20), (62, 8), (58, 22), n=2), curvy((44, 24), (40, 8), (50, 16), n=2), dome=4)
    a.add("B", ell(40, 33, 9, 8), dome=6); feet(a, "B", 20, 40, 11, 5)


def bolt(a):
    a.add("A", limb((0, -30), (0, -40), w=5), dome=3); a.add("C", ell(0, -41, 5.5, 4.5), dome=4)
    a.add("B", sup(-57, -4, 6, 13, 4), sup(57, -4, 6, 13, 4), dome=5); a.add("A", limb((-24, 30), (-38, 38), w=7), limb((24, 30), (38, 38), w=7), dome=4)
    a.add("A", sup(0, 34, 25, 10, 4), dome=8); a.add("C", ell(-9, 38, 2.5, 2.5), ell(0, 38, 2.5, 2.5), ell(9, 38, 2.5, 2.5), ink=False, dome=2)
    a.add("A", sup(0, -3, 54, 32, 5), dome=14); a.add("visor", sup(0, -3, 46, 26, 5)); a.add("glass", curvy((-38, -25), (-8, -25), (-26, -10), (-42, -10), n=1), ink=False, on=True)
    a.add("B", *[ell(x, y, 2, 2) for x in (-50, 50) for y in (-29, 23)], ink=False, dome=2)


def boo(a):
    a.add("A", curvy((-50, 12), (-64, 2), (-62, -8), (-48, 0), n=2), curvy((50, 12), (64, 2), (62, -8), (48, 0), n=2), dome=6)
    a.add("A", curvy((-50, -4), (-44, -34), (-20, -43), (20, -43), (44, -34), (50, -4), (52, 36), (44, 44), (36, 32), (27, 44), (18, 44), (9, 33), (0, 44), (-9, 33), (-18, 44), (-27, 44), (-36, 32), (-44, 44), (-52, 36)), dome=22)
    a.add("B", ell(-46, 14, 6, 3.5), both=True, ink=False, dome=3); a.add("C", limb((-34, -30), (-20, -37), w=4), ell(-38, -24, 2, 3), ink=False, dome=3)


def ember(a):
    a.add("A", curvy((38, 40), (62, 34), (63, 4), (50, 12), (40, 28), n=3), dome=9); a.add("C", curvy((63, 4), (62, 20), (51, 14), n=2), dome=5, ink=False)
    a.add("A", curvy((-56, -2), (-56, -45), (-44, -44), (-12, -26), n=2), both=True); a.add("B", curvy((-54, -30), (-56, -45), (-46, -44), (-38, -36), n=1), both=True, ink=False, dome=5); a.add("B", curvy((-49, -18), (-48, -34), (-28, -24), n=2), both=True, ink=False, dome=5)
    a.add("A", curvy((-46, -24), (-18, -34), (18, -34), (46, -24), (60, 6), (40, 24), (10, 41), (-10, 41), (-40, 24), (-60, 6)), dome=20)
    a.add("C", curvy((-58, 9), (-42, 11), (-18, 10), (0, 22), (-2, 42), (-14, 40), (-40, 24), n=2), both=True, ink=False, dome=10, on=True)
    a.add("ink", curvy((-7, 11), (7, 11), (0, 19), n=2), ink=False); a.add("C", curvy((-5, -34), (5, -34), (0, -16), n=2), ink=False, dome=4, on=True)
    a.add("B", ell(-20, 40, 10, 5), ell(20, 40, 10, 5), dome=5)


def jack(a):
    a.add("C", limb((0, -26), (2, -38), (12, -42), w=9, end=7), dome=5)
    for x, r in ((40, 21), (22, 24), (0, 24)):
        for s in ((-1, 1) if x else (1,)):
            a.add("A", ell(s * x, 6, r, 35 - x * .07), dome=13)
    a.add("C", curvy((4, -27), (18, -42), (38, -36), (30, -26), (14, -22), n=3), dome=6); a.add("C", limb((-4, -30), (-16, -38), (-24, -32), (-18, -28), w=3), dome=2)
    a.add("B", ell(-26, 40, 11, 5), ell(26, 40, 11, 5), dome=5)


def lotl(a):
    for y0, x1, y1 in ((-20, 61, -38), (-6, 63, -14), (8, 62, 10)):
        a.add("B", limb((44, y0), (52, y1 + 3), (x1, y1), w=10, end=5), both=True, dome=5)
        a.add("C", limb((48, y0 - 1), (x1 - 3, y1 + 1), w=2), both=True, ink=False, dome=2)
    a.add("A", limb((-36, 30), (-48, 38), w=9), both=True, dome=5)
    a.add("A", curvy((-40, -26), (-14, -34), (14, -34), (40, -26), (56, 2), (46, 28), (18, 40), (-18, 40), (-46, 28), (-56, 2)), dome=22)
    a.add("C", ell(0, 36, 24, 9), ink=False, dome=8, on=True); a.add("B", ell(-9, -26, 2.5, 2), ell(0, -29, 2.5, 2), ell(9, -26, 2.5, 2), ell(-47, 13, 5, 3), ell(47, 13, 5, 3), ink=False, dome=2)
    feet(a, "A", 18, 41, 9, 4)


def pip(a):
    a.add("A", curvy((-48, 6), (-64, 26), (-60, 34), (-44, 26), n=3), both=True, dome=7); feet(a, "B", 18, 40, 13, 5)
    a.add("A", limb((0, -36), (-5, -43), w=5, end=2), limb((2, -36), (6, -43), w=5, end=2), dome=3)
    a.add("A", curvy((-42, -26), (-18, -38), (18, -38), (42, -26), (54, 6), (48, 32), (18, 41), (-18, 41), (-48, 32), (-54, 6)), dome=20)
    a.add("C", curvy((-48, 0), (-44, -24), (-22, -28), (0, -14), (22, -28), (44, -24), (48, 0), (42, 30), (16, 38), (-16, 38), (-42, 30)), ink=False, dome=16)
    a.add("B", curvy((-11, 11), (11, 11), (0, 21), n=2), dome=5); a.add("pink", ell(-42, 16, 6, 3), both=True, ink=False)


def ribbit(a):
    a.add("A", limb((-44, 24), (-60, 32), (-52, 40), w=11), both=True, dome=6)
    a.add("A", curvy((-50, -4), (-30, -22), (30, -22), (50, -4), (60, 14), (50, 34), (18, 41), (-18, 41), (-50, 34), (-60, 14)), dome=18)
    a.add("A", ell(-33, -14, 22, 24), both=True, dome=13); a.add("A", sup(0, 8, 46, 17, 3), ink=False, dome=30, lift=.02)
    a.add("C", curvy((-34, 34), (-24, 20), (24, 20), (34, 34), (16, 42), (-16, 42)), ink=False, dome=9)
    a.add("B", ell(-8, -14, 4, 3), ell(6, -18, 3, 2.5), ell(10, -10, 2.5, 2), ell(-54, 18, 4, 3), ell(54, 20, 4, 3), ink=False, dome=3)
    a.add("ink", ell(-5, 11, 1.4, 1.4), ell(5, 11, 1.4, 1.4), ink=False); feet(a, "A", 24, 41, 14, 4)


def zorp(a):
    a.add("A", limb((-16, -28), (-24, -36), w=4), both=True, dome=2); a.add("C", ell(-26, -39, 6, 5.5), both=True, dome=5)
    a.add("A", limb((-20, 32), (-40, 36), (-46, 28), w=6), both=True, dome=4)
    a.add("A", curvy((-40, -28), (-14, -35), (14, -35), (40, -28), (60, -6), (50, 14), (24, 32), (16, 44), (-16, 44), (-24, 32), (-50, 14), (-60, -6)), dome=20)
    a.add("B", ell(-10, -26, 5, 3.5), ell(8, -29, 4, 3), ell(17, -23, 3, 2), ell(-52, 6, 3, 2.5), ell(51, 5, 3, 2.5), ink=False, dome=3); a.add("C", ell(0, 40, 6, 3), ink=False, dome=3)


def nox(a):
    a.add("C", curvy((-30, 0), (-63, 40), (-46, 38), (-34, 45), (34, 45), (46, 38), (63, 40), (30, 0), n=2), dome=9)
    a.add("A", curvy((-54, 0), (-58, -45), (-46, -38), (-16, -32), n=2), both=True, dome=8)
    a.add("A", curvy((-48, -22), (-20, -36), (20, -36), (48, -22), (56, 4), (44, 28), (18, 40), (-18, 40), (-44, 28), (-56, 4)), dome=18)
    a.add("A", curvy((0, -10), (-12, -26), (-44, -34), (-56, -24), (-38, -22), (-14, -8), n=2), both=True, dome=6, lift=.12)
    a.add("B", curvy((-9, 4), (0, -8), (9, 4), (4, 17), (0, 21), (-4, 17), n=2), dome=6)
    for y, n in ((34, 3), (40, 2)):
        for i in range(n):
            a.add("B", ell((i - (n - 1) / 2) * 11, y, 5.5, 4), dome=3)
    feet(a, "B", 24, 42, 9, 3.5)


def ruckus(a):
    a.add("C", curvy((-34, 24), (34, 24), (60, 36), (62, 45), (-62, 45), (-60, 36), n=2), dome=10)
    a.add("A", curvy((-44, -28), (-18, -42), (18, -42), (44, -28), (54, 0), (46, 28), (18, 42), (-18, 42), (-46, 28), (-54, 0)), dome=22)
    a.add("B", curvy((-10, -4), (-18, -30), (-34, -32), (-60, -42), (-54, -26), (-63, -20), (-56, -8), (-58, 6), (-44, 16), (-20, 14), n=2), both=True, dome=8)
    a.add("B", curvy((0, -44), (8, -28), (0, -12), (-8, -28), n=1), dome=5)
    a.add("C", curvy((-20, 18), (20, 18), (24, 28), (14, 38), (-14, 38), (-24, 28), n=2), dome=8)
    a.add("B", limb((-24, 19), (24, 19), w=2), ink=False, dome=2)


def webby(a):
    for x0, y0, xm, ym, x1, y1 in ((38, -8, 56, -30, 62, -12), (44, 4, 60, -8, 63, 12), (44, 18, 60, 12, 62, 32), (36, 28, 52, 26, 54, 44)):
        a.add("B", limb((x0, y0), (xm, ym), (x1, y1), w=8, end=4), both=True, dome=4)
    a.add("A", curvy((-42, -24), (-18, -36), (18, -36), (42, -24), (52, 4), (42, 28), (18, 40), (-18, 40), (-42, 28), (-52, 4)), dome=20)
    a.add("C", ell(0, 33, 22, 10), ink=False, dome=8, on=True)
    a.add("B", curvy((0, -40), (12, -30), (0, -20), (-12, -30), n=1), dome=5, on=True)
    for x, y, r in ((-9, -14, 5), (-18, -29, 3.5)):
        a.add("ink", ell(x, y, r, r), both=True, ink=False); a.add("fxWhite", ell(x + 1, y - 1.5, 1.4, 1.4), ell(-x + 1, y - 1.5, 1.4, 1.4), ink=False)
    a.add("fxWhite", curvy((-13, 34), (-7, 34), (-10, 43), n=1), both=True, ink=True)


def astro(a):
    a.add("A", sup(0, 38, 40, 12, 3), dome=9); a.add("C", sup(-26, 38, 5, 6, 4), dome=4); a.add("B", ell(8, 38, 4, 3), ell(18, 38, 4, 3), dome=3)
    a.add("C", sup(-57, -4, 6.5, 14, 4), both=True, dome=5); a.add("C", limb((46, -24), (56, -40), w=3), dome=2); a.add("B", ell(56, -41, 4, 4), dome=3)
    a.add("A", sup(0, -4, 55, 38, 2.7), dome=15); a.add("visor", sup(0, -3, 47, 29, 2.9))
    a.add("glass", curvy((-40, -14), (-24, -29), (-10, -30), (-34, -4), n=2), curvy((-6, -31), (0, -31), (-24, -2), (-29, -4), n=1), ink=False, on=True)
    a.add("C", curvy((-5, -43), (5, -43), (5, -33), (-5, -33), n=1), ink=False, dome=4, on=True)
    a.add("fxWhite", ell(30, 16, 1, 1), ell(38, -20, 1.2, 1.2), ell(-8, 17, 1, 1), ink=False)


def draco(a):
    a.add("B", curvy((-34, 10), (-63, -26), (-61, 0), (-63, 16), (-54, 18), (-50, 32), (-34, 30), n=2), both=True, dome=8)
    a.add("C", limb((-28, -26), (-42, -34), (-44, -44), w=11, end=3), both=True, dome=5)
    a.add("B", *[curvy((x - 7, -28), (x, -44 + abs(x) * .3), (x + 7, -28), n=1) for x in (-12, 12, 0)], dome=5)
    a.add("A", curvy((-42, -26), (-18, -35), (18, -35), (42, -26), (54, 0), (46, 24), (24, 40), (-24, 40), (-46, 24), (-54, 0)), dome=20)
    a.add("A", sup(0, 21, 30, 15, 2.6), dome=11, lift=.06); a.add("ink", ell(-9, 12, 2.2, 1.6), ell(9, 12, 2.2, 1.6), ink=False)
    a.add("C", *[ell(0, y, 16 - i * 2, 3) for i, y in enumerate((38, 43))], dome=3); a.add("fxWhite", curvy((-22, 28), (-15, 28), (-18, 36), n=1), both=True)
    a.add("B", ell(-44, 13, 3, 2), ell(-38, 18, 2.5, 2), ell(-48, 6, 2, 2), both=True, ink=False, dome=2)


def oni(a):
    a.add("B", curvy((-46, -20), (-63, -34), (-54, -10), (-64, 0), (-56, 8), (-62, 26), (-46, 20), (46, 20), (62, 26), (56, 8), (64, 0), (54, -10), (63, -34), (46, -20), (20, -40), (-20, -40), n=1), dome=9)
    a.add("A", curvy((-44, -24), (-16, -34), (16, -34), (44, -24), (52, 2), (42, 28), (16, 43), (-16, 43), (-42, 28), (-52, 2)), dome=18)
    a.add("C", limb((-20, -26), (-30, -36), (-26, -45), w=13, end=3), both=True, dome=6)
    a.add("A", curvy((-4, -10), (-14, -30), (-50, -26), (-52, -18), (-20, -18), n=2), both=True, dome=6, lift=.14)
    a.add("A", curvy((-7, 2), (0, -8), (7, 2), (11, 13), (0, 17), (-11, 13), n=2), dome=6, lift=.08)
    a.add("B", curvy((-26, 18), (0, 20), (26, 18), (22, 37), (0, 40), (-22, 37), n=2), dome=30); a.add("fxWhite", curvy((-23, 36), (-15, 36), (-20, 18), n=1), both=True)
    a.add("C", limb((-48, 10), (-34, 18), w=3), both=True, ink=False, dome=2)


def merlin(a):
    a.add("A", curvy((-46, 30), (46, 30), (54, 45), (-54, 45), n=1), dome=9)
    a.add("B", curvy((-50, -8), (-40, 20), (-58, 30), (-30, 34), (-14, 45), (14, 45), (30, 34), (58, 30), (40, 20), (50, -8)), dome=14)
    a.add("skin", curvy((-48, -18), (48, -18), (50, 6), (36, 18), (-36, 18), (-50, 6), n=2)); a.add("skinLo", curvy((-7, 6), (0, -4), (7, 6), (8, 13), (-8, 13), n=2), ink=False)
    a.add("B", curvy((0, 15), (-14, 11), (-38, 18), (-44, 28), (-22, 25), (-8, 22), n=2), both=True, dome=6)
    a.add("A", curvy((-46, -24), (-22, -36), (-8, -46), (16, -45), (34, -40), (20, -36), (46, -24), n=2), dome=10)
    a.add("A", ell(0, -23, 62, 6), dome=5); a.add("C", limb((-40, -29), (0, -31), (40, -29), w=4.5), dome=3); a.add("C", curvy((-6, -40), (-1, -39), (2, -44), (4, -39), (9, -38), (5, -35), (6, -31), (1, -33), (-4, -31), (-2, -36), n=1), ink=False, dome=3)


def byte(a):
    a.add("B", limb((-24, 34), (-24, 42), w=8), limb((24, 34), (24, 42), w=8), dome=4); a.add("A", ell(-26, 42, 9, 3), ell(26, 42, 9, 3), dome=3)
    a.add("A", limb((-54, 6), (-63, 14), (-60, 22), w=7), both=True, dome=4)
    a.add("A", sup(0, -3, 57, 40, 6), dome=9); a.add("B", sup(0, -4, 51, 33, 6), dome=5); a.add("visor", sup(0, -4, 47, 29, 5))
    a.add("glass", curvy((-40, -30), (-14, -32), (-30, -14), (-43, -12), n=1), ink=False, on=True)
    a.add("B", limb((14, 33), (40, 33), w=2.6), ink=False, dome=2); a.add("C", ell(-44, 33, 2, 2), ell(-37, 33, 2, 2), ink=False, dome=2)


def crabby(a):
    for x0, y0, x1, y1 in ((-44, 20, -62, 30), (-40, 28, -56, 40), (-30, 34, -40, 45)):
        a.add("B", limb((x0, y0), (x1, y0 + 2), (x1 - 1, y1), w=7, end=4), both=True, dome=4)
    a.add("A", limb((-44, 4), (-58, -4), (-54, -16), w=8), both=True, dome=4)
    a.add("A", curvy((-52, -14), (-64, -26), (-60, -44), (-52, -30), (-46, -45), (-36, -34), (-42, -18), n=2), both=True, dome=8)
    a.add("A", curvy((-38, -26), (-14, -32), (14, -32), (38, -26), (54, 4), (46, 28), (20, 38), (-20, 38), (-46, 28), (-54, 4)), dome=18)
    a.add("C", curvy((-36, 28), (-18, 18), (18, 18), (36, 28), (18, 37), (-18, 37), n=2), ink=False, dome=8)
    a.add("C", ell(-10, -25, 3, 2), ell(3, -28, 4, 2.5), ell(14, -24, 2.5, 2), ell(-47, 12, 4, 3), ell(47, 12, 4, 3), ink=False, dome=3)


def inky(a):
    for x0, x1, y1 in ((-42, -62, 30), (-30, -46, 42), (-12, -16, 44)):
        a.add("A", limb((x0, 18), (x0 - 4, 32), (x1, y1), (x1 - 2 if x1 < -50 else x1 - 8, y1 - 7), w=14, end=6), both=True, dome=6)
        a.add("C", *[ell(x0 - 1 + (x1 - x0) * t, 26 + (y1 - 26) * t, 2, 1.8) for t in (.35, .65, .95)], both=True, ink=False, dome=2)
    a.add("A", curvy((-48, 0), (-46, -30), (-20, -45), (20, -45), (46, -30), (48, 0), (44, 26), (20, 36), (-20, 36), (-44, 26)), dome=22)
    a.add("B", ell(-14, -34, 5, 3.5), ell(-2, -38, 3, 2.5), ell(24, -34, 6, 4), ell(12, -28, 3, 2), ink=False, dome=3); a.add("pink", ell(-42, 14, 6, 3), both=True, ink=False)


def percy(a):
    a.add("C", curvy((-4, -30), (-10, -44), (14, -46), (44, -44), (62, -28), (58, -6), (46, -18), (24, -28), n=3), dome=10); a.add("C", limb((8, -40), (34, -36), (52, -22), w=2), ink=False, dome=2, lift=-.4)
    a.add("B", curvy((-36, 28), (36, 28), (60, 38), (60, 45), (-60, 45), (-60, 38), n=2), dome=8)
    a.add("A", curvy((-40, -28), (-14, -38), (14, -38), (40, -28), (53, -4), (48, 24), (14, 42), (-14, 42), (-48, 24), (-53, -4)), dome=18)
    a.add("B", limb((0, -40), (0, -24), w=7), dome=4); a.add("visor", sup(0, -7, 51, 19, 3.4)); a.add("A", curvy((-6, -26), (6, -26), (8, 14), (-8, 14), n=1), dome=5)
    a.add("B", limb((-49, 14), (0, 18), (49, 14), w=5), dome=3)
    a.add("ink", *[limb((x, 27), (x, 34), w=2.2) for x in (-32, -24, 24, 32)], ink=False); a.add("C", ell(-46, 15, 2.5, 2.5), ell(46, 15, 2.5, 2.5), ink=False, dome=2)


def kage(a):
    a.add("B", curvy((42, -26), (62, -40), (64, -28), (48, -16), n=2), curvy((44, -22), (64, -18), (60, -6), (46, -14), n=2), dome=5)
    a.add("A", curvy((-38, 24), (38, 24), (60, 40), (56, 45), (-56, 45), (-60, 40), n=2), dome=9)
    a.add("A", curvy((-44, -26), (-18, -40), (18, -40), (44, -26), (54, 2), (46, 28), (18, 41), (-18, 41), (-46, 28), (-54, 2)), dome=20)
    a.add("skin", sup(0, -5, 51, 18, 3)); a.add("skinLo", sup(0, -20, 48, 5, 3), ink=False, on=True)
    a.add("B", curvy((-50, -24), (0, -32), (50, -24), (51, -16), (0, -23), (-51, -16), n=1), dome=5); a.add("C", sup(0, -28, 13, 6.5, 4), dome=5); a.add("ink", curvy((-5, -28), (0, -31), (5, -28), (0, -25), n=0), ink=False)
    a.add("A", curvy((-48, 12), (0, 17), (48, 12), (40, 30), (0, 38), (-40, 30), n=2), dome=10, lift=.05); a.add("A", limb((-40, 26), (0, 33), w=2), ink=False, dome=2, lift=-.5)


def dusk(a):
    a.add("B", curvy((-40, 22), (-62, 34), (-60, 45), (60, 45), (62, 34), (40, 22), n=2), dome=9)
    a.add("C", limb((-12, -30), (-22, -42), (-40, -44), w=5, end=3), both=True, dome=3)
    a.add("C", *[limb((x, -41 + i), (x - 3, -34 + i * 2), w=3.4, end=2) for i, x in enumerate((-38, -31, -24))], both=True, dome=2)
    a.add("A", curvy((-42, -26), (-16, -38), (16, -38), (42, -26), (54, 0), (46, 26), (18, 41), (-18, 41), (-46, 26), (-54, 0)), dome=20)
    a.add("skin", curvy((-32, 16), (0, 12), (32, 16), (24, 36), (-24, 36), n=2)); a.add("skinLo", limb((-16, 33), (16, 33), w=3), ink=False)
    a.add("B", curvy((-52, -16), (-18, -24), (0, -12), (18, -24), (52, -16), (50, 10), (14, 13), (0, 5), (-14, 13), (-50, 10), n=2), dome=8)
    a.add("C", curvy((-7, -28), (0, -36), (7, -28), (0, -20), n=0), dome=4)


def volt(a):
    a.add("B", curvy((-36, 28), (36, 28), (60, 40), (60, 45), (-60, 45), (-60, 40), n=2), dome=8)
    a.add("B", curvy((-46, -14), (-63, -30), (-56, -14), (-64, -10), (-48, 4), n=0), both=True, dome=5)
    a.add("A", curvy((-42, -28), (-16, -39), (16, -39), (42, -28), (53, 0), (46, 26), (18, 41), (-18, 41), (-46, 26), (-53, 0)), dome=20)
    a.add("skin", curvy((-34, 13), (34, 13), (28, 36), (-28, 36), n=2)); a.add("skinLo", limb((-18, 33), (18, 33), w=3), ink=False)
    a.add("C", curvy((8, -42), (-12, -24), (-2, -23), (-7, -8), (13, -28), (3, -29), n=0), dome=4)
    a.add("B", limb((-50, 12), (-34, 14), (-26, 24), w=3), both=True, ink=False, dome=2)


def nova(a):
    a.add("B", curvy((-46, -8), (-54, -34), (-30, -46), (4, -41), (34, -46), (58, -30), (60, 8), (54, 34), (40, 30), (-40, 30), (-54, 36), (-60, 10)), dome=14)
    a.add("skin", curvy((-42, -20), (-14, -28), (14, -28), (42, -20), (49, 4), (40, 26), (14, 39), (-14, 39), (-40, 26), (-49, 4)))
    a.add("skinLo", curvy((-36, 30), (0, 34), (36, 30), (14, 39), (-14, 39), n=2), ink=False, on=True)
    a.add("A", curvy((-54, -12), (-34, -26), (-8, -17), (8, -17), (34, -26), (54, -12), (46, 10), (18, 11), (0, 2), (-18, 11), (-46, 10), n=2), dome=8)
    a.add("B", curvy((-44, -20), (-40, -42), (0, -44), (30, -38), (6, -22), (-14, -28), n=2), dome=9)
    a.add("C", curvy((0, -36), (3, -28), (11, -27), (5, -21), (7, -13), (0, -17), (-7, -13), (-5, -21), (-11, -27), (-3, -28), n=0), dome=4)


def ronin(a):
    a.add("C", curvy((-8, -34), (-34, -45), (-40, -42), (-14, -24), n=2), both=True, dome=5)
    a.add("B", *[curvy((-44, y), (-63, y + 9), (-61, y + 18), (-42, y + 11), n=1) for y in (14, 2, -10)], both=True, dome=5)
    a.add("skin", curvy((-44, -20), (44, -20), (51, 4), (40, 28), (-40, 28), (-51, 4), n=2)); a.add("skinLo", limb((-46, -15), (46, -15), w=4), ink=False, on=True)
    a.add("B", curvy((-48, 12), (-22, 16), (0, 11), (22, 16), (48, 12), (36, 36), (12, 44), (-12, 44), (-36, 36), n=2), dome=10)
    a.add("C", limb((-34, 22), (-22, 28), w=3), limb((-30, 30), (-18, 35), w=3), both=True, ink=False, dome=2)
    a.add("A", curvy((-52, -16), (-42, -34), (-14, -42), (14, -42), (42, -34), (52, -16), (0, -23), n=2), dome=12)
    a.add("A", limb((-56, -13), (0, -21), (56, -13), w=6), dome=4); a.add("C", ell(0, -29, 7, 7), dome=5)


def bjorn(a):
    a.add("C", limb((-40, -22), (-58, -26), (-60, -44), w=13, end=3), both=True, dome=6)
    a.add("B", curvy((-52, -2), (-44, 14), (-58, 24), (-42, 32), (-32, 45), (32, 45), (42, 32), (58, 24), (44, 14), (52, -2)), dome=13)
    a.add("skin", curvy((-46, -20), (46, -20), (50, 4), (32, 18), (-32, 18), (-50, 4), n=2)); a.add("skinLo", ell(0, 9, 8, 6), ink=False)
    a.add("B", curvy((0, 14), (-16, 10), (-36, 18), (-40, 28), (-18, 25), n=2), both=True, dome=6)
    a.add("B", limb((-24, 32), (-26, 45), w=8), both=True, dome=4); a.add("C", limb((-30, 38), (-20, 38), w=4), both=True, dome=2)
    a.add("A", curvy((-50, -18), (-38, -36), (-12, -45), (12, -45), (38, -36), (50, -18), n=2), dome=14); a.add("A", limb((-53, -19), (0, -24), (53, -19), w=8), dome=4)
    a.add("A", curvy((-5, -45), (5, -45), (6, 2), (0, 7), (-6, 2), n=1), dome=4); a.add("C", ell(-42, -20, 2, 2), ell(-28, -22, 2, 2), ell(-14, -23, 2, 2), both=True, ink=False, dome=2)


def cog(a):
    a.add("C", limb((-50, 6), (-60, 0), (-59, -18), w=8), both=True, dome=4); a.add("B", ell(-59, -20, 5, 3), both=True, dome=3)
    a.add("B", sup(0, 38, 34, 7, 4), dome=5)
    a.add("A", sup(0, 1, 52, 36, 3.4), dome=16)
    a.add("B", curvy((-34, -31), (-30, -44), (30, -44), (34, -31), n=1), dome=6); a.add("B", limb((-44, -30), (44, -30), w=5), dome=3)
    a.add("C", *[ell(12 + 9 * np.cos(t), -38 + 6 * np.sin(t), 2.4, 2.2) for t in np.linspace(0, 6.28, 8)], ell(12, -38, 7.5, 5.5), dome=4); a.add("ink", ell(12, -38, 2.5, 2), ink=False)
    a.add("B", limb((-50, -7), (50, -7), w=8), dome=4); a.add("C", ell(-33, -7, 20, 20), both=True, dome=5)
    a.add("C", ell(-44, 26, 2, 2), ell(-46, 18, 2, 2), ell(-22, 33, 2, 2), both=True, ink=False, dome=2)
    a.add("B", sup(0, 21, 19, 9, 4), dome=4)


def salty(a):
    a.add("B", curvy((-50, 0), (-46, 16), (-56, 28), (-34, 34), (-10, 45), (12, 45), (34, 34), (56, 28), (46, 16), (50, 0)), dome=13)
    a.add("skin", curvy((-46, -22), (46, -22), (50, 4), (36, 20), (-36, 20), (-50, 4), n=2)); a.add("skinLo", curvy((-7, 6), (0, -2), (7, 6), (6, 12), (-6, 12), n=2), ink=False)
    a.add("B", curvy((0, 14), (-18, 11), (-38, 20), (-20, 25), n=2), both=True, dome=6)
    a.add("C", ell(-54, 14, 4, 5), dome=3)
    a.add("A", curvy((-62, -20), (-44, -36), (-20, -39), (0, -46), (20, -39), (44, -36), (62, -20), (30, -23), (0, -20), (-30, -23), n=2), dome=10)
    a.add("C", limb((-58, -20), (-30, -22), (0, -19), (30, -22), (58, -20), w=3), ink=False, dome=2)
    a.add("fxWhite", ell(0, -34, 6, 5), sup(0, -29, 3.5, 2.5, 4), ink=False); a.add("ink", ell(-2.4, -34, 1.4, 1.5), ell(2.4, -34, 1.4, 1.5), ink=False)


def rex(a):
    a.add("B", *[curvy((x - 8, -30 + abs(x) * .16), (x, -46 + abs(x) * .3), (x + 8, -30 + abs(x) * .16), n=1) for x in (-34, 34, -18, 18, 0)], dome=5)
    a.add("A", limb((-44, 26), (-58, 28), (-60, 38), w=9, end=6), both=True, dome=4)
    a.add("A", curvy((-42, -26), (-16, -35), (16, -35), (42, -26), (54, 0), (48, 26), (22, 41), (-22, 41), (-48, 26), (-54, 0)), dome=20)
    a.add("C", curvy((-38, 24), (0, 27), (38, 24), (22, 40), (-22, 40), n=2), dome=8)
    a.add("A", sup(0, 14, 34, 12, 2.6), dome=10, lift=.06); a.add("ink", ell(-10, 7, 2.2, 1.6), ell(10, 7, 2.2, 1.6), ink=False)
    a.add("fxWhite", *[curvy((x - 3, 25), (x + 3, 25), (x, 32), n=0) for x in (-26, -17, 17, 26)])
    a.add("B", ell(-46, 14, 3, 2.4), ell(-42, 21, 2.4, 2), ell(-8, -27, 4, 2.4), ell(10, -24, 3, 2), ell(47, 13, 3, 2.4), ink=False, dome=2)


INK, V = "#1a1420", ("#101b30", "#1f3354")
# name, blurb, accent, A, B, C, ink, eye (shape, colour, pupil colour, pupil kind), more flat colours, what shut eyes are drawn in, drawing
CAST = {
    "mochi": ("Mochi", "An orange cat who moonwalks.", "#f5b86c", "#e8954a", "#a9581f", "#fff0dc", "#2d1710", ("round", "#fffaf0", "#20140c", ""), {}, 0, mochi),
    "bao": ("Bao", "A panda with a tea habit.", "#9fe08c", "#f1f1ec", "#33343e", "#79c25a", "#16171d", ("round", "#ffffff", "#14161a", ""), {}, 1, bao),
    "bolt": ("Bolt", "A robot, mostly charged.", "#4fd8ff", "#93a7c0", "#566a86", "#ffcf4a", "#10192a", ("square", "#58dcff", "#0a1424", ""), {"visor": V[0], "glass": V[1]}, 1, bolt),
    "boo": ("Boo", "A ghost with good manners.", "#c4b5fd", "#d9d2f7", "#ff9dc0", "#ffffff", "#2b2447", ("round", "#fdfcff", "#2b2447", ""), {}, 0, boo),
    "ember": ("Ember", "A fox with a temper.", "#ff9a5c", "#e8682c", "#4a2520", "#fff1e0", "#2a120e", ("lens", "#fffaf0", "#22100a", ""), {}, 0, ember),
    "jack": ("Jack", "A pumpkin, seasonal.", "#ffa940", "#ee7e1f", "#8a4a1c", "#5fa53f", "#32140a", ("round", "#ffd95a", "#2b1005", ""), {}, 0, jack),
    "lotl": ("Lotl", "An axolotl, always up.", "#ff9ec7", "#f7aac8", "#dc4f8d", "#ffe0ec", "#4a1832", ("round", "#fffafd", "#3a1026", ""), {}, 0, lotl),
    "pip": ("Pip", "A penguin in a dinner jacket.", "#7cc4ff", "#35507e", "#f6a02c", "#f6faff", "#121b30", ("round", "#d5e6fa", "#101a2c", ""), {}, 0, pip),
    "ribbit": ("Ribbit", "A frog, on drums.", "#a5e65a", "#62b845", "#33772f", "#e2f5b4", "#12301a", ("round", "#fbffe9", "#12240c", ""), {}, 0, ribbit),
    "zorp": ("Zorp", "An alien, just looking.", "#6ff0c8", "#3fae96", "#217266", "#b06bff", "#0b2a2a", ("big", "#c9ffe9", "#08201f", ""), {}, 0, zorp),
    "nox": ("Nox", "An owl who guards the desk at night.", "#ffc94d", "#3c4a78", "#f4b43a", "#6b3f94", "#0c1024", ("fierce", "#ffdf6b", "#120f24", ""), {}, 1, nox),
    "ruckus": ("Ruckus", "A wrestler, retired twice.", "#ff6a5a", "#d92f3a", "#ffc53d", "#c98256", "#2a0a12", ("lens", "#ffffff", "#1c0a10", ""), {}, 0, ruckus),
    "webby": ("Webby", "A spider, all eyes.", "#c79bff", "#8a5bd0", "#4e2f8a", "#ffb0d8", "#1b0f33", ("big", "#fdfaff", "#1b0f33", ""), {"fxWhite": None}, 0, webby),
    "astro": ("Astro", "An astronaut, slightly lost.", "#6fe0ff", "#e9eef6", "#e8483f", "#ff9a3d", "#161c2e", ("square", "#7fe8ff", "#081428", ""), {"visor": "#14204a", "glass": "#2c4182", "fxWhite": None}, 1, astro),
    "draco": ("Draco", "A dragon, small flames only.", "#5fe0a0", "#2fa57c", "#e0503c", "#ffe3a8", "#0c2822", ("fierce", "#ffe45c", "#10160a", "slit"), {"fxWhite": None}, 0, draco),
    "oni": ("Oni", "A demon mask with a soft centre.", "#ff7a6a", "#cf2f34", "#30222f", "#f5c451", "#1c0a10", ("fierce", "#ffdc5e", "#1c0a10", ""), {"fxWhite": None}, 0, oni),
    "merlin": ("Merlin", "A wizard, still loading.", "#b79bff", "#5a45b8", "#e9ecf5", "#ffd24d", "#1a1236", ("round", "#ffffff", "#1c2c5c", ""), {"skin": "#f1b98c", "skinLo": "#d18e66"}, 0, merlin),
    "byte": ("Byte", "A computer from before computers.", "#7dffa0", "#e3d5b8", "#8c7d68", "#ff6a4d", "#241c1a", ("square", "#76f59a", "#06200f", ""), {"visor": "#0c2016", "glass": "#1c4530"}, 1, byte),
    "crabby": ("Crabby", "A crab, sideways about it.", "#ff8a6a", "#e84b3a", "#9c2432", "#ffc49c", "#300a14", ("big", "#fffaf4", "#240810", ""), {}, 0, crabby),
    "inky": ("Inky", "An octopus, eight jobs.", "#7fa8ff", "#4f6fdc", "#33439c", "#ffb3d0", "#10163c", ("big", "#fafcff", "#10163c", ""), {}, 0, inky),
    "percy": ("Percy", "A knight, squeaks a little.", "#9fd4ff", "#a9b7c9", "#64748c", "#e0374a", "#141a28", ("square", "#8fe9ff", "#08121f", ""), {"visor": "#0c1220"}, 1, percy),
    "kage": ("Kage", "A ninja. You saw nothing.", "#ff8a8a", "#3d4468", "#dc3345", "#c3cede", "#0e1020", ("lens", "#ffffff", "#14101c", ""), {"skin": "#eeb486", "skinLo": "#c98a62"}, 0, kage),
    "dusk": ("Dusk", "A moth who fights crime near lamps.", "#b9a4ff", "#4a4f7d", "#7a4fae", "#ffd37a", "#12122a", ("fierce", "#ffffff", "#16122c", ""), {"skin": "#e9b18c", "skinLo": "#c78a66"}, 0, dusk),
    "volt": ("Volt", "A hero at two percent battery.", "#ffe14d", "#2f7fd6", "#f0b429", "#ffe766", "#0c1c3a", ("lens", "#ffffff", "#0c1c3a", ""), {"skin": "#c98a5e", "skinLo": "#a56b45"}, 0, volt),
    "nova": ("Nova", "A star, off duty.", "#ff8fd8", "#7b3fc4", "#e8579f", "#ffd84f", "#260f3c", ("round", "#ffffff", "#2b1248", ""), {"skin": "#a8694a", "skinLo": "#875038"}, 0, nova),
    "ronin": ("Ronin", "A samurai between projects.", "#ff9a6a", "#3c5a86", "#b5303c", "#f2bd4a", "#121626", ("fierce", "#fffaf0", "#1a1018", ""), {"skin": "#efbd92", "skinLo": "#c98f6a"}, 0, ronin),
    "bjorn": ("Bjorn", "A viking who raids the fridge.", "#ffb45c", "#9aa8ba", "#d9762c", "#f3dfb4", "#2a1712", ("round", "#ffffff", "#1d3a5c", ""), {"skin": "#f4bd98", "skinLo": "#d98f70"}, 0, bjorn),
    "cog": ("Cog", "A brass robot, runs on tea.", "#ffc46b", "#b9793f", "#6a4632", "#f0c25a", "#24140e", ("round", "#a8f0e0", "#0e2a2a", ""), {}, 0, cog),
    "salty": ("Salty", "A pirate. Pays for software.", "#ff8080", "#a92b3e", "#4a3230", "#f2c14e", "#1e1014", ("round", "#ffffff", "#20301c", ""), {"skin": "#e3a67c", "skinLo": "#bf7f58", "fxWhite": None}, 0, salty),
    "rex": ("Rex", "A dinosaur with short arms and long emails.", "#a6e36a", "#6fae3e", "#e2703a", "#f4ecb4", "#1a2c12", ("round", "#fffbe6", "#1a240c", ""), {"fxWhite": None}, 0, rex),
}
LETTERS = "abcdehijklmnopqrstuvwxyz"


def sprite(art, colours, anchor):
    n = art.rows()
    used = [i for i in range(1, len(art.names)) if (n == i).any()]
    key = {i: LETTERS[k] for k, i in enumerate(used)}
    return {"keys": {key[i]: colours[art.names[i]] for i in used}, "anchor": list(anchor), "glow": 0, "frames": {"base": ["".join(key.get(v, ".") for v in r) for r in n]}}


def headphones(colours):
    """Lit from straight above so both cups match; the left half is mirrored to the last pixel."""
    a = Art(127, 72, 63, 45, light=(0, -.8, .55))
    ring = lambda r0, r1: [(r0 * np.cos(t), -4 - (r0 - 18) * np.sin(t)) for t in np.linspace(0, np.pi, 40)] + [(r1 * np.cos(t), -4 - (r1 - 18) * np.sin(t)) for t in np.linspace(np.pi, 0, 40)]
    a.add("B", ring(60, 53), dome=5); a.add("C", sup(-55, -6, 5, 13, 4), both=True, dome=4); a.add("B", sup(-58, -6, 4.5, 11, 4), both=True, dome=4)
    s = sprite(a, colours, (63, 45))
    s["frames"]["base"] = [r[:64] + r[:63][::-1] for r in s["frames"]["base"]]
    del s["glow"]
    return s


def build(cid):
    name, blurb, accent, A, B, C, ink, (kind, white, iris, pup), flat, light_shut, draw = CAST[cid]
    own = {"a0": tone(A, .1), "a1": A, "a2": tone(A, -.12), "a3": tone(A, -.22), "b0": tone(B, .1), "b1": B, "b2": tone(B, -.1), "c1": C, "c2": tone(C, -.14), "ink": ink}
    if len(flat) - ("fxWhite" in flat) < 2:
        own["eyeLo"] = tone(white, -.16)
    own.update({k: v for k, v in flat.items() if v})
    eye_c = "fxWhite" if min(rgb(white)) > .9 else "eye"
    if eye_c == "eye":
        own["eye"] = white
    names = {"A0": "a0", "A1": "a1", "A2": "a2", "A3": "a3", "B0": "b0", "B1": "b1", "B2": "b2", "C0": "c1", "C1": "c1", "C2": "c2", "ink": "ink", "pink": "pink", "fxWhite": "fxWhite", **{k: k for k in flat}}
    for gone, use in (("a3", "a2"), ("b0", "b1"), ("c2", "c1")):       # twelve colours of one's own is the limit
        if len(own) > 12:
            del own[gone]
            names = {k: (use if v == gone else v) for k, v in names.items()}
    a = Art(); draw(a)
    frames, masks = eyes(kind)
    pupil = pupils(pup)
    low = eye_c if light_shut else "ink"
    lo = "eyeLo" if "eyeLo" in own else "glove"
    looks = {n: {"pupil": None, "shift": [4, 2]} for n in ("shut", "happy", "heart", "heart2", "star", "star2", "spiral")}
    for n, m in masks.items():
        lidded = n in ("half", "sleepy")
        b = box(m, pupil["low" if lidded else "L"], 6, 6, (3, 0) if lidded else (4, 4))
        if b is None:
            sys.exit(f"{cid}: the pupil does not fit the {n} eye")
        looks[n] = {"pupil": "low" if lidded else "auto", "box": b, "boxR": [36 - b[2], b[1], 36 - b[0], b[3]]}
    mouth = dict(OLD["mouth"], keys={"#": eye_c if light_shut and cid in ("bolt", "astro", "byte") else "ink", "p": "pink"})
    d = {"format": "chip-skin/1", "id": cid, "name": name, "author": "deskbuddy", "accent": accent, "colors": own,
         "sprites": {"base": sprite(a, names, (AX, AY)),
                     "eyeL": {"keys": {"e": eye_c, "f": lo, "k": "ink", "l": low, "h": "pink", "s": "fxYellow"}, "anchor": [EX, EY], "glow": 0, "frames": frames},
                     "eyeR": {"mirror": "eyeL"}, "pupil": {"keys": {"o": "iris", "g": "fxWhite"}, "anchor": [6, 6], "glow": 0, "frames": pupil}, "mouth": mouth, "phones": headphones(names)},
         "eyes": {"label": name, "blurb": blurb, "sprites": {"eyeL": "eyeL", "eyeR": "eyeR", "pupilL": "pupil", "pupilR": "pupil"}, "shift": [2, 1], "converge": 1, "pupils": ["S", "M", "L"], "pupilDefault": "M", "frames": looks},
         "faceBase": "base", "mouth": "mouth", "headphones": "phones"}
    if len(own) < 12:
        own["iris"] = iris
    else:
        d["sprites"]["pupil"]["keys"]["o"] = "ink"
    with open(os.path.join(OUT, cid + ".json"), "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), ensure_ascii=False)
    print(cid, len(own), "colours", len(json.dumps(d)) // 1024, "KB")


if __name__ == "__main__":
    for c in sys.argv[1:] or CAST:
        build(c)
