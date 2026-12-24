"""Load a story either from a python module (blocky/<name>.py) or a JSON file (stories/<id>.json).
JSON stories are written daily by the writer; this turns them into the same shape the
voice/finish/upload/build scripts already use (SHOTS, TITLE, VOICE, RATE, PITCH, PAD, KEYWORDS, SFX, HOOK).
"""
import importlib, json, os, types

ROLE_VOICES = {
    "narrator": {},
    "creature": {"voice": "en-US-AriaNeural", "rate": "-12%", "pitch": "-10Hz", "fx": "far"},
    "whisper": {"voice": "en-US-JennyNeural", "rate": "-15%", "pitch": "-6Hz", "fx": "far"},
    "man": {"voice": "en-US-GuyNeural", "rate": "-5%", "pitch": "-6Hz", "fx": "far"},
    "child": {"voice": "en-US-AnaNeural", "rate": "-10%", "pitch": "-2Hz", "fx": "far"},
    "mom": {"voice": "en-US-JennyNeural", "rate": "-4%", "pitch": "+0Hz", "fx": "far"},   # 24 Dec town stories
}
FX_KIND = {"knock": "knock", "buzz": "buzz", "sting": "sting", "slam": "slam", "heartbeat": "heartbeat",
           "creak": "slide", "drone": "drone", "musicbox": "musicbox", "ding": "ding", "click": "click", "bgm": "bgm"}


def load(name=None):
    name = name or os.environ.get("STORY", "story")
    if name.endswith(".json"):
        here = os.path.dirname(os.path.abspath(__file__))
        path = name if os.path.exists(name) else os.path.join(here, "..", name)
        d = json.load(open(path))
        m = types.SimpleNamespace()
        m.DATA = d
        m.STORY_ID = d.get("id", os.path.basename(name)[:-5])
        m.TITLE = d["title"]
        m.HOOK = d.get("hook", d["shots"][0]["text"])
        m.VOICE = d.get("voice", "en-US-AndrewMultilingualNeural")
        m.RATE = d.get("rate", "+6%")
        m.PITCH = d.get("pitch", "-4Hz")
        m.PAD = d.get("pad", 0.32)
        m.KEYWORDS = set(w.lower() for w in d.get("keywords", []))
        m.TAGS = d.get("tags") or None
        shots, sfx = [], []
        for i, s in enumerate(d["shots"]):
            sid = s.get("id") or f"s{i + 1}"
            sh = {"id": sid, "text": s["text"]}
            sh.update(ROLE_VOICES.get(s.get("voice_role", "narrator"), {}))
            sh.update((d.get("roles") or {}).get(s.get("voice_role", "narrator"), {}))   # 24 Dec: per-story voices (Urdu)
            shots.append(sh)
            for fx in (s.get("fx") or []):
                kind, frac = (fx.split("@") + ["0.1"])[:2] if "@" in fx else (fx, "0.1")
                if kind in FX_KIND:
                    sfx.append((sid, float(frac), FX_KIND[kind]))
        m.SHOTS = shots
        if not any(k == "drone" for _, _, k in sfx) and len(shots) > 1:
            sfx.insert(0, (shots[1]["id"], 0.0, "drone"))
        m.SFX = sfx
        if m.TAGS is None:
            del m.TAGS
        return m
    return importlib.import_module(name)
