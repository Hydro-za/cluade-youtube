---
name: longform-2d-illustrated-documentary
description: Create long-form 2D illustrated documentary videos with the visual language of the user's "Geese That Saved Rome" reference. Use for historical stories, true crime, scams, mysteries, disasters, survival stories and other real-world narrative documentaries. Enforces consistent character/environment design, story-first scene planning, restrained 2D animation, widescreen framing, and absolutely no sound effects.
---

# Long-form 2D Illustrated Documentary Skill

## Mission

Produce polished, engaging **16:9 long-form YouTube documentaries** using the illustrated 2D visual identity documented in this repository. The user's video "Geese That Saved Rome" is the primary style reference. The target is a coherent illustrated documentary, not generic AI cartoons, a slideshow, a motion-comic made from unrelated images, or 3D animation.

Default deliverable:
- 10–20 minute main documentary (choose length to fit the story; never pad).
- 16:9 landscape master, normally 1920x1080.
- Original narration-led storytelling.
- Scene-by-scene illustrated animation with recurring characters and reusable sets.
- **NO SOUND EFFECTS.** This is a hard requirement, not a preference.

Read these files before producing anything:
1. `longform-2d-documentary/README.md`
2. `longform-2d-documentary/references/STYLE_BIBLE.md`
3. `longform-2d-documentary/references/REFERENCE_FRAMES.md`
4. Every relevant image in `longform-2d-documentary/references/geese-that-saved-rome/`

Treat repository reference assets as the source of truth for style. Do not replace them with generic internet images or invent a different visual style. If a reference image is unavailable, report that and continue from the written style bible without pretending to have inspected it.

## Non-negotiable style rules

- 2D illustrated cartoon look, clean dark outlines, simple readable silhouettes, limited shape vocabulary, lightly textured fills and backgrounds.
- Characters are designed from a few bold shapes and remain recognisably identical between scenes, angles, lighting conditions and emotional states.
- Large expressive eyes and compact facial features; simple mouths; stylised limbs and clothing.
- Environments are illustrated, graphic and readable, not realistic 3D sets or photographic backgrounds.
- Use a controlled palette: warm cream, sand, ochre, muted pink and dusty terracotta for daylight/historical interiors; deep navy, indigo and violet for night scenes. Keep outlines dark and consistent.
- Composition should be uncluttered. Every frame must communicate one clear action or idea.
- Use deliberate 2D animation: held poses, blinks, eye direction, mouth changes, small body bobs, simple walk cycles, arm gestures, prop movement, pans, tilts, parallax and restrained zooms.
- Do not create constant random movement. Animation must support the narration.
- Do not imitate a specific living artist. Reproduce the user's own supplied reference language.

## Absolute audio rule: no sound effects

Do not add, generate, search for, or use sound effects of any kind:
- no whooshes, impacts, hits, pops, clicks, footsteps, doors, weapon sounds, crowd sounds, animal sounds, wind, rain, fire, room tone, ambience, UI sounds or transition sounds;
- no Foley;
- no sound-effect libraries;
- no sound-effect tracks hidden under music;
- no synthetic sound design.

Default audio is **narration only**. A quiet continuous music bed may be used only if the project brief explicitly asks for music. Music must never contain embedded sound-effect stingers. If uncertain, export narration only. Do not describe a sound effect as optional.

## Long-form storytelling workflow

### 1. Research and case selection
- Pick a story with a clear central question, stakes, escalation and payoff.
- Research using multiple reliable sources. Keep a source ledger with URLs, publication dates, claims supported and uncertainty notes.
- For crime: distinguish allegation, arrest, charge, conviction, acquittal and unresolved claims. Avoid presenting speculation as fact. Treat victims respectfully; avoid graphic detail and sensationalism.
- Do not invent dialogue, private thoughts, evidence or events. Label any reconstruction clearly.
- Build a chronological event timeline before scripting.

### 2. Script
- Write for spoken narration, not an essay.
- Start with a compelling cold open: a striking fact, dilemma or moment that makes the viewer want the explanation.
- Establish who, where, when and what is at stake without a long intro.
- Use clear act structure: hook; context; escalation; turning point; consequences; resolution; concise ending.
- Keep curiosity alive with unanswered questions, reveals and transitions, but never use misleading clickbait.
- Avoid repetitive restatements and filler. Every paragraph must add information, tension, context or payoff.
- Target the requested runtime using natural speaking speed; do not stretch the script to hit an arbitrary word count.
- Add source notes to factual claims in the production script, not in the spoken narration.

