# Characters

A character is a folder in `assets/characters/<name>/` with PNG parts and a `rig.json`. The scene builder
(`lib.Character`) hangs the parts on pivots and animates them; the parts stay flat, illustrated cards inside the
3D set, lit by its lights.

## Using your own design
Export your character **front view, standing**, as separate PNG layers, **all on the same canvas size and aligned**
(as if stacked in Photoshop/Procreate), transparent background, at least about 1200 px tall:

| layer file | contents |
|---|---|
| `torso.png` | body |
| `arm_L.png`, `arm_R.png` | each whole arm with hand (L = the character's left = screen right) |
| `leg_L.png`, `leg_R.png` | each whole leg with foot |
| `head_neutral.png` | head with face (hat or hair included) |
| `head_blink.png`, `head_talk.png`, `head_smirk.png`, ... | same head, other expressions (as many as you like) |
| any prop, e.g. `sack.png` | optional, drawn at its real size next to the character |

Put them in `assets/characters/<name>/incoming/` and ask Claude to "rig <name>". Claude crops each layer and
writes `rig.json` with the pivots (shoulders, hips, neck, hands). It then renders a test pose for you to check.
Thin limbs with a clear outline animate best; an arm or leg drawn bent can still swing, but it can't bend further.

## rig.json format (for reference)
```json
{"name": "prospector", "sole": [300, 975],
 "parts": {"torso": {"file": "torso.png", "box": [x0, y0, x1, y1], "pivot": [x, y], "z": 2},
           "arm_L": {"file": "arm_L.png", "box": [...], "pivot": [...], "z": 4, "hand": [x, y]},
           "sack":  {"file": "sack.png", "box": [...], "pivot": [...], "z": 5, "prop": true}}}
```
Coordinates are in one shared drawing space (y down): `box` is where the PNG sits, `pivot` the joint it turns
around, `sole` the point between the feet on the ground. `z` is draw order. The height in metres comes from the
storyboard's `height`.

## The drawn test character
`pipeline/characters/draw_prospector.py` draws `assets/characters/prospector` in code, following the reference
character spec (refs reports/characters.md): 3.5 head heights, bean torso, stroke limbs, thick-thin plum ink.
