"""Draws the README's illustrations (docs/img/doodles/*.png, through Chrome), after the style of Ian Xiaohei Illustrations by Ian
(https://github.com/helloianneo/ian-xiaohei-illustrations, MIT): white paper, thin shaky ink, few red, orange and blue notes,
and a blank-faced worker doing an absurd job. The workers are deskbuddy's own characters and the scenes are new.
Run: python3 -I design/doodles.py"""
import math
import os
import random
import subprocess
import tempfile

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "img", "doodles")
INK, RED, ORANGE, BLUE = "#161616", "#e0382e", "#ee7a1c", "#2f6fd0"
FONT = "'Bradley Hand','Segoe Print','Comic Sans MS',cursive"


class Page:
    def __init__(self, name, what):
        self.name, self.what, self.out, self.r = name, what, [], random.Random(name)

    def path(self, pts, color=INK, width=3, fill="none", close=False, dash="", shake=1.6):
        """A hand-drawn line through the points: extra points on long stretches, each a little off, joined by curves."""
        src, p = list(pts) + ([pts[0]] if close else []), []
        for (x0, y0), (x1, y1) in zip(src, src[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 45))
            for i in range(n):
                p.append((x0 + (x1 - x0) * i / n + self.r.uniform(-shake, shake), y0 + (y1 - y0) * i / n + self.r.uniform(-shake, shake)))
        p.append(p[0] if close else src[-1])
        d = f"M{p[0][0]:.1f} {p[0][1]:.1f}"
        for i in range(len(p) - 1):
            a, b, c, e = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
            t = 0.12
            d += f"C{b[0] + (c[0] - a[0]) * t:.1f} {b[1] + (c[1] - a[1]) * t:.1f} {c[0] - (e[0] - b[0]) * t:.1f} {c[1] - (e[1] - b[1]) * t:.1f} {c[0]:.1f} {c[1]:.1f}"
        self.out.append(f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"'
                        + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def curve(self, a, b, bend, **k):
        """A bow from a to b, its middle pushed sideways by bend."""
        (x0, y0), (x1, y1) = a, b
        n = max(4, int(math.hypot(x1 - x0, y1 - y0) / 40))
        ln = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln
        self.path([(x0 + (x1 - x0) * i / n + nx * bend * 4 * (i / n) * (1 - i / n), y0 + (y1 - y0) * i / n + ny * bend * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)], **k)

    def arrow(self, a, b, bend=20, color=INK, width=3, dash=""):
        self.curve(a, b, bend, color=color, width=width, dash=dash)
        ln = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        back = math.atan2(b[1] - a[1], b[0] - a[0]) - 4 * bend / ln + math.pi
        for t in (-0.5, 0.5):
            self.path([b, (b[0] + 18 * math.cos(back + t), b[1] + 18 * math.sin(back + t))], color=color, width=width, shake=0.6)

    def oval(self, x, y, rx, ry, turn=0, **k):
        t = math.radians(turn)
        n = max(10, int((rx + ry) / 7))
        pts = [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
        self.path([(x + a * math.cos(t) - b * math.sin(t), y + a * math.sin(t) + b * math.cos(t)) for a, b in pts], close=True, **k)

    def box(self, x, y, w, h, **k):
        self.path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], close=True, **k)

    def text(self, x, y, s, color=INK, size=38, turn=0, anchor="middle"):
        self.out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-family="{FONT}" text-anchor="{anchor}" transform="rotate({turn} {x} {y})">{s}</text>')

    def pal(self, who, x, y, h=130, turn=0, hands=(), feet=None, asleep=False, look=(0, 0), mouth="flat"):
        """One of the characters on thin legs. x, y is the middle of the body; hands and feet are points to reach."""
        t, w = math.radians(turn), h * 0.40
        at = lambda a, b: (x + a * w * math.cos(t) - b * h * math.sin(t), y + a * w * math.sin(t) + b * h * math.cos(t))
        shape = lambda pts, fill, width=3.5, **k: self.path([at(*q) for q in pts], close=True, fill=fill, width=width, shake=1.2, **k)
        dot = lambda a, b, r, fill, squash=1.0, **k: self.oval(*at(a, b), r * h, r * h * squash, turn, fill=fill, shake=0.7, **{"width": 3, **k})
        skin = {"cat": "#f2a65a", "frog": "#7cc463", "robot": "#a9bbd0", "penguin": "#4c6c9c", "panda": "#ffffff"}[who]
        limb = {"penguin": "#ee9a2e"}.get(who, INK)
        for i, f in enumerate(feet or [(x - w * .5, y + h * .82), (x + w * .5, y + h * .82)]):
            self.path([at((-.4, .4)[i], .4), f, (f[0] + 13, f[1] + 1)], color=limb, width=5, shake=0.8)
        for i, q in enumerate(hands):
            self.curve(at((-.85, .85)[i % 2], .06), q, (14, -14)[i % 2], width=5, shake=0.8)
        if who == "cat":
            self.path([at(.9, .35), at(1.45, .3), at(1.6, .02), at(1.42, -.12)], color="#c97a30", width=8)
            for m in (-1, 1):
                shape([(m * .92, -.28), (m * .84, -.74), (m * .28, -.48)], skin); shape([(m * .76, -.42), (m * .74, -.58), (m * .52, -.48)], "#ffb3c4", 1.5)
        elif who == "panda":
            for m in (-1, 1):
                dot(m * .78, -.46, .13, "#33343c")
        elif who == "robot":
            self.path([at(0, -.5), at(0, -.68)], width=4); dot(0, -.72, .055, "#ffcf4a")
            for m in (-1, 1):
                shape([(m * 1.0, -.2), (m * 1.2, -.2), (m * 1.2, .05), (m * 1.0, .05)], "#7c90aa")
        elif who == "frog":
            for m in (-1, 1):
                dot(m * .52, -.46, .17, skin)
        bean = [(-1, -.1), (-.86, -.36), (-.42, -.5), (.4, -.5), (.86, -.36), (1, -.08), (1, .25), (.82, .44), (0, .5), (-.84, .44), (-1.02, .22)]
        shape([(-1, -.48), (1, -.48), (1, .46), (-1, .46)] if who == "robot" else bean, skin, 4)
        if who == "cat":
            for a in (-.18, 0, .18):
                self.path([at(a, -.48), at(a, -.36)], color="#c97a30", width=4, shake=0.6)
            for m in (-1, 1):
                for b in (.02, .08):
                    self.path([at(m * .62, b), at(m * 1.25, b + .04 * (b - .05) / .03)], width=2, shake=0.6)
        elif who == "robot":
            shape([(-.8, -.36), (.8, -.36), (.8, .1), (-.8, .1)], "#1d2b3a", 3)
            for a, c in ((-.5, "#ff6f6f"), (-.15, "#ffcf4a"), (.2, "#7cc463")):
                dot(a, .28, .035, c, width=2)
        elif who == "penguin":
            shape([(-.72, -.2), (-.3, -.34), (0, -.24), (.3, -.34), (.72, -.2), (.74, .3), (0, .45), (-.74, .3)], "#ffffff", 2.5)
        elif who == "frog":
            dot(0, .24, .26, "#d8efae", .75, width=2)
        elif who == "panda":
            for m in (-1, 1):
                dot(m * .4, -.16, .13, "#33343c", 1.15)
        ex, ey, er = {"frog": (.52, -.47, .1), "robot": (.38, -.14, .09)}.get(who, (.4, -.16, .085))
        for m in (-1, 1):
            if asleep:
                self.path([at(m * ex - .16, ey), at(m * ex, ey + .035), at(m * ex + .16, ey)], color="#fff" if who in ("panda", "robot") else INK, width=3.5, shake=0.5)
            else:
                dot(m * ex, ey, er, "#4de8ff" if who == "robot" else "#ffffff", width=2.5)
                cx, cy = at(m * ex, ey)
                self.oval(cx + look[0] * er * h * .4, cy + look[1] * er * h * .4, er * h * .5, er * h * .5, fill=INK, width=1, shake=0.3)
            if who != "robot":
                dot(m * .7, .02, .05, "#ff9db5", .6, color="none", width=0)
        if who == "penguin":
            shape([(-.16, -.06), (.16, -.06), (0, .05)], "#ee9a2e", 2.5)
        else:
            my = .03 if who == "robot" else .06
            c = "#4de8ff" if who == "robot" else INK
            if mouth == "scream":
                dot(0, my + .05, .075, "#8a2b3a", 1.2, width=2.5)
            elif mouth == "grin":
                self.path([at(-.22, my - .01), at(-.1, my + .04), at(.1, my + .04), at(.22, my - .01)], color=c, width=3.5, shake=0.4)
            else:
                self.path([at(-.13, my), at(.13, my)], color=c, width=3.5, shake=0.4)

    def tablet(self, x, y, w=250, h=160, face=True, pupils=True, turn=0):
        t = math.radians(turn)
        cx, cy = x + w / 2, y + h / 2
        at = lambda a, b: (cx + a * math.cos(t) - b * math.sin(t), cy + a * math.sin(t) + b * math.cos(t))
        rect = lambda a, b, u, v, **k: self.path([at(a, b), at(a + u, b), at(a + u, b + v), at(a, b + v)], close=True, **k)
        rect(-w / 2, -h / 2, w, h, fill="#fff", width=4)
        rect(-w / 2 + 18, -h / 2 + 14, w - 36, h - 28, width=2.5)
        if face:
            for s in (-1, 1):
                rect(s * w * .16 - 17, -h * .22, 34, 46, width=3)
                if pupils:
                    rect(s * w * .16 - 5, -h * .22 + 14, 13, 18, fill=INK, width=2, shake=0.6)
            self.path([at(-14, h * .22), at(0, h * .26), at(14, h * .22)], width=3, shake=0.6)

    def laptop(self, x, y, w=250, h=150, label="Mac"):
        self.box(x, y, w, h, fill="#fff", width=4)
        self.box(x + 13, y + 12, w - 26, h - 24, width=2)
        self.path([(x - 28, y + h + 26), (x, y + h), (x + w, y + h), (x + w + 28, y + h + 26)], close=True, fill="#fff", width=4)
        self.text(x + w / 2, y + h / 2 + 12, label, size=36)

    def ground(self, x0, x1, y):
        self.path([(x0, y), (x1, y)], width=2.5)

    def save(self):
        os.makedirs(OUT, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, "page.svg")
            with open(page, "w", encoding="utf-8") as f:
                f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720"><rect width="1280" height="720" fill="#fff"/>' + "".join(self.out) + "</svg>")
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + tmp + "/profile", "--window-size=1280,720",
                            "--screenshot=" + os.path.join(OUT, self.name + ".png"), "file://" + page], check=True, capture_output=True, timeout=40)


