# Installation

Required: Blender 4.2+, FFmpeg on PATH. A video editor is optional.

Verify with `blender --version` and `ffmpeg -version`. If Blender is not on PATH, open it normally and run scripts from its Scripting workspace.

For the first preview, open `blender/pipeline/build_project.py` in Blender's Text Editor and run it. It creates a procedural sample scene and saves a .blend file in `output/`. Then run `blender/pipeline/render_shots.py`.

RTX 2060 guidance: start with Eevee, 720x1280, 24 fps, 8-bit textures and short shots. If rendering fails, use 540x960 previews, reduce shadow quality and texture sizes, and render shots individually. Performance varies by card and scene.


## Generate the complete original asset library

Open Blender's Scripting workspace and run these scripts in order:
1. `blender/asset_studio/generate_asset_pack.py` — characters, faces, outfits, environments and props.
2. `blender/asset_studio/rig_characters.py` — editable armatures and rigid-part bone parenting.
3. Optional: `blender/asset_studio/export_asset_pack.py` — exports each character as FBX and GLB.

Then, from a terminal in the repository:
```bash
python tools/generate_audio.py
python tools/validate_assets.py
```

The rigged pack is saved as `output/asset_pack_rigged.blend`; exports are saved under `output/exports/`. Test every rig in Pose Mode before using it in a final render.