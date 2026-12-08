# Roblox Animation Production Studio

A modular local-first toolkit for original Roblox-inspired cinematic YouTube Shorts using Claude and Blender.

## Quick start
1. Install Blender 4.2+ and FFmpeg.
2. Clone or download this repository.
3. Open Blender > Scripting and run `blender/pipeline/build_project.py`.
4. Run `blender/pipeline/render_shots.py` to render the configured timeline.
5. Assemble the image sequence and optional audio with `tools/assemble_video.py`.

## Hardware profile
Default preview target: RTX 2060-class GPU, Eevee, 720x1280, 24 fps, compressed textures and short shot renders. Reduce resolution, shadows and texture sizes if memory is tight.

## Project structure
- `claude/SKILL.md`: story director, storyboard, Blender and QA workflow.
- `blender/`: scene, character, camera, lighting, animation and render scripts.
- `templates/`: story, character, shot and asset manifests.
- `docs/`: installation, workflow, asset licensing, quality and limitations.
- `blender/asset_studio/`: original procedural characters, environments, props, rigid-part armatures, action library and FBX/GLB export.\n- `tools/`: FFmpeg assembly, project validation and original WAV sound-effect generation.
- `examples/`: sample story.

## Generate the original asset pack\nSee [Original Asset Pack](docs/original_asset_pack.md) and [Rigging and Animation](docs/rigging_and_animation.md). Run `generate_asset_pack.py`, then `rig_characters.py`, then optionally `export_asset_pack.py` in Blender. Run `python tools/generate_audio.py` to create original WAV effects. Use `python tools/validate_assets.py` to check the source pack.\n\n## Important limits
This repo contains original scripts, templates and procedural placeholders. It does not bundle commercial character packs, copyrighted face decals, third-party animation libraries, voices, music or sound effects. Source those separately and record licences. Procedural characters are starter assets, not official Roblox avatars. Test scripts in your Blender version.

Claude Skills do not independently control a local Blender installation. Blender and FFmpeg must run locally, or through a separately configured local automation bridge.
