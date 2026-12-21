"""Blocky Nightmares, 3D blocky style test (22 Dec 2026): "The Night Shift", part 1. Original story.
Rendered by blocky/facility_build.py (sets: office, corridor, factory hall, control room, locker room).
"""

VOICE = "en-US-AndrewMultilingualNeural"
RATE = "+6%"
PITCH = "-4Hz"
PAD = 0.32
TITLE = "I Took the Night Shift at an Empty Toy Factory 😨 (Part 1) #shorts"
HOOK = "The manager gave me one rule: never talk to the night workers. I never said a word. They still found me. 😨"
STORY_ID = "factory1"

WORKER = {"voice": "en-US-AriaNeural", "rate": "-12%", "pitch": "-10Hz", "fx": "far"}

SHOTS = [
    {"id": "office", "text": "A toy factory hired me for one night shift. Two hundred dollars. Easy money."},
    {"id": "boss", "text": "The old manager gave me one rule. Never talk to the night workers."},
    {"id": "patrol", "text": "At midnight, I started my first patrol."},
    {"id": "hall", "text": "The machines were already running. And the workers were already there."},
    {"id": "smile", "text": "They didn't blink. They didn't breathe. They just smiled."},
    {"id": "monitors", "text": "In the control room, I counted them on the cameras. Twelve workers."},
    {"id": "thirteen", "text": "Then I counted again. Thirteen."},
    {"id": "run", "text": "Something was walking right behind me. So I ran."},
    {"id": "hide", "text": "I hid inside a locker and held my breath."},
    dict(id="slits", text="Why are you talking to us?", **WORKER),
    {"id": "heads", "text": "But I never said a word. Follow for part two."},
]

DATA = {"cold_open": "slits"}

KEYWORDS = {"factory", "night", "rule", "never", "workers", "smiled", "twelve", "thirteen", "ran", "locker", "breath",
            "talking", "word", "two"}

SFX = [
    ("office", 0.0, "musicbox"),
    ("patrol", 0.0, "drone"),
    ("hall", 0.05, "rumble"),
    ("smile", 0.55, "sting"),
    ("monitors", 0.1, "buzz"),
    ("thirteen", 0.25, "sting"),
    ("run", 0.0, "heartbeat"),
    ("hide", 0.55, "slam"),
    ("slits", 0.0, "sting"),
    ("heads", 0.45, "sting"),
]
