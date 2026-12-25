# Phone stories (Would You Survive?)

**Writers: first read the newest "Would You Survive?" ideas in https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/main/competitors/ideas.md (competitor watcher, updated daily). Learn the situation and hook type only, never copy.**

Owner approved this look on 25 Dec 2026. A scary story told through phone messages and dark drawn rooms, 35-60 seconds, ending with an A or B choice.

- `catalog.py`: every place, state, figure, sound and voice a story may use, and `validate()`. Run `python3 phone/catalog.py stories/<id>.json`.
- `make.py`: voice, pictures, sound. `python3 phone/make.py stories/<id>.json out` (`--stills` makes only `sheet.jpg`).
- `scenes.py`: the 14 drawn places. To add a place write `s_<name>` (still part), its moving part in `draw()`, and add it to `PLACES`.
- `.github/workflows/phone.yml`: renders a story and puts `final.mp4`, `sheet.jpg` and `timing.json` on branch `v/<id>`. It uploads nothing; `publish.yml` with `channel: wys` does that.

Story shape: see `stories/wys-2026-12-27-1.json`. `who`: `n` = narrator, `me` = the viewer's own message, or a contact. `view`: `place` (default), `chat` or `call`. `chat` says whose conversation is open when the narrator talks over it. `notif` drops a message banner from another contact. `photo` sends a picture of a place. `voice` on a narrator line = somebody heard aloud. `buzz` = seconds until the phone lights up in the bedroom.

`make.py` stops on a bad story, a video under 24 or over 70 seconds, or a cut-off video; then nothing reaches the branch. Look at `sheet.jpg` before publishing: one picture per shot, in order.

Vary places, contacts, colors and who is texting. Do not use the same trick twice in a week. Never copy real app designs, logos or other creators' stories.
