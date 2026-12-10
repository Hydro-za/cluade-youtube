---
name: blender-shorts
description: Make a vertical (1080x1920) animated YouTube Short in this project's Blender pipeline. 2D cut-out characters in textured 3D Blender sets with ink lines, light shafts and depth of field, word-by-word captions, and a mixed, loudness-normalised MP4. Built to match the reference look studied in refs/cluade-youtube. Use whenever the owner asks for a new short/video/episode here, gives a script or voiceover, or says "make videos/<name>". Read its "Next videos" section first: from 2026-12-10 the owner wants new videos built with three.js + Remotion (cartoon-3d-short skill) plus the upgrades listed there, with Blender for look tests and props.
---

# blender-shorts

Turns `script.txt` + `voice.wav` into `videos/<slug>/out/<slug>.mp4`. All stages run from one command:
`python pipeline/run.py videos/<slug>`. It resumes from the latest finished stage and stops at a preview for review.
Read CLAUDE.md first: the output contract and QC checklist there are binding.

## Next videos: the upgrade route (owner's brief, 2026-12-10)
Vesna (videos/vesna) was the last video made fully in Blender. The owner found the style cheap next to RicksClips,
mostly the characters. Every next video gets these upgrades:
- **Tools** (all allowed, plus Node, ffmpeg, Python; ask before others). Blender to test the look, model modular props (houses, trees, fences, lamps, vehicles; export glTF)
  and try ink lines. three.js builds the world and Remotion renders it: the `cartoon-3d-short` skill
  (~/.claude/skills/claude-animated-shorts), approach of github.com/mromidev/claude-animated-shorts. Render time drops
  from hours (Blender, 4 GB GPU) to about 10 min. This project's CLAUDE.md output contract still wins over that skill's
  own rules: 1080x1920, 30 fps, H.264 + AAC, -14 LUFS / -2 dBTP, captions ON, and the QA in `pipeline/tools/qa.py`.
- **Characters (top priority), rules from the two reference videos, never their designs:** a big plain white circle
  head (~40 % of body height) with a thick dark-navy outline; a tiny simple face sitting a little low (short stroke
  brows, dot eyes, a small curve mouth); acting through a few swaps only: half-lidded eyes = smug, ring eyes + teeth
  grid = shock, brow angle = mood, plus preset laughing / whistling / shocked faces; a rounded bean torso in one flat
  colour or a simple pattern; thick stick limbs, no hands; identity from hat, bow tie, torso colour. Keep them simple.
  Motion has physics: bouncy steps that build, squash on landing, anticipation before a reaction.
- **Premium look:** hand-drawn ink outlines, lens blur / depth of field, smooth eased camera glides over frames instead of
  abrupt cuts, tuned shadow colours and a warm saturated grade.
- **World:** a colourful, painterly stylised 3D place built from modular props, soft light, crowds as small repeated cards.
- **Captions:** the reference uses 1-2 words at a time (white heavy sans, black outline, centred about 70 % down);
  Vesna used phrases. Ask the owner which before building.
- **Format:** 30 fps, about 45 s.
- **First step:** a short character + style test clip (one character walking with bounce, 3-4 expressions, a small
  street with ink and blur) shown to the owner before any full video.

## Before anything: read the look rules
Read the measured specs in `refs/cluade-youtube/claude-animated-shorts/animated-shorts/upstream/references/`:
`STYLE_BIBLE.md`, then the `reports/` you need (characters, lighting, grade, depth, motion, outlines). If `refs/` is
missing, clone it: `git clone --depth 1 -b feature/universal-animation-studio https://github.com/Hydro-za/cluade-youtube.git refs/cluade-youtube`.
That material is private study only: never upload, publish or copy his characters, props or shots. Take rules and
numbers from it, not designs. CLAUDE.md wins over the reports (captions are on).

## Steps
1. **Inputs.** `videos/<slug>/script.txt` (narration, never rewrite it unless asked) and `voice.wav`.
   No voiceover yet: offer the placeholder `powershell -File pipeline/tools/tts_placeholder.ps1 script.txt voice.wav 3`
   and say plainly that it is a placeholder.
   Fact-check the script's claims and flag anything doubtful to the owner before building.
2. **Timing.** Run `python pipeline/run.py videos/<slug>` once; it writes `work/words.json` and stops asking for a
   storyboard. Read the word times.
3. **Storyboard.** Write `videos/<slug>/storyboard.json` (field reference: `docs/STORYBOARD.md`; example:
   `videos/test10/storyboard.json`). Rules:
   - Illustrate every sentence literally; key the actions to words (`"because+6"`), not to raw frames.
   - Camera: holds with slow push, eased glides of 20+ frames, close-ups with shallow DOF and short `ink_far`.
   - Leave a caption band free: captions go to the first free band of 70 %, 28 %, 50 % of frame height; keep
     characters out of at least one of them per shot.
   - Characters: reuse `assets/characters/<rig>` (use `hue` for variety). The owner's own design goes in a new rig
     folder (see docs/CHARACTERS.md); a new drawn character is a new `pipeline/characters/draw_<name>.py`.
   - Sets: use an existing `pipeline/blender/sets/<type>.py`. A new location means a new set module with the same
     `build(rnd, options)` shape, built from PBR textures in `assets/textures` (CC0 Poly Haven; ask before
     downloading new ones) with the "painted" push (`lib.pbr` tint/sat/bright), warm key, violet fill, cold shafts as
     volume cones, thin global fog.
