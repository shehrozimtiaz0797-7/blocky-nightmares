"""3D blocky kit (owner approved 22 Dec 2026): what a daily story may use. Shared by kit3d_build.py and the writers.
Coordinates are relative to the set origin. Cameras: two keys (start, end), each (location, look-at).
A story is a series part (45-60 s). Actors are blocky 3D characters; each shot lists what each actor does.
"""

ORIGIN = {"office": (3000, 0, 0), "corridor": (3100, 0, 0), "hall": (3200, 0, 0), "control": (3300, 0, 0),
          "lockers": (3400, 0, 0)}

LOCKX = [-3.6, -2.6, -1.6, -0.6, 0.4, 1.4, 2.4, 3.4]
LY = 3.1

SETS = {
    "office": {
        "about": "manager's office: desk with a lamp, shelves of toy boxes, window with blinds, door",
        "spots": {"door": (2.4, 2.8), "desk_front": (0.4, -0.2), "behind_desk": (0, -2.2), "shelf": (-2.2, -2.4),
                  "window": (3.0, -0.8), "center": (-0.9, 0.9)},
        "cams": {"wide": [((-3.2, 2.9, 3.2), (0.6, -0.8, 1.6)), ((-2.6, 2.2, 2.9), (0.2, -1.2, 1.7))],
                 "desk": [((1.7, 0.4, 2.55), (0, -2.2, 2.35)), ((1.4, 0.0, 2.5), (0, -2.2, 2.4))],
                 "door": [((-0.6, -2.4, 2.4), (2.4, 2.8, 1.6)), ((-0.3, -2.0, 2.3), (2.4, 2.8, 1.7))]},
    },
    "corridor": {
        "about": "long factory corridor with lockers, pipes, yellow-black floor stripes, strip lights, red EXIT at the end",
        "spots": {"start": (0, -1), "lockers": (-1.2, -8), "mid": (0, -12), "far": (0, -24), "end": (0, -35)},
        "cams": {"follow": [((0.7, 3.5, 3.2), (0, -6, 1.8)), ((0.7, -6.5, 3.2), (0, -16, 1.8))],
                 "toward": [((-0.5, -12, 2.4), (0, -26, 1.8)), ((-0.5, 0.5, 2.6), (0, -12, 1.9))],
                 "low": [((0.6, -2, 0.6), (0, -20, 1.6)), ((0.6, -3, 0.6), (0, -20, 1.7))],
                 "far_end": [((0.4, -38, 2.8), (0, -10, 1.8)), ((0.4, -36.5, 2.7), (0, -10, 1.8))]},
    },
    "hall": {
        "about": "huge factory hall: a long conveyor belt with moving toy boxes, 8 work posts, hazard-striped pillars, crates, hanging lamps",
        "spots": {"entrance": (-13, 6), "floor": (-9, 3.2), "center": (0, 4), "crates": (-10.5, 7.5), "far": (10, 8),
                  "belt_1": (-10.5, -3.75), "belt_2": (-7.5, -3.75), "belt_3": (-4.5, -3.75), "belt_4": (-1.5, -3.75),
                  "belt_5": (1.5, -3.75), "belt_6": (4.5, -3.75), "belt_7": (7.5, -3.75), "belt_8": (10.5, -3.75),
                  "behind_workers": (-6.3, -5.2)},
        "cams": {"wide": [((6, 14, 8.0), (-2, -2, 1.0)), ((4, 12, 6.2), (-3, -2, 1.2))],
                 "workers_back": [((-4.5, -9.0, 3.0), (-4.5, -3.75, 2.1)), ((-4.5, -7.6, 2.8), (-4.5, -3.75, 2.2))],
                 "belt": [((-12, -6.5, 2.2), (4, -2, 1.4)), ((-6, -6.5, 2.2), (10, -2, 1.4))],
                 "floor": [((-5.5, 8.5, 2.6), (-9.5, 3.0, 1.6)), ((-6.2, 7.5, 2.5), (-9.5, 3.0, 1.7))]},
    },
    "control": {
        "about": "control room: a wall of 24 camera monitors, desk with keyboard, chair",
        "spots": {"monitors": (-0.3, -1.2), "door": (3.0, 2.2), "corner": (-3.2, 2.2)},
        "cams": {"back": [((1.6, 2.6, 3.0), (-0.4, -2.9, 1.8)), ((1.2, 1.6, 2.8), (-0.4, -2.9, 1.9))],
                 "screens": [((0.2, 0.2, 2.2), (-0.4, -2.9, 2.0)), ((0.0, -0.4, 2.2), (-0.6, -2.9, 2.1))],
                 "door": [((-1.5, -1.6, 2.6), (3.0, 2.2, 1.6)), ((-1.2, -1.2, 2.5), (3.0, 2.2, 1.7))]},
    },
    "lockers": {
        "about": "locker room: a row of 8 metal lockers (locker_1..locker_8) with slit vents, a bench, a flickering tube light",
        "spots": {"entrance": (-2.0, -1.4), "bench": (0.0, -0.1), "middle": (0.8, -1.5),
                  **{f"locker_{k + 1}": (LOCKX[k], LY - 1.0) for k in range(8)}},
        "cams": {"wide": [((3.5, -4.2, 3.0), (-0.5, 1.5, 1.4)), ((2.6, -3.4, 2.8), (-0.6, 2.6, 1.6))],
                 "bench": [((-2.5, -3.5, 2.4), (0.5, 0.5, 1.4)), ((-2.0, -3.0, 2.3), (0.5, 0.5, 1.5))]},
    },
}
# special cameras for any set: "close" (needs "on": actor id), "follow_actor" (needs "on"), "slits" (lockers only:
# from inside the locker given by "locker": 1-8, looking out through the vents)

