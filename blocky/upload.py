"""Upload out/final.mp4 to the Blocky Nightmares channel (and only that channel).
python blocky/upload.py out <publish_at_iso_utc or ''>
- Refuses to upload if the token's channel is not Blocky Nightmares.
- Skips if this story id is already in history.json (no duplicates).
- Scheduled uploads go up as private with publishAt (YouTube makes them public at that time).
"""
import importlib, json, os, sys, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import storyload
story = storyload.load()
STORY = getattr(story, "STORY_ID", os.environ.get("STORY", "story"))
D = sys.argv[1]
PUBLISH_AT = sys.argv[2] if len(sys.argv) > 2 else ""
WYS = os.environ.get("CHANNEL", "") == "wys"   # Would You Survive? (owner 23 Dec): own token, own history file
CHANNEL_ID = "UC95WlWMspzSHq_1D3vmsnHg"   # Blocky Nightmares
HIST = "history-wys.json" if WYS else "history.json"


def token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["WYS_YT_CLIENT_ID" if WYS else "YT_CLIENT_ID"], "client_secret": os.environ["WYS_YT_CLIENT_SECRET" if WYS else "YT_CLIENT_SECRET"],
        "refresh_token": os.environ["WYS_YT_REFRESH_TOKEN" if WYS else "BN_YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data), timeout=30))["access_token"]


def api(url, tok, body=None, method="GET", headers=None):
    h = {"Authorization": "Bearer " + tok}
    h.update(headers or {})
    req = urllib.request.Request(url, body, h, method=method)
    return urllib.request.urlopen(req, timeout=600)


hist = json.load(open(HIST)) if os.path.exists(HIST) else []
if any(x.get("story") == STORY and x.get("videoId") for x in hist):
    print("already uploaded:", STORY); sys.exit(0)

tok = token()
me = json.load(api("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", tok))
cid = me["items"][0]["id"] if me.get("items") else None
cname = me["items"][0]["snippet"]["title"] if me.get("items") else ""
if WYS:
    if "survive" not in cname.lower() or cid == CHANNEL_ID:
        sys.exit(f"REFUSING: token belongs to {cid} ({cname}), not Would You Survive?")
elif cid != CHANNEL_ID:
    sys.exit(f"REFUSING: token belongs to {cid}, not Blocky Nightmares")

title = story.TITLE if "#shorts" in story.TITLE.lower() else story.TITLE + " #shorts"
hook = getattr(story, "HOOK", story.SHOTS[0]["text"])
DATA = getattr(story, "DATA", None) or {}
_ch, _kw = DATA.get("choice") or {}, [k for k in DATA.get("keywords", []) if k]
_ab = f"A: {_ch['a']}\nB: {_ch['b']}\n\n" if _ch.get("a") and _ch.get("b") else ""
_ht = " ".join("#" + "".join(w for w in k.lower() if w.isalnum()) for k in _kw[:4])   # 25 Dec: every WYS video gets its own description and tags
desc = (f"{hook}\n\n" + _ab +
        "What would YOU do? Comment your choice below and follow for Part 2. 😨\n"
        "A new animated horror story every day, and you decide what happens next.\n\n"
        "This story is fiction. Narration uses an AI voice.\n\n"
        f"#wouldyousurvive #whatwouldyoudo #horror {_ht} #shorts") if WYS else (f"{hook}\n\n"
        "A short original 3D horror story from Blocky Nightmares. New scary stories every day.\n"
        "🔔 Subscribe so you don't miss the next part!\n\n"
        "This story is fiction. Narration uses an AI voice.\n\n"
        "#horror #scarystories #horrorstory #animation #3danimation #creepy #shorts")
CHOICE = DATA.get("style") == "wys_choice"   # 31 Dec 2026: the only style of Would You Survive? now
if CHOICE:
    desc = (f"{hook}\n\n" + "\n".join(f"{i + 1}. {c[1].capitalize()}" for i, c in enumerate(DATA["choices"])) +
            "\n\nPick your number before the time runs out and write it in the comments. 👇\nFour new survival choices every day.\n\n"
            f"Source of the safety advice: {DATA['source']}\nGeneral information only. In a real emergency call your local emergency number.\n"
            "Pictures are 3D animation, the voice is an AI voice.\n\n"
            f"#wouldyousurvive #survival {_ht} #shorts")
tags = (_kw[:10] + ["would you survive", "survival quiz", "survival tips", "what would you do", "which one would you choose", "safety tips"]) if CHOICE else (_kw[:10] + ["would you survive", "what would you do", "horror story", "scary story"]) if WYS else getattr(story, "TAGS", ["horror stories", "scary stories", "3d animation", "animated horror", "horror shorts",
                               "creepy stories", "scary story animation", "horror story with twist", "blocky nightmares"])
FAKE = DATA.get("style") == "fake"   # 31 Dec 2026: the only style of Blocky Nightmares now
if FAKE:
    desc = (f"{hook}\n\nPick a number before the time runs out and write it in the comments: 1, 2 or 3? 👇\nNew \"find the fake\" horror every day. Subscribe and see if you can fool them all.\n\n"
            "Original characters and 3D animation. The story is fiction, the voice is an AI voice.\n\n"
            "#horror #findthefake #scary " + _ht + " #shorts")
    tags = _kw[:10] + ["find the fake", "spot the fake", "horror quiz", "which one is not human", "blocky horror", "scary animation", "horror shorts"]
try:   # 26 Dec: also what people search worldwide now
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import searched; tags = tags if CHOICE or FAKE else searched.plus(tags, ['would you survive', 'scary text messages', 'what would you do scary', 'text message horror story'] if WYS else ['blocky horror', 'animated horror stories', 'scary stories animated', 'horror shorts'])
except Exception as e: print('own tags only:', e)
status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
if PUBLISH_AT:
    status["publishAt"] = PUBLISH_AT
meta = {"snippet": {"title": title[:100], "description": desc, "tags": tags, "categoryId": "24",
                    "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": status}
path = f"{D}/final.mp4"
size = os.path.getsize(path)
r = api("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", tok,
        json.dumps(meta).encode(), "POST",
        {"Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4",
         "X-Upload-Content-Length": str(size)})
loc = r.headers["Location"]
with open(path, "rb") as f:
    res = json.load(api(loc, tok, f.read(), "PUT", {"Content-Type": "video/mp4"}))
vid = res["id"]
print("uploaded", vid, res["status"].get("privacyStatus"), res["status"].get("publishAt"))
hist.append({"story": STORY, "videoId": vid, "title": title, "publishAt": PUBLISH_AT or None})
json.dump(hist, open(HIST, "w"), indent=1)
