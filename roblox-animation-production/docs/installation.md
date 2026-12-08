# Installation

Required: Blender 4.2+, FFmpeg on PATH. A video editor is optional.

Verify with `blender --version` and `ffmpeg -version`. If Blender is not on PATH, open it normally and run scripts from its Scripting workspace.

For the first preview, open `blender/pipeline/build_project.py` in Blender's Text Editor and run it. It creates a procedural sample scene and saves a .blend file in `output/`. Then run `blender/pipeline/render_shots.py`.

RTX 2060 guidance: start with Eevee, 720x1280, 24 fps, 8-bit textures and short shots. If rendering fails, use 540x960 previews, reduce shadow quality and texture sizes, and render shots individually. Performance varies by card and scene.