LOOKS = {"boy": "teen in a red hoodie (default hero)", "girl": "teen girl in purple, long hair", "man": "man in a blue shirt",
         "woman": "woman in yellow, long hair", "old_man": "old manager: grey hair, glasses, brown suit",
         "guard": "security guard in navy uniform and cap", "worker": "pale night-shift worker: grey overalls, yellow cap, frozen smile",
         "shadow": "pitch-black figure with two white eyes"}
ACTS = ["stand", "walk", "run", "talk", "point", "work", "turn_head", "look_back", "peek", "hide", "sit"]
MOODS = ["neutral", "happy", "scared"]
FACE = "camera | away | <spot> | <actor id>  (only for acts that do not move)"
LIGHTS = ["normal", "flicker", "red", "dark"]
FX = ["knock", "buzz", "sting", "slam", "heartbeat", "creak", "ding", "click", "rumble", "drone", "musicbox"]
VOICE_ROLES = ["narrator", "creature", "whisper", "man", "child"]
LIMITS = {"shots": (8, 12), "words": (95, 135), "shot_words": 22}
SERIES = {"night_shift": "The Night Shift: a teen takes the night job at an empty toy factory; the smiling night workers are not human. "
                         "Rule: never talk to the night workers. Part 1 is done (he hid in a locker, a worker whispered "
                         "'Why are you talking to us?', and every worker turned its head)."}


def spot_ok(st, sp):
    return sp in SETS.get(st, {}).get("spots", {})


def validate(story):
    """Fix small things, report real problems. Returns (story, problems)."""
    P = []
    cast = story.setdefault("cast", {})
    cast.setdefault("hero", story.get("hero_look", "boy"))
    for k, v in list(cast.items()):
        if v not in LOOKS:
            P.append(f"cast {k}: unknown look {v}")
    shots = story.get("shots") or []
    lo, hi = LIMITS["shots"]
    if not (lo <= len(shots) <= hi):
        P.append(f"{len(shots)} shots (need {lo}-{hi})")
    ids = []
    for i, s in enumerate(shots):
        s["id"] = s.get("id") or f"s{i + 1}"
        ids.append(s["id"])
        st = s.get("set")
        if st not in SETS:
            P.append(f"shot {i + 1}: unknown set {st}"); continue
        cam = s.get("cam")
        if cam not in SETS[st]["cams"] and cam not in ("close", "follow_actor", "slits"):
            s["cam"] = next(iter(SETS[st]["cams"]))
        if s["cam"] in ("close", "follow_actor") and s.get("on") not in [a.get("who") for a in s.get("actors", [])]:
            P.append(f"shot {i + 1}: cam {s['cam']} needs 'on' = an actor in this shot")
        if s["cam"] == "slits" and (st != "lockers" or not (1 <= int(s.get("locker", 0) or 0) <= 8)):
            P.append(f"shot {i + 1}: slits cam needs set lockers and locker 1-8")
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
            if a.get("act") == "hide" and not str(a.get("to", "")).startswith("locker_"):
                P.append(f"shot {i + 1}: hide needs to = locker_N")
            if a.get("mood", "neutral") not in MOODS:
                a["mood"] = "neutral"
        cr = s.get("crowd")
        if cr is True or (cr is not None and not isinstance(cr, dict)):
            s["crowd"] = cr = {"heads": True} if cr else None  # 23 Dec: crowd: true crashed the 3D build
            if cr is None: s.pop("crowd", None)
        if cr and st != "hall":
            P.append(f"shot {i + 1}: crowd (belt workers) only in the hall")
        if s.get("light", "normal") not in LIGHTS:
            s["light"] = "normal"
        s["fx"] = [f for f in (s.get("fx") or []) if f.split("@")[0] in FX]
        if s.get("voice_role", "narrator") not in VOICE_ROLES:
            s["voice_role"] = "narrator"
        if len(s.get("text", "").split()) > LIMITS["shot_words"]:
            P.append(f"shot {i + 1}: narration too long")
    words = sum(len(s.get("text", "").split()) for s in shots)
    lo, hi = LIMITS["words"]
    if not (lo <= words <= hi):
        P.append(f"{words} words (need {lo}-{hi})")
    if story.get("cold_open") not in ids:
        story["cold_open"] = ids[-2] if len(ids) > 1 else (ids[0] if ids else "")
    return story, P
