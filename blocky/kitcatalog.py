"""What the daily story writer may use, and where things go in each 3D set.
Coordinates are relative to the set origin (x, y, z). Cameras: (loc, target).
Shared by kit_build.py (Blender) and the writer (prompt + validation).
"""

ORIGIN = {"house_ext": (-200, 0, 0), "bedroom": (0, 0, 0), "stairs": (200, 0, 0), "phone": (400, 0, 0),
          "hallway": (600, 0, 0), "kitchen": (800, 0, 0), "bathroom": (1000, 0, 0), "basement": (1200, 0, 0),
          "forest": (1400, 0, 0), "school": (1600, 0, 0),
          "living_room": (1800, 0, 0), "attic": (2000, 0, 0)}
CEIL = {"bedroom": 3.0, "bathroom": 2.8, "basement": 2.6, "kitchen": 3.0, "hallway": 3.0, "school": 3.2, "living_room": 2.8, "attic": 2.4}

SETS = {
    "house_ext": {
        "about": "outside the family house at night, one lit window upstairs",
        "hero": {"yard": (-1.2, -6.5, 0)},
        "creature": {"window": (-1.0, -3.42, 4.3), "yard_far": (7.0, -6.0, 0)},
        "cams": {"wide": ((-1, -24, 3.2), (1.2, 0, 4.0)), "hero": ((-0.6, -10.5, 1.6), (-1.2, -6.5, 1.3)),
                 "window": ((-0.4, -11, 2.4), (-1.0, -3.5, 4.5)), "yard_far": ((-2.5, -11, 1.6), (7.0, -6.0, 1.4))},
    },
    "bedroom": {
        "about": "kid's bedroom at night, bed, desk, window, a door with light under it",
        "hero": {"bed": (-1.8, -1.55, 0.62), "door": (1.2, 2.2, 0), "center": (0.2, 0.2, 0)},
        "creature": {"corner": (2.0, -2.0, 0), "window": (-2.43, 1.2, 1.45)},
        "cams": {"wide": ((1.9, 1.9, 2.4), (-1, -1, 1.0)), "bed": ((-0.9, 1.0, 1.95), (-1.8, -1.45, 1.45)),
                 "door": ((-0.8, -0.8, 1.35), (1.2, 2.15, 1.05)), "door_low": ((0.75, 0.6, 0.42), (1.2, 2.5, 0.35)),
                 "corner": ((-0.8, 0.9, 1.5), (2.0, -2.0, 1.6)), "window": ((0.8, 0.4, 1.5), (-2.45, 1.2, 1.6))},
    },
    "stairs": {
        "about": "top of a dark staircase looking down into the hallway below",
        "hero": {"top": (0, 1.4, 0)},
        "creature": {"bottom": (0, -6.3, -3.3), "mid": (0, -3.3, -2.35)},
        "cams": {"down": ((0.1, 0.9, 1.55), (0, -6.0, -2.4)), "low_up": ((0.35, -3.7, -2.5), (0, -6.3, -0.75)),
                 "hero": ((0.4, -1.6, 0.9), (0, 1.4, 1.2))},
    },
    "phone": {"about": "close-up of a phone screen with text messages", "hero": {}, "creature": {},
              "cams": {"screen": ((0, -2.2, 1.62), (0, 0, 1.62))}},
    "hallway": {
        "about": "long dark house hallway with doors on both sides and a window at the far end",
        "hero": {"near": (0, -1.0, 0)},
        "creature": {"end": (0, -13.5, 0), "mid": (0, -8.0, 0), "close": (0, -3.5, 0)},
        "cams": {"pov": ((0.25, 1.4, 1.55), (0, -13, 1.1)), "hero": ((0.5, -4.6, 1.6), (0, -1.0, 1.3)),
                 "creature_low": ((0.3, -1.4, 0.5), (0, -3.5, 2.2))},
    },
    "school": {
        "about": "empty school corridor at night with lockers and an EXIT sign",
        "hero": {"near": (0, -1.0, 0)},
        "creature": {"end": (0, -13.5, 0), "mid": (0, -8.0, 0), "close": (0, -3.5, 0)},
        "cams": {"pov": ((0.25, 1.4, 1.55), (0, -13, 1.1)), "hero": ((0.5, -4.6, 1.6), (0, -1.0, 1.3)),
                 "creature_low": ((0.3, -1.4, 0.5), (0, -3.5, 2.2))},
    },
    "kitchen": {
        "about": "kitchen at night: counters, fridge, table, a dark doorway to the rest of the house",
        "hero": {"table": (0.4, 0.3, 0), "fridge": (1.6, -1.4, 0)},
        "creature": {"doorway": (-3.7, 1.5, 0), "behind": (-0.9, -2.0, 0)},
        "cams": {"wide": ((2.6, 2.6, 2.4), (-0.5, -0.5, 1.0)), "hero": ((1.6, 2.4, 1.6), (0.4, 0.3, 1.3)),
                 "doorway": ((1.5, 0.2, 1.5), (-3.7, 1.5, 1.5)), "creature_low": ((-2.0, 1.2, 0.5), (-3.7, 1.5, 2.1))},
    },
    "bathroom": {
        "about": "small tiled bathroom with a mirror over the sink",
        "hero": {"mirror": (0, -0.4, 0)},
        "creature": {"reflection": (0, -2.7, 0), "behind": (0.2, 1.2, 0)},
        "cams": {"mirror": ((0.35, 1.62, 1.8), (0, -2.7, 1.65)), "hero": ((0.9, -1.45, 1.7), (0, -0.4, 1.4)),
                 "wide": ((1.4, 1.5, 2.3), (-0.3, -1.0, 1.0))},
    },
    "basement": {
        "about": "concrete basement with a single swinging light bulb, boxes and a furnace",
        "hero": {"stairs": (2.5, 2.2, 0), "center": (0.3, 0.6, 0)},
        "creature": {"corner": (-3.2, -3.2, 0), "boxes": (-1.8, -2.4, 0)},
        "cams": {"wide": ((3.3, 3.3, 2.2), (-1, -1, 1.0)), "hero": ((1.0, -0.9, 1.5), (0.3, 0.6, 1.2)),
                 "corner": ((1.2, 1.4, 1.4), (-3.2, -3.2, 1.3)), "creature_low": ((-1.6, -1.4, 0.4), (-3.2, -3.2, 1.9))},
    },
    "forest": {
        "about": "empty road through a dark forest at night",
        "hero": {"road": (0, 0, 0)},
        "creature": {"treeline": (2.4, -11, 0), "road_far": (0, -22, 0), "close": (0.8, -4.0, 0)},
        "cams": {"wide": ((1.5, 6.0, 2.5), (0, -10, 1.0)), "hero": ((0.6, -3.2, 1.5), (0, 0, 1.3)),
                 "pov": ((0.2, 1.5, 1.6), (0, -20, 1.4)), "creature_low": ((0.5, -1.8, 0.5), (0.8, -4.0, 2.1))},
    },
    "living_room": {
        "about": "dark living room lit only by a TV showing static, a couch, a window with curtains",
        "hero": {"center": (0, 0.2, 0), "tv": (0.9, -1.6, 0)},
        "creature": {"window": (-2.93, 0.6, 1.45), "behind_couch": (0.2, 2.6, 0), "corner": (-2.3, -2.3, 0)},
        "cams": {"wide": ((2.6, 2.6, 2.2), (-0.5, -0.8, 1.0)), "hero": ((0.6, -1.9, 1.5), (0, 0.2, 1.25)),
                 "tv": ((-0.6, 1.0, 1.3), (0.3, -2.8, 0.9)), "behind_couch": ((0.7, -1.9, 1.5), (0.2, 2.6, 1.5)),
                 "corner": ((1.6, 1.4, 1.5), (-2.3, -2.3, 1.4)), "window": ((1.2, 0.2, 1.45), (-2.95, 0.6, 1.5))},
    },
    "attic": {
        "about": "low dusty attic with wooden beams, boxes, furniture under white sheets and a small round window",
        "hero": {"center": (0, 0.5, 0), "hatch": (1.8, 2.8, 0)},
        "creature": {"sheet": (-1.8, -2.6, 0), "window": (0, -3.85, 1.35), "corner": (2.2, -3.2, 0)},
        "cams": {"wide": ((2.4, 3.6, 1.9), (-0.5, -2, 1.0)), "hero": ((0.5, -2.0, 1.4), (0, 0.5, 1.15)),
                 "sheet": ((1.1, 0.8, 1.3), (-1.8, -2.6, 1.1)), "corner": ((-0.4, 1.2, 1.3), (2.2, -3.2, 1.2)),
                 "window": ((0.2, 0.9, 1.3), (0, -3.9, 1.4))},
    },
}

