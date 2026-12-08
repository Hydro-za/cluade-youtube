# Timeline, keyframes and synchronization

The timeline is the source of truth for the entire animation. Every visual and audio event must resolve to the same frame clock.

## Core systems

| System | Role |
|---|---|
| Remotion frame clock | Authoritative frame-by-frame video time |
| Three.js | Scene graph, cameras, materials and 3D animation |
| GSAP | Deterministic easing and property timelines |
| Theatre.js | Optional visual keyframe authoring |
| React Three Fiber | React lifecycle and Three.js integration |
| FFmpeg | Final audio/video mux and encoding |
| OpenTimelineIO | Optional interchange with external editorial tools |

## Rules

1. Set frame rate once in project config.
2. Store shot start/end as integer frames.
3. Derive seconds from frames; do not independently maintain two conflicting timelines.
4. Store camera keyframes, character actions, lighting changes, transitions and effects against frame numbers.
5. Store narration word timings and audio cue frames in the same coordinate system.
6. Use GSAP timelines only when they can be deterministically driven or mapped to the Remotion frame clock. Do not rely on free-running wall-clock playback for final renders.
7. Theatre.js is optional. If used for authoring, export keyframes and normalize them into the master timeline before rendering.
8. Any change to shot timing requires checking voice sync, subtitles, SFX, music cues and transitions again.

## Example shot schema

```ts
type Shot = {
  id: string;
  startFrame: number;
  endFrame: number;
  location: string;
  camera: Array<{
    frame: number;
    position: [number, number, number];
    target: [number, number, number];
    fov?: number;
  }>;
  actions: Array<{
    characterId: string;
    action: string;
    startFrame: number;
    endFrame: number;
  }>;
  narrationWordIds: string[];
  audioCueIds: string[];
};
```

## Quality checks

- No overlapping or missing frame ranges unless intentional.
- No audio cue outside the video duration.
- No narration word timing that runs beyond its associated shot without a planned continuation.
- Camera and character keyframes are sorted.
- Crossfades have enough frames to complete.
- Chapter boundaries have no duplicate or missing frames.
