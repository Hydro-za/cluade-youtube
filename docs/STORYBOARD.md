# storyboard.json reference

One file per video (`videos/<slug>/storyboard.json`) describes the whole picture. `pipeline/blender/build.py`
turns it into the Blender scene; no per-video code. Worked example: `videos/test10/storyboard.json`.

## Frame references
Anywhere a time is asked for (`at`, `start`, `end`, `release`, ...):
- an integer frame (30 fps), or `"end"` for the last frame;
- a script word, optionally the nth occurrence (`#1` = second) and an offset in frames:
  `"because"`, `"it#1"`, `"swore-4"`, `"because+20"`. Punctuation and case are ignored.
Prefer words: a new voiceover take then re-times the whole video by itself.

## Top level
| field | meaning |
|---|---|
| `title` | free text |
| `seed` | random seed for scatter, timber lean, dust (same seed = same scene) |
| `emphasis` | extra caption words to highlight (numbers and 7+ letter words are highlighted anyway); caption-only, editing it does not re-render |
| `set` | `{"type": "<module in pipeline/blender/sets/>", ...options}`; options are documented at the top of each set module |
| `cast` | list of characters, see below |
| `actions` | list, run in order, see below |
| `camera` | list of camera keys, see below |
| `ink_px` | world ink line width in pixels (default 2.8) |

## cast
`{"id": "A", "rig": "<folder in assets/characters>", "height": 1.72, "hue": 0.83, "expr": "neutral", "hold": {"arm_L": "sack"}}`
- `hue` shifts shirt and arm colours (0.5 = unchanged), so one design gives several people.
- `hold` puts a prop part from the rig in that arm's hand; a held arm doesn't swing when walking.
- Characters always face the camera (cut-out cards). Screen left is the character's right (`arm_R`, `leg_R`).

## actions
| type | fields | does |
|---|---|---|
| `walk` | `who, x, from, to, start, end, phase?, bob?` | walks along y from `from` to `to` at lane `x`, eases in and out, then stands. Legs swing toward and away from the camera with a bent knee (thigh + shin), never side to side |
| `pose` | `who, bone, keys: [[at, degrees], ...]` | rotates `arm_L/arm_R/leg_L/leg_R/neck` in the picture plane (negative = raise a right arm outward) |
| `expression` | `who, at, expr` | swaps the head drawing (`neutral, talk, smirk, blink`, or whatever the rig has); put it 2 frames before the word |
| `blinks` | `who, at: [...], expr?` | 4-frame blinks, returning to `expr` |
| `scatter` | `name, rig_of, part, count, x:[a,b], y:[a,b], scale:[a,b], lift?` | strews prop cards on the floor |
| `sparkles` | `on, rig_of, count, cues: [...], jitter?, size?` | star pops on scattered items at the given cues (also adds sparkle SFX) |
| `toss` | `who, bone, part, start, release, land_at, land:[x,y,z], arc?` | prop rides the hand, then arcs to `land` |
| `sfx` | `at, sfx` | extra sound cue: `step, sparkle, shimmer, whoosh, tink` (see `pipeline/tools/audio.py`) |
Footstep sounds are added automatically from walks.

## camera
`{"at": "swore", "loc": [x,y,z], "look": [x,y,z], "lens": 26, "fstop": 2.8, "ink_far": 30}`
- Keys are eased (Bezier): glides between keys, holds when two keys are close in value.
- `look` is also the focus point. `fstop` 1.6-2.0 for close-ups (shallow), 2.8+ for wide shots.
- `ink_far` (metres): world ink fades out beyond this. Use about 30 for wide shots, and about 1.5x the focus
  distance for close-ups so sharp lines don't sit on blurred backgrounds.
- Reference motion (refs reports/motion.md): hold about 80 % of the time, slow push-in on holds, glides of 20+
  frames, almost no hard cuts.

## Layout of the mine set
Tunnel along +y, floor z = 0, rails at x = 0.6 and 1.2, walking lane x = -1.5 to 0.3, timber sets every 4 m
(y = -2, 2, 6, ...), lanterns on some of them; light shafts and the key light come from the set options.