HEROES = ["boy", "girl", "man", "woman"]
POSES = ["stand", "arms_up", "phone", "sit_phone", "back"]
MOODS = ["neutral", "worried", "scared"]
CREATURES = {"thing": "very tall woman-like thing in a pink dress, long arms, glowing eyes, too-wide grin",
             "shadow": "tall black shadow figure with a hat and two white eyes",
             "doll": "small creepy doll with button eyes and a stitched smile",
             "eyes": "only a pair of glowing red eyes in the dark",
             "twin": "an exact copy of the hero with black eyes and a huge grin",
             "granny": "Grandma with grey hair, glasses and a cardigan, but with black eyes and a long grin (use for the twist)",
             "smiler": "only a pale floating face with a huge grin and two long hands in the dark",
             "crawler": "pale thin figure crawling on all fours with very long limbs"}
MOVES = ["", "walk", "run", "back_away", "turn"]   # hero movement in a shot ("turn" = from behind to facing camera)
SERIES = {"grandmas_rules": "Grandma's Rules: Grandma leaves strange rules for the house; each episode one rule is broken"}
LIMITS = {"shots": (5, 8), "words": (50, 75), "shot_words": 16}   # 22 Dec: 25-32 second videos
VOICE_ROLES = ["narrator", "creature", "whisper", "man", "child"]
FX = ["knock", "buzz", "sting", "slam", "heartbeat", "creak", "ding", "click"]


