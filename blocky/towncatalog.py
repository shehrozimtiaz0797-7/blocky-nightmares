"""Blocky Nightmares "town stories" kit (24 Dec 2026, owner asked for 2-2.5 min story videos in the style of popular
blocky-town TikToks): what a long story may use.
WRITERS: first read the newest "Blocky Nightmares" ideas in https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/main/competitors/ideas.md
(competitor watcher, updated daily). Learn the situation and hook type only, never copy.
 All sets and characters are original boxes (no outside assets).
Shared by blocky/town_build.py and the writers. Coordinates are relative to the set origin.
Cameras: two keys (start, end), each (location, look-at). Special cams for any set: "close" and "follow_actor"
(both need "on": an actor id in the shot).
"""

ORIGIN = {"street": (5000, 0, 0), "school": (5600, 0, 0), "townhall": (6200, 0, 0), "bedroom": (6800, 0, 0),
          "graveyard": (7400, 0, 0)}

HOUSE_Y = [-42, -28, -14, 0, 14, 28, 42]   # houses on both sides of the street (x = +-13); the hero's is (+13, 0)

SETS = {
    "street": {
        "about": "small-town street: road, sidewalks, picket fences, two-storey houses with gable roofs, round trees, "
                 "street lamps, a telephone pole covered in MISSING posters. The hero's house is on the right (porch), "
                 "the neighbor's house faces it.",
        "spots": {"road": (0, 0), "road_far": (0, -30), "sidewalk": (5.2, -6), "sidewalk_far": (5.2, -24),
                  "porch": (7.6, 0.8), "porch_side": (7.6, -1.6), "lawn": (6.8, -4.5), "neighbor_porch": (-7.6, 0.4),
                  "neighbor_lawn": (-6.8, -3.5), "pole": (5.0, 8.2),
                  **{f"door_{k + 1}": (7.6 * (1 if k % 2 == 0 else -1), y + 0.8) for k, y in enumerate(HOUSE_Y)}},
        "cams": {"wide": [((-3.5, -26, 9.5), (4, 2, 1.5)), ((-3.0, -22, 8.0), (4, 3, 1.5))],
                 "street": [((2.6, -16, 1.9), (5.2, 6, 1.6)), ((2.6, -12, 1.9), (5.2, 8, 1.6))],
                 "house": [((-2.5, -5.5, 2.2), (9.5, 1.5, 3.0)), ((-1.8, -4.2, 2.0), (9.5, 1.0, 2.6))],
                 "neighbor": [((3.0, -5.0, 2.0), (-9.0, 1.0, 2.4)), ((2.4, -4.0, 1.9), (-9.0, 0.6, 2.2))],
                 "porch_high": [((8.2, -5.0, 4.8), (7.4, 0.8, 0.9)), ((8.2, -4.6, 4.6), (7.4, 0.8, 1.0))],
                 "pole": [((3.2, 7.4, 2.1), (5.8, 8.2, 2.0)), ((3.7, 7.6, 2.05), (5.8, 8.2, 2.0))],
                 "doors": [((-0.8, -48, 2.6), (1.5, -10, 1.4)), ((-0.8, -44, 2.4), (1.5, -6, 1.4))]},
    },
    "school": {
        "about": "school hallway: blue lockers on both sides, checker tile floor, ceiling light panels, classroom doors, "
                 "a trophy case and school banners",
        "spots": {"start": (0, 0), "lockers": (-1.9, -6), "mid": (0, -10), "far": (0, -22), "end": (0, -28),
                  "kid_1": (-1.9, -13), "kid_2": (1.9, -15), "kid_3": (-1.9, -17.5), "kid_4": (1.9, -11),
                  "kid_5": (1.9, -19.5), "kid_6": (-1.9, -21)},
        "cams": {"hall": [((0.6, 4.0, 2.4), (0, -14, 1.7)), ((0.6, 1.5, 2.3), (0, -16, 1.7))],
                 "toward": [((-0.4, -24, 2.2), (0, -8, 1.8)), ((-0.4, -21, 2.2), (0, -6, 1.8))],
                 "side": [((2.2, -4.0, 2.2), (-1.9, -7.5, 1.7)), ((2.2, -5.0, 2.1), (-1.9, -7.0, 1.8))]},
    },
    "townhall": {
        "about": "town square: a white town hall with columns, wide steps, a triangle roof with a clock, a flagpole, "
                 "trees and lamps on a paved plaza",
        "spots": {"plaza": (0, 6), "plaza_left": (-4, 4), "steps": (0, -3.5, 0.5), "top": (0, -6.2, 1.0), "door": (0, -8.8, 1.0),
                  "flag": (6, 2)},
        "cams": {"front": [((0, 22, 3.0), (0, -6, 4.5)), ((0, 17, 2.4), (0, -6, 4.2))],
                 "steps": [((3.5, 4.0, 2.0), (0, -4.5, 2.6)), ((2.8, 3.0, 1.9), (0, -4.5, 2.7))],
                 "low": [((0.8, 0.5, 0.7), (0, -7, 3.6)), ((0.8, 1.5, 0.7), (0, -7, 3.8))]},
    },
    "bedroom": {
        "about": "the hero's bedroom at home: bed, desk with a lamp and a digital clock, posters, a window with curtains "
                 "looking at the street, a door",
        "spots": {"center": (0, 0.2), "bed": (-0.75, 0.9), "window": (0.5, -1.75), "door": (-1.9, -1.7), "desk": (1.0, 1.3)},
        "cams": {"room": [((1.9, -1.7, 2.3), (-1.2, 1.4, 0.9)), ((1.6, -1.4, 2.2), (-1.2, 1.4, 1.0))],
                 "window": [((-1.2, 0.4, 2.1), (1.5, -2.5, 1.7)), ((-0.9, 0.1, 2.05), (1.5, -2.5, 1.7))],
                 "door": [((1.7, 1.4, 2.1), (-1.8, -2.4, 1.2)), ((1.5, 1.1, 2.05), (-1.8, -2.4, 1.25))],
                 "clock": [((2.05, 0.45, 1.25), (2.0, 1.55, 1.12)), ((2.02, 0.65, 1.2), (2.0, 1.55, 1.12))]},
    },
    "graveyard": {
        "about": "old graveyard behind the school: iron fence and gate, rows of crooked tombstones, dead trees, a small "
                 "stone chapel, the oldest grave in the middle with writing on it",
        "spots": {"gate": (0, 9), "path": (0, 3), "old_grave": (0, -3.4), "left": (-3.5, 0), "right": (3.5, 1)},
        "cams": {"wide": [((6, 14, 5.0), (0, -2, 1.0)), ((5, 12, 4.2), (0, -2, 1.1))],
                 "path": [((0.8, 12, 1.8), (0, -4, 1.5)), ((0.8, 8, 1.8), (0, -4, 1.5))],
                 "grave": [((0.05, -2.2, 1.25), (0, -5.0, 1.15)), ((0.05, -2.6, 1.22), (0, -5.0, 1.15))],
                 "name": [((0.05, -2.7, 0.9), (0, -5.0, 0.7)), ((0.05, -3.0, 0.88), (0, -5.0, 0.7))]},
    },
}

