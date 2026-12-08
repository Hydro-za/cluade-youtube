# Roblox Animation Production Repo

A lightweight starter repository for cinematic Roblox-style story Shorts using Claude + Blender. It includes a procedural demo scene, simple block-character builder, face/emotion helpers, basic keyframe motion, RTX 2060-friendly render settings, story templates, and a Claude Skill instruction file.

## Quick start
1. Install Blender 4.x and extract this repository.
2. Open Blender → Scripting workspace → open `blender/build_demo.py` → Run Script.
3. Press F12 for a still preview or choose Render → Render Animation.
4. Install FFmpeg for final audio/video assembly (see `docs/audio_and_export.md`).

## What this is / isn't
This is a working starter pipeline, not a finished one-click AI video generator. It creates simple procedural placeholder characters and a school set. It does not bundle third-party character models, 28 face image files, a trained motion model, TTS voices, or a sound library. Replace placeholders with assets whose licences permit your intended use.

## RTX 2060 defaults
Use Eevee, 720×1280 preview, 24 fps, short shot-based renders, and modest textures. Your GPU's VRAM varies by model. If memory is tight, lower resolution, texture sizes, shadow quality, and scene complexity.

## Claude
Upload `claude/SKILL.md` as a custom Skill or add it to a Claude Project. Claude.ai does not automatically control Blender on your PC; run generated scripts in Blender or configure a separate local execution bridge.