def validate(story):
    """Fix or reject a writer's story. Returns (story, problems)."""
    probs = []
    if story.get("hero") not in HEROES:
        story["hero"] = "boy"
    shots = story.get("shots") or []
    lo, hi = LIMITS["shots"]
    if not (lo <= len(shots) <= hi):
        probs.append(f"{len(shots)} shots (need {lo}-{hi})")
    for i, s in enumerate(shots):
        s["id"] = f"s{i + 1}"
        st = s.get("set")
        if st not in SETS:
            probs.append(f"shot {i + 1}: unknown set {st}"); continue
        if s.get("cam") not in SETS[st]["cams"]:
            s["cam"] = next(iter(SETS[st]["cams"]))
        h = s.get("hero")
        if h:
            if h.get("spot") not in SETS[st]["hero"]:
                s["hero"] = None if not SETS[st]["hero"] else dict(h, spot=next(iter(SETS[st]["hero"])))
            if s["hero"]:
                if s["hero"].get("pose") not in POSES: s["hero"]["pose"] = "stand"
                if s["hero"].get("mood") not in MOODS: s["hero"]["mood"] = "neutral"
                if s["hero"]["pose"] == "sit_phone" and not (st == "bedroom" and s["hero"]["spot"] == "bed"):
                    s["hero"]["pose"] = "phone"
                if st == "bedroom" and s["hero"]["spot"] == "bed":
                    s["hero"]["pose"] = "sit_phone"
                if s["hero"].get("move") not in MOVES or s["hero"]["pose"] == "sit_phone":
                    s["hero"]["move"] = ""
        c = s.get("creature")
        if c:
            if c.get("type") not in CREATURES or c.get("spot") not in SETS[st]["creature"]:
                s["creature"] = None
        if st == "phone" and not s.get("phone"):
            probs.append(f"shot {i + 1}: phone shot without phone text")
        s["fx"] = [f for f in (s.get("fx") or []) if f.split("@")[0] in FX]
        if s.get("voice_role") not in VOICE_ROLES:
            s["voice_role"] = "narrator"
        if len(s.get("text", "").split()) > LIMITS["shot_words"]:
            probs.append(f"shot {i + 1}: narration too long")
    words = sum(len(s.get("text", "").split()) for s in shots)
    lo, hi = LIMITS["words"]
    if not (lo <= words <= hi):
        probs.append(f"{words} words (need {lo}-{hi})")
    if story.get("series") and story["series"] not in SERIES:
        story["series"] = ""
    ids = [s["id"] for s in shots]
    if story.get("cold_open") not in ids:
        cre = [s["id"] for s in shots if s.get("creature")]
        story["cold_open"] = cre[-1] if cre else (ids[-1] if ids else "")
    return story, probs
