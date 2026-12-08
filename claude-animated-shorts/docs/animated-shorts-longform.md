# Long-form animation workflow

The upstream Claude Animated Shorts source is tuned for roughly 55–70 second vertical Shorts. This guide extends the same visual system to longer videos without turning the project into one fragile timeline.

## Project structure

Use one Remotion project with reusable assets and chapter compositions:

```text
studio/
  src/
    Root.tsx
    shared/
      characters/
      environments/
      materials/
      audio/
      timeline/
    chapters/
      01-hook/
      02-background/
      03-escalation/
      04-reveal/
      05-conclusion/
  public/
    models/
    textures/
    audio/
  projects/
    <video-slug>/
      SCRIPT.md
      research.md
      characters.json
      assets.json
      story.ts
      words.json
      cues.md
      qa/
      renders/
```

## Timeline architecture

- Keep one master frame clock for the entire video.
- Each chapter owns a local shot plan, but every chapter has an explicit master start frame.
- Store frame rate, dimensions and total duration in a single project config.
- Use integer frame numbers for shot boundaries and audio events.
- Keep narration word timings in a separate editable JSON file and map them to master frames.
- Make each chapter independently previewable and renderable.
- Reuse the same character IDs, materials, lighting presets and environment assets across chapters.

## Recommended editorial structure

For a 5–20 minute video, choose chapters based on the story rather than fixed durations. A useful starting structure is:
1. Cold open / visual hook.
2. Context and stakes.
3. First escalation.
4. Complication or reversal.
5. Main reveal / explanation.
6. Consequences.
7. Ending and callback.

Break long chapters into shots that are easy to revise. Avoid holding on an unchanged frame; use meaningful character action, camera movement, environmental motion or a deliberate still when the story calls for it.

## Rendering strategy

- Render each chapter or sequence to a separate intermediate file.
- Keep the same codec, frame rate, dimensions, colour settings and audio sample rate across all chapters.
- Create chapter contact sheets before full renders.
- Run visual and audio QA on every chapter.
- Concatenate only after all segments pass QA.
- Keep narration, music and SFX stems separate until final mixing.

## Aspect ratio

Use 16:9 (1920x1080) by default for long-form YouTube unless the user requests vertical. Keep a separate 9:16 Shorts composition; do not simply crop a 16:9 master if the framing was not designed for vertical.

## Performance

Reuse loaded assets, avoid rebuilding geometry every frame, instance repeated props, compress textures and render previews at reduced scale. Use a chapter-based render queue so a failed chapter does not force the entire video to be rendered again.
