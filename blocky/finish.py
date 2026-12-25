"""Mux picture + narration + simple sound design, burn word-by-word captions.
python blocky/finish.py out
"""
import json, subprocess, sys, wave
import numpy as np
import importlib, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import storyload
story = storyload.load()

D = sys.argv[1]
T = json.load(open(f"{D}/timing.json"))
SR = 48000
total = T["total"]
n = int(total * SR) + SR


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


# ---------- captions (one word at a time, pop-in)
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
       "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: W,Poppins ExtraBold,138,&H00FFFFFF,&H00FFFFFF,&H00101010,&H78000000,1,0,0,0,100,100,0,0,1,10,5,5,40,40,0,1",
       "Style: E,Poppins ExtraBold,74,&H003A3AFF,&H003A3AFF,&H00101010,&H78000000,1,0,0,0,100,100,2,0,1,7,3,5,40,40,0,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
KEY = getattr(story, "KEYWORDS", {"b7", "down", "neighbors", "still", "me", "smiled", "five", "new", "button", "turned", "two"})
words = [w for s in T["shots"] for w in s["words"]]
# 24 Dec: a shot may carry "cap" (e.g. Roman Urdu) while the voice reads "text" in another script: spread the caption
# words over the spoken words of that shot
_CAPS = {(x.get("id") or f"s{i + 1}"): x.get("cap") for i, x in enumerate(((getattr(story, "DATA", None) or {}).get("shots") or []))}
if any(_CAPS.values()):
    words = []
    for s_ in T["shots"]:
        cw = (_CAPS.get(s_["id"]) or "").split()
        tw = s_["words"] or [[s_["start"], s_["start"] + s_["dur"], ""]]
        if not cw:
            words += tw; continue
        m, n = len(tw), len(cw)
        for i_, w_ in enumerate(cw):
            x = i_ * m / n; j = min(m - 1, int(x)); fr_ = x - j
            t0 = tw[j][0] + fr_ * (tw[j][1] - tw[j][0])
            words.append([t0, t0 + 0.3, w_])
        words[-1][1] = tw[-1][1]
TOWN = (getattr(story, "DATA", None) or {}).get("style") == "town"   # 24 Dec: town stories keep the word's own case
for i, (a, b, w) in enumerate(words):
    end = words[i + 1][0] if i + 1 < len(words) and words[i + 1][0] - a < 1.2 else b + 0.25
    clean = w.strip(".,!?").lower()
    colr = "\\c&H00D7FF&" if clean in KEY else ""
    shown = w.strip(".,!?\"'“”‘’…") if TOWN else clean
    txt = "{\\pos(540,1250)\\fscx80\\fscy80\\t(0,90,\\fscx108\\fscy108)\\t(90,160,\\fscx100\\fscy100)" + colr + "}" + shown
    ass.append(f"Dialogue: 0,{ts(a)},{ts(end)},W,,0,0,0,,{txt}")
# ---------- cold open (22 Dec): the scariest moment first, then the story from the start
DATA = getattr(story, "DATA", None) or {}
CO_LEN = 1.5
co = None
if DATA.get("cold_open", "") != "none":
    ids = [x["id"] for x in T["shots"]]
    cid = DATA.get("cold_open") if DATA.get("cold_open") in ids else None
    if not cid:
        cre = [x.get("id") for x in DATA.get("shots", []) if x.get("creature")]
        cid = cre[-1] if cre and cre[-1] in ids else (ids[-1] if ids else None)
    if cid:
        sh = next(x for x in T["shots"] if x["id"] == cid)
        co = max(sh["start"], min(sh["start"] + sh["dur"] - CO_LEN, sh["start"] + sh["dur"] * 0.45))
