# Blocky Nightmares

Daily 3D blocky horror stories for the YouTube channel **Blocky Nightmares**.

- `blocky/*_build.py` Blender scene scripts (sets, characters, cameras, lights). Rendered with Cycles on GitHub Actions in 16 parallel parts.
- `blocky/<story>.py` story files: narration per shot, voices, keywords, sound events.
- `blocky/voice.py` narration (Edge neural voices) with word timings.
- `blocky/finish.py` captions, sound design, final mix.
- `.github/workflows/render.yml` run with mode=stills|full, scene=<script>, story=<module>. Output goes to branch `blocky-out`.

All stories, characters and sounds are original.
