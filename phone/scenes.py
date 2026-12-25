"""Drawn places for the phone stories (Would You Survive?). Everything here is our own drawing, made with cairo.
Each place has a still part (drawn once) and a moving part. Options come from the story shot, see catalog.py."""
import math
import cairocffi as C
W, H = 1080, 1920
F = "Poppins"
_still = {}


def surf(w=W, h=H):
    s = C.ImageSurface(C.FORMAT_ARGB32, w, h); return s, C.Context(s)


def ease(x):
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3


def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()


def font(c, s, b=True):
    c.select_font_face(F, C.FONT_SLANT_NORMAL, C.FONT_WEIGHT_BOLD if b else C.FONT_WEIGHT_NORMAL); c.set_font_size(s)


def text(c, x, y, s, size, col, b=True, al="l"):
    font(c, size, b); w = c.text_extents(s)[4]
    c.move_to(x - (w if al == "r" else w/2 if al == "c" else 0), y); c.set_source_rgba(*col); c.show_text(s); c.new_path(); return w


def lin(c, x0, y0, x1, y1, *st):
    g = C.LinearGradient(x0, y0, x1, y1)
    for o, *k in st: g.add_color_stop_rgba(o, *k)
    c.set_source(g)


def glow(c, x, y, r, col, a):
    g = C.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0); c.set_source(g); c.paint()


def box(c, x, y, w, h, col, r=0):
    c.set_source_rgba(*(col if len(col) == 4 else (*col, 1)))
    rr(c, x, y, w, h, r) if r else c.rectangle(x, y, w, h)
    c.fill()


def poly(c, pts, col=None):
    if col: c.set_source_rgba(*(col if len(col) == 4 else (*col, 1)))
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path(); c.fill()


def eyes(c, x, y, gap, r, t):
    if (t % 2.7) < .12: return
    for sx in (-1, 1):
        c.set_source_rgba(1, .95, .85, .95); c.save(); c.translate(x + sx*gap, y); c.scale(1, .6); c.arc(0, 0, r, 0, 7); c.restore(); c.fill()
        c.set_source_rgb(0, 0, 0); c.arc(x + sx*gap, y, r*.32, 0, 7); c.fill()


def person(c, x, foot, h, t, col=(.012, .012, .02), eye=True, lean=0):
    """a tall dark shape, too thin, arms too long"""
    c.save(); c.translate(x, foot); c.scale(h/1000, h/1000); c.rotate(lean + .01*math.sin(t*1.3)); c.set_source_rgb(*col)
    c.save(); c.translate(0, -905); c.scale(.8, 1); c.arc(0, 0, 92, 0, 7); c.restore(); c.fill()
    c.move_to(-30, -840); c.curve_to(-60, -790, -165, -800, -170, -700); c.line_to(-185, -250); c.line_to(-150, -230); c.line_to(-118, -640)
    c.line_to(-105, -400); c.line_to(-95, 0); c.line_to(-20, 0); c.line_to(0, -380); c.line_to(20, 0); c.line_to(95, 0); c.line_to(105, -400); c.line_to(118, -640)
    c.line_to(150, -230); c.line_to(185, -250); c.line_to(170, -700); c.curve_to(165, -800, 60, -790, 30, -840); c.close_path(); c.fill()
    if eye: eyes(c, 0, -915, 32, 15, t)
    c.restore()


def wall(c, floor, a=(.05, .09, .13), b=(.09, .13, .17), stripe=True):
    lin(c, 0, 0, 0, H, (0, *a, 1), (1, *b, 1)); c.paint()
    if stripe:
        for x in range(0, W, 90): box(c, x, 0, 36, floor, (b[0]+.04, b[1]+.07, b[2]+.08, .25))
    lin(c, 0, floor, 0, H, (0, .10, .07, .06, 1), (1, .03, .02, .02, 1)); c.rectangle(0, floor, W, H); c.fill()
    for i in range(-8, 18):
        c.set_source_rgba(0, 0, 0, .35); c.set_line_width(4); c.move_to(W/2+(i*90-405)*.7, floor); c.line_to(W/2+(i*90-405)*2.2, H); c.stroke()
    box(c, 0, floor-44, W, 44, (.10, .14, .17))


