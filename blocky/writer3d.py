"""Backup story writer (Gemini) for Blocky Nightmares, 3D blocky kit (owner approved 22 Dec 2026).
python blocky/writer3d.py <story_id>   e.g. 2026-12-24-1  -> writes stories/<story_id>.json if it does not exist.
The main writer is Claude (daily scheduled task); this only fills a missing slot so the channel never skips.
It continues the current series: the next part after the newest 3D story.
"""
import glob, json, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit3dcatalog as K

SID = sys.argv[1]
OUT = f"stories/{SID}.json"
if os.path.exists(OUT):
    print("exists", OUT); sys.exit(0)
KEY = os.environ.get("GEMINI_API_KEY", "")
API = "https://generativelanguage.googleapis.com/v1beta"
prev = []
for f in sorted(glob.glob("stories/*.json")):
    try:
        d = json.load(open(f))
        base = os.path.basename(f)
        # 24 Dec: only the Night Shift series (wys-*/town-* stories also have a cast and no part, which made every
        # backup story "Part 2"); newest = highest part number
        if d.get("cast") and d.get("part") and d.get("style") != "town" and not base.startswith(("wys-", "town-")):
            prev.append(d)
    except Exception:
        pass
prev.sort(key=lambda d: int(d.get("part", 0)))
last = prev[-1] if prev else {}
series = last.get("series", "night_shift")
part = int(last.get("part", 1)) + 1
recap = [{"part": p.get("part"), "title": p.get("title"), "story": " ".join(s["text"] for s in p["shots"])} for p in prev[-4:]]
catalog = {k: {"about": v["about"], "spots": list(v["spots"]), "cams": list(v["cams"])} for k, v in K.SETS.items()}
lo, hi = K.LIMITS["words"]
PROMPT = f"""You write the NEXT part (part {part}) of an original horror series for a YouTube Shorts channel (Blocky Nightmares):
3D blocky characters, a calm first-person narrator (the hero, Max), 45-55 seconds, {K.LIMITS['shots'][0]}-{K.LIMITS['shots'][1]} shots,
{lo}-{hi} words in total, each shot at most {K.LIMITS['shot_words']} words.
Series: {K.SERIES.get(series, series)}
The last parts (continue from the end of the newest one, do not repeat it): {json.dumps(recap, ensure_ascii=False)[:5000]}
Rules: first line hooks; something scary happens every 2-3 shots; end on a cliffhanger with "Follow for part {part + 1}.";
no gore, no real people or brands, nothing sexual, no self-harm; suitable for teens.
Every shot: set, cam, text, actors (list). Actor = who (a cast id), act, at (spot), and for walk/run/hide also to (spot);
optional mood (neutral|happy|scared), face (camera|away|<spot>|<actor id>), talk (true), flashlight (true, hero only).
Acts: {K.ACTS}. hide = walk into a locker (to = locker_N). peek = lean toward the camera (scary close look).
Cams: the set's named cams, or "close" / "follow_actor" with "on": <actor id in the shot>, or "slits" (set lockers, "locker": 1-8,
view from inside that locker; put a worker at locker_N with act peek and face locker_N).
Hall only: "crowd": {{}} shows 8 workers at the belt; {{"heads": true}} they all turn their heads; {{"look": true}} they stare.
light: {K.LIGHTS} (flicker in corridor/lockers, red in control). voice_role: {K.VOICE_ROLES}. fx: {K.FX} (add "@0.5" for timing).
Cast looks: {json.dumps(K.LOOKS)}. Use cast ids: hero (boy), boss (old_man), w (worker), guard (guard) unless the story needs another.
Sets (only these names, spots and cams): {json.dumps(catalog)}
Set "cold_open" to the id of the scariest shot. Title: "The Night Shift: <short hook> 😨 (Part {part}) #shorts". hook: 1-2 sentences.
keywords: 8-12 single lowercase words from the narration.
Return ONLY JSON shaped exactly like this example: {json.dumps(last, ensure_ascii=False)[:4500]}
"""


def ask(model):
    body = {"contents": [{"parts": [{"text": PROMPT}]}], "generationConfig": {"temperature": 0.95, "responseMimeType": "application/json"}}
    req = urllib.request.Request(f"{API}/models/{model}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=180))
    return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])


for attempt in range(6):
    model = ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-pro-latest"][attempt % 3]
    try:
        st = ask(model)
    except Exception as e:
        print("gemini", model, "failed:", str(e)[:200]); continue
    st["id"], st["series"], st["part"] = SID, series, part
    st, probs = K.validate(st)
    if probs:
        print("rejected:", probs[:6]); continue
    if not st.get("title", "").lower().endswith("#shorts"):
        st["title"] = st.get("title", f"The Night Shift 😨 (Part {part})").strip() + " #shorts"
    os.makedirs("stories", exist_ok=True)
    json.dump(st, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("wrote", OUT, "|", st["title"], "| by", model)
    sys.exit(0)
sys.exit("writer failed")
