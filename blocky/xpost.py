# Cross-post Blocky Nightmares videos to the Blocky Nightmares Facebook Page and Instagram (@blockynightmares1).
# Owner Shehroz, 22 Dec 2026: same 4 videos a day on Facebook and Instagram at the YouTube times.
# Run INSIDE the Composio remote workbench:
#   g = {'run_composio_tool': run_composio_tool, 'proxy_execute': proxy_execute}; exec(src, g)
#   item = g['next_due']()          # a story that is public on YouTube and not on FB/IG yet (or None)
#   g['post_fb'](item); cid = g['ig_create'](item)   # then in a NEW cell:
#   g['ig_publish'](item, cid); g['record'](item)
import json, base64, re, datetime as dt, urllib.request

OWNER, REPO = "shehrozimtiaz0797-7", "blocky-nightmares"
LEDGER = "xposted.json"
FB_ACC, PAGE = "blocky-fb", "1446349291903514"
IG_ACC, IG_ID = "blocky-ig", "29563395109993237"
TAGS = "#horror #scarystories #horrorstory #creepy #animation #scary #shorts"
MAX_AGE_H = 48


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _gh(method, path, **kw):
    r = proxy_execute(method, f"/repos/{OWNER}/{REPO}{path}", "github", **kw)
    return r[0] if isinstance(r, tuple) else r


def _file(path):
    r = _gh("GET", f"/contents/{path}", query_params={"ref": "main"})
    if not isinstance(r, dict) or "content" not in r:
        return None, None
    return json.loads(base64.b64decode(r["content"]).decode()), r["sha"]


def _public(video_id):
    try:
        u = "https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=" + video_id
        return urllib.request.urlopen(u, timeout=20).status == 200
    except Exception:
        return False


def next_due():
    hist, _ = _file("history.json")
    led, _ = _file(LEDGER)
    led = led or {}
    now = _now()
    due = []
    for h in hist or []:
        sid, vid, pa = h.get("story"), h.get("videoId"), h.get("publishAt")
        if not (sid and vid and pa):
            continue
        v = led.get(sid, {})
        if (v.get("fb") and v.get("ig")) or v.get("fails", 0) >= 3:
            continue
        t = dt.datetime.fromisoformat(pa.replace("Z", "+00:00"))
        if t > now or (now - t).total_seconds() > MAX_AGE_H * 3600:
            continue
        due.append((pa, sid, h, v))
    for _, sid, h, v in sorted(due):
        if not _public(h["videoId"]):
            continue
        c = _gh("GET", f"/commits/v/{sid}")
        st, _ = _file(f"fake/items/{sid}.json" if sid.startswith("fk-") else f"stories/{sid}.json")
        return {"key": sid, "videoId": h["videoId"], "title": h.get("title", ""), "hook": (st or {}).get("hook", ""),
                "url": f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{c['sha']}/final.mp4",
                "fb": v.get("fb"), "ig": v.get("ig")}
    return None


def _clean(t):
    return re.sub(r"\s*#shorts\s*$", "", t, flags=re.I).strip()


def _caption(item):
    return f"{_clean(item['title'])}\n\n{item.get('hook', '')}\n\n1, 2 or 3? Comment your number 👇 New horror every day on Blocky Nightmares.\n\n{TAGS}"


def _find(d, *keys):
    if isinstance(d, dict):
        for k in keys:
            if d.get(k):
                return d[k]
        for v in d.values():
            h = _find(v, *keys)
            if h:
                return h
    elif isinstance(d, list):
        for v in d:
            h = _find(v, *keys)
            if h:
                return h
    return None


def post_fb(item):
    if item.get("fb"):
        return item["fb"]
    r, e = run_composio_tool("FACEBOOK_PUBLISH_PAGE_REEL", {
        "page_id": PAGE, "file_url": item["url"], "title": _clean(item["title"])[:250],
        "description": _caption(item), "video_state": "PUBLISHED", "is_ai_generated": True}, account=FB_ACC)
    if e:
        # 25 Dec: Page reels must be <= 90 s; the 2-3 min town videos go up as a normal Page video instead
        print("FB reel failed:", str(e)[:200])
        r, e = run_composio_tool("FACEBOOK_CREATE_VIDEO_POST", {
            "page_id": PAGE, "file_url": item["url"], "title": _clean(item["title"])[:250],
            "description": _caption(item), "published": True}, account=FB_ACC)
        if e:
            print("FB video failed:", str(e)[:300]); return None
    item["fb"] = str(_find(r, "video_id", "id"))
    return item["fb"]


def ig_create(item):
    if item.get("ig"):
        return None
    r, e = run_composio_tool("INSTAGRAM_POST_IG_USER_MEDIA", {
        "ig_user_id": IG_ID, "video_url": item["url"], "caption": _caption(item),
        "media_type": "REELS", "share_to_feed": True}, account=IG_ACC)
    if e:
        print("IG container failed:", str(e)[:300]); return None
    return _find(r, "creation_id", "id")


def ig_publish(item, cid, wait=150):
    if item.get("ig") or not cid:
        return item.get("ig")
    r, e = run_composio_tool("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {
        "ig_user_id": IG_ID, "creation_id": cid, "max_wait_seconds": wait}, account=IG_ACC)
    if e:
        print("IG publish failed:", str(e)[:300]); return None
    item["ig"] = str(_find(r, "id", "media_id"))
    return item["ig"]


def record(item):
    led, sha = _file(LEDGER)
    led = led or {}
    v = led.setdefault(item["key"], {"videoId": item["videoId"], "title": item["title"]})
    for p in ("fb", "ig"):
        if item.get(p) and item[p] != "None":
            v[p] = item[p]
    if not (v.get("fb") and v.get("ig")):
        v["fails"] = v.get("fails", 0) + 1
    v["posted"] = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
    body = {"message": f"xpost: {item['key']} fb={v.get('fb')} ig={v.get('ig')}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>",
            "content": base64.b64encode(json.dumps(led, indent=1, ensure_ascii=False).encode()).decode(), "branch": "main"}
    if sha:
        body["sha"] = sha
    _gh("PUT", f"/contents/{LEDGER}", body=body)
    return v
