# Project: Animated YouTube Shorts production system

Owner runs a YouTube Shorts channel of factual storytelling, animated. Goal: a repeatable pipeline that turns a script plus voiceover into a finished MP4, with the look of the @RicksClips3000 Shorts (for example "How Mine Salting Worked").

## Output contract (non-negotiable)
- Real MP4: 1080x1920 (9:16), 30 fps, H.264 video, AAC audio, duration matching the voiceover.
- No WebM, slideshow, or screen-recording substitutes.
- Narration text stays unchanged unless the owner asks for edits.
- Never claim a test passed unless it was actually run. Never overwrite the owner's files without asking. The workflow must resume from the current stage.

## Target look
- Style is the top priority. The owner found the Blender-era style (videos/vesna) cheap next to RicksClips, mostly the characters.
- Characters like RicksClips (rules from the references in `refs/` and https://github.com/mromidev/claude-animated-shorts, never copied designs): flat 2D cartoon with ink outlines, rounder heads, thin limbs, white faces, consistent across shots, placed inside the 3D world. Several preset expressions (laughing, whistling, shocked...). Keep the design simple: quality comes from expressions and motion, not added detail.
- Movement has physics: every step gives a bounce that builds (like soldiers marching until a bridge snaps).
- Camera and characters are synchronised with slow, smooth eased glides over frames rather than abrupt cuts.
- Premium look: hand-drawn ink lines on characters and world, lens blur / depth of field, smooth camera glides, carefully tuned shadow colours and colour grade.
- Environments: a colourful, stylised 3D world (town, streets, buildings, castle, bridge...) built from modular props (trees, fences, flowers, lamps, buildings), with custom lighting, shadow colours and depth of field. Avoid a Roblox, Minecraft or low-poly look.
- Videos are 30 fps and about 45 s long.
- Bold word-by-word captions with selective word highlighting, placed away from characters.
- The owner wants to upload their own character design and have it animated.
- The owner has said the quality of the first attempt "was very bad". The target is RicksClips quality.

## Tools now available (the owner has Claude Code on Windows)
Blender (a Blender MCP exists but was failing to connect), Remotion, three.js, ammo.js/Rapier, ffmpeg, Node, Python: use any of them when needed, and ask before adding other tools or anything paid. The route (from the next video after Vesna): Blender to test the early look, model the modular 3D props and try ink lines; three.js code to build the full 3D world from those props; Remotion (Node) to render, with ffmpeg/Python for captions, mix, encode and QA. The plan is in the "Next videos" section of `.claude/skills/blender-shorts/SKILL.md`. Check what is actually installed first (`node -v`, `ffmpeg -version`, `blender --version`) and fix the Blender MCP connection if it is needed.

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
