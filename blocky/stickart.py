"""2D stickman art library for Blocky Nightmares (all original characters), drawn with Pillow.
python blocky/stickart.py out/art
Files: <kind>_<pose>_<mood>.png for kinds boy/girl/man/woman, poses stand/arms_up/phone/sit_phone,
moods neutral/worried/scared; twin_<kind>.png (the hero's double: black eyes, grin);
creatures: thing.png (tall), shadow.png, doll.png, eyes.png.
"""
import os, sys
from PIL import Image, ImageDraw

OUT = sys.argv[1] if len(sys.argv) > 1 else "art"
os.makedirs(OUT, exist_ok=True)
INK = (38, 28, 30, 255)
SKIN = (250, 246, 240, 255)
S = 2

KINDS = {
    "boy":   dict(shirt=(40, 95, 70, 255), bottom="shorts", bcol=(60, 62, 72, 255), hair="messy", hcol=(30, 24, 24, 255), tie=False),
    "girl":  dict(shirt=(110, 70, 150, 255), bottom="skirt", bcol=(45, 45, 60, 255), hair="long", hcol=(92, 52, 30, 255), tie=False),
    "man":   dict(shirt=(238, 236, 230, 255), bottom="pants", bcol=(40, 42, 55, 255), hair="side", hcol=(70, 45, 28, 255), tie=True),
    "woman": dict(shirt=(220, 170, 60, 255), bottom="pants", bcol=(60, 80, 120, 255), hair="pony", hcol=(120, 40, 30, 255), tie=False),
}


def canvas(w, h):
    return Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))


