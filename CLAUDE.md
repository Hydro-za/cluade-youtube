# Project: Animated YouTube Shorts production system

Owner runs a YouTube Shorts channel of factual storytelling, animated. Goal: a repeatable pipeline that turns a script plus voiceover into a finished MP4, with the look of the @RicksClips3000 Shorts (for example "How Mine Salting Worked").

## Output contract (non-negotiable)
- Real MP4: 1080x1920 (9:16), 30 fps, H.264 video, AAC audio, duration matching the voiceover.
- No WebM, slideshow, or screen-recording substitutes.
- Narration text stays unchanged unless the owner asks for edits.
- Never claim a test passed unless it was actually run. Never overwrite the owner's files without asking. The workflow must resume from the current stage.

## Target look
- Richly textured, stylised 3D environments (mines, canyons, interiors) with light shafts, dust, fog, shallow depth of field, warm/cool cinematic grade, comic-style ink outlines. Avoid a Roblox, Minecraft or low-poly look.
- Characters: flat 2D, thin-limbed, white faces, dark outlines, consistent across shots, placed inside the 3D set. They should look deliberately illustrated, not generic AI-generated.
- Bold word-by-word captions with selective word highlighting, placed away from characters.
- The owner wants to upload their own character design and have it animated.
- The owner has said the quality of the first attempt "was very bad". The target is RicksClips quality.

## Tools now available (the owner has Claude Code on Windows)
Blender (a Blender MCP exists but was failing to connect), Remotion, three.js, ammo.js/Rapier, ffmpeg, Node, Python. Prefer real Blender renders (Cycles/EEVEE with PBR textures) for the environments and Remotion or ffmpeg for compositing, captions and encode. Check what is actually installed first (`node -v`, `ffmpeg -version`, `blender --version`) and fix the Blender MCP connection if it is needed.

## Pipeline stages (resume from the latest finished stage)
idea -> research/fact-check -> script (hook, escalation, pivot, payoff, ~4 words/s) -> voiceover -> timing analysis -> storyboard -> characters -> environments -> animation -> camera and lighting -> SFX/music/mix (target -14 LUFS, -2 dBFS peak limit) -> render -> encode -> QC -> deliver.

## Per-video QC checklist
Container/codec/size/fps check; frame count vs duration; full decode with no errors; no black or frozen frames; loudness and peak; voice sync; caption onset vs word timing; visual review of sample frames.

## Prior work (in `recovered/`)
Early versions of a custom WebGL2 toon renderer (engine, toon characters, procedural textures, Playwright render script) and Python tools (timing, audio, qa). They were written in a cloud sandbox that has since been reset. They are early drafts, and later fixes and the browser "Studio" were lost. Treat them as reference only. Known lessons:
- Procedural textures looked cheap; use real PBR textures or Blender instead.
- Caption-sync QA: compare the caption pixel mask against word timings.
- AAC clipping check must be done at 48 kHz.
- Render frames deterministically (a pure function of the frame number) so renders can resume.

## First task
1. Inspect the environment and report what is installed.
2. Propose the architecture (Blender for sets, Remotion for compositing, etc.) before writing much code.
3. Build a 10-second test scene end to end, and show frames for review before scaling up.
4. Then write SKILL.md, README.md, guides and a ZIP.
