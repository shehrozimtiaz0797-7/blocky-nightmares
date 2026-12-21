"""2D stickman art for Blocky Nightmares (original characters), drawn with Pillow.
python blocky/stickart.py out/art   -> transparent PNGs used as cut-outs inside the 3D sets.
Style: big round white head with a dark outline, small body, long thin legs.
"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else "art"
os.makedirs(OUT, exist_ok=True)
INK = (38, 28, 30, 255)
SKIN = (250, 246, 240, 255)
S = 2   # supersample


def canvas(w, h):
    return Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))


def done(im, name):
    w, h = im.size
    im = im.resize((w // S, h // S), Image.LANCZOS)
    im.save(f"{OUT}/{name}.png")


def line(d, pts, w, col=INK):
    pts = [(x * S, y * S) for x, y in pts]
    d.line(pts, fill=col, width=int(w * S), joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = w * S / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def ell(d, cx, cy, rx, ry, fill, outline=INK, ow=6):
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill, outline=outline, width=int(ow * S))


def poly(d, pts, fill, outline=INK, ow=6):
    p = [(x * S, y * S) for x, y in pts]
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=int(ow * S), joint="curve")


def face(d, cx, cy, r, mood, eye_col=INK):
    ex = r * 0.36
    ey = cy - r * 0.05
    if mood == "scared":
        for sx in (-1, 1):
            ell(d, cx + sx * ex, ey, r * 0.2, r * 0.24, (255, 255, 255, 255), INK, 4)
            ell(d, cx + sx * ex, ey + r * 0.03, r * 0.07, r * 0.08, INK, None, 0)
            line(d, [(cx + sx * ex - r * 0.16, ey - r * 0.42 + (0 if sx < 0 else 0)), (cx + sx * ex + r * 0.14, ey - r * 0.36 - sx * r * 0.06)], 6)
        ell(d, cx, cy + r * 0.5, r * 0.14, r * 0.17, (90, 20, 25, 255), INK, 4)
        # sweat drop
        poly(d, [(cx + r * 0.86, cy - r * 0.35), (cx + r * 0.95, cy - r * 0.12), (cx + r * 0.77, cy - r * 0.12)], (150, 210, 255, 255), INK, 3)
    elif mood == "worried":
        for sx in (-1, 1):
            ell(d, cx + sx * ex, ey, r * 0.17, r * 0.13, (255, 255, 255, 255), INK, 4)
            ell(d, cx + sx * ex, ey + r * 0.02, r * 0.06, r * 0.07, INK, None, 0)
            line(d, [(cx + sx * ex - r * 0.15 * sx, ey - r * 0.3 - r * 0.06), (cx + sx * ex + r * 0.16 * sx, ey - r * 0.3 + r * 0.04)], 6)
        line(d, [(cx - r * 0.18, cy + r * 0.52), (cx, cy + r * 0.46), (cx + r * 0.18, cy + r * 0.52)], 6)
    else:  # neutral, half-lidded "deadpan" look
        for sx in (-1, 1):
            ell(d, cx + sx * ex, ey, r * 0.16, r * 0.12, (255, 255, 255, 255), INK, 4)
            ell(d, cx + sx * ex, ey + r * 0.03, r * 0.06, r * 0.07, eye_col, None, 0)
            line(d, [(cx + sx * ex - r * 0.17, ey - r * 0.1), (cx + sx * ex + r * 0.17, ey - r * 0.1)], 5)
            line(d, [(cx + sx * ex - r * 0.15, ey - r * 0.32), (cx + sx * ex + r * 0.15, ey - r * 0.34)], 6)
        line(d, [(cx - r * 0.14, cy + r * 0.5), (cx + r * 0.14, cy + r * 0.5)], 6)


def kid(mood, pose):
    """Kid in a dark-green hoodie with messy black hair. pose: stand | arms_up | sit_phone"""
    W, H = 520, 1100
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx = W / 2
    head_r = 150
    hy = 190
    if pose == "sit_phone":
        H2 = 760
        im = canvas(W, H2); d = ImageDraw.Draw(im)
        hy = 200
        # body (hoodie) and blanket hides legs
        poly(d, [(cx - 95, hy + 135), (cx + 95, hy + 135), (cx + 120, 620), (cx - 120, 620)], (40, 95, 70, 255))
        # arms forward holding the phone
        line(d, [(cx - 80, hy + 190), (cx - 60, 430), (cx - 15, 470)], 12)
        line(d, [(cx + 80, hy + 190), (cx + 60, 430), (cx + 15, 470)], 12)
        poly(d, [(cx - 45, 405), (cx + 45, 405), (cx + 45, 520), (cx - 45, 520)], (20, 20, 26, 255), INK, 5)
        poly(d, [(cx - 36, 413), (cx + 36, 413), (cx + 36, 510), (cx - 36, 510)], (160, 210, 255, 255), None, 0)
    else:
        # legs
        line(d, [(cx - 40, 640), (cx - 55, 1010), (cx - 95, 1030)], 11)
        line(d, [(cx + 40, 640), (cx + 55, 1010), (cx + 95, 1030)], 11)
        # shorts
        poly(d, [(cx - 92, 590), (cx + 92, 590), (cx + 98, 720), (cx + 8, 720), (cx, 680), (cx - 8, 720), (cx - 98, 720)], (60, 62, 72, 255))
        # hoodie
        poly(d, [(cx - 95, hy + 135), (cx + 95, hy + 135), (cx + 108, 610), (cx - 108, 610)], (40, 95, 70, 255))
        line(d, [(cx - 30, hy + 150), (cx - 22, hy + 230)], 4, (230, 230, 230, 255))
        line(d, [(cx + 30, hy + 150), (cx + 22, hy + 230)], 4, (230, 230, 230, 255))
        if pose == "arms_up":
            line(d, [(cx - 88, hy + 175), (cx - 200, hy + 110), (cx - 215, hy + 10)], 11)
            line(d, [(cx + 88, hy + 175), (cx + 200, hy + 110), (cx + 215, hy + 10)], 11)
            ell(d, cx - 215, hy, 20, 20, SKIN, INK, 5); ell(d, cx + 215, hy, 20, 20, SKIN, INK, 5)
        else:
            line(d, [(cx - 88, hy + 175), (cx - 150, 430), (cx - 160, 560)], 11)
            line(d, [(cx + 88, hy + 175), (cx + 150, 430), (cx + 160, 560)], 11)
            ell(d, cx - 160, 570, 20, 20, SKIN, INK, 5); ell(d, cx + 160, 570, 20, 20, SKIN, INK, 5)
    # head + messy hair
    ell(d, cx, hy, head_r, head_r * 0.98, SKIN, INK, 7)
    poly(d, [(cx - 150, hy - 20), (cx - 160, hy - 95), (cx - 110, hy - 150), (cx - 40, hy - 172), (cx + 40, hy - 170),
             (cx + 115, hy - 145), (cx + 160, hy - 85), (cx + 150, hy - 25), (cx + 105, hy - 85), (cx + 60, hy - 60),
             (cx + 20, hy - 95), (cx - 30, hy - 62), (cx - 75, hy - 92), (cx - 115, hy - 55)], (30, 24, 24, 255), INK, 5)
    face(d, cx, hy + 15, head_r, mood)
    return im


def thing(grin=True):
    """The tall thing: impossibly long limbs, pink dress, long black hair, glowing eyes, too-wide grin."""
    W, H = 640, 1900
    im = canvas(W, H); d = ImageDraw.Draw(im)
    cx = W / 2
    hy = 230
    hr = 150
    # long legs and long arms
    line(d, [(cx - 45, 1050), (cx - 70, 1840), (cx - 110, 1860)], 12)
    line(d, [(cx + 45, 1050), (cx + 70, 1840), (cx + 110, 1860)], 12)
    line(d, [(cx - 95, hy + 210), (cx - 175, 760), (cx - 190, 1320), (cx - 230, 1400)], 11)
    line(d, [(cx + 95, hy + 210), (cx + 175, 760), (cx + 190, 1320), (cx + 230, 1400)], 11)
    for sx in (-1, 1):   # long fingers
        for k in range(3):
            line(d, [(cx + sx * 230, 1400), (cx + sx * (240 + k * 12), 1470 + k * 10)], 5)
    # pink dress
    poly(d, [(cx - 100, hy + 160), (cx + 100, hy + 160), (cx + 150, 1080), (cx - 150, 1080)], (196, 92, 140, 255))
    # long black hair behind the head
    poly(d, [(cx - 170, hy - 60), (cx + 170, hy - 60), (cx + 190, hy + 360), (cx + 120, hy + 400), (cx - 120, hy + 400), (cx - 190, hy + 360)], (14, 12, 14, 255), None, 0)
    ell(d, cx, hy, hr, hr, (214, 216, 212, 255), INK, 7)
    poly(d, [(cx - 160, hy + 10), (cx - 150, hy - 110), (cx, hy - 165), (cx + 150, hy - 110), (cx + 160, hy + 10), (cx + 100, hy - 60), (cx - 100, hy - 60)], (14, 12, 14, 255), None, 0)
    # empty black eyes (glow added in 3D) + grin
    for sx in (-1, 1):
        ell(d, cx + sx * 55, hy + 5, 38, 44, (0, 0, 0, 255), None, 0)
        ell(d, cx + sx * 55, hy + 5, 13, 15, (255, 255, 255, 255), None, 0)
    if grin:
        d.chord([(cx - 105) * S, (hy + 20) * S, (cx + 105) * S, (hy + 125) * S], 0, 180, fill=(250, 250, 240, 255), outline=INK, width=6 * S)
        for k in range(-4, 5):
            x = cx + k * 21
            line(d, [(x, hy + 74), (x, hy + 112 - abs(k) * 6)], 3)
    return im


done(kid("neutral", "sit_phone"), "kid_sit")
done(kid("scared", "sit_phone"), "kid_sit_scared")
done(kid("scared", "arms_up"), "kid_scared_up")
done(kid("worried", "stand"), "kid_worried")
done(thing(), "thing")
print("art ok", sorted(os.listdir(OUT)))