def night(c, x, y, w, h, moon=True):
    lin(c, 0, y, 0, y+h, (0, .10, .20, .34, 1), (1, .22, .36, .46, 1)); c.rectangle(x, y, w, h); c.fill()
    if moon: c.set_source_rgb(.86, .9, .86); c.arc(x+w*.73, y+h*.2, w*.12, 0, 7); c.fill()
    for i in range(5): poly(c, [(x+w*(.02+.2*i), y+h), (x+w*(.1+.2*i), y+h*(.68-.12*(i % 2))), (x+w*(.18+.2*i), y+h)], (.03, .06, .09))


def door_leaf(c, x, y, w, h, tone=1.0):
    lin(c, x, 0, x+w, 0, (0, .30*tone, .22*tone, .17*tone, 1), (1, .20*tone, .14*tone, .11*tone, 1)); c.rectangle(x, y, w, h); c.fill()
    for px, py, ph in ((.1, .065, .37), (.54, .065, .37), (.1, .5, .42), (.54, .5, .42)):
        box(c, x+w*px, y+h*py, w*.36, h*ph, (0, 0, 0, .4)); box(c, x+w*px+10, y+h*py+12, w*.36-16, h*ph-18, (.25*tone, .18*tone, .14*tone))


# ---------------------------------------------------------------- still parts
def s_bedroom(c, o):
    wall(c, 1080); box(c, 590, 170, 400, 560, (.16, .2, .23)); night(c, 615, 195, 350, 510)
    box(c, 782, 195, 16, 510, (.16, .2, .23)); box(c, 615, 440, 350, 16, (.16, .2, .23))
    for x in (545, 945): lin(c, x, 0, x+95, 0, (0, .25, .07, .09, 1), (.5, .36, .10, .12, 1), (1, .2, .05, .07, 1)); c.rectangle(x, 130, 95, 680); c.fill()
    box(c, -60, 720, 560, 560, (.17, .10, .08), 30); box(c, 60, 960, 360, 150, (.55, .6, .64), 60)
    lin(c, 0, 1060, 0, 1560, (0, .17, .28, .36, 1), (1, .05, .09, .13, 1)); rr(c, -80, 1070, 900, 600, 70); c.fill()
    for k in range(5): c.set_source_rgba(.03, .06, .09, .5); c.set_line_width(7); c.move_to(80+k*150, 1120); c.curve_to(60+k*160, 1300, 150+k*150, 1400, 90+k*170, 1600); c.stroke()
    box(c, 800, 1180, 250, 420, (.2, .12, .09), 14); box(c, 780, 1160, 290, 36, (.27, .17, .12), 10)
    box(c, 820, 1050, 210, 112, (.04, .04, .05), 18); text(c, 925, 1126, o.get("clock", "11:58"), 62, (1, .22, .2, 1), al="c")


def s_door(c, o):
    wall(c, 1330); box(c, 220, 240, 640, 1092, (.19, .15, .13)); door_leaf(c, 262, 284, 556, 1036)


def s_handle(c, o):
    lin(c, 0, 0, W, 0, (0, .28, .20, .155, 1), (1, .17, .12, .09, 1)); c.paint()
    for i in range(70):
        x = (i*197) % W; c.set_source_rgba(.08, .05, .03, .25); c.set_line_width(2+i % 5); c.move_to(x, 0); c.curve_to(x+20, 600, x-20, 1300, x+8, H); c.stroke()
    box(c, 0, 0, 150, H, (0, 0, 0, .45)); lin(c, 470, 0, 650, 0, (0, .62, .5, .28, 1), (1, .3, .23, .12, 1)); rr(c, 470, 560, 180, 620, 50); c.fill()
    c.set_source_rgb(.05, .03, .02); c.arc(560, 1050, 24, 0, 7); c.fill(); c.rectangle(549, 1050, 22, 70); c.fill()


