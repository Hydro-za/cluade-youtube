"""Render a scene.blend to numbered PNGs, skipping frames already on disk (resumable; each frame is a pure
function of its number).

blender -b <scene.blend> --python pipeline/blender/render.py -- <out_dir> [first last | f1,f2,f3] [--pct 50] [--job k/n]
--job k/n renders every n-th frame starting at k, so n processes can share one range (run.py uses 2).
"""
import os, sys, time
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
pct = 100
if "--pct" in args:
    i = args.index("--pct"); pct = int(args[i + 1]); del args[i:i + 2]
samples = None
if "--samples" in args:
    i = args.index("--samples"); samples = int(args[i + 1]); del args[i:i + 2]
job, jobs = 0, 1
if "--job" in args:
    i = args.index("--job"); job, jobs = map(int, args[i + 1].split("/")); del args[i:i + 2]
out = os.path.abspath(args[0]); os.makedirs(out, exist_ok=True)
s = bpy.context.scene
s.render.resolution_percentage = pct
if samples: s.eevee.taa_render_samples = samples
if len(args) == 2:
    frames = [int(x) for x in args[1].split(",")]
elif len(args) >= 3:
    frames = list(range(int(args[1]), int(args[2]) + 1))
else:
    frames = list(range(s.frame_start, s.frame_end + 1))

for f in frames[job::jobs]:
    path = os.path.join(out, f"{f:04d}.png")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        continue
    t = time.time(); s.frame_set(f); s.render.filepath = path + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    os.replace(path + ".tmp.png", path)        # a frame only appears once it is complete
    print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
