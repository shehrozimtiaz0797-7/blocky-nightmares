"""New channel test (owner 22 Dec 2026): "What If?" 3D science Shorts. Test only, not uploaded.
Facts: tides without the Moon would be roughly a third (Sun's tide ~46% of the Moon's); the Moon steadies Earth's tilt;
lunar tides slow Earth's spin; the Moon recedes ~3.8 cm per year; many corals and sea turtles use moonlight.
"""

VOICE = "en-US-AndrewMultilingualNeural"
RATE = "+4%"
PITCH = "+0Hz"
PAD = 0.35
TITLE = "What If the Moon Disappeared Tonight? 🌙 #shorts"
HOOK = "What would really happen to Earth if the Moon vanished? The answer is stranger than you think."
STORY_ID = "whatif_moon"
DATA = {"cold_open": "none"}

SHOTS = [
    {"id": "vanish", "text": "What if the Moon disappeared tonight?"},
    {"id": "dark", "text": "First, every night would be much darker. No more moonlight, anywhere on Earth."},
    {"id": "tides", "text": "Ocean tides would shrink to about one third of their size."},
    {"id": "tilt", "text": "The Moon also keeps Earth's tilt steady. Without it, our seasons could slowly go wild."},
    {"id": "spin", "text": "Earth's days would stop getting longer, because the Moon is the brake on our spin."},
    {"id": "ocean", "text": "And corals and sea turtles that follow moonlight would lose their guide."},
    {"id": "back", "text": "Good news: the Moon is only drifting away about four centimeters a year. Follow for more What Ifs."},
]

KEYWORDS = {"moon", "disappeared", "darker", "moonlight", "tides", "third", "tilt", "seasons", "days", "spin",
            "corals", "turtles", "centimeters", "what", "ifs"}

SFX = [
    ("vanish", 0.62, "sting"),
    ("dark", 0.0, "drone"),
    ("tides", 0.2, "ding"),
    ("tilt", 0.25, "ding"),
    ("spin", 0.2, "ding"),
    ("back", 0.15, "musicbox"),
]
