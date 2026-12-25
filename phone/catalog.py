"""What a phone story may use, and validate(). Read this before writing a story."""
PLACES = {   # place: options it understands (all optional)
    "bedroom": ["clock", "buzz", "figure"], "door": ["state", "figure"], "handle": ["state"], "window": ["figure"], "hallway": ["light", "figure"],
    "school": ["light", "figure"], "peephole": ["light", "figure"], "stairs": ["figure"], "kitchen": ["state", "figure", "light"], "livingroom": ["state", "figure"],
    "underbed": ["state", "figure"], "closet": ["figure"], "elevator": ["state", "figure", "floor"], "street": ["light", "figure"]}
STATES = {"door": ["closed", "feet", "open"], "handle": ["turn", "still"], "kitchen": ["closed", "open"], "livingroom": ["static", "off"], "underbed": ["empty", "feet", "still"], "elevator": ["closed", "open"]}
FIGURES = ["far", "near"]            # a tall dark shape; leave out for nobody
LIGHTS = ["on", "off", "flicker", "red"]
FX = ["buzz", "ding", "creak", "knock", "steps", "slam", "sting", "heartbeat", "static", "ring", "thunder", "whoosh"]   # "knock@0.5" = half way through the shot
VOICES = ["woman", "man", "girl", "boy", "old_woman", "slow_woman", "slow_man", "robot", "real_mom"]
COLORS = ["red", "teal", "purple", "green", "amber", "blue", "pink", "grey"]
VIEWS = ["place", "chat", "call"]
LIMITS = {"shots": (10, 18), "words": (75, 135), "max_words_shot": 20, "chat_share": (0.3, 0.7), "min_places": 3}


def validate(d):
    e = []; S = d.get("shots") or []; con = d.get("contacts") or {}
    for k in ("id", "title", "hook", "contacts", "choice", "shots"):
        if not d.get(k): e.append("missing " + k)
    if d.get("style") != "wys_phone": e.append('style must be "wys_phone"')
    if not LIMITS["shots"][0] <= len(S) <= LIMITS["shots"][1]: e.append(f"{len(S)} shots, need {LIMITS['shots']}")
    n = sum(len(s.get("text", "").split()) for s in S)
    if not LIMITS["words"][0] <= n <= LIMITS["words"][1]: e.append(f"{n} words, need {LIMITS['words']}")
    for k, c in con.items():
        if k in ("n", "me"): e.append("contact key may not be n or me")
        if c.get("voice") not in VOICES: e.append(f"contact {k}: voice {c.get('voice')}")
        if c.get("color") not in COLORS: e.append(f"contact {k}: color {c.get('color')}")
        if not c.get("name") or len(c["name"]) > 20: e.append(f"contact {k}: name missing or over 20 letters")
    chats = 0; places = set(); per = {}
    for i, s in enumerate(S):
        w = f"shot {i+1}: "; v = s.get("view", "place"); who = s.get("who", "n"); chats += v != "place"
        if not s.get("text"): e.append(w + "no text")
        if len(s.get("text", "").split()) > LIMITS["max_words_shot"]: e.append(w + "too many words")
        if s.get("voice") and (s["voice"] not in VOICES or who != "n"): e.append(w + "voice (only for who n, somebody heard aloud)")
        if v not in VIEWS: e.append(w + f"view {v}")
        if who not in ("n", "me") and who not in con: e.append(w + f"who {who} is not a contact")
        if who != "n" and v == "place": e.append(w + "a message needs view chat (or call)")
        if v in ("chat", "call") and s.get("chat", who) not in con: e.append(w + 'needs "chat": <contact>')
        if v == "chat" and (who != "n" or s.get("photo")): per[s.get("chat", who)] = per.get(s.get("chat", who), 0) + (4 if s.get("photo") else 1)
        if s.get("notif") and s["notif"] not in con: e.append(w + "notif must be a contact")
        for pl, o in ((s.get("place"), s), ((s.get("photo") or {}).get("place"), s.get("photo") or {})):
            if pl is None: continue
            if pl not in PLACES: e.append(w + f"place {pl}"); continue
            if o is s: places.add(pl)
            if o.get("state") and o["state"] not in STATES.get(pl, []): e.append(w + f"{pl} has no state {o['state']}")
            if o.get("figure") and o["figure"] not in FIGURES: e.append(w + f"figure {o['figure']}")
            if o.get("light") and o["light"] not in LIGHTS: e.append(w + f"light {o['light']}")
        if v == "place" and not s.get("place"): e.append(w + "no place")
        if s.get("photo") and v != "chat": e.append(w + "photo needs view chat")
        for f in s.get("fx") or []:
            if f.split("@")[0] not in FX: e.append(w + f"fx {f}")
    if S and (S[-1].get("who", "n") != "n" or S[-1].get("view", "place") != "place"): e.append("last shot must be narration in a place (the A or B question)")
    ch = d.get("choice") or {}
    for k in "ab":
        if not ch.get(k) or len(ch[k]) > 24: e.append(f"choice {k}: 1-24 letters")
    if S and not all(x in " " + S[-1].get("text", "") for x in (" A,", " B,")): e.append('last shot must say "A, ..." and "B, ..."')
    if S and not LIMITS["chat_share"][0] <= chats/len(S) <= LIMITS["chat_share"][1]: e.append(f"{chats} of {len(S)} shots are on the phone, need 30-70%")
    if len(places) < LIMITS["min_places"]: e.append(f"only {len(places)} places, need 3 or more")
    for k, v in per.items():
        if v > 14: e.append(f"chat {k} is long")
    if S and S[0].get("view", "place") == "place" and not S[0].get("place"): e.append("first shot needs a picture")
    return e


if __name__ == "__main__":
    import json, sys
    bad = 0
    for f in sys.argv[1:]:
        p = validate(json.load(open(f))); bad += bool(p); print(f, p or "OK")
    sys.exit(bad)