def drawer():
    p = Page("06-drawer", "A cat fishes an old tablet out of a drawer of forgotten gadgets")
    p.box(130, 330, 430, 290, width=4)                                   # the cabinet, its top drawer pulled out
    p.path([(130, 330), (175, 285), (605, 285), (560, 330)], width=4); p.path([(605, 285), (605, 575), (560, 620)], width=4)
    p.path([(105, 395), (585, 395), (585, 505), (105, 505)], close=True, fill="#fff", width=4)
    p.box(300, 440, 90, 18, width=3)
    p.box(130, 530, 430, 75, width=3); p.box(300, 558, 90, 16, width=3)
    for x, h in ((150, 60), (205, 85), (470, 70)):                      # dead things sticking out
        p.box(x, 395 - h, 40, h, fill="#fff", width=3); p.box(x + 7, 403 - h, 26, max(14, h - 34), width=2)
    p.path([(520, 395), (530, 345), (552, 350), (545, 372), (565, 380), (560, 395)], width=3)
    p.text(345, 485, "forgotten gadgets", size=30)
    p.pal("cat", 860, 330, 170, turn=8, hands=[(770, 285), (800, 250)], feet=[(835, 480), (905, 480)], look=(-1, 0), mouth="grin")
    p.ground(760, 1010, 484)
    p.path([(720, 335), (800, 250), (860, 215)], width=5)                 # the rod
    p.curve((720, 335), (610, 250), -40, color=ORANGE, width=3)
    p.path([(610, 250), (588, 222)], color=ORANGE, width=3)
    p.tablet(375, 90, 250, 160, turn=-10)
    p.text(265, 120, "still works!", RED, 40, -8); p.arrow((285, 135), (362, 165), -14, RED)
    p.text(1105, 200, "new job:", BLUE, 40); p.text(1105, 250, "desk buddy", BLUE, 44)
    p.save()


