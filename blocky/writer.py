"""Backup story writer (Gemini) for Blocky Nightmares.
python blocky/writer.py <story_id>   e.g. 2026-12-23-1  -> writes stories/<story_id>.json if it does not exist.
The main writer is Claude (daily scheduled task); this only fills a missing slot so the channel never skips a day.
"""
import json, os, random, sys, urllib.request, glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitcatalog as KC

SID = sys.argv[1]
OUT = f"stories/{SID}.json"
if os.path.exists(OUT):
    print("exists", OUT); sys.exit(0)
KEY = os.environ.get("GEMINI_API_KEY", "")
API = "https://generativelanguage.googleapis.com/v1beta"
used = []
for f in sorted(glob.glob("stories/*.json"))[-60:]:
    try:
        used.append(json.load(open(f))["title"])
    except Exception:
        pass

catalog = {k: {"about": v["about"], "hero_spots": list(v["hero"]), "creature_spots": list(v["creature"]), "cams": list(v["cams"])}
           for k, v in KC.SETS.items()}
EXAMPLE = {}
for f in sorted(glob.glob("stories/*.json"), reverse=True):   # newest story that fits today's rules
    try:
        ex = json.load(open(f))
        if not KC.validate(json.loads(json.dumps(ex)))[1]:
            EXAMPLE = ex; break
    except Exception:
        pass
LO, HI = KC.LIMITS["words"]
PROMPT = f"""You write ONE original, short horror story for a YouTube Shorts channel (Blocky Nightmares):
2D stickman characters inside 3D sets, a calm narrator, 25-32 seconds, {KC.LIMITS["shots"][0]}-{KC.LIMITS["shots"][1]} shots,
{LO}-{HI} words in total. Each shot's text is 4-{KC.LIMITS["shot_words"]} words.
Rules: the first sentence is the hook (a rule, a warning, a strange text or a sound at night); build tension fast; a twist
near the end; the last shot ends with "Follow for part two."; no gore, no real people or brands, no self-harm, suitable for teens.
The video opens with a 1.5 second flash of the scariest shot: set "cold_open" to the id of that shot (a creature shot, e.g. "s6").
Make it MOVE: give the hero a "move" in at least 3 shots: walk, run, back_away or turn (turn = seen from behind, then turns).
Creature shots: set "approach": true when it should come closer. Use the creature in 2-4 shots.
Use a phone shot (set "phone") for any text message. For a mirror shot use set "bathroom", cam "mirror", hero pose "back",
creature "twin" at "reflection". In bedroom the "bed" spot means the hero sits in bed. "window" spots show glowing eyes
(or the "smiler" face). Use a set or creature that the last stories did NOT use, so every video looks different.
Series (optional): {json.dumps(KC.SERIES)}; if you write an episode, set "series" and start the title with "Grandma's Rule #N:".
Voice roles: narrator (default), creature (a creepy voice from the dark), whisper, man, child.
FX (optional, list, add "@0.5" for the moment in the shot): {KC.FX}.
Heroes: {KC.HEROES}. Poses: {KC.POSES}. Moves: {KC.MOVES}. Moods: {KC.MOODS}. Creatures: {json.dumps(KC.CREATURES)}.
Sets (use only these names, spots and cams): {json.dumps(catalog)}
Do NOT reuse these story ideas/titles: {json.dumps(used[-40:])}
Return ONLY JSON in exactly this shape (title ends with an emoji and " #shorts", hook is 1-2 sentences for the description,
keywords are 8-12 single lowercase words that appear in the narration):
{json.dumps(EXAMPLE, ensure_ascii=False)[:3500]}
"""


def ask(model):
    body = {"contents": [{"parts": [{"text": PROMPT}]}],
            "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}}
    req = urllib.request.Request(f"{API}/models/{model}:generateContent?key={KEY}", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=120))
    return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])


for attempt in range(6):
    model = ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-pro-latest"][attempt % 3]
    try:
        st = ask(model)
    except Exception as e:
        print("gemini", model, "failed:", str(e)[:200]); continue
    st["id"] = SID
    st, probs = KC.validate(st)
    if probs:
        print("rejected:", probs); continue
    if not st.get("title", "").lower().endswith("#shorts"):
        st["title"] = st.get("title", "Don't Look Behind You 😨").strip() + " #shorts"
    os.makedirs("stories", exist_ok=True)
    json.dump(st, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("wrote", OUT, "|", st["title"], "| by", model)
    sys.exit(0)
sys.exit("writer failed")
