# Architecture

Status (2026-12-09): approved by the owner; the 10-second test (`videos/test10`) is built with it.

## Machine (checked 2026-12-09)
| Tool | Found |
|---|---|
| Node / npm | 26.14.0 / 11.21.3 (not used yet; Remotion is optional, see below) |
| ffmpeg / ffprobe | 9.1 full build (gyan.dev): libx264, AAC, libass, loudnorm, ebur128 |
| Blender | 5.3.1 at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (not on PATH). EEVEE; OptiX/CUDA see the GPU |
| GPU | RTX 2050, 4 GB VRAM. CPU i5-13420H, 15.7 GB RAM |
| Python | 3.13.14, numpy, Pillow 13 (installed for character drawing), faster-whisper 1.2.1 (base model cached), torch CPU-only |
| Blender MCP | Not configured and not needed: Blender runs headless from scripts, which keeps renders deterministic and resumable |

## Pipeline (what each stage runs)
One command runs all of it and resumes: `python pipeline/run.py videos/<slug>` (then `--approve` after the preview).
The `blender-shorts` project skill (`.claude/skills/blender-shorts/SKILL.md`) tells Claude the whole workflow.
```
videos/<slug>/script.txt + voice.wav
 1 timing      pipeline/tools/timing.py           faster-whisper word times, script text kept -> work/words.json
 2 characters  pipeline/characters/draw_*.py      PNG parts + rig.json (or the owner's own parts, same format)
 3 scene       pipeline/blender/build.py          reads storyboard.json (docs/STORYBOARD.md): set module from
                                                   pipeline/blender/sets/, cast, actions, camera -> work/scene.blend,
                                                   work/meta.json (character screen boxes, SFX cues)
   preview     pipeline/run.py                    7 graded half-size stills -> work/previs.jpg, waits for approval
 4 render      pipeline/blender/render.py         EEVEE PNG frames, skips finished frames (resumable)
 5 captions    pipeline/tools/captions.py         word-by-word ASS, highlight words, bands chosen away from characters
 6 audio       pipeline/tools/audio.py            SFX from cues + music bed + voice, loudnorm -14 LUFS / -2 dBTP, 48 kHz
 7 encode      pipeline/tools/encode.py           grade + burned captions + mix -> out/<slug>.mp4 (H.264/AAC, 1080x1920, 30 fps)
 8 qa          pipeline/tools/qa.py               CLAUDE.md checklist -> qa/report.json + qa/sheet.jpg
```
Shared Blender code lives in `pipeline/blender/lib.py`: box-projected PBR materials with a "painted" saturation push,
Freestyle ink on the SET collection only, EEVEE look settings, and the `Character` cut-out rig (pivot hierarchy,
camera-facing, lit cards with a brightness floor, expression swaps, props in hands).

## Look decisions (from refs/cluade-youtube/.../references/reports/)
- Characters: 3.5 head heights, bean torso, single-stroke limbs with dot hands, thick-thin plum ink `#241726`,
  lidded deadpan face, no blush, soft crescent shading. Lit by the scene (diffuse plus a 0.62 emission floor) so
  faces stay near white.
- World ink: near-black `#0b0a0c`, about 2.8 px, thinner with distance; fades out per shot beyond the focus area,
  because Freestyle lines are drawn after depth of field and would otherwise stay sharp on blurred backgrounds.
- Light: warm lantern key plus a violet ambient/fill; cold light shafts as dense volume cones (global fog stays thin).
- Grade (ffmpeg at encode): violet shadows, warm highlights, +15 % saturation, soft vignette.
- Camera: eased glides between holds, slow push on holds, shallow DOF on close shots.
- Captions: CLAUDE.md asks for them (the reference study's "no captions" rule is overridden).

## Changed from the first proposal
- Captions are made with ffmpeg/libass instead of Remotion. That needs no headless-Chrome download, and the output is
  identical every run. Remotion stays an option for heavier motion graphics later.

## Reuse from `recovered/`
Reference only. timing/audio/qa were rewritten. The lessons kept: 48 kHz clipping check, caption-mask sync QA,
and deterministic, resumable frames.
