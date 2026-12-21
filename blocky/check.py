"""Read-only key check for Blocky Nightmares (no uploads, no changes).
Prints which YouTube channel the refresh token belongs to and whether the Gemini key answers.
Never prints the keys themselves.
"""
import json, os, urllib.parse, urllib.request

ok = True


def post(url, data):
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode())
    return json.load(urllib.request.urlopen(req, timeout=30))


# ---- YouTube
try:
    tok = post("https://oauth2.googleapis.com/token", {
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["BN_YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    print("youtube token: OK, scopes =", tok.get("scope"))
    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&mine=true",
                                 headers={"Authorization": "Bearer " + tok["access_token"]})
    ch = json.load(urllib.request.urlopen(req, timeout=30))
    for it in ch.get("items", []):
        print("CHANNEL:", it["snippet"]["title"], "| id:", it["id"], "| handle:", it["snippet"].get("customUrl"),
              "| subs:", it["statistics"].get("subscriberCount"), "| videos:", it["statistics"].get("videoCount"))
    if not ch.get("items"):
        print("CHANNEL: none found for this token"); ok = False
except urllib.error.HTTPError as e:
    print("youtube FAILED:", e.code, e.read()[:300]); ok = False
except Exception as e:
    print("youtube FAILED:", repr(e)[:300]); ok = False

# ---- Gemini
key = os.environ.get("GEMINI_API_KEY", "")
api = "https://generativelanguage.googleapis.com/v1beta"
gem_ok = False
for m in ["gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest"]:
    try:
        body = {"contents": [{"parts": [{"text": "Reply with the single word: ready"}]}]}
        req = urllib.request.Request(f"{api}/models/{m}:generateContent?key={key}", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        r = json.load(urllib.request.urlopen(req, timeout=60))
        txt = r["candidates"][0]["content"]["parts"][0]["text"].strip()
        print("gemini OK:", m, "->", txt[:40])
        gem_ok = True
        break
    except urllib.error.HTTPError as e:
        print("gemini", m, "failed:", e.code, e.read()[:200])
    except Exception as e:
        print("gemini", m, "failed:", repr(e)[:200])
ok = ok and gem_ok
print("ALL OK" if ok else "SOMETHING FAILED")
