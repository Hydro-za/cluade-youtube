# Optional integrations and MCP servers

Install only the integrations needed by the project. MCP servers provide Claude Code with access to tools; npm packages provide runtime functionality inside the animation project. They are not interchangeable.

## Runtime packages

| Package | Use |
|---|---|
| three | 3D engine |
| @remotion/three | Three.js inside Remotion |
| @react-three/fiber | React renderer for Three.js |
| @react-three/drei | Reusable Three.js helpers |
| @react-three/postprocessing | Post-processing integration |
| postprocessing | Bloom, depth-of-field and other effects |
| gsap | Timeline and property animation |
| @theatre/core / @theatre/studio | Optional visual keyframe authoring |
| remotion / @remotion/cli | Video composition and rendering |

Install compatible versions based on the current Remotion and React peer requirements.

## External tools

| Tool | Use | Requirement |
|---|---|---|
| Blender | Create models, rigs and environments | Local Blender install |
| Mixamo | Source compatible character motion | Check asset/export terms |
| ElevenLabs | Optional generated narration | API key; never commit it |
| Whisper | Transcription and word timing | Local or hosted runtime |
| FFmpeg | Audio/video processing | Local executable |
| Poly Haven | HDRIs, textures and models | Check each asset licence |
| Kenney | CC0 game assets | Preserve source/asset notes |

## MCP servers

- **Blender MCP:** optional control of a local Blender session; requires a separately configured local bridge.
- **Context7 MCP:** fetch current library documentation while coding.
- **Playwright MCP:** browser-based preview and UI testing.
- **GitHub MCP:** repository and issue workflows.
- **Filesystem MCP:** local file operations, subject to user permissions.

MCP availability and setup differ by Claude Code installation. Follow each server's official repository instructions and review permissions before enabling it.

## Security and reliability

- Never place API keys in source code, committed JSON, screenshots or logs.
- Use environment variables or a local untracked `.env` file.
- Review third-party MCP server code before granting file, shell, browser or network access.
- Do not let an agent install global packages or modify unrelated projects without approval.
- Keep asset licences and attribution in `assets.json`.
