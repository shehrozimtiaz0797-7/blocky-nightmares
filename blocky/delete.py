"""Delete ONE video from the Blocky Nightmares channel (only when the owner asks).
python blocky/delete.py <videoId>
"""
import json, os, sys, urllib.parse, urllib.request
VID = sys.argv[1]
CHANNEL_ID = "UC95WlWMspzSHq_1D3vmsnHg"
data = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                               "refresh_token": os.environ["BN_YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
tok = json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data), timeout=30))["access_token"]
H = {"Authorization": "Bearer " + tok}
v = json.load(urllib.request.urlopen(urllib.request.Request(
    "https://www.googleapis.com/youtube/v3/videos?part=snippet,status&id=" + VID, headers=H), timeout=30))
if not v.get("items"):
    sys.exit("video not found: " + VID)
it = v["items"][0]
if it["snippet"]["channelId"] != CHANNEL_ID:
    sys.exit("REFUSING: video is not on Blocky Nightmares")
print("deleting", VID, "|", it["snippet"]["title"], "|", it["status"].get("privacyStatus"))
urllib.request.urlopen(urllib.request.Request("https://www.googleapis.com/youtube/v3/videos?id=" + VID, headers=H, method="DELETE"), timeout=30)
print("deleted", VID)
