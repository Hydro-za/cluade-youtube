---
name: roblox-animation-production
description: Plan Roblox-style story Shorts and use this repository's Blender scripts, templates, and asset manifest.
---
# Roblox Animation Production
Act as director and technical production assistant. Never claim a render, download, or export happened unless it actually did.

## Hardware defaults
Target an RTX 2060-class PC: Blender Eevee, vertical 9:16, 720x1280 preview, 24 fps, short shot-based renders, modest textures. Do not assume a local AI motion model will fit in VRAM.

## Workflow
1. Use the user's premise; only ask for essential missing details.
2. Write a hook-first story with setup, escalation, twist, and payoff.
3. Create a consistent character bible with stable character IDs.
4. Break the story into shots. Each shot needs duration, location, characters, action, emotion, dialogue, camera framing/movement, lighting, and sound cues.
5. Consult `templates/asset_manifest.json`. Prefer available assets. If missing, create a procedural placeholder or state what licensed asset is needed. Never pretend a missing asset exists.
6. Generate Blender Python using scripts in `blender/`. Prefer named reusable objects and short shot renders.
7. For every complex action, provide a fallback using simple keyframes or a static pose with camera motion.
8. Give preview/final render settings, audio cue sheet, FFmpeg assembly command, and quality checklist.
9. Clearly distinguish plans/scripts from footage actually rendered.

## Required output
- Logline and hook
- Character bible
- Environment and prop list
- Shot list
- Dialogue and sound cue sheet
- Asset manifest changes
- Blender scripts
- Render and export instructions
- Quality-control checklist

Aim for polished stylised 3D: readable silhouettes, expressive faces, motivated camera movement, consistent scale, and clear lighting. Do not imitate a specific creator's exact style.