def s_window(c, o):
    wall(c, 1500, (.07, .07, .10), (.10, .10, .14)); box(c, 170, 210, 740, 1060, (.2, .22, .26)); night(c, 205, 245, 670, 990)
    lin(c, 0, 1050, 0, 1235, (0, .07, .13, .15, 1), (1, .03, .06, .07, 1)); c.rectangle(205, 1060, 670, 175); c.fill()


def window_front(c, o):
    box(c, 526, 245, 28, 990, (.2, .22, .26)); box(c, 205, 690, 670, 26, (.2, .22, .26)); box(c, 130, 1262, 820, 50, (.27, .29, .33), 8)
    for x in (60, 860):
        for k in range(4): lin(c, x+k*42, 0, x+k*42+42, 0, (0, .16, .20, .27, 1), (.5, .24, .29, .38, 1), (1, .12, .15, .21, 1)); c.rectangle(x+k*42, 150, 43, 1260); c.fill()


def pr(x, y, z): return 540+620*x/z, 740+760*y/z


def corridor(c, wallc, floorc, ceil, ends=9.0):
    q = [pr(-1, -1, 1), pr(-1, -1, ends), pr(-1, 1, ends), pr(-1, 1, 1)]
    X0, Y0 = pr(-1, -1, ends); X1, Y1 = pr(1, 1, ends)
    c.set_source_rgb(0, 0, 0); c.paint()
    lin(c, 0, 0, X0, 0, (0, *wallc, 1), (1, *(v*.35 for v in wallc), 1)); c.move_to(*q[0]); [c.line_to(*p) for p in q[1:]]; c.fill()
    lin(c, W, 0, X1, 0, (0, *wallc, 1), (1, *(v*.35 for v in wallc), 1)); c.move_to(*pr(1, -1, 1)); [c.line_to(*pr(1, y, z)) for y, z in ((-1, ends), (1, ends), (1, 1))]; c.fill()
    lin(c, 0, H, 0, Y1, (0, *floorc, 1), (1, *(v*.3 for v in floorc), 1)); c.move_to(*pr(-1, 1, .6)); [c.line_to(*pr(x, 1, z)) for x, z in ((-1, ends), (1, ends), (1, .6))]; c.fill()
    lin(c, 0, 0, 0, Y0, (0, *ceil, 1), (1, *(v*.3 for v in ceil), 1)); c.move_to(*pr(-1, -1, .6)); [c.line_to(*pr(x, -1, z)) for x, z in ((-1, ends), (1, ends), (1, .6))]; c.fill()
    box(c, X0, Y0, X1-X0, Y1-Y0, tuple(v*.3 for v in wallc))
    for z in (1.4, 1.9, 2.6, 3.6, 5.2, 7.4):
        c.set_source_rgba(0, 0, 0, .25); c.set_line_width(6/z); c.move_to(*pr(-1, 1, z)); c.line_to(*pr(1, 1, z)); c.stroke()


def s_hallway(c, o):
    corridor(c, (.17, .16, .20), (.20, .11, .09), (.09, .09, .12))
    for s in (-1, 1):
        for z0, z1 in ((1.35, 1.9), (2.5, 3.5), (4.6, 6.2)):
            poly(c, [pr(s, -.55, z0), pr(s, -.55, z1), pr(s, 1, z1), pr(s, 1, z0)], (.10/z0**.4, .07/z0**.4, .06/z0**.4))
            poly(c, [pr(s*.995, -.48, z0+.06), pr(s*.995, -.48, z1-.08), pr(s*.995, .98, z1-.08), pr(s*.995, .98, z0+.06)], (.27/z0**.6, .19/z0**.6, .15/z0**.6))


def s_school(c, o):
    corridor(c, (.22, .27, .27), (.23, .25, .26), (.16, .18, .19))
    for s in (-1, 1):
        for i in range(16):
            z0 = 1.15*1.13**i; z1 = z0*1.12; k = 1/z0**.55; col = (.12*k, .30*k, .38*k) if s < 0 else (.12*k, .27*k, .34*k)
            poly(c, [pr(s, -.42, z0), pr(s, -.42, z1), pr(s, .95, z1), pr(s, .95, z0)], col)
            for yy in (-.3, -.25, -.2): poly(c, [pr(s*.995, yy, z0*1.02), pr(s*.995, yy, z1*.98), pr(s*.995, yy+.02, z1*.98), pr(s*.995, yy+.02, z0*1.02)], (0, 0, 0, .55))


