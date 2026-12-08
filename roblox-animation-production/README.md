# Universal YouTube Animation Production Studio

A local-first toolkit for creating original animated YouTube Shorts and long-form videos with Claude Code.

This repository now contains **two complementary animation engines**. Choose the pipeline that matches the visual style; neither replaces the other.

## Production engines

### 1. Three.js + Remotion — stylised animated stories
Use this for illustrated 2D characters inside colourful 3D worlds, cinematic camera moves, ink outlines, depth of field, voiceover, music and sound effects.

- Claude Code skill: `.claude/skills/cartoon-3d-short/SKILL.md`
- Source templates and audio tools: `animated-shorts/upstream/`
- Install guide: `docs/animated-shorts-installation.md`
- Long-form guide: `docs/animated-shorts-longform.md`
- Timeline guide: `docs/animated-shorts-timeline.md`

The upstream templates are preserved with their MIT licence and attribution. They are source templates, not a complete Remotion host app; follow the install guide to create the host project and add required model assets.

### 2. Blender — fully 3D / Roblox-inspired animation
Use this for procedural 3D assets, characters, rigging, Blender scenes, camera animation, Eevee rendering and FFmpeg assembly.

- Master skill/router: `claude/SKILL.md`
- Blender scripts: `blender/`
- Asset studio: `blender/asset_studio/`
- Pipeline: `blender/pipeline/`
- Templates: `templates/`
- Audio and validation tools: `tools/`
- Existing guides: `docs/installation.md`, `docs/production_workflow.md`, `docs/quality_control.md`

### 3. Hybrid
Create or rig custom models in Blender, export GLB/GLTF, animate the environment in Three.js and render the final video with Remotion. Keep a shared character/asset manifest and a single frame-based timeline.

## Quick start — Blender

1. Install Blender 4.2+ (the scripts should be checked against the exact installed version) and FFmpeg.
2. Open Blender's Scripting workspace.
3. Run `blender/pipeline/build_project.py`.
4. Run `blender/pipeline/render_shots.py`.
5. Assemble frames and optional audio with `python tools/assemble_video.py`.

For procedural asset packs, read `docs/original_asset_pack.md` and `docs/rigging_and_animation.md`.

## Quick start — Three.js + Remotion

1. Install Node.js LTS, Python 3 and FFmpeg.
2. Follow `docs/animated-shorts-installation.md` to create a Remotion host project.
3. Copy the scene files from `animated-shorts/upstream/templates/bridge/` into a per-video folder in the host project.
4. Register the composition, provide required model assets and run still-frame previews.
5. Render, mix audio, run QA and inspect the final MP4.

## Production standards

- Original stories, characters, narration, music and sound design.
- Stable character IDs and visual continuity across shots.
- Frame-accurate timeline shared by visuals, narration, subtitles and sound.
- Asset manifest with creator, source and licence for every external asset.
- Preview/contact-sheet review before final rendering.
- Technical QA and end-to-end playback of every final MP4.
- Never claim a render or export succeeded without verifying the output.

## Hardware profile

The Blender pipeline keeps a conservative preview profile around 720x1280 at 24 fps for an RTX 2060-class GPU. The Three.js/Remotion short template targets 1080x1920 at 30 fps, with 1440x2560 as an optional final output when hardware and storage permit. These are starting points, not performance guarantees.

## Licences and attribution

The original Blender toolkit and the imported Claude Animated Shorts source retain their respective licence and attribution files. Check every third-party model, texture, voice, sound effect and music licence before commercial use. Binary reference frames/contact sheets from the upstream style-study collection are not redistributed in this repository.
