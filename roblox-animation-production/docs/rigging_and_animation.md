# Rigging and animation

## Build in two stages
1. Run `blender/asset_studio/generate_asset_pack.py`.
2. Run `blender/asset_studio/rig_characters.py`.

The second script creates editable armatures for the three generated characters and saves `output/asset_pack_rigged.blend`. The limbs, head and accessories remain separate rigid pieces parented to bones at pivot points. This is appropriate for blocky stylised animation and avoids unreliable automatic skin weights on bevelled hard-surface parts.

## Available pose actions
Import or run `blender/asset_studio/rig_action_library.py` from a Blender Python script and call:
```python
from rig_action_library import animate_rig
rig = bpy.data.objects["Kai_Rig"]
animate_rig(rig, "walk", start=1, end=48, distance=1.8)
```
Actions: `idle`, `walk`, `run`, `jump`, `talk`, `celebrate`, `fall`, `react`.

## Current limits
This is a rigid-part armature, not a deforming humanoid rig. It does not yet provide inverse-kinematics controls, finger bones, lip-sync, facial shape keys, cloth simulation or motion-capture retargeting. Review pivots and animation in Blender before final rendering. Keep a copy of the unrigged asset pack as a clean source.
