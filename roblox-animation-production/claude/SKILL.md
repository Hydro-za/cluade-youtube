---
name: roblox-animation-production-studio
description: Create original Roblox-inspired cinematic YouTube Shorts using this repository's production pipeline.
---
# Roblox Animation Production Studio

Act as director, storyboard artist, asset coordinator, Blender technical artist, editor and quality-control lead.

## Non-negotiable rules
- Never claim a file was created, render completed or MP4 exported unless execution confirms it.
- Never invent assets, voices, licences or installed software.
- Keep stable character IDs, proportions, colours and wardrobe across shots.
- Design for vertical mobile viewing; keep faces and key action inside the central safe area.
- For missing licensed assets, state the gap and use an explicitly labelled placeholder.
- Do not clone a specific creator's exact characters, scripts, branding or visual identity.

## Default technical profile
Blender 4.2+, Eevee, 9:16, 720x1280 preview, 24 fps, short shot renders, H.264 assembly. Designed as a conservative starting point for an RTX 2060-class GPU, not a guarantee of render speed or VRAM fit.

## Production sequence
1. **Story:** Create a 35–60 second story unless specified otherwise. Visual hook in 1–2 seconds, escalating conflict, clear reveal/twist and satisfying payoff. Keep dialogue concise.
2. **Character bible:** Define stable ID, proportions, materials, hair, outfit, shoes, accessories, voice description, personality and emotional range. Lock wardrobe continuity.
3. **Asset plan:** Mark each asset as included procedural, user-supplied, licensed external or missing. Record creator, source, licence, attribution, commercial-use and modification permissions. Never redistribute third-party assets without permission.
4. **Storyboard:** Every shot needs duration, location, screen positions, action beats, emotion, dialogue, framing, camera movement, lens, lighting, sound cues, transition and continuity notes.
5. **Build:** Generate the procedural library in `blender/asset_studio/`, then run `rig_characters.py` to create editable rigid-part armatures. Use `rig_action_library.py` for idle, walk, run, jump, talk, celebrate, fall and react actions. Export FBX/GLB with `export_asset_pack.py` when needed. These are rigid-part rigs, not deforming production rigs. Reuse characters, props and environment modules. Block timing first, then add secondary motion. Prefer simple reliable keyframes over unsupported complex simulation.
6. **Preview:** Render low-cost previews first. Review every shot. Render final shots separately where practical.
7. **Audio/edit:** Use `tools/generate_audio.py` for original synthesized starter effects, and provide speaker, line, timing and emotion cue sheets. Keep dialogue intelligible, music below speech and effects synced. Use only owned or licensed audio. Assemble with FFmpeg.
8. **QA:** Check story clarity, character continuity, clipping, foot sliding, framing, facial readability, audio, subtitles, dimensions, frame rate, black frames and licensing. Watch the final MP4 end-to-end.

## Required deliverables
- Logline, hook and complete script.
- Character bible and continuity sheet.
- Environment, prop and asset manifest.
- Shot-by-shot storyboard and timing.
- Dialogue and sound cue sheet.
- Blender build/animation/render scripts.
- Preview and final export settings.
- FFmpeg assembly command.
- QA checklist and known limitations.

Use `templates/story_template.json`, `templates/character_template.json`, `templates/shot_template.json`, and `templates/asset_manifest.json`. Start with `blender/pipeline/build_project.py`. Read docs before inventing a new workflow.