4. **Preview.** Run `python pipeline/run.py videos/<slug>`; it builds the scene and renders a storyboard sheet,
   three stills per shot with the narration, to `work/storyboard.jpg`. Optional: `--draft` renders the whole video at
   half size (`out/<slug>_draft.mp4`) to judge motion, cuts and captions. Look at it yourself first and compare it with the reference sheets in `refs/.../references/sheets/`:
   faces near white, saturated, warm/cool contrast, ink on the set, nothing important cropped, caption band free.
   Fix the storyboard and re-run until it holds up, then show the owner the sheet and wait for their OK.
5. **Full run.** After the owner approves: `python pipeline/run.py videos/<slug> --approve`. Rendering takes about
   12-16 s per frame with scanned forests and volumes (Vesna, 2026-12-10: 1266 frames, about 4 h in total). Run it in the
   background; it resumes if stopped. Keep one Blender job (`RENDER_JOBS=1`, the default): two jobs overflow a 4 GB GPU
   and an explosion frame took 100 s instead of 15 s. Coarser volume tiles saved only about 10% (measured with
   `pipeline/tools/bench_render.py`, which times and compares settings on a few frames).
   Then captions, audio mix, encode and QA run on their own.
6. **Deliver.** Read `videos/<slug>/qa/report.json` and look at `qa/sheet.jpg`. Report any FAIL or WARN honestly;
   never say a check passed unless the report says so. Send the MP4 and the sheet.

## Quality bar (the owner's notes, learned on videos/vesna)
- **Every second needs a purposeful picture**; no empty sky or blank walls. Open on motion (a chase shot), end on a
  memorable reveal, not a repeat.
- **Poses must be true to the story**: after a crash the survivor lies pinned (`lie`), the rescuer kneels (`squat`).
- **Walks**: legs swing toward and away from the camera with knees (thigh + shin parts), never a side-to-side scissor.
- **Environments**: rich and detailed over many simple shapes. Use scanned CC0 models (`lib.asset`, Poly Haven,
  ask before downloading, state file, source and size) and build hero props by hand with real parts (a wreck shows
  ring frames, stringers, torn skin, insulation, cables, seats). Golden-hour look: low warm sun, deep blue sky,
  saturated colour, hard shadows, dense ground detail.
- **Explosions**: a volumetric `blast` with debris and sparks, never a flat starburst card.
- Captions: short phrases, white with a dark outline, yellow on numbers and key words, kept off faces.
- Check each fix with 2-6 test frames (`render.py <out> f1,f2 --pct 50 --samples 8`) before rebuilding everything.

## Pitfalls already hit
- Black blob in a shot: the camera's `clip_end` was shorter than the distance to the sky dome (now 2000 m).
- Distant objects too dark: area lights fall off with distance; use follow lights (COPY_LOCATION, mark `"unparented"`).
- Blender crash "Malloc returns null ... Freestyle": scanned meshes in the ink view layer. Keep them in `SCAN`.
- Scanned kits contain loose parts and every LOD: load one `part` at one `lod`, or render time explodes.
- Objects that build.py should not parent to a set root need `o["unparented"] = True`.
- Clouds or props in front of a camera path: exclude the camera's corridor when scattering.
- Render crawl (explosion frames 100 s): two Blender jobs overflowed the 4 GB GPU. Keep `RENDER_JOBS=1` (now the
  default); time settings with `pipeline/tools/bench_render.py` before changing them.
- Volumes (fog, fireballs) are the GPU cost; coarser volume tiles saved only about 10 %.
- A contact sheet can catch a caption mid fade-in and make it look faint: check the frame itself before "fixing" it.
- Captions on white clouds or snow need a thick outline: Cap style outline 9, shadow 4.
- `run.py` hashes every file in `pipeline/blender/`: editing one mid-render makes the next run delete all frames.
  Change render settings for a running video by saving them into `work/scene.blend` instead.

## Stage files (for fixing a single stage)
| stage | tool | output |
|---|---|---|
| timing | `pipeline/tools/timing.py` | `work/words.json` |
| scene | `pipeline/blender/build.py` (+ `lib.py`, `sets/*.py`) | `work/scene.blend`, `work/meta.json` |
| render | `pipeline/blender/render.py` | `frames/####.png` |
| captions | `pipeline/tools/captions.py` | `work/captions.ass` |
| audio | `pipeline/tools/audio.py` | `work/mix.wav` (-14 LUFS, -2 dBTP, 48 kHz) |
| encode | `pipeline/tools/encode.py` | `out/<slug>.mp4` |
| qa | `pipeline/tools/qa.py` | `qa/report.json`, `qa/sheet.jpg` |
| storyboard sheet | `pipeline/tools/storyboard_sheet.py` | `work/storyboard.jpg`, `work/shotlist.md` |
Blender lives at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (not on PATH; set `BLENDER` to override).
Changing storyboard.json invalidates the frames (run.py clears them); changing only `emphasis` does not.