def done(im, name):
    w, h = im.size
    im.resize((w // S, h // S), Image.LANCZOS).save(f"{OUT}/{name}.png")


def line(d, pts, w, col=INK):
    pts = [(x * S, y * S) for x, y in pts]
    d.line(pts, fill=col, width=int(w * S), joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = w * S / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def ell(d, cx, cy, rx, ry, fill, outline=INK, ow=6):
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill,
              outline=outline, width=int(ow * S) if outline else 0)


def poly(d, pts, fill, outline=INK, ow=6):
    p = [(x * S, y * S) for x, y in pts]
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=int(ow * S), joint="curve")


def face(d, cx, cy, r, mood):
    ex, ey = r * 0.36, cy - r * 0.05
    if mood == "scared":
        for sx in (-1, 1):
            ell(d, cx + sx * ex, ey, r * 0.2, r * 0.24, (255, 255, 255, 255), INK, 4)
            ell(d, cx + sx * ex, ey + r * 0.03, r * 0.07, r * 0.08, INK, None)
            line(d, [(cx + sx * ex - r * 0.16, ey - r * 0.42), (cx + sx * ex + r * 0.14, ey - r * 0.36 - sx * r * 0.06)], 6)
        ell(d, cx, cy + r * 0.5, r * 0.14, r * 0.17, (90, 20, 25, 255), INK, 4)
        poly(d, [(cx + r * 0.86, cy - r * 0.35), (cx + r * 0.95, cy - r * 0.12), (cx + r * 0.77, cy - r * 0.12)], (150, 210, 255, 255), INK, 3)
    elif mood == "worried":
        for sx in (-1, 1):
            ell(d, cx + sx * ex, ey, r * 0.17, r * 0.13, (255, 255, 255, 255), INK, 4)
            ell(d, cx + sx * ex, ey + r * 0.02, r * 0.06, r * 0.07, INK, None)
            line(d, [(cx + sx * ex - r * 0.15 * sx, ey - r * 0.36), (cx + sx * ex + r * 0.16 * sx, ey - r * 0.26)], 6)
        line(d, [(cx - r * 0.18, cy + r * 0.52), (cx, cy + r * 0.46), (cx + r * 0.18, cy + r * 0.52)], 6)
    elif mood == "twin":
        for sx in (-1, 1):
            ell(d, cx + sx * ex, ey, r * 0.17, r * 0.16, (0, 0, 0, 255), None)
            ell(d, cx + sx * ex, ey, r * 0.05, r * 0.05, (255, 255, 255, 255), None)
        d.chord([(cx - r * 0.55) * S, (cy + r * 0.12) * S, (cx + r * 0.55) * S, (cy + r * 0.78) * S], 0, 180,
                fill=(250, 250, 240, 255), outline=INK, width=5 * S)
        for k in range(-3, 4):
            line(d, [(cx + k * r * 0.13, cy + r * 0.46), (cx + k * r * 0.13, cy + r * 0.7 - abs(k) * r * 0.05)], 3)
    else:
        for sx in (-1, 1):
            ell(d, cx + sx * ex, ey, r * 0.16, r * 0.12, (255, 255, 255, 255), INK, 4)
            ell(d, cx + sx * ex, ey + r * 0.03, r * 0.06, r * 0.07, INK, None)
            line(d, [(cx + sx * ex - r * 0.17, ey - r * 0.1), (cx + sx * ex + r * 0.17, ey - r * 0.1)], 5)
            line(d, [(cx + sx * ex - r * 0.15, ey - r * 0.32), (cx + sx * ex + r * 0.15, ey - r * 0.34)], 6)
        line(d, [(cx - r * 0.14, cy + r * 0.5), (cx + r * 0.14, cy + r * 0.5)], 6)


def hair_back(d, cx, hy, r, style, col):
    if style == "long":
        poly(d, [(cx - r * 1.08, hy - r * 0.3), (cx + r * 1.08, hy - r * 0.3), (cx + r * 1.15, hy + r * 1.55), (cx - r * 1.15, hy + r * 1.55)], col, INK, 5)
    elif style == "pony":
        poly(d, [(cx + r * 0.7, hy - r * 0.5), (cx + r * 1.3, hy - r * 0.1), (cx + r * 1.25, hy + r * 1.1), (cx + r * 0.95, hy + r * 0.2)], col, INK, 5)


def hair_front(d, cx, hy, r, style, col):
    if style == "messy":
        pts = [(-1.0, -0.13), (-1.07, -0.63), (-0.73, -1.0), (-0.27, -1.15), (0.27, -1.13), (0.77, -0.97), (1.07, -0.57),
               (1.0, -0.17), (0.7, -0.57), (0.4, -0.4), (0.13, -0.63), (-0.2, -0.41), (-0.5, -0.61), (-0.77, -0.37)]
    elif style == "side":
        pts = [(-1.0, -0.2), (-0.95, -0.75), (-0.5, -1.08), (0.2, -1.12), (0.8, -0.9), (1.02, -0.4), (1.0, -0.2),
               (0.6, -0.62), (-0.1, -0.7), (-0.6, -0.5)]
    else:  # long / pony: smooth top with bangs
        pts = [(-1.04, -0.05), (-0.98, -0.7), (-0.55, -1.08), (0.0, -1.15), (0.55, -1.08), (0.98, -0.7), (1.04, -0.05),
               (0.8, -0.45), (0.4, -0.55), (0.0, -0.45), (-0.4, -0.55), (-0.8, -0.45)]
    poly(d, [(cx + x * r, hy + y * r) for x, y in pts], col, INK, 5)


def person(kind, mood, pose, twin=False):
    k = KINDS[kind]
    tall = kind in ("man", "woman")
    W = 560
    H = 760 if pose == "sit_phone" else (1240 if tall else 1100)
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx, r, hy = W / 2, 150, 200
    hair_back(d, cx, hy, r, k["hair"], k["hcol"])
    body_bot = 620 if pose == "sit_phone" else (700 if tall else 610)
    leg_top, foot = (body_bot + 20, H - 40)
    if pose in ("walk", "run"):
        lift = 90 if pose == "walk" else 170
        line(d, [(cx - 40, leg_top), (cx - 70, foot), (cx - 110, foot + 18)], 11)
        knee = (cx + 95, leg_top + (foot - leg_top) * 0.5 - lift * 0.4)
        line(d, [(cx + 40, leg_top), knee, (cx + 70, foot - lift), (cx + 115, foot - lift + 14)], 11)
    elif pose != "sit_phone":
        line(d, [(cx - 40, leg_top), (cx - 55, foot), (cx - 95, foot + 18)], 11)
        line(d, [(cx + 40, leg_top), (cx + 55, foot), (cx + 95, foot + 18)], 11)
        if k["bottom"] == "shorts":
            poly(d, [(cx - 92, body_bot - 20), (cx + 92, body_bot - 20), (cx + 98, body_bot + 110), (cx + 8, body_bot + 110), (cx, body_bot + 70), (cx - 8, body_bot + 110), (cx - 98, body_bot + 110)], k["bcol"])
        elif k["bottom"] == "skirt":
            poly(d, [(cx - 92, body_bot - 20), (cx + 92, body_bot - 20), (cx + 135, body_bot + 150), (cx - 135, body_bot + 150)], k["bcol"])
        else:
            poly(d, [(cx - 92, body_bot - 20), (cx + 92, body_bot - 20), (cx + 70, foot - 30), (cx + 15, foot - 30), (cx, body_bot + 90), (cx - 15, foot - 30), (cx - 70, foot - 30)], k["bcol"])
    poly(d, [(cx - 95, hy + 135), (cx + 95, hy + 135), (cx + 112, body_bot), (cx - 112, body_bot)], k["shirt"])
    if k["tie"] and pose != "back":
        poly(d, [(cx - 18, hy + 140), (cx + 18, hy + 140), (cx + 26, hy + 330), (cx, hy + 370), (cx - 26, hy + 330)], (150, 95, 40, 255), INK, 4)
    if pose in ("phone", "sit_phone"):
        py = hy + 240
        line(d, [(cx - 82, hy + 180), (cx - 65, py + 20), (cx - 18, py + 50)], 12)
        line(d, [(cx + 82, hy + 180), (cx + 65, py + 20), (cx + 18, py + 50)], 12)
        poly(d, [(cx - 45, py - 10), (cx + 45, py - 10), (cx + 45, py + 105), (cx - 45, py + 105)], (20, 20, 26, 255), INK, 5)
        poly(d, [(cx - 36, py - 2), (cx + 36, py - 2), (cx + 36, py + 95), (cx - 36, py + 95)], (160, 210, 255, 255), None)
    elif pose in ("walk", "run"):
        sw = 1.0 if pose == "walk" else 1.6
        line(d, [(cx - 88, hy + 175), (cx - 150 - 40 * sw, hy + 240 - 60 * sw), (cx - 170 - 60 * sw, hy + 200 - 120 * sw)], 11)
        ell(d, cx - 170 - 60 * sw, hy + 190 - 120 * sw, 20, 20, SKIN, INK, 5)
        line(d, [(cx + 88, hy + 175), (cx + 140, hy + 270), (cx + 150 + 30 * sw, body_bot + 10 * sw)], 11)
        ell(d, cx + 150 + 30 * sw, body_bot + 20 * sw, 20, 20, SKIN, INK, 5)
    elif pose == "arms_up":
        for sx in (-1, 1):
            line(d, [(cx + sx * 88, hy + 175), (cx + sx * 200, hy + 110), (cx + sx * 215, hy + 10)], 11)
            ell(d, cx + sx * 215, hy, 20, 20, SKIN, INK, 5)
    else:
        for sx in (-1, 1):
            line(d, [(cx + sx * 88, hy + 175), (cx + sx * 150, hy + 230), (cx + sx * 160, body_bot - 40)], 11)
            ell(d, cx + sx * 160, body_bot - 30, 20, 20, SKIN, INK, 5)
    if pose == "back":   # seen from behind: the head is all hair
        ell(d, cx, hy, r, r * 0.98, k["hcol"], INK, 7)
        if k["hair"] in ("long", "pony"):
            hair_back(d, cx, hy, r, "long", k["hcol"])
        return im
    ell(d, cx, hy, r, r * 0.98, (214, 216, 212, 255) if twin else SKIN, INK, 7)
    hair_front(d, cx, hy, r, k["hair"], k["hcol"])
    face(d, cx, hy + 15, r, "twin" if twin else mood)
    return im


def thing():
    W, H = 640, 1900
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx, hy, hr = W / 2, 230, 150
    line(d, [(cx - 45, 1050), (cx - 70, 1840), (cx - 110, 1860)], 12)
    line(d, [(cx + 45, 1050), (cx + 70, 1840), (cx + 110, 1860)], 12)
    for sx in (-1, 1):
        line(d, [(cx + sx * 95, hy + 210), (cx + sx * 175, 760), (cx + sx * 190, 1320), (cx + sx * 230, 1400)], 11)
        for k in range(3):
            line(d, [(cx + sx * 230, 1400), (cx + sx * (240 + k * 12), 1470 + k * 10)], 5)
    poly(d, [(cx - 100, hy + 160), (cx + 100, hy + 160), (cx + 150, 1080), (cx - 150, 1080)], (196, 92, 140, 255))
    poly(d, [(cx - 170, hy - 60), (cx + 170, hy - 60), (cx + 190, hy + 360), (cx + 120, hy + 400), (cx - 120, hy + 400), (cx - 190, hy + 360)], (14, 12, 14, 255), None)
    ell(d, cx, hy, hr, hr, (214, 216, 212, 255), INK, 7)
    poly(d, [(cx - 160, hy + 10), (cx - 150, hy - 110), (cx, hy - 165), (cx + 150, hy - 110), (cx + 160, hy + 10), (cx + 100, hy - 60), (cx - 100, hy - 60)], (14, 12, 14, 255), None)
    for sx in (-1, 1):
        ell(d, cx + sx * 55, hy + 5, 38, 44, (0, 0, 0, 255), None)
        ell(d, cx + sx * 55, hy + 5, 13, 15, (255, 255, 255, 255), None)
    d.chord([(cx - 105) * S, (hy + 20) * S, (cx + 105) * S, (hy + 125) * S], 0, 180, fill=(250, 250, 240, 255), outline=INK, width=6 * S)
    for k in range(-4, 5):
        line(d, [(cx + k * 21, hy + 74), (cx + k * 21, hy + 112 - abs(k) * 6)], 3)
    return im


def shadow():
    W, H = 700, 2000
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx, hy = W / 2, 260
    sil = (8, 8, 10, 255)
    poly(d, [(cx - 150, hy + 150), (cx + 150, hy + 150), (cx + 230, 1900), (cx - 230, 1900)], sil, None)
    for sx in (-1, 1):
        line(d, [(cx + sx * 140, hy + 190), (cx + sx * 230, 900), (cx + sx * 250, 1500)], 26, sil)
    ell(d, cx, hy, 170, 190, sil, None)
    d.pieslice([(cx - 230) * S, (hy - 260) * S, (cx + 230) * S, (hy + 120) * S], 180, 360, fill=sil)   # hat brim/top
    for sx in (-1, 1):
        ell(d, cx + sx * 60, hy + 20, 22, 14, (255, 255, 255, 255), None)
    return im


def doll():
    W, H = 600, 900
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx, hy, r = W / 2, 280, 210
    poly(d, [(cx - 110, hy + 170), (cx + 110, hy + 170), (cx + 200, 780), (cx - 200, 780)], (170, 40, 50, 255))
    poly(d, [(cx - 200, 780), (cx + 200, 780), (cx + 190, 810), (cx - 190, 810)], (245, 240, 230, 255))
    for sx in (-1, 1):
        line(d, [(cx + sx * 70, 810), (cx + sx * 75, 880)], 12)
        line(d, [(cx + sx * 100, hy + 220), (cx + sx * 190, hy + 400)], 11)
    poly(d, [(cx - r * 1.05, hy - r * 0.2), (cx + r * 1.05, hy - r * 0.2), (cx + r * 1.1, hy + r * 1.1), (cx - r * 1.1, hy + r * 1.1)], (240, 200, 80, 255), INK, 5)
    ell(d, cx, hy, r, r, (236, 232, 226, 255), INK, 7)
    poly(d, [(cx - r, hy - r * 0.1), (cx - r * 0.9, hy - r * 0.8), (cx, hy - r * 1.1), (cx + r * 0.9, hy - r * 0.8), (cx + r, hy - r * 0.1), (cx + r * 0.5, hy - r * 0.55), (cx - r * 0.5, hy - r * 0.55)], (240, 200, 80, 255), INK, 5)
    for sx in (-1, 1):
        ell(d, cx + sx * 75, hy + 10, 42, 42, (10, 10, 12, 255), INK, 4)
        line(d, [(cx + sx * 95, hy - 5), (cx + sx * 60, hy + 30)], 6, (230, 230, 230, 255))
        line(d, [(cx + sx * 60, hy - 5), (cx + sx * 95, hy + 30)], 6, (230, 230, 230, 255))
        ell(d, cx + sx * 125, hy + 85, 28, 16, (240, 150, 160, 255), None)
    line(d, [(cx - 70, hy + 120), (cx + 70, hy + 120)], 6, (120, 20, 30, 255))
    for k in range(-3, 4):
        line(d, [(cx + k * 20, hy + 108), (cx + k * 20, hy + 132)], 3, (120, 20, 30, 255))
    return im


def eyes():
    W, H = 400, 160
    im = canvas(W, H); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        ell(d, W / 2 + sx * 95, H / 2, 48, 26, (255, 255, 255, 255), None)
        ell(d, W / 2 + sx * 95, H / 2, 12, 20, (200, 20, 20, 255), None)
    return im


def granny():
    """Grandma for the 'Grandma's Rules' series: grey bun, glasses, cardigan; creepy black eyes and a long grin."""
    W, H = 600, 1150
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx, hy, r = W / 2, 210, 140
    for sx in (-1, 1):
        line(d, [(cx + sx * 40, 760), (cx + sx * 50, 1100), (cx + sx * 90, 1115)], 11)
    poly(d, [(cx - 110, 640), (cx + 110, 640), (cx + 150, 900), (cx - 150, 900)], (90, 70, 95, 255))
    poly(d, [(cx - 100, hy + 125), (cx + 100, hy + 125), (cx + 125, 680), (cx - 125, 680)], (150, 60, 55, 255))
    for k in range(4):
        ell(d, cx, hy + 190 + k * 110, 9, 9, (240, 220, 170, 255), INK, 3)
    for sx in (-1, 1):
        line(d, [(cx + sx * 92, hy + 165), (cx + sx * 170, hy + 330), (cx + sx * 185, 720)], 11)
        for k in range(3):
            line(d, [(cx + sx * 185, 720), (cx + sx * (192 + k * 10), 790 + k * 6)], 5)
    ell(d, cx, hy - r * 1.0, 72, 60, (205, 205, 210, 255), INK, 6)
    ell(d, cx, hy, r, r * 0.98, (214, 216, 212, 255), INK, 7)
    poly(d, [(cx - r * 1.02, hy - 10), (cx - r * 0.9, hy - r * 0.72), (cx, hy - r * 1.0), (cx + r * 0.9, hy - r * 0.72), (cx + r * 1.02, hy - 10),
             (cx + r * 0.55, hy - r * 0.5), (cx - r * 0.55, hy - r * 0.5)], (205, 205, 210, 255), INK, 5)
    for sx in (-1, 1):
        ell(d, cx + sx * 52, hy + 5, 40, 34, (20, 20, 22, 255), INK, 5)
        ell(d, cx + sx * 52, hy + 5, 9, 10, (255, 255, 255, 255), None)
    line(d, [(cx - 12, hy + 5), (cx + 12, hy + 5)], 5)
    d.chord([(cx - 110) * S, (hy + 30) * S, (cx + 110) * S, (hy + 115) * S], 0, 180, fill=(250, 250, 240, 255), outline=INK, width=6 * S)
    for k in range(-4, 5):
        line(d, [(cx + k * 22, hy + 74), (cx + k * 22, hy + 104 - abs(k) * 5)], 3)
    return im


def smiler():
    """Only a pale face with a huge grin and two long hands, floating in the dark."""
    W, H = 700, 760
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx, hy = W / 2, 300
    ell(d, cx, hy, 190, 230, (238, 236, 228, 255), INK, 7)
    for sx in (-1, 1):
        ell(d, cx + sx * 72, hy - 50, 30, 44, (5, 5, 6, 255), None)
        ell(d, cx + sx * 72, hy - 44, 7, 9, (255, 255, 255, 255), None)
    d.chord([(cx - 150) * S, (hy - 10) * S, (cx + 150) * S, (hy + 170) * S], 0, 180, fill=(250, 250, 240, 255), outline=INK, width=7 * S)
    for k in range(-6, 7):
        line(d, [(cx + k * 22, hy + 80), (cx + k * 22, hy + 160 - abs(k) * 9)], 3)
    for sx in (-1, 1):
        bx = cx + sx * 250
        for k in range(4):
            line(d, [(bx, 640), (bx + sx * (k - 1.5) * 22, 540 - abs(k - 1.5) * 10)], 9, (230, 228, 220, 255))
        ell(d, bx, 660, 46, 40, (230, 228, 220, 255), INK, 5)
    return im


def crawler():
    """Pale, thin figure crawling on all fours with long limbs and a turned-up head."""
    W, H = 1300, 700
    im = canvas(W, H); d = ImageDraw.Draw(im)
    pale, gy = (222, 224, 218, 255), 660
    line(d, [(330, 330), (900, 360)], 30, pale)
    line(d, [(330, 330), (900, 360)], 4)
    for x0, y0, kx, ky, fx in ((360, 340, 240, 180, 200), (420, 345, 560, 160, 470), (860, 360, 760, 170, 700), (900, 365, 1080, 190, 1130)):
        line(d, [(x0, y0), (kx, ky), (fx, gy)], 11)
        for k in range(3):
            line(d, [(fx, gy), (fx + (k - 1) * 22, gy + 18)], 5)
    for k in range(6):
        line(d, [(150 + k * 40, 200), (120 + k * 50, 430 + (k % 2) * 40)], 7, (14, 12, 14, 255))
    ell(d, 250, 270, 120, 115, pale, INK, 7)
    poly(d, [(140, 230), (170, 130), (250, 100), (330, 130), (365, 230), (320, 175), (190, 180)], (14, 12, 14, 255), None)
    for sx in (-1, 1):
        ell(d, 250 + sx * 42, 265, 22, 28, (0, 0, 0, 255), None)
        ell(d, 250 + sx * 42, 265, 7, 8, (255, 255, 255, 255), None)
    d.chord([170 * S, 280 * S, 330 * S, 360 * S], 0, 180, fill=(250, 250, 240, 255), outline=INK, width=5 * S)
    return im


for kind in KINDS:
    for pose in ("stand", "arms_up", "phone", "sit_phone", "walk", "run"):
        for mood in ("neutral", "worried", "scared"):
            done(person(kind, mood, pose), f"{kind}_{pose}_{mood}")
    for mood in ("neutral", "worried", "scared"):
        done(person(kind, mood, "back"), f"{kind}_back_{mood}")
    done(person(kind, "neutral", "stand", twin=True), f"twin_{kind}")
done(thing(), "thing")
done(shadow(), "shadow")
done(doll(), "doll")
done(eyes(), "eyes")
done(granny(), "granny")
done(smiler(), "smiler")
done(crawler(), "crawler")
print("art ok", len(os.listdir(OUT)), "files")