def wifi():
    p = Page("05-one-sip", "A penguin walks a tightrope from the Mac to the tablet with one bucket of internet")
    p.path([(90, 110), (210, 110), (210, 150)], width=5); p.path([(90, 145), (175, 145), (175, 150), (218, 150)], width=5)   # the tap
    p.path([(150, 110), (150, 82)], width=4); p.path([(120, 80), (180, 80)], width=5)
    for y in (180, 222):
        p.path([(197, y - 14), (187, y + 6), (197, y + 14), (207, y + 6)], close=True, color=BLUE, width=3, shake=0.6)
    p.text(330, 110, "Wi-Fi", BLUE, 40)
    p.laptop(95, 290); p.box(120, 466, 200, 150, width=3)
    p.tablet(955, 300, 240, 165); p.box(975, 466, 200, 150, width=3)
    p.ground(60, 1230, 618)
    p.curve((375, 452), (955, 440), 42, color=BLUE, width=4, dash="16 12")
    p.pal("penguin", 660, 355, 135, turn=-5, hands=[(560, 368), (765, 344)], feet=[(630, 488), (695, 490)], look=(1, 0))
    p.path([(500, 375), (830, 336)], width=5)
    p.path([(806, 392), (814, 436), (858, 436), (866, 392)], close=True, fill="#fff", width=4); p.curve((806, 392), (866, 392), -28, width=3)
    p.path([(812, 408), (836, 403), (862, 408)], color=BLUE, width=3)
    p.text(850, 270, "weather, 4 KB", ORANGE, 32)
    p.oval(500, 412, 23, 23, fill="#fff", width=3); p.path([(500, 375), (500, 389)], width=3); p.path([(500, 400), (500, 414), (509, 418)], width=2.5)
    p.text(600, 200, "one trip a day", RED, 44, -3); p.arrow((625, 218), (650, 272), -8, RED)
    p.text(650, 570, "Bluetooth. No cable, no net", BLUE, 34)
    p.save()


