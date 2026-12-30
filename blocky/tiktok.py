"""TikTok for Blocky Nightmares through Buffer (the owner's second Buffer account).
  python blocky/tiktok.py list                       -> prints Buffer channels (service | name | id)
  python blocky/tiktok.py schedule <mp4_url> <dueAt> -> schedules the current STORY on the Blocky TikTok channel
  python blocky/tiktok.py delete <postId>           -> deletes one Buffer post (owner request only)
Secret: BUFFER_API_KEY. The channel is matched by name ("blocky"), never "the first one".
"""
import json, os, re, sys, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
API = "https://api.buffer.com"
KEY = os.environ.get("BUFFER_API_KEY", "").strip()
TAGS = "#horror #scarystories #horrortok #creepy #animation #scary #fyp #foryou"


def gql(query):
    req = urllib.request.Request(API, data=json.dumps({"query": query}).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            out = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Buffer HTTP {e.code}: {e.read().decode()[:400]}")
    if out.get("errors"):
        raise RuntimeError("Buffer error: " + json.dumps(out["errors"])[:600])
    return out["data"]


def q(t):
    return json.dumps(t, ensure_ascii=False)


def channels():
    out = []
    for o in gql("query { account { organizations { id name } } }")["account"]["organizations"]:
        out += gql("query { channels(input: { organizationId: %s }) { id name service } }" % q(o["id"]))["channels"]
    return out


WANT = "survive" if os.environ.get("CHANNEL", "") == "wys" else "blocky"   # which TikTok account (by name)


def blocky(chs):
    for c in chs:
        if str(c.get("service", "")).lower() == "tiktok" and WANT in re.sub(r"[^a-z]", "", str(c.get("name", "")).lower()):
            return c
    return None


def main():
    if not KEY:
        sys.exit("Missing secret BUFFER_API_KEY.")
    mode = sys.argv[1] if len(sys.argv) > 1 else "list"
    chs = channels()
    if mode == "list":
        for c in chs:
            print(c.get("service"), "|", c.get("name"), "|", c.get("id"))
        print("blocky tiktok:", (blocky(chs) or {}).get("name"))
        return
    if mode == "status":   # read-only: what happened to scheduled posts (23 Dec: owner asked why WYS TikTok was not posted)
        tt = blocky(chs)
        print("channel:", (tt or {}).get("name"), (tt or {}).get("id"))
        fields = "id status dueAt sentAt text error { message } "
        for pid in sys.argv[2:]:
            for sh in ["query { post(input: { id: %s }) { " + fields + "} }", "query { post(id: %s) { " + fields + "} }",
                       "query { post(input: { id: %s }) { id status dueAt } }"]:
                try:
                    print("post", pid, json.dumps(gql(sh % q(pid)))[:600]); break
                except Exception as e:
                    print("try failed:", str(e)[:300])
        orgs = gql("query { account { organizations { id } } }")["account"]["organizations"]
        for o in orgs:
            for sh in ["query { posts(input: { organizationId: %s, filter: { channelIds: [%s] } }, first: 20) { edges { node { " + fields + "} } } }",
                       "query { posts(input: { organizationId: %s, filter: { channelIds: [%s] } }) { edges { node { id status dueAt } } } }"]:
                try:
                    print("posts", json.dumps(gql(sh % (q(o["id"]), q((tt or {}).get("id", ""))))) [:3000]); break
                except Exception as e:
                    print("try failed:", str(e)[:300])
        return
    if mode == "delete":   # owner asked (22 Dec) to remove the old stickman posts; only posts on the Blocky TikTok channel
        pid = sys.argv[2]
        tt = blocky(chs)
        shapes = [
            "mutation { deletePost(input: { id: %s }) { __typename ... on MutationError { message } } }",
            "mutation { deletePost(input: { postId: %s }) { __typename ... on MutationError { message } } }",
            "mutation { deletePost(id: %s) { __typename } }",
        ]
        for sh in shapes:
            try:
                print("Buffer delete:", gql(sh % q(pid)), "| channel", (tt or {}).get("name")); return
            except Exception as e:
                print("try failed:", str(e)[:400])
        sys.exit("Buffer delete failed")
    import storyload
    st = storyload.load()
    url, due = sys.argv[2], sys.argv[3]
    tt = blocky(chs)
    if not tt:
        sys.exit("No Blocky TikTok channel in Buffer")
    title = re.sub(r"\s*#shorts\s*$", "", st.TITLE, flags=re.I).strip()
    text = f"{title}\n\n{TAGS if st.DATA.get('style') != 'wys_choice' else '#wouldyousurvive #survival #survivaltips #safetytips #quiz #whatwouldyoudo #fyp #foryou'}"
    base = "text: %s, channelId: %s, schedulingType: automatic, assets: [ { video: { url: %s } } ]" % (q(text), q(tt["id"]), q(url))
    tries = [f"mode: customScheduled, dueAt: {q(due)}", "mode: addToQueue"]
    for extra in tries:
        mq = "mutation { createPost(input: { %s, %s }) { ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }" % (base, extra)
        try:
            res = gql(mq)["createPost"]
        except Exception as e:
            print("Buffer:", str(e)[:300]); continue
        if res.get("message"):
            print("Buffer refused:", res["message"]); continue
        print("TikTok scheduled:", res.get("post"), "|", extra.split(",")[0])
        return
    sys.exit("TikTok scheduling failed")


if __name__ == "__main__":
    main()
