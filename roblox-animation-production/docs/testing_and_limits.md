# Testing and known limitations

## Automated checks
Run from the production folder:

    python -m unittest discover -s tests -v
    python tools/validate_project.py examples/demo_story.json
    python tools/validate_assets.py
    python tools/preflight.py

GitHub Actions runs static Python syntax tests and project checks on pushes and pull requests.

## One-command Blender asset build
With Blender 4.2+ installed and available on PATH:

    blender --background --python blender/asset_studio/run_asset_pipeline.py

To also export FBX and GLB:

    blender --background --python blender/asset_studio/run_asset_pipeline.py -- --export

The pipeline creates the source and rigged .blend files. Open the result and inspect pivots, materials, face placement, rig pose and render framing.

## Honest verification boundary
Static tests verify Python syntax and story structure without Blender. They cannot prove Blender operators work in every Blender build, that bone parenting looks correct, or that an RTX 2060 can render a particular scene at a given speed. Blender generation, rigging, animation, rendering and export still require a local integration test on the target machine.

## Current artistic limits
The pack is a procedural stylised block-character system. Rigs use rigid-part bone parenting rather than deforming skin weights. Environments and props are modular starter scenes, not photorealistic sets. Facial features are separate geometry, not a complete expression/viseme shape-key system. Audio generation produces original effects and ambience, not natural dialogue or a composed soundtrack.
