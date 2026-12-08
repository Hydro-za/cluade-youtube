# Production checklist

## Before building
- [ ] Confirm story hook lands in the first 1–2 seconds.
- [ ] Lock character IDs, outfits, face styles and voice profiles.
- [ ] Confirm every external asset has commercial-use permission and required attribution.
- [ ] Keep a clean unrigged source asset pack.

## Asset generation
- [ ] Run `generate_asset_pack.py`.
- [ ] Inspect each character collection; verify facial features/accessories are grouped correctly.
- [ ] Run `rig_characters.py`.
- [ ] Test each rig in Pose Mode: rotate head, arms, hands, legs and feet.
- [ ] Check pivot placement and accessory attachment.
- [ ] Run `export_asset_pack.py` if FBX/GLB assets are needed.
- [ ] Generate original sound effects with `python tools/generate_audio.py`.

## Animation and staging
- [ ] Block timing before polishing.
- [ ] Use readable silhouettes and strong pose changes.
- [ ] Keep characters inside vertical safe margins.
- [ ] Check foot contact, intersections and camera clipping.
- [ ] Add secondary motion only where it improves clarity.
- [ ] Use close-ups for emotional reveals; avoid excessively fast cuts.

## Render and edit
- [ ] Render a low-resolution preview first.
- [ ] Inspect every shot, not only the first and last frame.
- [ ] Confirm 9:16 framing, 24 or 30 fps consistency and no missing frames.
- [ ] Keep dialogue clear above music and effects.
- [ ] Add captions with safe margins and high contrast.
- [ ] Export H.264 MP4 and watch it end-to-end on a phone.

## Final acceptance
- [ ] Hook, story logic and twist are understandable without explanation.
- [ ] No broken rigs, detached accessories, clipping, black frames or frozen shots.
- [ ] Sound is balanced and ends cleanly.
- [ ] Final duration, dimensions, frame rate and audio are correct.
- [ ] All music, voices, models, textures and sound effects are owned or licensed.
