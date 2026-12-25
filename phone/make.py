"""Phone story for Would You Survive?  python3 phone/make.py stories/wys-D-n.json out [--stills] [--novoice]
Writes out/final.mp4 (1080x1920), out/sheet.jpg (pictures to look at) and out/timing.json."""
import asyncio, json, math, os, subprocess, sys, time, wave
import numpy as np, cv2, cairocffi as C
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes import *
import scenes, catalog
FPS, SR = 30, 48000
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
bad = catalog.validate(S)
if bad: sys.exit("story problems: " + "; ".join(bad))
P = S["shots"]; CON = S["contacts"]; rng = np.random.default_rng(7)
VO = {"n": (S.get("voice", "en-US-AvaMultilingualNeural"), "+4%", "+0Hz"), "me": ("en-US-AnaNeural", "+0%", "+0Hz"), "woman": ("en-US-JennyNeural", "+6%", "+6Hz"), "slow_woman": ("en-US-JennyNeural", "-14%", "-6Hz"),
      "man": ("en-US-GuyNeural", "+4%", "+0Hz"), "slow_man": ("en-US-GuyNeural", "-14%", "-10Hz"), "girl": ("en-US-AnaNeural", "-4%", "+0Hz"), "boy": ("en-US-AnaNeural", "+2%", "-14Hz"),
      "old_woman": ("en-US-MichelleNeural", "-16%", "-16Hz"), "real_mom": ("en-US-MichelleNeural", "+0%", "+0Hz"), "robot": ("en-US-ChristopherNeural", "-18%", "-22Hz")}
COL = {"red": (.78, .2, .24), "teal": (.24, .62, .6), "purple": (.55, .36, .85), "green": (.25, .62, .34), "amber": (.86, .55, .13), "blue": (.22, .47, .85), "pink": (.85, .34, .58), "grey": (.42, .44, .5)}


async def _say(tx, v, r, p):
    import edge_tts
    a, w = b"", []
    async for ch in edge_tts.Communicate(tx, v, rate=r, pitch=p, boundary="WordBoundary").stream():
        if ch["type"] == "audio": a += ch["data"]
        elif ch["type"] == "WordBoundary": w.append([ch["text"], ch["offset"]/1e7, ch["duration"]/1e7])
    return a, w


def say(i, p):
    f = f"{OUT}/v{i}.json"; who = p.get("who", "n"); v = VO[p.get("voice") or (who if who in ("n", "me") else CON[who]["voice"])]; key = [p["text"], *v]
    if os.path.exists(f):
        d = json.load(open(f))
        if d["key"] == key: return bytes.fromhex(d["mp3"]), d["words"]
    if "--novoice" in sys.argv:
        ws = p["text"].split(); return None, [[w, .1+.33*k, .3] for k, w in enumerate(ws)]
    for k in range(8):
        try:
            a, w = asyncio.run(_say(p["text"], *v))
            if len(a) > 1000 and w: json.dump({"key": key, "words": w, "mp3": a.hex()}, open(f, "w")); return a, w
        except Exception as e: print("voice", i, k, str(e)[:100], flush=True)
        time.sleep(5+10*k)
    sys.exit("no voice for shot %d" % (i+1))


t = .3
for i, p in enumerate(P):
    p["who"] = p.get("who", "n"); p["view"] = p.get("view", "place"); p["chat"] = p.get("chat", p["who"]); a, p["words"] = say(i, p)
    p["pcm"] = np.zeros(int(SR*(p["words"][-1][1]+.4)), np.float32) if a is None else np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], input=a, capture_output=True).stdout, np.float32)
    if a is not None:   # every voice equally loud
        r = np.sqrt((p["pcm"][np.abs(p["pcm"]) > .01]**2).mean()) if (np.abs(p["pcm"]) > .01).any() else 0; p["pcm"] = p["pcm"]*(min(.13/r, 4) if r else 1)
    p["t0"] = t; p["end"] = t+p["words"][-1][1]+p["words"][-1][2]; last = i == len(P)-1; nx = None if last else P[i+1]
    gap = 1.7 if last else p.get("pause", .5 if nx.get("who", "n") != "n" else .38)
    p["pre"] = (.5 if p["who"] != "n" and p["view"] == "chat" else .12); t = p["end"]+gap
