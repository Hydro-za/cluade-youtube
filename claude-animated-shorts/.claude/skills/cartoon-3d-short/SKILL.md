---
name: cartoon-3d-short
description: Create original 55–70 second vertical animated story Shorts with illustrated 2D characters in colourful Three.js 3D worlds, rendered by Remotion. Also supports configurable short and long-form adaptations.
---

# Cartoon 3D Short — Three.js + Remotion

This skill adapts the MIT-licensed mromidev/claude-animated-shorts source preserved in `animated-shorts/upstream/`. Keep its attribution and upstream license. The original source templates are reference implementations, not a complete standalone Remotion application. Follow `docs/animated-shorts-installation.md` to create the Remotion host project.

## When to use

Use this skill for animated history, science, facts and story videos with flat illustrated characters inside colourful 3D worlds, painted environments, ink outlines, cinematic camera moves, depth of field, narration, original sound effects and music.

For fully 3D/Roblox-inspired characters, use the repository's Blender pipeline instead. For hybrid projects, create/export models in Blender and import GLB/GLTF into Three.js.

## Engine and tools

- Three.js: world, geometry, materials, lights, cameras and animation.
- React Three Fiber: React integration for the Three.js scene.
- Remotion + `@remotion/three`: deterministic frame-based video rendering.
- `@react-three/postprocessing` + `postprocessing`: ink, depth-of-field, bloom and grading effects.
- GSAP: optional precise animation timelines for camera/object properties.
- Theatre.js: optional visual keyframe authoring; keep final timing mapped to integer frames.
- Python audio scripts in `animated-shorts/upstream/templates/audio/`: procedural original SFX/music and mixing.
- FFmpeg: final audio/video muxing and encoding.
- Blender: optional external model creation and rigging.
- Mixamo: optional animation source for compatible rigged characters; check licence and export requirements.

## Required workflow

### 1. Research and script
- Select one visually explainable story with a strong physical or human cause-and-effect.
- Record sources for factual claims.
- For a 55–70 second short, target narration length and pace based on the actual voice recording, not a fixed word count alone.
- Use an immediate hook, setting, escalation, turning point, explanation/payoff and memorable ending.
- Write original dialogue and narration. Do not reuse the upstream example story or another creator's material.

### 2. Voice and timing
- Generate or record narration.
- Create word-level timestamps in JSON and manually correct them.
- Treat the corrected word map as the timing authority for every shot and sound cue.
- Keep voice files and timing files inside the project folder; never commit API keys.

### 3. Shot plan
Create a typed `story.ts` containing:
- Total frame count and frame rate.
- Shot IDs and start/end frames.
- Lighting preset and environment.
- Camera keyframes and easing.
- Character positions, poses, expressions and actions.
- Depth-of-field focus and strength.
- Crossfades, flashes and impact cues.
- Narration word/frame anchors.
- Sound effect and music events.

Use integer frame numbers. Avoid ambiguous floating-point seconds as the only timing source.

### 4. Build the world
Start from the upstream templates in `animated-shorts/upstream/templates/bridge/`:
- `build.ts`: environment/prop construction.
- `world.ts`: world update, environment and per-frame posing.
- `paint.ts`: painted Canvas2D textures.
- `lights.ts` and `shade.ts`: lighting and shading.
- `story.ts`: shots, camera and story timeline.
- `Bridge.tsx`: Remotion composition and Three.js render integration.

Copy the template into a new per-video folder. Do not edit the upstream template in place. Keep project-specific imports and assets local to that video.

### 5. Characters
- Use the upstream `toon.ts`, `cast.ts` and `cardshade.ts` for illustrated camera-facing characters.
- Keep a stable character ID, silhouette, palette, wardrobe and face library across shots.
- Animate blink, walk, gesture, turn, reaction and secondary motion with planted feet and clear anticipation/follow-through.
- For 3D characters, import GLB/GLTF rigs and use Three.js AnimationMixer. Retarget Mixamo/Blender animations only after validating skeleton compatibility.
- Lip-sync from corrected word/phoneme timing; if precise visemes are unavailable, use readable mouth-shape beats synced to speech.

### 6. Cinematic direction
- Use establishing wides, mediums, close-ups and inserts intentionally.
- Camera moves must support the story, not move constantly without purpose.
- Use cuts for major spatial/time changes and eased glides for continuous movement.
- Use foreground layers, parallax, focus pulls, restrained bloom and depth-of-field to create depth.
- Keep key faces/action readable on a phone screen.

### 7. Post-processing
Use the upstream ordering as the baseline: ink pass, lens blur pre/main, bloom, tone mapping, colour grade, optional grain. Preserve pass order and test each effect independently. Scale pixel-based parameters with output resolution.

### 8. Audio
- Use the Python scripts in `animated-shorts/upstream/templates/audio/` as original procedural audio starting points.
- Keep separate voice, music and SFX stems.
- Duck music under dialogue.
- Match mix duration exactly to final video duration.
- Use only original or properly licensed music/SFX. Do not imitate a copyrighted score.

### 9. Preview and QA
Use the upstream scripts in `animated-shorts/upstream/templates/scripts/`:
- `bridge-stills.mjs`: render representative stills.
- `sbs_sheet.py`: create side-by-side review sheets.
- `bridge_shots.py`: shot helpers.
- `bridge_merge.py`: sandbox merge helper; read before using and only use when its folder assumptions match.
- `short_qa.py`: frame/audio technical checks.

Render hook, action, transition and ending frames before full video. Inspect every shot. Fix visual errors before final rendering.

### 10. Final render
Use the Remotion render command appropriate to the installed Remotion version. Default composition target: 1080x1920 at 30 fps; optional 1440x2560 final when hardware/storage allow. Mux the final audio with FFmpeg and verify the exported MP4 has both video and audio streams.

## Long-form adaptation

For 5–20 minute videos:
- Use the same style system but split the story into chapters/sequences.
- Build a master timeline with chapter start/end frames and local shot timelines.
- Reuse character and environment assets; avoid duplicating large models and textures.
- Use 16:9 by default unless the user requests vertical.
- Keep each chapter independently previewable and renderable.
- See `docs/animated-shorts-longform.md`.

## Technical discipline

- Never claim render success without checking output files and exit codes.
- Never commit API keys, private voice recordings or unlicensed assets.
- Keep `REMOTION_TMP` on a drive with sufficient free space; the upstream notes that Remotion bundling can copy a large public asset directory into temp storage.
- Inspect package versions and peer dependencies before installation.
- Treat upstream style reports as guidance, not mandatory copying of a specific creator's identity.
