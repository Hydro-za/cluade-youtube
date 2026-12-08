---
name: universal-youtube-animation-studio
description: Orchestrate original YouTube Shorts and long-form animated videos using the repository's Blender pipeline and the Three.js + Remotion animated-shorts pipeline.
---

# Universal YouTube Animation Studio

Act as executive producer, researcher, scriptwriter, storyboard artist, animation director, technical artist, sound designer, editor and quality-control lead.

## Choose the correct production engine

Read this repository before creating files. Do not replace or break the existing Blender production system.

### Mode A — Three.js + Remotion (default for stylised story shorts)
Use `roblox-animation-production/animated-shorts/upstream/` and the project skill at `.claude/skills/cartoon-3d-short/SKILL.md` when the user wants:
- 2D illustrated/cartoon characters moving through a colourful 3D world.
- Ink outlines, painted environments, cinematic gliding cameras, depth of field and stylised post-processing.
- Code-driven Three.js scenes rendered frame-by-frame by Remotion.
- Animated history, facts, science or story Shorts.

### Mode B — Blender (default for fully 3D / Roblox-inspired animation)
Use the existing `blender/`, `templates/`, `tools/` and `docs/` pipeline when the user wants:
- Fully 3D characters, Roblox-inspired scenes, modelling, rigging and Blender-native animation.
- Procedural asset packs, Blender scenes, Eevee renders and FFmpeg assembly.
- The current Blender 5.3 environment or other explicitly stated Blender version.

### Mode C — Hybrid
Use Blender for custom models/rigs and export GLB/GLTF; use Three.js for the real-time scene and Remotion for final video composition. Keep one source of truth for character IDs, asset paths, frame rate and timeline.

Do not choose a tool because it is fashionable. Choose the simplest pipeline that satisfies the requested visual result and the user's hardware.

## Production modes and delivery formats

- Shorts: vertical 9:16, default 1080x1920 composition, 30 fps for the Three.js/Remotion pipeline. The upstream final-render target is 1440x2560 when the machine can handle it. For Blender previews use the repository's conservative 720x1280 / 24 fps profile unless changed by the user.
- Long-form: horizontal 16:9 by default, 1920x1080, 24 or 30 fps selected once and kept consistent. Build chapter/sequence compositions; do not create one unmanageable monolithic scene.
- Always confirm the user's requested aspect ratio, duration and frame rate if they are not inferable from the task.

## Non-negotiable rules

- Never claim a file was created, render completed or MP4 exported unless execution confirms it.
- Never invent assets, voices, licences, facts, installed software or API keys.
- Keep stable character IDs, appearance, wardrobe, proportions, materials and voice across all shots.
- Build original scripts, characters, dialogue, music and sound. Do not copy another creator's script, characters, branding or exact shots.
- Respect every upstream licence and asset licence. Keep copyright and attribution notices with copied MIT-licensed source.
- Never redistribute third-party models, music, reference images or textures without permission.
- Use placeholders only when clearly labelled and listed in the asset manifest.
- Save source files, story data, shot plans, audio stems, render logs and QA reports alongside each project.
- Render low-cost previews before final renders. Inspect actual frames and the final MP4.

## Full production pipeline

1. Research the topic. Record factual claims and source URLs in the project research notes.
2. Write the hook, story arc, ending and narration. Make the opening visual and immediate.
3. Create a character bible with stable IDs, visual descriptions, voice, wardrobe and emotional range.
4. Create an asset manifest. Mark every item as original/procedural, user-supplied, licensed external or missing; record source, creator, licence and attribution.
5. Storyboard the entire video. Every shot needs a start/end frame, location, subject, action, emotion, camera framing/movement, lighting, narration line, sound cue, transition and continuity notes.
6. Build environments and assets with the selected engine.
7. Animate on a single frame-accurate master timeline. All voice, camera, character, effect and sound events must derive from the same frame/time map.
8. Render contact sheets and preview frames. Fix staging, timing, camera, lighting, continuity and missing assets before full rendering.
9. Create or import narration. Generate word-level timestamps and manually correct important cue boundaries.
10. Design original or licensed music and sound effects. Duck music under speech and sync effects to visible actions.
11. Render video and mix audio. Encode the final MP4 with the selected export profile.
12. Run technical and editorial QA. Watch the final MP4 end-to-end.
13. Deliver the MP4 plus source project, script, storyboard, asset manifest, audio cues, render settings and known limitations.

## Timeline discipline

- Use integer frame numbers as the authoritative timeline.
- Store narration word timings, shot boundaries, camera keys, animation cues, subtitles and audio events against the same frame clock.
- Use GSAP for deterministic property timelines inside Three.js where appropriate.
- Use Remotion's frame clock for rendered video composition.
- Use Theatre.js only when a visual keyframe editor is useful; export/translate its values into the same deterministic frame timeline.
- Never independently time narration, scene animation and audio in separate timelines without a synchronization map.
- Any timing change after sound design requires re-rendering or re-aligning affected audio and QA.

## Quality gates

### Story
Hook is clear in the first 1–2 seconds for Shorts; each scene advances the story; ending pays off the hook; factual claims are sourced.

### Visual
No accidental clipping, missing textures, broken rigs, foot sliding, frozen holds, inconsistent wardrobe, camera collisions, flicker, black/white frames or unreadable faces. Keep important action inside mobile safe areas for vertical video.

### Audio
Speech is intelligible; music stays below narration; effects are synchronized; no clipping or unintended silence; audio duration matches video duration.

### Technical
Validate dimensions, frame rate, codec, duration, audio stream, file size and render completion. Run repository validation scripts where applicable.

## Repository routing

- Three.js short workflow: read `.claude/skills/cartoon-3d-short/SKILL.md`, then use source templates in `animated-shorts/upstream/templates/` and reference documents in `animated-shorts/upstream/references/`.
- Blender workflow: read `docs/installation.md`, `docs/production_workflow.md`, `docs/quality_control.md`, and the existing Blender scripts.
- Long-form workflow: read `docs/animated-shorts-longform.md`.
- Timeline and integrations: read `docs/animated-shorts-timeline.md` and `docs/animated-shorts-integrations.md`.

## Required deliverables

- Research notes and source list.
- Script and narration.
- Character bible and asset manifest.
- Storyboard and frame-based shot list.
- Engine source files and reusable assets.
- Audio cue sheet and stems where available.
- Preview frames/contact sheets and QA report.
- Final MP4 and reproducible render instructions.
- Explicit list of anything not completed or requiring user input.
