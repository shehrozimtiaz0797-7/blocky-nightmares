"""25 Dec: one video went out 10 s long because picture parts were missing. Never upload a cut-off video.
27 Dec: this check stood inside an if-block of render.yml as a here-document; bash could not read it, so all 4 finished videos of 27 Dec were not uploaded. Now a file."""
import json, subprocess
want = json.load(open("out/timing.json"))["total"]
got = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "out/final.mp4"], capture_output=True, text=True).stdout)
print("final", got, "story", want)
if got < want * 0.9: raise SystemExit("video is cut off, not uploading: render again")
