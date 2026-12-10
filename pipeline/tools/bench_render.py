"""Speed vs quality benchmark for render settings. Renders a few frames of a built scene per variant, times
them and compares each to the 'base' variant (PSNR via ffmpeg). Nothing in the scene file is changed.

python pipeline/tools/bench_render.py videos/<slug> [frame,frame,...]
Results: videos/<slug>/work/bench/<variant>/####.png and bench.json.
"""
import json, os, re, subprocess, sys, time

BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
VARIANTS = {   # eevee attribute overrides; 'base' = scene as built
    "base": {},
    "vol_tile8": {"volumetric_tile_size": "8"},
    "vol_tile8_s32": {"volumetric_tile_size": "8", "volumetric_samples": 32},
    "vol_tile16": {"volumetric_tile_size": "16"},
}
INNER = r"""
import bpy, json, os, sys, time
a = sys.argv[sys.argv.index("--") + 1:]; out, frames, over = a[0], [int(x) for x in a[1].split(",")], json.loads(a[2])
s = bpy.context.scene
for k, v in over.items(): setattr(s.eevee, k, v)
os.makedirs(out, exist_ok=True); times = {}
s.frame_set(frames[0]); s.render.filepath = os.path.join(out, "_warm.png"); bpy.ops.render.render(write_still=True)   # shader compile out of the timings
for f in frames:
    t = time.time(); s.frame_set(f); s.render.filepath = os.path.join(out, f"{f:04d}.png")
    bpy.ops.render.render(write_still=True); times[f] = time.time() - t; assert os.path.exists(s.render.filepath), s.render.filepath
print("BENCH " + json.dumps(times), flush=True)
"""


def psnr(a, b):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", a, "-i", b, "-lavfi", "psnr", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"average:([\d.inf]+)", r.stderr)
    return None if not m else (99.0 if m.group(1) == "inf" else float(m.group(1)))   # None = comparison failed


def main():
    vid = sys.argv[1]; frames = sys.argv[2] if len(sys.argv) > 2 else "120,450,1150"
    scene = os.path.join(vid, "work", "scene.blend"); root = os.path.join(vid, "work", "bench")
    assert os.path.exists(scene), scene
    inner = os.path.join(root, "_inner.py"); os.makedirs(root, exist_ok=True)
    open(inner, "w").write(INNER)
    res = {}
    for name, over in VARIANTS.items():
        out = os.path.abspath(os.path.join(root, name))
        r = subprocess.run([BLENDER, "-b", scene, "--python", inner, "--", out, frames, json.dumps(over)],
                           capture_output=True, text=True)
        line = next((l for l in r.stdout.splitlines() if l.startswith("BENCH ")), None)
        if not line:
            print(name, "FAILED", r.stdout[-800:], r.stderr[-800:]); continue
        t = json.loads(line[6:])
        res[name] = {"sec_per_frame": {f: round(v, 1) for f, v in t.items()},
                     "psnr_vs_base": {f: psnr(os.path.join(root, "base", f"{int(f):04d}.png"),
                                              os.path.join(out, f"{int(f):04d}.png")) for f in t}}
        print(name, json.dumps(res[name]), flush=True)
    json.dump(res, open(os.path.join(root, "bench.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