# ---------- 23 Dec: "Would You Survive?" must not look like a copy of Blocky Nightmares (YouTube held its reach back):
# own colour grade, captions lower with a different highlight colour, and the channel name always on top.
WYS = DATA.get("style") == "wys"
GRADE = ""
if WYS:
    ass[:] = [l.replace("\\pos(540,1250)", "\\pos(540,1430)").replace("\\c&H00D7FF&", "\\c&H7CFF3A&") for l in ass]
    tot = T.get("total") or (words[-1][1] + 2 if words else 60)
    ass.append(f"Dialogue: 2,0:00:00.00,{ts(tot + 3)},E,,0,0,0,,{{\\pos(540,175)\\fs62\\c&H35D7FF&\\fad(300,0)}}WOULD YOU SURVIVE?")
    GRADE = (",colorbalance=rs=0.06:gs=-0.01:bs=-0.07:rm=0.04:bm=-0.04:rh=0.03:bh=-0.05,"
             "eq=saturation=1.22:contrast=1.05:gamma=1.04,vignette=angle=PI/5")
if TOWN:   # 24 Dec town stories: brighter, punchier colour like the blocky-town videos
    GRADE = ",eq=saturation=1.28:contrast=1.06:gamma=1.03"
if co is not None:
    ass.append("Dialogue: 1,0:00:00.00,0:00:01.60,E,,0,0,0,,{\\pos(540,300)\\fad(150,250)}EARLIER THAT NIGHT...")
open(f"{D}/cap.ass", "w").write("\n".join(ass) + "\n")


# ---------- "WHAT WOULD YOU DO?" choice card (new channel format): DATA["choice"] = {"a":..,"b":..,"shot":id}
CARD = None
ch = DATA.get("choice") if isinstance(DATA.get("choice"), dict) else None
if ch:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:   # the finish runner has no Pillow by default
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pillow"], check=True)
        from PIL import Image, ImageDraw, ImageFont
    F = lambda z: ImageFont.truetype("fonts/Poppins-ExtraBold.ttf", z)
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1080, 1920), fill=(0, 0, 0, 120))
    def ctext(y, txt, f, fill=(255, 255, 255, 255)):
        w = d.textlength(txt, font=f); d.text(((1080 - w) / 2, y), txt, font=f, fill=fill, stroke_width=6, stroke_fill=(10, 10, 10, 255))
    ctext(360, "WHAT WOULD", F(104)); ctext(480, "YOU DO?", F(104))
    for y, col, txt in ((660, (46, 170, 80, 255), ch["a"]), (900, (214, 48, 49, 255), ch["b"])):
        d.rounded_rectangle((150, y, 930, y + 150), 30, fill=col, outline=(255, 255, 255, 255), width=6)
        f = F(64)
        while d.textlength(txt.upper(), font=f) > 720: f = F(f.size - 4)
        d.text((540, y + 75), txt.upper(), font=f, fill=(255, 255, 255, 255), anchor="mm")
    ctext(830, "OR", F(60))
    ctext(1090, "Comment for Part 2", F(62), (255, 215, 0, 255))
    im.save(f"{D}/card.png")
    ids = [x["id"] for x in T["shots"]]
    cs = next((x for x in T["shots"] if x["id"] == ch.get("shot")), T["shots"][-1])
    CARD = (cs["start"], cs["start"] + cs["dur"] + 0.6)
# ---------- sound design (made with math: no outside music)
rng = np.random.default_rng(3)
t = np.arange(n) / SR
bed = np.zeros(n)
mus = np.zeros(n)


def at(shot):
    for s in T["shots"]:
        if s["id"] == shot:
            return s["start"], s["dur"]


def add(i0, sig):
    i0 = max(0, i0); L = min(len(sig), n - i0)
    if L > 0:
        bed[i0:i0 + L] += sig[:L]


