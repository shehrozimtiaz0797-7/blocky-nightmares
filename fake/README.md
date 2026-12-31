# Blocky Nightmares - which one is not human? (the only style of this channel since 31 Dec 2026)

Three blocky people who look the same stand in front of you at night. One of them is not human. The clue is in the picture from the first second. Countdown 3-2-1, then the answer, then the fake one shows his real face. 18-22 seconds.
Owner: "hn thek hai chala do asy he style mujh grow chaye channels" and "no body and blocky par b aj sari new style ki lagy videos". The town stories (town_build.py) are over.

## How it runs (no Claude needed)
`.github/workflows/blocky-fake.yml` twice a day: next items with `"ok": true` (lowest `n`) -> free slots 7, 10 AM, 5, 7 PM Malaysia of the next 38 hours -> pictures (scene.py), voice, film (film.py), upload (scheduled) to YouTube and TikTok, history.json. Facebook and Instagram: blocky/xpost.py.
`dry: true` + `item: id` only renders to branch `v/<id>`. LOOK at sheet.jpg, then set `"ok": true`.

## An item: `fake/items/fk-NAME.json` (copy the nearest one)
- `place`: porch, school, street (rain, bus stop), snow, park (light path, swings, slide, bench; good for shadow, float, feet, name, eyes).
- `cast`: shirt, pants, hair, skin, shoe, cap (colours 0-1), size (kids about .8), extra: tie, moustache, glasses, cap, apron, backpack, scarf, badge, box, dress, long, bun, tails. `each` (list of 3) can change single things per person. `names` (3 texts) = name tags.
- `acts` (3): smile, wave, cry, laugh, nod, stare, point, dance. `fake`: 1-3 (change it from video to video).
- `clue`: shadow (none), horns (a shadow that is not human, porch or snow), reflect (no mirror image, school or street), breath (no breath, snow), float (feet above the ground), feet (backwards), name (wrong tag), prints (no footprints, snow), eyes (never blinks), late (dances too late, all acts dance). For shadow, horns, reflect and prints use fake 2 (the floor in the middle is easy to see).
- `reveal`: lunge, dark, tall. `head`, `head2`, `look` (2 short lines each), `answer`, `she` true for women and girls.
- `title` (under 65 characters + " 😨 #shorts"), `hook`, `keywords`, `shots`: exactly 7 lines: 0 "Three ... . One of them is not ...", 1-3 "Number one is smiling." (must fit acts), 4 the hint, 5 "Did you find him?", 6 "It's number two. And now, he knows that you know."
## Rules
The clue must be true in the picture and visible on a phone. New people, new place, new clue every time; never the same clue twice in one day. No blood, no weapons, nothing sexual, no self-harm, no real people, brands or characters from games, nobody else's story. Say "one of them is not ..." (never "only one is real", the other two are normal).