def s_stairs(c, o):
    lin(c, 0, 0, 0, H, (0, .13, .12, .16, 1), (1, .05, .05, .07, 1)); c.paint(); box(c, 310, 330, 460, 420, (.02, .02, .03))
    n = 11
    for i in range(n):
        k = i/(n-1); y = 730+(1-(1-k)**.6)*1150 if False else 740+1180*k**1.35; w = 460+620*k**1.2; y2 = 740+1180*((i+1)/(n-1))**1.35; b = .10+.20*k
        lin(c, 0, y, 0, y2, (0, b*1.25, b*.85, b*.65, 1), (.35, b*.9, b*.6, b*.45, 1), (.36, b*.45, b*.3, b*.22, 1), (1, b*.35, b*.22, b*.16, 1)); c.rectangle(540-w/2, y, w, y2-y+2); c.fill()
    for s in (-1, 1):
        c.set_source_rgb(.30, .20, .15); c.set_line_width(34); c.move_to(540+s*230, 560); c.line_to(540+s*560, 1330); c.stroke()
        for i in range(7):
            k = i/6; c.set_line_width(8+14*k); c.set_source_rgb(.20+.05*k, .14, .10); c.move_to(540+s*(232+300*k), 570+690*k); c.line_to(540+s*(232+300*k), 750+900*k); c.stroke()


def s_kitchen(c, o):
    wall(c, 1290, (.08, .10, .09), (.12, .14, .12), False)
    for r in range(8):
        for q in range(10): box(c, q*112+(56 if r % 2 else 0)-50, 560+r*44, 106, 38, (.17, .21, .19))
    for x in (30, 250): box(c, x, 170, 205, 340, (.20, .25, .22), 8); box(c, x+165, 430, 14, 54, (.6, .55, .4), 6)
    box(c, 0, 910, 500, 44, (.42, .36, .28)); box(c, 0, 954, 490, 380, (.17, .22, .19))
    for x in (30, 250): box(c, x, 990, 200, 310, (.21, .27, .23), 8)
    box(c, 130, 780, 120, 130, (.35, .37, .39), 20); c.set_source_rgb(.35, .37, .39); c.set_line_width(14); c.arc(265, 840, 34, -1.5, 1.5); c.stroke()
    box(c, 620, 230, 400, 1070, (.15, .13, .12)); box(c, 650, 262, 340, 1036, (0, 0, 0))


def s_livingroom(c, o):
    wall(c, 1230, (.07, .06, .10), (.11, .09, .14)); box(c, 250, 900, 580, 160, (.13, .09, .08), 12); box(c, 290, 1060, 40, 170, (.10, .07, .06)); box(c, 750, 1060, 40, 170, (.10, .07, .06))
    box(c, 215, 480, 650, 420, (.03, .03, .035), 24)
    box(c, 60, 330, 120, 160, (.25, .2, .14)); box(c, 74, 344, 92, 132, (.1, .12, .15))
    box(c, 900, 330, 120, 160, (.25, .2, .14)); box(c, 914, 344, 92, 132, (.1, .12, .15))


def s_peephole(c, o):
    corridor(c, (.24, .21, .17), (.22, .16, .12), (.16, .14, .12), 6)


def s_underbed(c, o):
    c.set_source_rgb(.02, .02, .03); c.paint(); lin(c, 0, 620, 0, 1010, (0, .10, .12, .17, 1), (1, .15, .17, .22, 1)); c.rectangle(0, 620, W, 400); c.fill()
    box(c, 0, 950, W, 46, (.18, .20, .25)); door_leaf(c, 640, 620, 330, 376, .6)
    lin(c, 0, 996, 0, 1500, (0, .22, .15, .12, 1), (1, .05, .035, .03, 1)); c.rectangle(0, 996, W, 924); c.fill()
    for i in range(-7, 18): c.set_source_rgba(0, 0, 0, .35); c.set_line_width(4); c.move_to(540+(i*90-450)*.8, 996); c.line_to(540+(i*90-450)*3, H); c.stroke()


