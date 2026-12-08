# Original Asset Pack

This repository now includes source generators for an original, reusable asset library.

## Generate 3D assets

In Blender 4.2+:
1. Open the repository folder.
2. Open **Scripting**.
3. Load `blender/asset_studio/generate_asset_pack.py`.
4. Run the script.

Or from a terminal:
```bash
blender --background --python blender/asset_studio/generate_asset_pack.py
```

The script creates `output/asset_pack.blend` with:
- Three original stylised characters (Kai, Mira, Rex), each with distinct colours, hair, face expression and accessory.
- Four reusable environment collections: school, neon city, park and studio.
- Reusable props: crate, mystery box, trophy and phone.
- A vertical preview camera and three-point lighting setup.

Character parts are separate mesh objects for posing and later rig conversion. This first generated pack is **not yet a production armature rig**; use it for blocking, staging and close-up shots, not complex full-body animation. Facial features are mesh-based and can be swapped by editing the expression argument.

## Generate original sound effects

Requires Python 3, no extra packages:
```bash
python tools/generate_audio.py
```

Creates mono 44.1 kHz WAV files in `output/audio/`: whoosh, pop, impact, success sting, surprise sting, footstep and soft pulse ambience. They are synthesized from scratch. They are useful starter effects, not a replacement for professionally recorded dialogue, licensed music or a final sound mix.

## Quality and hardware

- Preview at 720x1280, 24 fps, Eevee.
- Render short test shots before a full sequence.
- RTX 2060 is a reasonable target for this profile, but render speed depends on scene complexity, VRAM, drivers and Blender version.
- The generated assets are original procedural assets. They are not official Roblox assets and do not imitate a specific creator.
- Run the scripts locally and inspect the output; this repository cannot confirm your local Blender/FFmpeg installation or render result.