def deck():
    p = Page("04-big-button", "A frog belly-flops onto a giant button and the Mac obeys")
    p.oval(400, 520, 210, 52, width=4, fill="#fff"); p.path([(190, 520), (190, 575)], width=4); p.path([(610, 520), (610, 575)], width=4)
    p.curve((190, 575), (610, 575), 50, width=4)
    p.oval(400, 490, 150, 36, width=4, fill="#fff"); p.path([(250, 490), (250, 522)], width=4); p.path([(550, 490), (550, 522)], width=4)
    p.text(400, 503, "MUTE", RED, 40)
    p.pal("frog", 400, 270, 165, turn=-12, hands=[(290, 190), (505, 170)], feet=[(350, 425), (465, 420)], look=(0, 1), mouth="scream")
    for x, a in ((255, 350), (225, 300), (545, 350), (578, 300)):
        p.path([(x, a), (x, a + 45)], width=3)
    p.curve((612, 555), (850, 480), 50, color=ORANGE, width=4)
    p.laptop(850, 330, 270, 165, "")
    p.path([(935, 395), (960, 395), (990, 368), (990, 450), (960, 423), (935, 423)], close=True, width=4)
    p.path([(1012, 392), (1046, 428)], color=RED, width=5); p.path([(1046, 392), (1012, 428)], color=RED, width=5)
    p.text(985, 270, "silence", BLUE, 42); p.arrow((985, 284), (985, 322), 0, BLUE)
    p.text(195, 130, "boss is coming", RED, 42, -4); p.arrow((215, 145), (300, 235), 20, RED)
    p.text(900, 660, "16 buttons on the Deck, add your own", ORANGE, 34)
    p.save()