def underbed_front(c, o):
    lin(c, 0, 0, 0, 700, (0, .03, .03, .04, 1), (1, .06, .06, .08, 1)); c.rectangle(0, 0, W, 640); c.fill()
    for i in range(6): box(c, 0, 60+i*92, W, 46, (.10, .075, .06))
    c.set_source_rgb(.12, .20, .27); c.move_to(0, 600)
    for i in range(12): c.curve_to(i*90+30, 730+20*(i % 3), i*90+60, 730-15*(i % 2), i*90+90, 690)
    c.line_to(W, 600); c.fill(); box(c, 40, 640, 60, 560, (.08, .055, .045))


def s_closet(c, o):
    wall(c, 1330, (.09, .11, .16), (.13, .15, .20)); box(c, 90, 760, 700, 380, (.19, .29, .36), 40); box(c, 120, 700, 260, 120, (.5, .54, .58), 50); box(c, 840, 300, 230, 1030, (.02, .02, .03))


def closet_front(c, o):
    for i in range(23):
        y = -30+i*88; lin(c, 0, y, 0, y+58, (0, .27, .19, .14, 1), (1, .10, .07, .05, 1)); c.rectangle(0, y, W, 56); c.fill()
    box(c, 0, 0, 90, H, (.15, .10, .08)); box(c, 990, 0, 90, H, (.15, .10, .08)); box(c, 520, 0, 40, H, (.13, .09, .07))


def s_elevator(c, o):
    lin(c, 0, 0, W, 0, (0, .20, .21, .23, 1), (.5, .30, .31, .33, 1), (1, .18, .19, .21, 1)); c.paint(); box(c, 0, 1500, W, 420, (.10, .09, .09))
    box(c, 170, 330, 740, 1170, (.12, .12, .13)); box(c, 200, 360, 680, 1140, (0, 0, 0)); box(c, 400, 150, 280, 130, (.03, .03, .03), 14)
    box(c, 950, 760, 90, 260, (.14, .14, .15), 12)
    for y in (830, 940): c.set_source_rgb(.45, .42, .3); c.arc(995, y, 28, 0, 7); c.fill()


def s_street(c, o):
    lin(c, 0, 0, 0, 1000, (0, .04, .06, .12, 1), (1, .12, .15, .22, 1)); c.paint()
    for x, w, h in ((-20, 300, 520), (300, 260, 400), (770, 330, 480)):
        box(c, x, 1010-h, w, h, (.05, .06, .09)); poly(c, [(x-24, 1010-h), (x+w/2, 1010-h-150), (x+w+24, 1010-h)], (.035, .04, .065))
        for wx in (.18, .6): box(c, x+w*wx, 1010-h+90, w*.22, 90, (.09, .11, .15))
    lin(c, 0, 1000, 0, H, (0, .10, .11, .13, 1), (1, .04, .04, .05, 1)); c.rectangle(0, 1000, W, 920); c.fill(); poly(c, [(505, 1000), (575, 1000), (760, H), (320, H)], (.13, .14, .16))
    box(c, 640, 330, 18, 700, (.03, .03, .04)); box(c, 560, 330, 98, 16, (.03, .03, .04)); box(c, 530, 336, 80, 26, (.9, .75, .45), 8)


STILL = {k[2:]: v for k, v in list(globals().items()) if k.startswith("s_")}
FRONT = {"window": window_front, "underbed": underbed_front, "closet": closet_front}


