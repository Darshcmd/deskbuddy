"""Draws deskbuddy's own characters as chip-skin/1 files. Usage: python3 characters/make.py  (writes characters/<id>.json)"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, CX, CY = 121, 92, 60, 40          # faceBase: CX,CY = the head's centre; the eyes sit at x 27 / 93, y 33


class Art:
    def __init__(s, w=W, h=H): s.w, s.h, s.g = w, h, [["."] * w for _ in range(h)]
    def put(s, test, k):
        for y in range(s.h):
            for x in range(s.w):
                if test(x, y): s.g[y][x] = k
        return s
    def oval(s, cx, cy, rx, ry, k): return s.put(lambda x, y: ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2 <= 1, k)
    def pair(s, cx, cy, rx, ry, k): return s.oval(cx, cy, rx, ry, k).oval(s.w - 1 - cx, cy, rx, ry, k)
    def box(s, x0, y0, x1, y1, r, k):
        def t(x, y):
            dx, dy = max(x0 + r - x, x - (x1 - r), 0), max(y0 + r - y, y - (y1 - r), 0)
            return x0 <= x <= x1 and y0 <= y <= y1 and dx * dx + dy * dy <= r * r + 1
        return s.put(t, k)
    def poly(s, pts, k):
        def t(x, y):
            c, j = False, len(pts) - 1
            for i, (xi, yi) in enumerate(pts):
                xj, yj = pts[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
                j = i
            return c
        return s.put(t, k)
    def polys(s, pts, k): return s.poly(pts, k).poly([(s.w - 1 - x, y) for x, y in pts], k)
    def rows(s): return ["".join(r) for r in s.g]


# d = body, m = second tone, w = light, k = dark, a = accent, p = pink
def cat(a):
    a.polys([(12, 34), (15, 0), (45, 14)], "d").polys([(18, 24), (19, 8), (35, 15)], "p").box(4, 10, 116, 82, 34, "d")
    a.poly([(52, 10), (56, 10), (55, 24)], "m").poly([(59, 10), (62, 10), (60, 28)], "m").poly([(65, 10), (69, 10), (66, 24)], "m")
    a.oval(60, 68, 24, 13, "w").polys([(4, 58), (18, 60), (4, 62)], "m").polys([(5, 66), (18, 65), (6, 70)], "m").oval(60, 57, 4, 2.5, "p")
def robot(a):
    a.box(57, 0, 63, 14, 1, "m").oval(60, 4, 6, 4.5, "a").box(0, 32, 8, 56, 3, "m").box(112, 32, 120, 56, 3, "m")
    a.box(7, 11, 113, 88, 10, "d").box(12, 16, 108, 83, 7, "k").pair(13, 86, 1.5, 1.5, "w")
def ghost(a):
    a.box(10, 2, 110, 76, 44, "d").box(10, 46, 110, 78, 2, "d")
    for x in (20, 40, 60, 80, 100): a.oval(x, 78, 10.4, 10, "d")
    a.pair(20, 58, 6, 3.5, "p").oval(34, 14, 8, 3, "w")
def frog(a):
    a.pair(27, 24, 24, 23, "d").box(3, 26, 117, 86, 28, "d").oval(60, 76, 44, 11, "m").pair(56, 50, 1.6, 1.6, "k").pair(12, 60, 6, 4, "p")
def panda(a):
    a.pair(18, 14, 15, 13, "k").box(5, 7, 115, 86, 38, "d").pair(27, 35, 20, 22, "k").oval(60, 57, 5, 3, "k").pair(14, 64, 6, 4, "p")
def fox(a):
    a.polys([(6, 40), (8, 0), (44, 18)], "d").polys([(13, 26), (13, 9), (32, 19)], "k")
    a.poly([(4, 30), (18, 13), (102, 13), (116, 30), (112, 56), (72, 90), (48, 90), (8, 56)], "d")
    a.polys([(5, 46), (30, 56), (52, 58), (60, 70), (60, 91), (48, 91), (8, 58)], "w").oval(60, 57, 5, 3.5, "k")
def alien(a):
    a.polys([(38, 16), (30, 3), (33, 3), (43, 14)], "m").pair(30, 4, 5, 4, "a").oval(60, 36, 58, 30, "d").poly([(6, 46), (114, 46), (76, 90), (44, 90)], "d")
    a.pair(40, 13, 3, 2, "m").pair(48, 17, 2, 1.5, "m").pair(20, 62, 3, 2, "m")
def penguin(a):
    a.box(6, 3, 114, 88, 42, "d").pair(36, 42, 28, 30, "w").oval(60, 66, 40, 20, "w").pair(13, 58, 5, 3.5, "p").poly([(50, 52), (71, 52), (60, 61)], "a")
    a.poly([(58, 5), (55, 0), (61, 3), (66, 0), (63, 6)], "d")
def axolotl(a):
    for y0, y1 in ((22, 8), (42, 38), (62, 70)): a.polys([(16, y0 - 4), (0, y1 - 3), (0, y1 + 4), (16, y0 + 6)], "m")
    a.box(10, 10, 110, 84, 34, "d").pair(18, 56, 7, 4, "p").pair(50, 18, 2, 1.5, "m").oval(60, 14, 2, 1.5, "m")
def pumpkin(a):
    a.poly([(54, 14), (52, 2), (62, 0), (66, 14)], "g").oval(76, 7, 10, 4, "g")
    a.pair(26, 49, 25, 37, "d").pair(44, 49, 24, 40, "d").oval(60, 49, 20, 41, "d")
    for x in (42, 60, 78): a.put(lambda px, py, x=x: a.g[py][px] == "d" and abs(px - x) < 1 and (py < 22 or py > 74), "m")


PINK = "#ff8fb0"
CAST = [  # id, name, accent, draw, body, second, light, dark, eye (white, iris/pupil), eye size (rx, ry), mouth colour, blurb
    ("mochi", "Mochi", "#f5b86c", cat, "#d98f45", "#a8622a", "#fff0dc", "#2a1a12", ("#fffaf0", "#20140c"), (13, 16), "#5a2f1a", "A sleepy orange cat."),
    ("bolt", "Bolt", "#4fd8ff", robot, "#8c9bb0", "#5c6a80", "#e8f0fa", "#0c1420", None, (13, 14), "#4fd8ff", "A small robot with a big screen."),
    ("boo", "Boo", "#c4b5fd", ghost, "#dcd6f5", "#a79fd0", "#ffffff", "#241f3d", ("#2b2547", "#ffffff"), (11, 15), "#2b2547", "A friendly ghost."),
    ("ribbit", "Ribbit", "#8fe06a", frog, "#4f9e3a", "#c9e89a", "#f2ffe0", "#1c3a14", ("#fbfff0", "#16260e"), (15, 15), "#1c3a14", "A frog who likes rain."),
    ("bao", "Bao", "#9be3c0", panda, "#f2f2ee", "#c8c8c4", "#ffffff", "#23252b", ("#ffffff", "#14161a"), (12, 13), "#23252b", "A panda on a snack break."),
    ("ember", "Ember", "#ff9a5c", fox, "#d9642c", "#a8451a", "#fff1e2", "#2c1810", ("#fffaf2", "#24130b"), (12, 14), "#2c1810", "A quick little fox."),
    ("zorp", "Zorp", "#7df0c0", alien, "#3f9c86", "#2a6f62", "#d8fff0", "#0b1f1c", ("#0b1720", "#a8ffe0"), (16, 13), "#0b1f1c", "Just visiting this planet."),
    ("pip", "Pip", "#ffc05c", penguin, "#2f4766", "#22344d", "#f4f8ff", "#141c28", ("#e3ecf7", "#141c28"), (12, 14), "#a8621a", "A penguin with a plan."),
    ("lotl", "Lotl", "#ff9ec4", axolotl, "#f2a5c0", "#d4567f", "#ffeef5", "#4a1a2e", ("#fff7fa", "#3a1424"), (11, 13), "#6e2442", "An axolotl, always smiling."),
    ("jack", "Jack", "#ffa64d", pumpkin, "#d9701f", "#94440e", "#ffd98a", "#2a1206", ("#2a1206", "#ffd24d"), (14, 14), "#2a1206", "A pumpkin all year round."),
]
EW, EH, EX, EY = 35, 37, 17, 18


def eye_frames(rx, ry):
    def e(fn):
        a = Art(EW, EH); fn(a); return a.rows()
    full = lambda a, y=ry: a.oval(EX, EY, rx, y, "e")
    def lid(a, cut):       # cut(x) = the first row that stays
        full(a); a.put(lambda x, y: y < cut(x), ".")
    def heart(a, s):
        a.pair(EX - s * .5, EY - s * .3, s * .58, s * .55, "h").poly([(EX - s, EY - s * .1), (EX + s + 1, EY - s * .1), (EX + .5, EY + s + 1)], "h")
    import math
    def star(a, s):
        a.poly([(EX + (s if i % 2 == 0 else s * .45) * math.sin(i * math.pi / 5) + .01, EY - (s if i % 2 == 0 else s * .45) * math.cos(i * math.pi / 5) + .01) for i in range(10)], "s")
    def spiral(a):
        a.put(lambda x, y: math.hypot(x - EX, y - EY) <= rx and (math.hypot(x - EX, y - EY) - math.atan2(y - EY, x - EX) * 6 / (2 * math.pi)) % 6 < 2.6, "l")
    arc = lambda x, up: EY + up * (4 - ((x - EX) / rx) ** 2 * 7)
    inside = lambda x: abs(x - EX) <= rx
    return {"open": e(full), "wide": e(lambda a: a.oval(EX, EY, min(rx + 2, 17), min(ry + 2, 18), "e")),
            "half": e(lambda a: lid(a, lambda x: EY - 1)), "sleepy": e(lambda a: lid(a, lambda x: EY - 1)),
            "shut": e(lambda a: a.put(lambda x, y: inside(x) and abs(y - arc(x, 1)) < 1.6, "l")),
            "happy": e(lambda a: a.put(lambda x, y: inside(x) and abs(y - arc(x, -1)) < 2, "l")),
            "angry": e(lambda a: lid(a, lambda x: EY - ry * .75 + (x - EX) * .4)), "sad": e(lambda a: lid(a, lambda x: EY - ry * .75 - (x - EX) * .4)),
            "heart": e(lambda a: heart(a, 12)), "heart2": e(lambda a: heart(a, 10)), "star": e(lambda a: star(a, 16)), "star2": e(lambda a: star(a, 13)), "spiral": e(spiral)}


def mouths():
    def m(*rows): return [r.center(23, ".") if len(r) % 2 else (r + ".").center(23, ".") for r in rows]
    return {"neutral": m("#.......#", "##.....##", ".#######."), "small": m("#...#", "#####"), "happy": m("##.........##", ".##.......##.", "..#########..", "....#####...."),
            "grin": m("###############", "###############", ".####ppppp####.", "..##ppppppp##..", "....#######...."), "o": m(".#####.", "#######", "#######", "#######", "#######", ".#####."),
            "flat": m("###########", "###########"), "frown": m(".#######.", "##.....##", "#.......#"), "sad": m("..#######..", ".##.....##.", "##.......##"),
            "talkA": m(".#######.", "#########", "#########", ".#######."), "talkB": m("#########", "#########"), "yawn": m("..#######..", ".#########.", "###########", "###ppppp###", "##ppppppp##", "##ppppppp##", ".#########.")}


def phones(body):
    a = Art(127, 64); cx = 63
    a.oval(cx, 42, 62, 42, "a").oval(cx, 45, 57, 40, ".").put(lambda x, y: y > 34, ".")
    a.box(0, 26, 9, 58, 4, "a").box(117, 26, 126, 58, 4, "a").box(2, 31, 6, 53, 2, "m").box(120, 31, 124, 53, 2, "m")
    return {"keys": {"a": "main", "m": body}, "anchor": [cx, 40], "frames": {"base": a.rows()}}


def make(i, name, accent, draw, body, second, light, dark, eye, size, mouth, blurb):
    colors = {"body": body, "second": second, "pale": light, "ink": dark, "rose": PINK, "lip": mouth, "gold": "#ffd24d", "leaf": "#5f9e3f"}
    keys = {"d": "body", "m": "second", "w": "pale", "k": "ink", "a": "main", "p": "rose", "g": "leaf"}
    art = Art(); draw(art); rows = art.rows(); used = {c for r in rows for c in r} - {"."}
    white, iris = eye or ("#4fd8ff", "#0c1420")
    colors.update(white=white, iris=iris)
    line = "white" if name in ("Bolt", "Boo", "Jack", "Zorp") else "ink"
    rx, ry = size
    p = {k: Art(13, 13).oval(6, 6, r, r, "o").rows() for k, r in (("S", 4), ("M", 5.3), ("L", 6.4))}
    gx, gy = max(1, int((rx - 7) * .5)), max(1, int((ry - 7) * .5))
    box = [EX - gx, EY - gy, EX + gx, EY + gy]
    low = [EX - 1, EY + 4, EX + 1, EY + 5]
    looks = {k: {"pupil": "auto", "box": box} for k in ("open", "wide")}
    looks.update({k: {"pupil": None, "shift": [4, 2]} for k in ("half", "sleepy", "shut", "happy", "heart", "heart2", "star", "star2", "spiral")})
    looks.update({k: {"pupil": "auto", "box": [EX, EY + 2, EX, EY + 2]} for k in ("angry", "sad")})
    return {"format": "chip-skin/1", "id": i, "name": name, "author": "deskbuddy", "accent": accent, "colors": colors,
            "sprites": {"base": {"keys": {k: v for k, v in keys.items() if k in used}, "anchor": [CX, CY], "glow": 0, "frames": {"base": rows}},
                        "eyeL": {"keys": {"e": "white", "l": line, "h": "rose", "s": "gold"}, "anchor": [EX, EY], "glow": 0, "frames": eye_frames(rx, ry)}, "eyeR": {"mirror": "eyeL"},
                        "pupil": {"keys": {"o": "iris"}, "anchor": [6, 6], "glow": 0, "frames": p},
                        "mouth": {"keys": {"#": "lip", "p": "rose"}, "anchor": [11, 0], "glow": 0, "frames": mouths()}, "phones": phones("second")},
            "eyes": {"label": name, "blurb": blurb, "sprites": {"eyeL": "eyeL", "eyeR": "eyeR", "pupilL": "pupil", "pupilR": "pupil"}, "shift": [2, 1], "converge": 1,
                     "pupils": ["S", "M", "L"], "pupilDefault": "M", "frames": looks}, "faceBase": "base", "mouth": "mouth", "headphones": "phones"}


if __name__ == "__main__":
    for c in CAST:
        with open(os.path.join(HERE, c[0] + ".json"), "w") as f:
            json.dump(make(*c), f, separators=(",", ":"))