def jobs():
    p = Page("01-eight-jobs", "An octopus on a tablet does eight jobs at once")
    p.path([(420, 560), (860, 560), (900, 640), (380, 640)], close=True, fill="#fff", width=4); p.path([(445, 574), (836, 574), (862, 626), (418, 626)], close=True, width=2.5)
    arms = [((520, 430), (400, 470), (290, 520), (215, 500)), ((505, 380), (400, 370), (300, 350), (232, 318)), ((520, 320), (440, 230), (330, 190), (262, 130)), ((575, 260), (560, 190), (520, 130), (500, 112)),
            ((760, 430), (880, 470), (990, 520), (1065, 500)), ((775, 380), (880, 370), (980, 350), (1048, 318)), ((760, 320), (840, 230), (950, 190), (1018, 130)), ((705, 260), (720, 190), (760, 130), (780, 112))]
    for a in arms:
        for w, c in ((34, INK), (27, "#7fa0ec")):
            p.path(a, color=c, width=w, shake=0.1)
        for (x0, y0), (x1, y1) in zip(a[1:], a[2:]):
            p.oval((x0 + x1) / 2, (y0 + y1) / 2 + 5, 4.5, 4.5, fill="#ffc2d8", width=1.5, shake=0.3)
    p.path([(500, 470), (490, 330), (530, 240), (640, 205), (750, 240), (790, 330), (780, 470), (730, 560), (690, 520), (640, 565), (590, 520), (550, 560)], close=True, fill="#7fa0ec", width=4.5)
    for x, look in ((580, -1), (700, 1)):
        p.oval(x, 350, 40, 44, fill="#fff", width=3.5); p.oval(x + 12 * look, 354, 18, 20, fill=INK, width=2); p.oval(x + 12 * look + 6, 346, 5, 5, fill="#fff", color="#fff", width=1, shake=0.2)
    p.path([(600, 430), (625, 442), (655, 442), (680, 430)], width=4)
    for x in (535, 745):
        p.oval(x, 408, 17, 9, fill="#ffb3c8", color="none", width=0)
    # what the arms hold
    p.oval(178, 500, 42, 42, fill="#fff", width=4); p.path([(178, 474), (178, 502), (198, 512)], width=3.5); p.text(178, 592, "clock", size=34)
    p.path([(140, 318), (232, 318)], width=4); p.path([(140, 318), (150, 280), (186, 262), (222, 280), (232, 318)], fill="#ffd27a", width=4); p.path([(186, 318), (186, 372), (170, 372)], width=4); p.text(120, 408, "weather", BLUE, 34)
    p.oval(212, 122, 34, 30, fill="#f2664f", width=4); p.path([(196, 96), (212, 104), (230, 92)], color="#4c9a3f", width=6); p.text(140, 72, "focus timer", RED, 34)
    p.oval(474, 114, 15, 12, fill=INK, width=2); p.path([(488, 112), (488, 56), (524, 46), (524, 98)], width=4.5); p.oval(510, 100, 15, 12, fill=INK, width=2); p.text(400, 40, "music", size=34)
    p.path([(1064, 472), (1142, 472), (1142, 530), (1064, 530)], close=True, fill="#ffd27a", width=4); p.path([(1080, 472), (1080, 448), (1103, 434), (1126, 448), (1126, 472)], width=5); p.oval(1103, 498, 6, 8, fill=INK, width=2); p.text(1105, 580, "locks the Mac", size=34)
    p.path([(1052, 292), (1160, 284), (1184, 334), (1160, 344), (1132, 322), (1084, 326), (1060, 350), (1036, 340)], close=True, fill="#cdd6e2", width=4); p.path([(1070, 300), (1070, 318)], width=3.5); p.path([(1061, 309), (1079, 309)], width=3.5); p.oval(1144, 304, 5, 5, fill=RED, width=1); p.text(1115, 398, "games", BLUE, 34)
    p.box(1010, 62, 150, 96, fill="#fff", width=4); p.box(1026, 78, 58, 36, width=2.5); p.box(1070, 98, 70, 44, fill="#dfe9fb", width=2.5); p.text(1088, 40, "second screen", ORANGE, 34); p.path([(1010, 158), (1000, 176), (1170, 176), (1160, 158)], width=3)
    p.path([(756, 100), (772, 40), (820, 40), (838, 100)], close=True, fill="#ffe08a", width=4); p.path([(797, 100), (797, 122)], width=4)
    for a, b in (((744, 26), (756, 36)), ((797, 8), (797, 24)), ((850, 26), (838, 36))):
        p.path([a, b], color=ORANGE, width=3)
    p.text(885, 78, "lamp", ORANGE, 34)
    p.text(640, 700, "one old tablet, zero days off", RED, 40)
    p.save()