def ev(kind, st):
    i0 = int(st * SR)
    if kind == "drone":
        drone = (0.5 * np.sin(2 * np.pi * 55 * t) + 0.35 * np.sin(2 * np.pi * 82.4 * t + 0.5)
                 + 0.2 * np.sin(2 * np.pi * 110.7 * t)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.23 * t))
        bed[:] += 0.07 * drone * np.clip((t - st) / 2.5, 0, 1)
    elif kind == "musicbox":
        for k, f in enumerate([659.3, 587.3, 523.3, 493.9, 523.3, 440.0, 415.3]):
            L = int(1.6 * SR); tt = np.arange(L) / SR
            tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 3)
            add(i0 + int((0.3 + k * 0.62) * SR), 0.08 * tone)
    elif kind == "ding":
        L = int(1.5 * SR); tt = np.arange(L) / SR; t2 = np.clip(tt - 0.25, 0, None)
        add(i0, 0.12 * (np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt * 4) + 0.7 * np.sin(2 * np.pi * 1046.5 * t2) * np.exp(-t2 * 4) * (tt > 0.25)))
    elif kind == "click":
        L = int(0.06 * SR); add(i0, 0.3 * rng.standard_normal(L) * np.exp(-np.arange(L) / (0.01 * SR)))
    elif kind in ("slide", "rumble"):
        L = int(1.6 * SR); w = rng.standard_normal(L); w = np.convolve(w, np.ones(60) / 60, "same")
        add(i0, 0.25 * w * np.hanning(L))
    elif kind == "sting":
        L = int(2.8 * SR); tt = np.arange(L) / SR
        s = (np.sin(2 * np.pi * 61.7 * tt) + 0.6 * np.sin(2 * np.pi * 92.5 * tt) + 0.5 * np.sin(2 * np.pi * 130.8 * tt * (1 + 0.02 * tt))
             + 0.35 * rng.standard_normal(L) * np.exp(-tt * 5)) * np.exp(-tt * 1.1)
        add(i0, 0.22 * s)
    elif kind == "buzz":
        L = int(1.3 * SR); tt = np.arange(L) / SR
        gate = ((tt % 0.45) < 0.28).astype(float)
        add(i0, 0.16 * np.sign(np.sin(2 * np.pi * 150 * tt)) * gate * np.exp(-tt * 0.5) * 0.6)
    elif kind == "knock":
        L = int(0.35 * SR); tt = np.arange(L) / SR
        s = (np.sin(2 * np.pi * 95 * tt) + 0.5 * np.sin(2 * np.pi * 180 * tt)) * np.exp(-tt * 28) + 0.3 * rng.standard_normal(L) * np.exp(-tt * 90)
        add(i0, 0.55 * s)
    elif kind == "slam":
        L = int(0.8 * SR); tt = np.arange(L) / SR
        add(i0, 0.5 * (np.sin(2 * np.pi * 60 * tt) * np.exp(-tt * 9) + 0.4 * rng.standard_normal(L) * np.exp(-tt * 40)))
    elif kind == "bgm":   # 24 Dec town stories: a quiet minor-key piano arpeggio under the whole story (made with math)
        chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (146.8, 174.6, 220.0), (164.8, 207.7, 246.9)]
        beat, k = 0.42, 0
        tt0 = st
        while tt0 < total - 0.5:
            ch = chords[(k // 8) % 4]
            f0 = ch[[0, 1, 2, 1, 0, 2, 1, 2][k % 8]] * (2 if k % 8 in (5, 7) else 1)
            L = int(1.6 * SR); tt = np.arange(L) / SR
            tone = (np.sin(2 * np.pi * f0 * tt) + 0.35 * np.sin(2 * np.pi * 2 * f0 * tt) + 0.12 * np.sin(2 * np.pi * 3 * f0 * tt)) * np.exp(-tt * 2.6)
            add(int(tt0 * SR), 0.03 * tone * min(1.0, (tt0 - st) / 3 + 0.2))
            tt0 += beat; k += 1
    elif kind == "heartbeat":
        for k in range(8):
            for d, a in ((0.0, 1.0), (0.22, 0.7)):
                L = int(0.25 * SR); tt = np.arange(L) / SR
                add(i0 + int((k * 0.78 + d) * SR), 0.35 * a * np.sin(2 * np.pi * 48 * tt) * np.exp(-tt * 18))


EVENTS = getattr(story, "SFX", [("elev_in", 0.0, "drone"), ("ext_intro", 0.0, "musicbox"), ("elev_in", 0.0, "ding"),
                                ("press", 0.5, "click"), ("drop", 0.0, "rumble"), ("doors_open", 0.0, "ding"),
                                ("doors_open", 0.1, "slide"), ("reveal", 0.0, "sting"), ("ending", 0.66, "slide")])
for shot, frac, kind in EVENTS:
    s0, d0 = at(shot)
    if kind in ("drone", "bgm", "musicbox"):   # music apart from effects
        bed, fx_ = mus, bed
        ev(kind, s0 + d0 * frac)
        bed = fx_
    else:
        ev(kind, s0 + d0 * frac)

# 26 Dec (owner): the voice clearly over music and effects
import voicefirst as VF
with wave.open(f"{D}/voice.wav") as wf:
    vsr, vch = wf.getframerate(), wf.getnchannels()
    vox = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).reshape(-1, vch).mean(1) / 32768
vox = np.interp(np.arange(n) / SR, np.arange(len(vox)) / vsr, vox, right=0)
bed = VF.under(vox, bed, SR, *VF.FX, win=.15) + VF.under(vox, mus, SR, *VF.MUSIC)
bed = np.clip(bed, -1, 1)
with wave.open(f"{D}/sfx.wav", "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((bed * 32767).astype(np.int16).tobytes())

AF = "aformat=sample_rates=48000:channel_layouts=stereo"
OV1 = OV2 = ""
if CARD:
    OV1 = f"[cv0];[cv0][3:v]overlay=0:0:enable='between(t,{CARD[0]:.2f},{CARD[1]:.2f})'"
    OV2 = f"[cv0];[cv0][4:v]overlay=0:0:enable='between(t,{CARD[0]:.2f},{CARD[1]:.2f})'"

if co is None:
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", f"{D}/picture.mp4", "-i", f"{D}/voice.wav", "-i", f"{D}/sfx.wav",
           *(["-i", f"{D}/card.png"] if CARD else []), "-filter_complex",
           "[1:a]highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,volume=1.6[v];"
           "[v][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a];"
           f"[0:v]scale=1080:1920:flags=lanczos{GRADE}{OV1},subtitles={D}/cap.ass:fontsdir=fonts[vv]",
           "-map", "[vv]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
           "-shortest", f"{D}/final.mp4"]
else:
    # cold-open sound: a hit and a rising whine that cuts off at the flash
    L = int(CO_LEN * SR); tt = np.arange(L) / SR
    hit = (np.sin(2 * np.pi * 55 * tt) + 0.6 * np.sin(2 * np.pi * 82 * tt) + 0.5 * rng.standard_normal(L) * np.exp(-tt * 6)) * np.exp(-tt * 1.6)
    rise = np.sin(2 * np.pi * (300 * tt + 900 * tt ** 2)) * (tt / CO_LEN) ** 2 * 0.35
    coa = np.clip(0.45 * hit + rise, -1, 1) * np.minimum(1, (CO_LEN - tt) / 0.03)
    with wave.open(f"{D}/co.wav", "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((coa * 32767).astype(np.int16).tobytes())
    pdur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 f"{D}/picture.mp4"], capture_output=True, text=True).stdout.strip())
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", f"{D}/picture.mp4", "-i", f"{D}/voice.wav", "-i", f"{D}/sfx.wav",
           "-i", f"{D}/co.wav", *(["-i", f"{D}/card.png"] if CARD else []), "-filter_complex",
           "[1:a]highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,volume=1.6[v];"
           f"[v][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=11,{AF},apad,atrim=0:{pdur:.3f}[ma];"
           f"[3:a]{AF}[ca];"
           "[0:v]split[p1][p2];"
           f"[p1]trim=start={co:.3f}:duration={CO_LEN},setpts=PTS-STARTPTS,scale=1188:2112:flags=lanczos,crop=1080:1920,"
           f"eq=contrast=1.12:saturation=0.85,fade=t=out:st={CO_LEN - 0.12:.2f}:d=0.12:color=white,setsar=1[cv];"
           f"[p2]scale=1080:1920:flags=lanczos{GRADE}{OV2},subtitles={D}/cap.ass:fontsdir=fonts,fade=t=in:st=0:d=0.18:color=white,setsar=1[mv];"
           "[cv][ca][mv][ma]concat=n=2:v=1:a=1[vv][a]",
           "-map", "[vv]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", f"{D}/final.mp4"]
subprocess.run(cmd, check=True)
print("final ok")
