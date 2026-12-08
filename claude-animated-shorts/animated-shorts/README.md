# Animated Shorts Engine — Three.js + Remotion

This directory contains the upstream source implementation for **Claude Animated Shorts** by [mromidev](https://github.com/mromidev/claude-animated-shorts), integrated into Hydro-za/cluade-youtube alongside the existing Blender/Roblox animation pipeline.

## What is included

- Original upstream `SKILL.md`, `README.md` and MIT licence under `upstream/`.
- Three.js/React Three Fiber/Remotion scene templates for the Bridge example.
- Character drawing, cast, world-building, lighting, shading, ink outlines, lens blur and colour grading modules.
- Python procedural audio generation, music/SFX timeline and mix scripts.
- Still-render, side-by-side, shot and short-video QA scripts.
- Style bible and measured text reports.

The repository-level Claude Code skill is at `.claude/skills/cartoon-3d-short/SKILL.md`. The master router is at `claude/SKILL.md`.

## Important: source templates vs runnable studio

The upstream project supplies a skill and reusable source templates; it does **not** include a complete Remotion host app/package scaffold. Follow [the installation guide](../docs/animated-shorts-installation.md) to create a Remotion project and copy a template into it. Do not assume the sample template can run by itself.

## Modes

- **Shorts:** 9:16, default 1080x1920 at 30 fps; upscale final output only when hardware allows.
- **Long-form:** 16:9 by default, chapter-based compositions; see [long-form guide](../docs/animated-shorts-longform.md).
- **Hybrid:** use Blender to create custom models/rigs, export GLB/GLTF, then import them into Three.js.

## Attribution and assets

The upstream code and documentation are distributed under the included MIT licence. The upstream repository also contains reference frames/contact sheets described as style-study material; those binary reference images are intentionally not copied into this repository. Use the written style reports for general visual guidance. Do not reproduce another creator's scripts, characters, exact shots, branding or music.

Original source: https://github.com/mromidev/claude-animated-shorts