LOOKS = {"boy": "teen hero in a red hoodie", "girl": "teen girl, purple top, long hair", "man": "man in a blue shirt",
         "woman": "woman in a yellow coat, long hair", "old_man": "old mayor: grey hair, glasses, brown suit",
         "kid_green": "kid in a green hoodie", "kid_blue": "kid in a blue shirt", "kid_orange": "kid with orange hair",
         "shadow": "pitch-black figure with two white eyes"}
ACTS = ["stand", "walk", "run", "talk", "point", "turn_head", "look_back", "peek", "sit", "knock", "wave"]
MOODS = ["neutral", "happy", "scared", "angry", "creepy"]
TIMES = ["day", "dusk", "night"]
FX = ["knock", "buzz", "sting", "slam", "heartbeat", "creak", "ding", "click", "rumble", "drone", "musicbox", "bgm"]
VOICE_ROLES = ["narrator", "creature", "whisper", "man", "child", "mom"]
LIMITS = {"shots": (20, 36), "words": (260, 460), "shot_words": 28}


def spot_ok(st, sp):
    return sp in SETS.get(st, {}).get("spots", {})


def validate(story):
    """Fix small things, report real problems. Returns (story, problems)."""
    P = []
    cast = story.setdefault("cast", {"hero": "boy"})
    for k, v in list(cast.items()):
        if v not in LOOKS:
            P.append(f"cast {k}: unknown look {v}")
    shots = story.get("shots") or []
    lo, hi = LIMITS["shots"]
    if not (lo <= len(shots) <= hi):
        P.append(f"{len(shots)} shots (need {lo}-{hi})")
    for i, s in enumerate(shots):
        s["id"] = s.get("id") or f"s{i + 1}"
        st = s.get("set")
        if st not in SETS:
            P.append(f"shot {i + 1}: unknown set {st}"); continue
        if s.get("time", "day") not in TIMES:
            s["time"] = "day"
        cam = s.get("cam")
        if cam not in SETS[st]["cams"] and cam not in ("close", "follow_actor"):
            s["cam"] = next(iter(SETS[st]["cams"]))
        if s["cam"] in ("close", "follow_actor") and s.get("on") not in [a.get("who") for a in s.get("actors", [])]:
            P.append(f"shot {i + 1}: cam {s['cam']} needs 'on' = an actor in this shot")
        for a in s.get("actors", []):
            if a.get("who") not in cast:
                P.append(f"shot {i + 1}: actor {a.get('who')} is not in cast")
            if a.get("act", "stand") not in ACTS:
                a["act"] = "stand"
            if not spot_ok(st, a.get("at")):
                P.append(f"shot {i + 1}: {a.get('who')} at unknown spot {a.get('at')} in {st}")
            if a.get("to") and not spot_ok(st, a["to"]):
                P.append(f"shot {i + 1}: {a.get('who')} to unknown spot {a.get('to')} in {st}")
            if a.get("act") in ("walk", "run") and not a.get("to"):
                P.append(f"shot {i + 1}: {a.get('who')} {a['act']} needs 'to'")
            if a.get("mood", "neutral") not in MOODS:
                a["mood"] = "neutral"
        cr = s.get("crowd")
        if cr is not None:
            if not isinstance(cr, dict) or not cr.get("at"):
                P.append(f"shot {i + 1}: crowd must be {{'look': [...], 'at': [spots]}}")
            else:
                for sp in cr["at"]:
                    if not spot_ok(st, sp):
                        P.append(f"shot {i + 1}: crowd spot {sp} not in {st}")
        s["fx"] = [f for f in (s.get("fx") or []) if f.split("@")[0] in FX]
        if s.get("voice_role", "narrator") not in VOICE_ROLES:
            s["voice_role"] = "narrator"
        if len(s.get("text", "").split()) > LIMITS["shot_words"]:
            P.append(f"shot {i + 1}: narration too long")
    words = sum(len(s.get("text", "").split()) for s in shots)
    lo, hi = LIMITS["words"]
    if not (lo <= words <= hi):
        P.append(f"{words} words (need {lo}-{hi})")
    story["cold_open"] = "none"
    return story, P