def second():
    p = Page("02-second-screen", "A cat pushes a window off the edge of the Mac and the tablet catches it")
    p.laptop(110, 230, 460, 280, "")
    p.box(150, 265, 170, 110, width=3); p.path([(150, 288), (320, 288)], width=2.5); p.box(200, 330, 170, 130, fill="#fff", width=3); p.path([(200, 353), (370, 353)], width=2.5)
    p.text(285, 415, "work", size=34); p.text(232, 320, "more", size=30)
    p.pal("cat", 505, 140, 150, turn=8, hands=[(570, 190), (625, 172)], feet=[(478, 228), (530, 228)], look=(0.2, 1), mouth="flat")
    t = 14
    p.path([(640, 190), (800, 228), (774, 340), (614, 302)], close=True, fill="#dfe9fb", width=4); p.path([(635, 214), (794, 252)], width=2.5)
    p.text(702, 288, "email", size=38, turn=t)
    for x in (650, 700, 750):
        p.path([(x - 6, 150 + (x - 650) * .25), (x, 176 + (x - 650) * .25)], width=2.5)
    p.arrow((742, 360), (850, 430), -18, ORANGE, 4)
    p.tablet(830, 400, 320, 200); p.ground(60, 1230, 612)
    p.text(230, 130, "cats do this anyway", RED, 40); p.text(1010, 330, "three fingers on the tablet", BLUE, 36); p.arrow((1010, 345), (1000, 392), 6, BLUE)
    p.save()


def voice():
    p = Page("03-voice", "A panda stays in bed and tells the tablet to lock the Mac")
    p.path([(70, 420), (70, 600)], width=6); p.path([(470, 500), (470, 600)], width=6); p.path([(70, 540), (470, 540)], width=5)
    p.path([(84, 470), (180, 450), (196, 520), (90, 530)], close=True, fill="#fff", width=4)
    p.pal("panda", 205, 445, 170, turn=-68, hands=[(200, 380), (275, 395)], feet=[(320, 500), (330, 510)], mouth="scream", look=(1, 0))
    p.path([(252, 440), (330, 430), (420, 450), (476, 480), (474, 548), (240, 548)], close=True, fill="#cfe0fb", width=4)
    for x in (300, 360, 420):
        p.path([(x, 446 + (x - 300) * .12), (x - 6, 544)], color=BLUE, width=2.5)
    p.path([(330, 330), (300, 240), (310, 120), (420, 90), (640, 90), (720, 130), (716, 240), (640, 280), (400, 282)], close=True, fill="#fff", width=4)
    p.text(515, 172, "hey buddy,", size=44); p.text(515, 230, "lock the Mac", RED, 48)
    p.tablet(640, 370, 230, 150); p.box(690, 520, 130, 90, width=3)
    p.path([(640, 420), (606, 392), (590, 420), (598, 460), (630, 470)], fill="#ffd9c7", width=4); p.path([(622, 420), (610, 424), (616, 446)], width=2.5)
    p.curve((872, 440), (985, 420), 26, color=ORANGE, width=4)
    p.laptop(990, 380, 210, 135, ""); p.path([(1062, 440), (1128, 440), (1128, 486), (1062, 486)], close=True, fill="#ffd27a", width=4); p.path([(1076, 440), (1078, 420), (1095, 410), (1112, 420), (1114, 440)], width=4.5)
    p.text(1095, 340, "done", BLUE, 44); p.text(860, 672, "understood on the Mac, offline", ORANGE, 34)
    p.ground(50, 1230, 610)
    p.save()


for draw in (jobs, second, voice, deck, wifi, drawer):
    draw()
print("wrote", len(os.listdir(OUT)), "pictures")