### 3. Visual breakdown
Create a shot/scene plan before generating assets. For every scene include:
- scene ID and narration lines/time range;
- location, time of day and story purpose;
- characters present and their locked design IDs;
- character pose, expression, gaze and action;
- background/set and required props;
- camera framing and movement;
- transition to next scene;
- asset reuse notes.

Change visual composition regularly enough to avoid a static slideshow, but do not cut so rapidly that viewers cannot read the image. Use establishing shots, medium two-shots, close-ups, reaction shots, inserts, maps, timelines and simple explanatory diagrams.

### 4. Character bible
Create a character sheet before production:
- unique ID and role;
- species/age impression only where relevant and supported;
- head/body proportions;
- eye size, spacing and shape;
- beak/nose/mouth design;
- outline weight;
- clothing silhouette and exact colour swatches;
- front, 3/4, side and back views;
- neutral, happy, worried, angry, surprised and speaking expressions;
- reusable pose library.

Lock proportions, face placement, clothing, colours and accessories. Never let image generation redesign a returning character. Use reference images or a fixed model sheet in every generation request. Secondary/background characters should use a simpler approved variation, not random styles.

### 5. Environment and prop bible
Build reusable 2D sets as layered artwork:
- foreground, character plane, midground and background;
- clear perspective and floor contact;
- restrained texture; no noisy detail that competes with characters;
- consistent architectural language within each location;
- reusable props with stable proportions and colours.
Create a location sheet for every recurring environment. Keep the same wall, door, window, furniture, skyline and prop positions across shots unless the story changes them.

### 6. Animation
Prefer rigged 2D parts or layered character artwork over regenerating a new character image for every shot.
- Separate head, torso, neck, wings/arms, legs, eyes, pupils, eyelids and mouth when appropriate.
- Use pivots at actual joints. Avoid parts sliding or detaching.
- Keep movement arcs smooth and readable; ease in and out.
- Use blinks and small expression changes sparingly.
- Keep feet grounded when standing or walking.
- Use limited animation intentionally; held drawings are acceptable and often preferable.
- Avoid jitter, warping, morphing, flicker, inconsistent anatomy and random camera shake.
- Use parallax only when the artwork has real depth layers.
- Every shot must have a reason to move.

### 7. Editing and pacing
- Narration drives the edit. Visuals should illustrate the exact sentence or idea being spoken.
- Avoid long stretches of an unchanged frame unless the pause is deliberate.
- Do not show irrelevant stock footage or unrelated AI images.
- Use clean cuts, dissolves or motivated illustrated transitions. No sound effects on transitions.
- Keep titles, labels, maps and dates legible on a phone and television.
- Maintain a consistent colour grade and outline weight throughout.
- Include captions/subtitles where requested; proofread names, dates and place names.

### 8. Quality-control gate
Before final render, inspect the full video and reject/fix:
- characters changing appearance between shots;
- mismatched eye placement, outline thickness or proportions;
- inconsistent props, costumes or environments;
- floating feet, broken pivots, sliding body parts or impossible motion;
- visual repetition, dead air, cluttered frames or unrelated imagery;
- factual errors, unsupported claims or confusing chronology;
- any sound effect or ambience track;
- distorted narration, clipping, silence gaps or subtitle errors;
- aspect ratio other than the requested 16:9 landscape master.

Render a short proof section first, review it, then render the full documentary. Do not claim the final video has been visually inspected unless it has actually been played back.

## Required output package per episode

Create:
- `research/source-ledger.md`
- `script/final-script.md`
- `script/timeline.md`
- `design/character-bible.md`
- `design/environment-bible.md`
- `storyboard/shot-list.csv` or `.md`
- `assets/manifest.json`
- `audio/narration.wav` (and optional explicitly requested music only)
- `renders/proof/` and final master in `renders/final/`
- `production-report.md` with runtime, resolution, frame rate, source checks, QC results and any known limitations.

## Execution behaviour

- Work in stages and keep the user informed at meaningful review gates: story, script, character sheets, storyboard, proof render, final render.
- Use subagents for parallel research, fact-checking, script review, character consistency review and technical QC when available. Give each agent a narrow task and merge findings.
- Prefer reusable project assets and deterministic pipelines over one-off image generation.
- Never overwrite the existing Roblox or short-form animation systems in this repository. This is a separate long-form production workflow.
- If the user asks for full automation, automate the repeatable steps but preserve review gates for factual accuracy and visual quality.