T, N = t, int(t*FPS)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); VIG = cv2.merge([(np.clip(1.12-.75*(((xx-W/2)/W)**2*1.7+((yy-H/2)/H)**2*2.4), .25, 1)*255).astype(np.uint8)]*3)
GR = [cv2.merge([cv2.resize(rng.integers(0, 11, (H//2, W//2), np.uint8), (W, H))]*3) for _ in range(6)]


def img(s): return np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4)[:, :, :3].copy()
def zoom(im, z, dx=0, dy=0, cy=H/2): return cv2.warpAffine(im, np.float32([[z, 0, W/2*(1-z)+dx], [0, z, cy*(1-z)+dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def wrap(c, words, size, mw):
    font(c, size); L = [[]]
    for w in words:
        if L[-1] and c.text_extents(" ".join(L[-1]+[w]))[4] > mw: L.append([])
        L[-1].append(w)
    return L


def timed(p):
    """words as written, each with the time it is spoken"""
    ws, k, o = p["words"], 0, []
    for w in p["text"].split():
        core = "".join(ch for ch in w if ch.isalnum()).lower(); o.append((w, ws[min(k, len(ws)-1)][1]+p["t0"])); acc = ""
        while core and k < len(ws) and len(acc) < len(core): acc += "".join(ch for ch in ws[k][0] if ch.isalnum()).lower(); k += 1
    return o


for p in P: p["tw"] = timed(p)


def head(c, con, sub):
    lin(c, 0, 0, 0, H, (0, .055, .05, .075, 1), (1, .02, .02, .03, 1)); c.paint(); k = CON[con]; col = COL[k["color"]]
    c.set_source_rgb(*(v*.10+.02 for v in col)); c.paint_with_alpha(.35); box(c, 0, 0, W, 300, (.10, .09, .13))
    c.set_source_rgb(*col); c.arc(150, 200, 58, 0, 7); c.fill(); text(c, 150, 220, k["name"][0].upper(), 58, (1, 1, 1, 1), al="c")
    text(c, 235, 195, k["name"], 50, (1, 1, 1, 1)); text(c, 235, 248, sub, 34, (.62, .62, .68, 1), False)


def chat(c, t, con):
    head(c, con, CON[con].get("status", "online now")); col = COL[CON[con]["color"]]; items = []
    for p in P:
        if p["view"] != "chat" or p["chat"] != con: continue
        if p["who"] != "n" and t >= p["t0"]-p["pre"]: items.append(("typing" if t < p["t0"]-.05 else "msg", p))
        if p.get("photo") and t >= p["t0"]+.35: items.append(("photo", p))
    lay = []
    for k, p in items:
        if k == "msg": L = wrap(c, p["text"].split(), 74, 800); lay.append((k, p, L, len(L)*96+60))
        else: lay.append((k, p, None, 560 if k == "photo" else 110))
    tot = sum(x[3]+34 for x in lay); y = 380-max(0, tot-930)*1.0
    c.save(); c.rectangle(0, 300, W, H); c.clip()
    for k, p, L, hh in lay:
        me = p["who"] == "me"
        if k == "photo":
            a = ease((t-p["t0"]-.35)/.3); c.save(); c.translate(70, y+40*(1-a)); rr(c, 0, 0, 430, hh, 36); c.clip(); c.save(); c.scale(.42, .42); c.translate(-30, -190); draw(c, p["photo"]["place"], p["photo"], 1.0, 9, False); c.restore(); glow(c, 215, 300, 330, (1, .95, .8), .28*a); c.restore()
        elif k == "typing":
            box(c, W-240 if me else 70, y, 170, 96, (.15, .14, .19), 44)
            for j in range(3): c.set_source_rgba(1, 1, 1, .4+.5*max(0, math.sin(t*9-j))); c.arc((W-195 if me else 115)+j*40, y+48, 11, 0, 7); c.fill()
        else:
            a = ease((t-p["t0"]+.05)/.25); font(c, 74); bw = max(c.text_extents(" ".join(l))[4] for l in L)+90; x0 = W-70-bw if me else 70; f = .85 if p.get("strong") else .55
            c.push_group(); box(c, x0, y+40*(1-a), bw, hh, (.24, .25, .31) if me else tuple(f*v for v in col), 44); n = 0
            for i, l in enumerate(L):
                x = x0+45
                for w in l:
                    text(c, x, y+40*(1-a)+102+i*96, w, 74, (1, 1, 1, 1 if t >= p["tw"][n][1] else .45)); font(c, 74); x += c.text_extents(w+" ")[4]; n += 1
            c.pop_group_to_source(); c.paint_with_alpha(a)
        y += hh+34
    c.restore()


def call(c, t, u, con, talk=False):
    k = CON[con]; col = COL[k["color"]]; lin(c, 0, 0, 0, H, (0, *(v*.30 for v in col), 1), (1, .02, .02, .03, 1)); c.paint()
    for j in range(3): r = 170+((u*90+j*70) % 210); c.set_source_rgba(*col, .35*(1-(r-170)/210)); c.arc(540, 640, r, 0, 7); c.fill()
    c.set_source_rgb(*col); c.arc(540, 640, 165, 0, 7); c.fill(); text(c, 540, 700, k["name"][0].upper(), 170, (1, 1, 1, 1), al="c")
    text(c, 540, 330, k["name"], 78, (1, 1, 1, 1), al="c"); text(c, 540, 400, "on call" if talk else "incoming call", 42, (.75, .75, .8, 1), False, "c")
    for x, cc in ((300, (.80, .18, .18)), (780, (.20, .65, .32))):
        c.set_source_rgb(*cc); c.arc(x, 1080, 88+5*math.sin(t*9), 0, 7); c.fill(); c.save(); c.translate(x, 1080); c.rotate(2.35 if x < 500 else 0); c.set_source_rgb(1, 1, 1); c.set_line_width(20); c.new_path(); c.arc(0, 26, 44, 3.6, 5.8); c.stroke(); c.restore()


def notif(c, p, t):
    a = ease((t-p["t0"]-.45*(p["end"]-p["t0"]))/.3)
    if a <= 0: return
    k = CON[p["notif"]]; y = 260*a-190; box(c, 40, y, W-80, 170, (.17, .17, .22), 44); c.set_source_rgb(*COL[k["color"]]); c.arc(130, y+85, 46, 0, 7); c.fill(); text(c, 130, y+103, k["name"][0].upper(), 46, (1, 1, 1, 1), al="c")
    text(c, 205, y+72, k["name"], 44, (1, 1, 1, 1)); text(c, 205, y+124, "New message", 36, (.7, .7, .75, 1), False)


def caption(c, p, t):
    ps, cur = [], []
    for w, s in p["tw"]:
        cur.append((w, s))
        if len(cur) == 3 or w[-1] in ".,?!:": ps.append(cur); cur = []
    if cur: ps.append(cur)
    act = None
    for g in ps:
        if t >= g[0][1]-.04: act = g
    if act is None: act = ps[0] if p is P[0] else None   # words on screen from the very first frame
    if not act or t > p["end"]+.45: return
    size = 88; line = " ".join(w for w, _ in act); font(c, size)
    while c.text_extents(line)[4] > 960: size -= 4; font(c, size)
    x = W/2-c.text_extents(line)[4]/2; y = 1430; c.set_line_join(C.LINE_JOIN_ROUND)
    for i, (w, s) in enumerate(act):
        on = t >= s-.03 and (i+1 == len(act) or t < act[i+1][1]-.03); font(c, size); c.move_to(x, y); c.text_path(w); c.set_source_rgba(0, 0, 0, .95); c.set_line_width(18); c.stroke_preserve(); c.set_source_rgb(*((1, .24, .24) if on else (1, 1, 1))); c.fill(); x += c.text_extents(w+" ")[4]


def frame(i):
    t = i/FPS; pi = 0
    for k, p in enumerate(P):
        if t >= p["t0"]-p["pre"]: pi = k
    p = P[pi]; u = t-p["t0"]+p["pre"]; s, c = surf(); last = pi == len(P)-1
    if p["view"] == "chat": chat(c, t, p["chat"]); im = img(s)
    elif p["view"] == "call": call(c, t, u, p["chat"], p["who"] != "n"); im = img(s)
    else:
        q = P[pi-1] if pi else None; same = q is not None and q["view"] == "place" and all(q.get(k) == p.get(k) for k in ("place", "state", "figure")); draw(c, p["place"], p, t, u+(9 if same else 0), not same); im = img(s)
        z = (1.10-.03*u if pi % 2 else 1.02+.035*u) if not p.get("still") else 1.02; k = 0
        for f in p.get("fx") or []:
            n, _, at = f.partition("@")
            if n in ("slam", "sting", "knock") and 0 <= t-p["t0"]-float(at or .1)*(p["end"]-p["t0"]) < .28: k = 10
        im = zoom(im, max(z, 1.0)+(.02 if k else 0), *(rng.uniform(-k, k, 2) if k else (0, 0)), cy=800); im = cv2.multiply(im, VIG, scale=1/255)
    im = cv2.add(im, GR[i % 6]); s2, c = surf()
    if p.get("notif"): notif(c, p, t)
    if last:
        st = [None, None]
        for w, at in p["tw"]:
            if w in ("A,", "B,"): st["AB".index(w[0])] = at
        for k, (l, col) in enumerate((("A", (.85, .15, .18)), ("B", (.12, .55, .55)))):
            a = ease((t-st[k])/.3)
            if a > 0:
                y = 1010+k*190; x = -W*(1-a)+60; box(c, x, y, W-120, 160, (.04, .04, .06, .94), 40); box(c, x, y, 150, 160, col, 40); text(c, x+75, y+113, l, 96, (1, 1, 1, 1), al="c"); sz = 60; tx = S["choice"]["ab"[k]]; font(c, sz)
                while c.text_extents(tx)[4] > 740: sz -= 2; font(c, sz)
                text(c, x+185, y+101, tx, sz, (1, 1, 1, 1))
        if t < st[0]-.1: caption(c, p, t)
        elif t > st[1]+1.0: text(c, W/2, 1455, "Comment A or B", 68, (1, 1, 1, 1), al="c")
    elif p["who"] == "n" or p["view"] == "call": caption(c, p, t)
    o = np.frombuffer(s2.get_data(), np.uint8).reshape(H, W, 4); al = cv2.merge([o[:, :, 3]]*3)
    return cv2.add(cv2.multiply(im, 255-al, scale=1/255), o[:, :, :3].copy())


def sound():
    n = int(T*SR); v = np.zeros(n+SR*2, np.float32); fx = np.zeros(n+SR*2, np.float32); tt = np.arange(n+SR*2)/SR
    for p in P: i = int(p["t0"]*SR); v[i:i+len(p["pcm"])] += p["pcm"][:len(v)-i]
    half = P[len(P)//2]["t0"]; low = (.055*np.sin(2*np.pi*55*tt)+.04*np.sin(2*np.pi*82.6*tt+np.sin(tt*.7))+.02*np.sin(2*np.pi*116.5*tt)*(tt > half))*np.clip(tt/2, 0, 1)
    def e(d): return np.arange(int(d*SR))/SR
    def add(at, s): i = max(0, int(at*SR)); s = s[:max(0, len(fx)-i)]; fx[i:i+len(s)] += s
    def hit(k, a):
        if k == "buzz":
            for d in (0, .55): x = e(.4); add(a+d, .22*np.sign(np.sin(2*np.pi*150*x))*np.sin(2*np.pi*75*x)*np.minimum(1, (.4-x)/.05))
        elif k == "ding": x = e(.5); add(a, .16*(np.sin(2*np.pi*660*x)+.6*np.sin(2*np.pi*990*x))*np.exp(-x*11))
        elif k == "shutter": x = e(.35); add(a, .18*rng.normal(size=len(x))*np.exp(-x*28))
        elif k == "creak": x = e(1.3); f = 170+60*np.sin(x*5)+25*np.sin(x*31); add(a, .16*np.sin(2*np.pi*np.cumsum(f)/SR+2*np.sin(2*np.pi*np.cumsum(f*2.01)/SR))*np.sin(np.pi*x/1.3)*(.5+.5*np.sign(np.sin(x*140))))
        elif k == "knock":
            for d in (0, .33, .66): x = e(.25); add(a+d, (.55*np.sin(2*np.pi*(120-90*x)*x)+.12*rng.normal(size=len(x)))*np.exp(-x*26))
        elif k == "steps":
            for d in range(4): x = e(.3); add(a+d*.5, .38*np.sin(2*np.pi*(75-60*x)*x)*np.exp(-x*15)+.03*rng.normal(size=len(x))*np.exp(-x*30))
        elif k in ("slam", "thunder"): L = .9 if k == "slam" else 2.4; x = e(L); q = np.cumsum(rng.normal(size=len(x))); q = q-cv2.blur(q.reshape(-1, 1), (1, 2401)).ravel(); add(a, .5*q/np.abs(q).max()*np.exp(-x*(6 if k == "slam" else 1.8))+.4*np.sin(2*np.pi*60*x)*np.exp(-x*9))
        elif k == "sting": x = e(1.2); add(a, .3*(np.sin(2*np.pi*98*x)+.7*np.sin(2*np.pi*104*x)+.4*np.sin(2*np.pi*1480*x*(1-.1*x)))*np.exp(-x*2.6))
        elif k == "static": x = e(1.4); add(a, .05*rng.normal(size=len(x))*np.sin(np.pi*x/1.4))
        elif k == "ring":
            for d in (0, .9): x = e(.6); add(a+d, .12*(np.sin(2*np.pi*740*x)+np.sin(2*np.pi*880*x))*(.5+.5*np.sign(np.sin(2*np.pi*11*x)))*np.minimum(1, (.6-x)/.05))
        elif k == "whoosh": x = e(.7); add(a, .10*rng.normal(size=len(x))*np.sin(np.pi*x/.7)**2)
        elif k == "heartbeat":
            b = a
            while b < T-.5:
                for o in (0, .2): x = e(.18); add(b+o, .42*np.sin(2*np.pi*(58-60*x)*x)*np.exp(-x*20))
                b += .95
    beat = False
    for p in P:
        if p["who"] != "n" and p["view"] == "chat": hit("ding", p["t0"]-.08)
        if p.get("photo"): hit("shutter", p["t0"]+.35)
        if p.get("notif"): hit("ding", p["t0"]+.45*(p["end"]-p["t0"]))
        if p["view"] == "call": hit("ring", p["t0"]-.1)
        if p.get("buzz") is not None and p["view"] == "place": hit("buzz", p["t0"]-p["pre"]+p["buzz"])
        for f in p.get("fx") or []:
            k, _, at = f.partition("@")
            if k == "heartbeat" and beat: continue
            beat = beat or k == "heartbeat"; hit(k, p["t0"]+float(at or .1)*(p["end"]-p["t0"]))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blocky")); import voicefirst as VF   # 26 Dec (owner): the voice clearly over music and effects
    m = np.clip(v+VF.under(v, low*.8, SR, *VF.MUSIC)+VF.under(v, fx*.8, SR, *VF.FX, win=.15), -1, 1)[:n]
    with wave.open(f"{OUT}/a.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m*32000).astype(np.int16).tobytes())


def part(a, b, f):
    q = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-maxrate", "7M", "-bufsize", "14M", "-pix_fmt", "yuv420p", "-g", "60", f], stdin=subprocess.PIPE)
    for i in range(a, b): q.stdin.write(cv2.cvtColor(frame(i), cv2.COLOR_BGR2RGB).tobytes())
    q.stdin.close()
    if q.wait(): sys.exit(1)


if __name__ == "__main__":
    print("length", round(T, 1), "s,", N, "frames", flush=True)
    if not 24 <= T <= 70: sys.exit("video would be %.0f s, need 24-70" % T)
    json.dump({"fps": FPS, "total": round(T, 3), "shots": [{"id": p.get("id", f"s{i+1}"), "start": round(p["t0"], 3), "dur": round(p["end"]-p["t0"], 3), "text": p["text"]} for i, p in enumerate(P)]}, open(f"{OUT}/timing.json", "w"), indent=1)
    o = [cv2.resize(frame(min(N-1, int((p["end"]-.12 if p is not P[-1] else T-.4)*FPS))), (270, 480), interpolation=cv2.INTER_AREA) for p in P]
    while len(o) % 6: o.append(np.zeros((480, 270, 3), np.uint8))
    cv2.imwrite(f"{OUT}/sheet.jpg", np.vstack([np.hstack(o[i:i+6]) for i in range(0, len(o), 6)]))
    if "--stills" in sys.argv: sys.exit()
    from multiprocessing import Process
    n = max(1, os.cpu_count() or 1); cut = [N*k//n for k in range(n+1)]; pr_ = [Process(target=part, args=(cut[k], cut[k+1], f"{OUT}/p{k}.mp4")) for k in range(n)]
    [x.start() for x in pr_]; sound(); [x.join() for x in pr_]
    if any(x.exitcode for x in pr_): sys.exit("a part failed")
    open(f"{OUT}/l.txt", "w").write("".join(f"file 'p{k}.mp4'\n" for k in range(n)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{OUT}/l.txt", "-i", f"{OUT}/a.wav", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart", f"{OUT}/final.mp4"], check=True)
    got = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{OUT}/final.mp4"], capture_output=True, text=True).stdout)
    if abs(got-T) > 1: sys.exit(f"cut-off video: {got} of {T}")
    print("done", got, os.path.getsize(f"{OUT}/final.mp4")//1000, "KB")
