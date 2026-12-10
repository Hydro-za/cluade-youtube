# Animated Shorts

Turns a script and a voiceover into a finished vertical YouTube Short (1080x1920, 30 fps, H.264 + AAC):
flat 2D cut-out characters inside detailed 3D Blender sets, with ink outlines, volumetric light, phrase captions,
sound effects and a loudness-normalised mix.

**Next videos** move to three.js + Remotion (minutes to render instead of hours) with simpler, more expressive
RicksClips-style characters; Blender stays for look tests and props. The plan is in the "Next videos" section of
`.claude/skills/blender-shorts/SKILL.md`.

## Make a video
1. Put `script.txt` (narration) and `voice.wav` in `videos/<slug>/`.
2. `python pipeline/run.py videos/<slug>`: word timing; it then asks for `videos/<slug>/storyboard.json`
   (reference: `docs/STORYBOARD.md`, full example: `videos/vesna/storyboard.json`).
3. Run it again: it builds the scene and renders `work/storyboard.jpg` (three stills per shot). Fix weak shots.
   `--draft` renders a half-size draft MP4.
4. `python pipeline/run.py videos/<slug> --approve`: full render (about 1-2 h for 45 s on an RTX 2050), captions,
   mix (-14 LUFS, -2 dBTP), encode and QA (`qa/report.json`, `qa/sheet.jpg`). It resumes if stopped.

With Claude Code, just say "make videos/<slug>": the `blender-shorts` skill (`.claude/skills/blender-shorts/SKILL.md`)
holds the workflow, the quality bar and the pitfalls already solved.

## Needs
Blender 5.3 (`BLENDER` env var if not at the default path), ffmpeg with libass, Python 3.13 with numpy, Pillow and
faster-whisper. Textures and models are CC0 from Poly Haven and are not in the repository: download them into
`assets/textures/` and `assets/models/` (models: `python -I pipeline/tools/fetch_models.py assets/models fir_tree_01 fir_sapling_medium mountainside dead_tree_trunk boulder_01 rock_07`, about 360 MB).

## Docs
- `docs/ARCHITECTURE.md`: stages and tools
- `docs/STORYBOARD.md`: every storyboard field, action and camera option
- `docs/CHARACTERS.md`: adding your own character design
