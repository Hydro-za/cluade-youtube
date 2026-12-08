# Three.js + Remotion installation

This installs the animated-shorts engine alongside the existing Blender pipeline. It does not replace Blender.

## Prerequisites

- Node.js LTS and npm.
- Python 3.10+.
- FFmpeg available on PATH.
- A current Chrome/Chromium browser supported by the installed Remotion version.
- Enough disk space for dependencies, cached browser binaries, textures and Remotion temporary bundles.
- Optional: Blender for custom GLB/GLTF assets.

Check:
```bash
node --version
npm --version
python --version
ffmpeg -version
```

## Create the Remotion host app

The upstream source in `animated-shorts/upstream/` contains the skill, reusable scene templates and helper scripts, but it does not include a complete Remotion app scaffold.

Create a Remotion project using the current official starter:
```bash
npx create-video@latest animated-shorts-studio
cd animated-shorts-studio
```

Follow the starter prompts and make sure the selected starter uses React and TypeScript. Then install the scene dependencies:
```bash
npm install three @remotion/three @react-three/fiber @react-three/postprocessing postprocessing gsap
npm install -D @types/three
```

If npm reports peer-dependency conflicts, do not force-install blindly. Check the versions required by the installed Remotion and React Three Fiber packages, then install a compatible set.

## Copy the template

From the repository root, copy the original scene template into the new Remotion app:
```bash
# Create this destination inside animated-shorts-studio:
# src/videos/<your-short-name>/

# Copy the files from:
# roblox-animation-production/animated-shorts/upstream/templates/bridge/
```

Copy the helper scripts from:
`roblox-animation-production/animated-shorts/upstream/templates/scripts/`

Copy audio source files from:
`roblox-animation-production/animated-shorts/upstream/templates/audio/`

Register the composition in the Remotion root file and adapt the import paths to your new folder. Use the included `sandbox_index_example.tsx` as a minimal example of how the template is mounted. Do not assume the Bridge example is ready to render without its external model assets and the composition registration.

## Assets

The Bridge template expects the model/texture assets used by its world-building code. Inspect `world.ts` and `build.ts` for the exact paths, then provide the required assets in the Remotion app's `public/` directory. Use original or CC0/licensed assets and record their sources in an asset manifest.

The upstream README warns that its Remotion bundle can copy a large `public/` directory into the temporary folder. Point `REMOTION_TMP` to a drive with enough free space.

Linux/macOS:
```bash
export REMOTION_TMP="/path/to/large-drive/remotion-tmp"
```

PowerShell:
```powershell
$env:REMOTION_TMP = "D:\\remotion-tmp"
```

## Render workflow

1. Run the Remotion Studio preview.
2. Render representative still frames from the hook, major action, transition and ending.
3. Inspect the stills and fix all errors.
4. Render the full composition.
5. Generate/mix audio and mux it with FFmpeg.
6. Run the QA helper and watch the exported MP4 end-to-end.

Use the commands exposed by the generated Remotion starter and verify them against the installed Remotion version. Do not copy old CLI flags blindly.

## Hardware guidance

Start with half-resolution stills and short test ranges. Reduce shadow resolution, texture size, post-processing samples and output scale if rendering is too slow or runs out of memory. 1440x2560 is an optional final target, not a requirement for every machine.
