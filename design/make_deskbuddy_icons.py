"""Draws deskbuddy's logo and app icon: Chip's face, with the name in fat pixels.
uv run --with pillow python design/make_deskbuddy_icons.py"""
import os
from PIL import Image, ImageChops, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONT = {"d": "...## ...## .#### ##.## ##.## ##.## .####", "e": "..... ..... .###. ##.## ##### ##... .####", "s": "..... ..... .#### ##... .###. ...## ####.",
        "k": "##... ##... ##.## ####. ###.. ####. ##.##", "b": "##... ##... ####. ##.## ##.## ##.## ####.", "u": "..... ..... ##.## ##.## ##.## ##.## .####",
        "y": "..... ..... ##.## ##.## .#### ...## .###."}


def grow(mask, n):
    for _ in range(n):  # one pixel in four directions, so corners stay stepped
        mask = ImageChops.lighter(ImageChops.lighter(ImageChops.lighter(ImageChops.lighter(mask, ImageChops.offset(mask, 1, 0)), ImageChops.offset(mask, -1, 0)), ImageChops.offset(mask, 0, 1)), ImageChops.offset(mask, 0, -1))
    return mask


EYE, LINE, LOW, MOUTH = "#38e8f4", "#2cc6d6", "#1a9fb4", "#2ee6f2"


def eye(d, x, y, w=20, h=22):
    """Chip's eye: a square with stepped corners, scan lines, a darker band at the bottom and two white lights."""
    for r in range(h):
        inset = {0: 3, 1: 1, 2: 1, h - 1: 3, h - 2: 1, h - 3: 1}.get(r, 0)
        d.line((x + inset, y + r, x + w - 1 - inset, y + r), fill=LOW if r >= h - 5 else LINE if r % 2 else EYE)
    d.rectangle((x + 4, y + 4, x + 9, y + 9), fill="#ffffff")
    d.rectangle((x + 13, y + 13, x + 15, y + 15), fill="#ffffff")


def face(w, h, y):
    """Chip looking at you, w by h pixels, on nothing."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d, c = ImageDraw.Draw(im), w // 2
    eye(d, c - 25, y)
    eye(d, c + 5, y)
    d.rectangle((c - 7, y + 28, c - 5, y + 30), fill=MOUTH)
    d.rectangle((c + 4, y + 28, c + 6, y + 30), fill=MOUTH)
    d.rectangle((c - 5, y + 31, c + 4, y + 33), fill=MOUTH)
    return im


def glow(im, times):
    """The light around the eyes: whole pixels too, so it stays Chip's kind of drawing."""
    light = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for n, alpha in ((3, 34), (1, 70)):
        light.paste(tuple(int(EYE[i:i + 2], 16) for i in (1, 3, 5)) + (int(alpha * times),), (0, 0), grow(im.getchannel("A"), n))
    light.alpha_composite(im)
    return light


def icon():
    """80 pixels square; the face keeps clear of the corners, which phones cut off."""
    im = Image.new("RGBA", (80, 80), "#000000")
    im.alpha_composite(glow(face(80, 80, 23), 1))
    return im.convert("RGB")


def logo(ink, paper):
    word = Image.new("L", (74, 18), 0)
    x = 5
    for ch in "deskbuddy":
        for y, row in enumerate(FONT[ch].split()):
            for i, c in enumerate(row):
                if c == "#":
                    word.putpixel((x + i, 5 + y), 255)
        x += 7
    out, gap = grow(word, 3), grow(word, 2)
    im = Image.new("RGBA", (148, 118), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for n, c in ((0, "#17414d"), (2, "#000000")):  # his screen
        d.rectangle((30 + n, 6 + n, 117 - n, 71 - n), fill=c)
        for x, y in ((30 + n, 6 + n), (116 - n, 6 + n), (30 + n, 70 - n), (116 - n, 70 - n)):
            d.rectangle((x, y, x + 1, y + 1), fill=(0, 0, 0, 0) if n == 0 else "#17414d")
    im.alpha_composite(glow(face(148, 118, 21), 1))
    for m, c in ((out, ink), (gap, paper), (word, ink)):
        im.paste(c, (0, 82), m.resize((148, 36), Image.NEAREST))
    return im.resize((444, 354), Image.NEAREST)


if __name__ == "__main__":
    big, www = icon(), os.path.join(ROOT, "phone", "www", "icons")
    big.resize((2560, 2560), Image.NEAREST).resize((512, 512), Image.BOX).save(os.path.join(www, "deskbuddy-512.png"), optimize=True)
    small = big.resize((960, 960), Image.NEAREST).resize((192, 192), Image.BOX)
    for p in (os.path.join(www, "deskbuddy-192.png"), os.path.join(ROOT, "android", "res", "drawable-nodpi", "icon.png")):
        small.save(p, optimize=True)
    logo("#ffffff", "#000000").save(os.path.join(ROOT, "laptop", "logo", "deskbuddy-dark.png"), optimize=True)
    logo("#0b1115", "#ffffff").save(os.path.join(ROOT, "laptop", "logo", "deskbuddy-light.png"), optimize=True)
