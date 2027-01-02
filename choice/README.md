# Would You Survive? - choice Shorts (the only style of this channel since 31 Dec 2026)

You sit in the danger yourself (first person, 3D). Three things light up, you pick a number before the countdown ends, two wrong picks are shown, then the right one with a true safety rule. 25-32 seconds.
Owner: "bs yehi style lagao ab sy wys par isi time par old na chaly ab". Phone stories (phone/) and kit3d stories are over.

## How it runs (no Claude needed)
- `.github/workflows/wys-choice.yml`, twice a day: takes the next items with `"ok": true` (lowest `n`), fills the free slots of `phone/slots.json` for the next 38 hours, renders, uploads (scheduled) to YouTube and TikTok, writes `history-wys.json`. Facebook and Instagram: `blocky/xpost_wys.py`.
- `dry: true` + `item: id` renders to branch `v/<id>` only (final.mp4, sheet.jpg), uploads nothing. LOOK at the sheet, then set `"ok": true`.
- `wys-plates.yml` renders the places of `choice/sets.py` once to branch `choice-plates` (`SET_base.png`, `_alt`, `_mask`, sometimes `_done`). Only needed when a place is added or changed.

## Places and the things in them (tags)
| set | tags | alt picture is |
|---|---|---|
| kitchen | pan, lid, jug (water), tap, jar (flour), knob, towel, switch, window | firelight (done = lid on the pan) |
| field (sky storm) | car, tree, ground, house | lightning light |
| ice (sky dusk) | front (thin ice), trail (your footprints), cabin | cold and dark |
| bedroom | door, bed, desk, window, lamp, phone, alarm | red light, fire behind the door |
| lift | doors, panel (yellow bell), hatch, rail | light off, red |
| forest (sky night) | tree, path, stream, pack, eyes (mountain lion, only visible with alt = 1) | the animal is there |
| sea (sky day) | beach, rocks, side (buoys along the shore) | darker |
| pool (sky day) | pool (the water), ring (life ring on a post), ladder, chair, sign (3 FT marks), swimmer (only with alt = 1) | a friend in trouble in the deep end |
| living | heater (glowing, by the right curtain), curtain (both, use "x": 863 for the right one), sofa (with a blanket), strip (power strip on the floor), candle (on the table), phone, lamp, window | warmer, dimmer, the heater glows more |
| shore (sky day) | shore (wet sand at the water's edge), hill (green hill with a HIGH GROUND sign), tower (lifeguard tower), log (driftwood), rocks (in the water, right) | the sea has drained far out |
| car | own film (choice/car_film.py), only for the sinking car | |

## An item: `choice/items/wyc-NAME.json` (copy the nearest one)
- `id` = file name, `n` = order, `ok` false until looked at, `style` "wys_choice", `set`, optional `sky`, `title` (under 60 characters + " #shorts"), `hook`, `keywords` (4), `source` (official page).
- `shots`: exactly 9 lines: 0 the danger, 1-3 "One. ...", "Two. ...", "Three. ...", 4 "Choose. Now.", 5 and 6 the two wrong picks ("The door? ..."), 7 the right thing in 3-4 short sentences, 8 "Did you pick number X?".
- `head` (2 lines), `choices` ([tag, SHORT LABEL] x 3), `right` (1-3), `wrong` ([number, "LABEL?", [line, line]] x 2, same order as lines 5 and 6), `steps` (3) with `cues` = word number in line 7 where each step appears, `note`, optional `clock` (6 numbers in seconds), `focus` (tag for the first picture), optional `zoom`, `wfocus`, `rfocus`.
- `fx`: time points are LINE.FRACTION (5.40 = 40 % of line 5). Kinds with `p` [[time, value], ...]: alt, done, smoke, rain, snow, frost, breath, water (pixel height), dark, shake, dizzy, dust, tornado, fire (on, dy, w, h), ground (on), crack (on), arrow (a, b, c). Kinds with `at`: bolt, splash.
- `snd`: `bed` fire | rain | wind | room | forest | sea | alarm | quake | storm, `hits` [[time, thunder | far | boom | clang | crack | plunge | creak | knock | bell | growl]].

## Rules
- The advice must be true: check it on an official page (weather.gov, ready.gov, cdc.gov, nps.gov, usfa/nfpa, cpsc.gov ...) and put that page in `source`. If experts disagree, do not make it.
- The three choices look the same (same yellow) until the answer. Change the number of the right answer from video to video.
- Kids and teens watch: no blood, no dead people, nothing sexual, no weapons, no self-harm, no real people or brands. Never show something dangerous as a thing to try.
- Never the same danger twice in 30 days.