# ---------------------------------------------------------------- moving parts
def draw(c, name, o, t, u, first=True):
    """t = time in the video, u = time in this shot, o = shot options, first = the figure should walk in now"""
    key = (name, o.get("clock"))
    if key not in _still:
        s, k = surf(); STILL[name](k, o); _still[key] = s
    c.set_source_surface(_still[key]); c.paint(); fig = o.get("figure"); st = o.get("state"); a = ease(u/1.4) if first else 1
    if name == "bedroom":
        if fig: person(c, 700, 1130, 760 if fig == "near" else 560, t)
        if o.get("phone", True):
            b = ease((u-o.get("buzz", 0))/.2) if o.get("buzz") is not None else 0; jx = 5*math.sin(t*90)*(1 if o.get("buzz") is not None and 0 < u-o["buzz"] < 1.2 else 0)
            c.save(); c.translate(560+jx, 1290); c.rotate(-.12); box(c, -85, -55, 190, 110, (.02, .02, .03), 18); box(c, -75, -46, 170, 92, (.75, .88, 1, .12+.85*b), 10); c.restore()
            if b > 0: glow(c, 570, 1290, 620, (.55, .75, 1), .5*b)
    elif name == "door":
        if st == "open":
            w = 150+150*ease(u/.9)*(1 if first else 1); box(c, 262, 284, w, 1036, (0, 0, 0)); lin(c, 262+w, 0, 322+w, 0, (0, 0, 0, 0, .8), (1, 0, 0, 0, 0)); c.rectangle(262+w, 284, 60, 1036); c.fill()
            if fig: eyes(c, 361, 560, 31, 15, t) if u > .5 else None
        else:
            lin(c, 0, 1312, 0, 1700, (0, 1, .8, .45, .85), (.05, 1, .75, .4, .4), (1, 1, .7, .3, 0)); c.move_to(262, 1318); [c.line_to(*p) for p in ((818, 1318), (1000, 1700), (80, 1700))]; c.fill()
            c.set_source_rgb(.72, .58, .33); c.arc(765, 800, 26, 0, 7); c.fill(); rr(c, 670, 788, 100, 24, 12); c.fill()
            if st == "feet":
                x = a*300
                for q in (0, 95):
                    lin(c, 0, 1312, 0, 1700, (0, 0, 0, 0, .95), (1, 0, 0, 0, 0)); k = 210+x+q; d = (k-540)*.4; c.move_to(k, 1312); [c.line_to(*p) for p in ((k+60, 1312), (k+90+d, 1700), (k-30+d, 1700))]; c.fill()
    elif name == "handle":
        v = u-.3; ang = -.55*ease(v/1.2)+(.03*math.sin(t*40) if v < 1.2 else 0) if st != "still" else 0; c.save(); c.translate(560, 760); c.rotate(-ang)
        lin(c, 0, -50, 0, 50, (0, .88, .74, .45, 1), (1, .38, .29, .15, 1)); rr(c, -330, -42, 370, 84, 42); c.fill(); c.set_source_rgb(.75, .62, .36); c.arc(0, 0, 70, 0, 7); c.fill(); c.set_source_rgb(.45, .35, .2); c.arc(0, 0, 38, 0, 7); c.fill(); c.restore()
    elif name == "window":
        c.save(); c.rectangle(205, 245, 670, 990); c.clip()
        if fig == "near": person(c, 540, 1560, 1180, t)
        elif fig: person(c, 400, 1130, 430, t)
        c.restore()
    elif name in ("hallway", "school", "peephole"):
        L = o.get("light", "on"); on = 0 if L == "off" else (1 if L == "on" else (0 if math.sin(t*23)*math.sin(t*7.1) > .25 else 1))
        for z in (1.8, 3.2, 5.4):
            x, y = pr(0, -.98, z)
            if name == "school": poly(c, [pr(-.3, -.99, z), pr(.3, -.99, z), pr(.3, -.99, z*1.2), pr(-.3, -.99, z*1.2)], (.85, .95, .95, .15+.8*on))
            else: c.set_source_rgba(1, .85, .55, .15+.8*on); c.arc(x, y+20/z, 60/z, 0, 7); c.fill()
            if on: glow(c, x, y+40, 620/z**.5, (.8, .95, 1) if name == "school" else (1, .75, .4), .20)
        if L == "red": glow(c, 540, 600, 1300, (.9, .05, .05), .45)
        if fig == "far": x, y = pr(0, 1, 6.5); person(c, x, y, 190, t)
        elif fig: z = 6.5-4.6*(ease(u/1.0) if first else 1); x, y = pr(0, 1, z); person(c, x, y, 1240/z, t)
        if not on and L != "red": box(c, 0, 0, W, H, (0, 0, 0, .55))
        if name == "peephole":
            g = C.RadialGradient(540, 760, 330, 540, 760, 455); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 1); c.set_source(g); c.paint(); c.set_source_rgb(.35, .28, .16); c.set_line_width(16); c.arc(540, 760, 462, 0, 7); c.stroke()
    elif name == "stairs":
        if fig == "near": person(c, 540, 1240, 860, t)
        elif fig: person(c, 540, 770, 380, t)
    elif name == "kitchen":
        w = 340 if st != "open" else 340-190*a; night(c, 650, 262, 340, 1036, False) if st == "open" else None
        if st == "open" and fig: person(c, 900, 1290, 860, t)
        door_leaf(c, 650, 262, w, 1036, .9)
        if st != "open": c.set_source_rgb(.72, .58, .33); c.arc(950, 800, 24, 0, 7); c.fill()
        if o.get("light") != "off": glow(c, 330, 420, 760, (1, .8, .45), .22)
    elif name == "livingroom":
        if st != "off":
            for i in range(70): v = .25+.6*abs(math.sin(i*12.9+int(t*24)*7.7)); box(c, 236, 500+i*5.4, 608, 5.6, (v*.8, v*.9, v))
            glow(c, 540, 690, 900, (.6, .75, 1), .28+.08*math.sin(t*31))
        else:
            box(c, 236, 500, 608, 380, (.05, .055, .07), 8)
            if fig: c.save(); c.rectangle(236, 500, 608, 380); c.clip(); person(c, 640, 960, 420, t, (.0, .0, .005)); c.restore()
        if fig and st != "off": person(c, 930, 1300, 900, t)
        box(c, 130, 1330, 820, 700, (.10, .07, .13), 70); box(c, 150, 1300, 780, 160, (.15, .10, .19), 60)
    elif name == "underbed":
        if fig or st in ("feet", "still"):
            x = 860-340*a if st != "still" else 520
            for q, ph in ((-75, 0), (75, 2)):
                y = 1080-(18*abs(math.sin(u*5+ph)) if u < 1.4 and st != "still" else 0); box(c, x+q-34, 560, 68, y-590, (.10, .10, .12)); c.set_source_rgb(.33, .29, .28); rr(c, x+q-44, y-50, 88, 62, 28); c.fill(); lin(c, 0, y+6, 0, y+130, (0, 0, 0, 0, .6), (1, 0, 0, 0, 0)); c.rectangle(x+q-50, y+8, 100, 120); c.fill()
    elif name == "closet":
        if fig: person(c, 300+(330 if fig == "near" else 640)*(a if first else 1), 1340 if fig != "near" else 1500, 1250 if fig == "near" else 860, t)
    elif name == "elevator":
        k = ease((u-.4)/1.3) if st == "open" else 0
        if k > 0:
            lin(c, 0, 360, 0, 1500, (0, .05, .06, .08, 1), (1, .02, .02, .03, 1)); c.rectangle(200, 360, 680, 1140); c.fill()
            if fig: person(c, 540, 1490, 960 if fig == "near" else 520, t)
        for s in (0, 1):
            x = 200-340*k if not s else 540+340*k; c.save(); c.rectangle(200, 360, 680, 1140); c.clip(); lin(c, x, 0, x+340, 0, (0, .36, .37, .39, 1), (.5, .5, .51, .53, 1), (1, .32, .33, .35, 1)); c.rectangle(x, 360, 338, 1140); c.fill(); c.restore()
        text(c, 540, 248, o.get("floor", "13"), 96, (1, .25, .15, 1), al="c")
    elif name == "street":
        L = o.get("light", "on"); on = L == "on" or (L == "flicker" and math.sin(t*23)*math.sin(t*7.1) < .25)
        if on: lin(c, 0, 350, 0, 1300, (0, 1, .8, .45, .40), (1, 1, .8, .45, .03)); c.move_to(535, 362); [c.line_to(*p) for p in ((605, 362), (840, 1300), (300, 1300))]; c.fill()
        if fig == "near": person(c, 540, 1380, 900, t)
        elif fig and on: person(c, 560, 1120, 460, t)
    if name in FRONT:
        FRONT[name](c, o)