## Several locations, cuts and effects (added for videos/vesna)
- `sets`: a list instead of `set`, e.g. `[{"type": "cabin", "at": [0,0,0]}, {"type": "sky", "at": [600,0,0]}, {"type": "forest", "at": [1200,0,0]}]`.
  Keep sets 600 m apart. All positions in the storyboard are world positions (add the set's `at`).
  Set types: `mine`, `cabin`, `sky` (airliner: objects `plane_front`, `plane_rear`, torn section `piece`), `forest` (wreck: `wreck`).
- Camera keys: `"cut": true` makes a hard cut at that key (otherwise an eased glide). Optional `roll` (degrees),
  `exposure` (held until changed; give it on every cut to another set). Top-level `shake`: `[{start, end, amp}]` (metres, decays).
- `place`: `{who, at, loc, rot?}` jumps a cast member or a named set object to a spot (use it on each cut).
- `move`: `{who, start, end, from, to, rot_from?, rot_to?, ease: smooth|linear|in}` moves it, keyed every frame.
  Walks and moves keep a character's root still afterwards; to match a falling object, give its camera the same `linear` timing.
- `fx`: `{card: explosion|smoke|snowburst|badge, at, end, loc, size?, grow?, flash? (watts), parent? (object name; loc is then relative)}`.
  Flat cartoon cards from `assets/fx/` (redraw with `pipeline/characters/draw_fx.py`), always facing the camera.
- `sfx` names: step, sparkle, shimmer, whoosh, tink, boom, crash, wind.
- Preview: three stills per shot (just after the cut, middle, end) on `work/storyboard.jpg`, with the narration under each shot.
  Read it shot by shot and fix weak ones before any full render.

## More actions (videos/vesna)
| type | fields | does |
|---|---|---|
| `react` | `who, at, hold?, arms?` | startle: hop, arms up `arms` degrees, back after `hold` frames |
| `look` | `who, at, dir: left/right/front` | turns the head card |
| `turbulence` | `start, end, amp` | everyone in the cabin jolts |
| `struggle` | `who, start, end` | pinned character wriggles in place |
| `lie` | `who, at, end, side?, expr?` | lies flat on the ground (pinned, unconscious). After a crash nobody stands: use this |
| `squat` | `who, at, end, depth?` | knees bend, crouches beside someone |
| `light` | `name, keys: [[at, factor], ...]` | scales a light's energy over time (dim, switch on) |
| `flicker` | `start, end` | cabin lights stutter |
| `glow` | `on, at, end` | warm point light that follows an object (fire) |
| `trail` | `on, start, end, size?, fire_first?, rise?` | smoke puffs left behind a moving object; `fire_first` makes the first puffs burn, `rise` drifts them up |
| `blast` | `at, loc, size, debris?, sparks?, flash?, parent?` | real volumetric fireball (noise density, burning emission that cools to smoke), ballistic debris and sparks, a light flash |
| `visible` | `at, names: [globs], show` | shows or hides objects (swap the intact plane for its torn halves) |
| `idle` | `who, start, end` | small breathing sway |

Camera keys: `follow: "<object>"` makes `loc` and `look` offsets from that object every frame (chase shots).
`dip: "white"|"black"` fades through a colour at that cut. `shake` entries take `kind: impact|rumble`.
Top level `counters`: `[{start, end, from, to, suffix, label, y}]` draws a counting number (e.g. ALTITUDE 10160 m to 0).

## Scanned models (assets/models)
CC0 Poly Haven `.blend` files, loaded with `lib.asset(name, lod, part)` and placed with `lib.instance(...)` (one mesh in
memory, many copies). `lib.snowify(col)` whitens every upward face. They carry no ink lines (the ink comes from a
second view layer without the `SCAN` collection; Freestyle runs out of memory on scanned meshes). Use LOD 1-2: a
full-detail fir is 1.3 M polygons. Kits like `fir_tree_01` hold whole trees `_a/_b/_c` plus loose parts: pass `part`.

