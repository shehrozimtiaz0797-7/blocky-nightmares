"""Blocky Nightmares YouTube numbers for the live dashboard (owner 22 Dec 2026: "live dasboard b update kar do").
Read-only. Writes stats.json (same shape as one channel in empire-maps-pipeline stats.json) to the current folder.
python blocky/stats.py
"""
import json, os, sys, datetime as dt, urllib.error, urllib.parse, urllib.request

CHANNEL_ID = "UC95WlWMspzSHq_1D3vmsnHg"
WYS = os.environ.get("CHANNEL", "") == "wys"   # 23 Dec: Would You Survive? -> stats-wys.json
API = "https://www.googleapis.com/youtube/v3/"


def token(wys=None):
    WYS = globals()["WYS"] if wys is None else wys
    data = urllib.parse.urlencode({
        "client_id": os.environ["WYS_YT_CLIENT_ID" if WYS else "YT_CLIENT_ID"], "client_secret": os.environ["WYS_YT_CLIENT_SECRET" if WYS else "YT_CLIENT_SECRET"],
        "refresh_token": os.environ["WYS_YT_REFRESH_TOKEN" if WYS else "BN_YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data), timeout=30))["access_token"]


PUBLIC = False
try:
    TOK = token()
except urllib.error.HTTPError as e:
    why = e.read().decode()[:200]; print("login failed:", why)     # only the reason, never a key
    if not WYS: raise
    # 30 Dec 2026: the WYS login ran out and the client's dashboard stood still. Public numbers can be read with the other login too (read-only).
    PUBLIC = True; TOK = token(False)


def get(path, **q):
    u = API + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + TOK}), timeout=30))


ch = get("channels", part="statistics,contentDetails,snippet", **({"id": "UCgXyut6f66tIalVXFvF7Tqg"} if PUBLIC else {"mine": "true"}))["items"][0]
if WYS:
    if ch["id"] == CHANNEL_ID or "survive" not in ch["snippet"]["title"].lower():
        sys.exit("REFUSING: token is not Would You Survive?")
elif ch["id"] != CHANNEL_ID:
    sys.exit("REFUSING: token is not Blocky Nightmares")
st = ch["statistics"]
uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
ids, tok = [], None
for _ in range(10):
    q = {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}
    if tok:
        q["pageToken"] = tok
    try:
        r = get("playlistItems", **q)
    except Exception:
        break  # a brand-new channel has no uploads playlist yet
    ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
    tok = r.get("nextPageToken")
    if not tok:
        break
vids = []
for i in range(0, len(ids), 50):
    vids += get("videos", part="snippet,statistics,status", id=",".join(ids[i:i + 50])).get("items", [])

latest, likes, comments, views, public = [], 0, 0, 0, 0
for v in vids:
    s, sn, ss = v.get("statistics", {}), v["snippet"], v["status"]
    sched = ss.get("privacyStatus") != "public" and ss.get("publishAt")
    if ss.get("privacyStatus") != "public" and not sched:
        continue  # private test videos are not shown
    item = {"id": v["id"], "title": sn["title"], "published": ss.get("publishAt") or sn["publishedAt"],
            "views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)), "short": True}
    if sched:
        item["scheduled"] = ss["publishAt"]
    else:
        public += 1
        views += item["views"]; likes += item["likes"]; comments += int(s.get("commentCount", 0))
    latest.append(item)
if PUBLIC:   # scheduled videos are not public: take them from our own list
    try:
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for h in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "history-wys.json"))):
            if h.get("videoId") and h.get("title") and (h.get("publishAt") or "") > now and h["videoId"] not in ids:
                latest.append({"id": h["videoId"], "title": h["title"], "published": h["publishAt"], "views": 0, "likes": 0, "short": True, "scheduled": h["publishAt"]})
    except Exception as e: print("no scheduled list:", type(e).__name__)
soon = sorted([x for x in latest if x.get("scheduled")], key=lambda x: x["scheduled"])
pub = sorted([x for x in latest if not x.get("scheduled")], key=lambda x: x["published"], reverse=True)
latest = soon + pub

out = {"channel": ch["snippet"]["title"], "channelId": ch["id"], "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
       "subscribers": int(st.get("subscriberCount", 0)), "views": max(int(st.get("viewCount", 0)), views),
       "videos": public, "likes": likes, "comments": comments, "latest": latest[:12]}
json.dump(out, open("stats-wys.json" if WYS else "stats.json", "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in out.items() if k != "latest"}, len(latest), "listed")
