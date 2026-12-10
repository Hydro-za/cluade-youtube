#!/usr/bin/env python3
"""One command for a whole video. Runs every stage that is missing or out of date, in order, and resumes from the
latest finished stage. Stops after the preview stills until you approve the look.

usage:
  python pipeline/run.py videos/<slug>             run what is needed, stop at the preview for review
  python pipeline/run.py videos/<slug> --draft     also render the whole video fast at half size: out/<slug>_draft.mp4
  python pipeline/run.py videos/<slug> --approve   accept the preview and go on to the full render and delivery

Inputs in videos/<slug>/: script.txt, voice.wav, storyboard.json (see docs/STORYBOARD.md).
"""
import glob, hashlib, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
PY = sys.executable


def newer(out, *ins):
    return os.path.exists(out) and all(os.path.getmtime(out) >= os.path.getmtime(i) for i in ins if os.path.exists(i))


def sh(cmd, **kw):
    print(">", " ".join(os.path.relpath(c, ROOT) if os.path.isabs(c) and c.startswith(ROOT) else c for c in cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT, **kw)
    if r.returncode: sys.exit(f"stage failed (exit {r.returncode}); fix it and run the same command again to resume")


def blender(*args, env=None):
    sh([BLENDER, "-b", *args], env={**os.environ, **(env or {})})


def scene_stamp(sb, words):
    """Identity of the rendered picture: storyboard minus caption-only fields, word timing, and the scene code itself
    (a builder fix must re-render, or old frames would mix with new ones)."""
    d = json.load(open(sb, encoding="utf-8"))
    for k in ("title", "emphasis"): d.pop(k, None)
    code = "".join(open(p, encoding="utf-8").read() for p in sorted(glob.glob(os.path.join(ROOT, "pipeline", "blender", "**", "*.py"), recursive=True)))
    return hashlib.sha1((json.dumps(d, sort_keys=True) + open(words, encoding="utf-8").read() + code).encode()).hexdigest()[:12]


def captions_audio(vid, work, sb, words):
    meta = os.path.join(work, "meta.json"); ass = os.path.join(work, "captions.ass"); mix = os.path.join(work, "mix.wav")
    print("[5/8] captions")
    if not newer(ass, words, meta, sb, os.path.join(ROOT, "pipeline", "tools", "captions.py")):
        emph = json.load(open(sb, encoding="utf-8")).get("emphasis")
        sh([PY, "pipeline/tools/captions.py", work, "--storyboard", os.path.join(work, "counters.json")] + (["--emphasis", ",".join(emph)] if emph else []))
    print("[6/8] audio")
    if not newer(mix, os.path.join(vid, "voice.wav"), meta):
        sh([PY, "pipeline/tools/audio.py", vid])
    return ass, mix


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    vid = os.path.abspath(sys.argv[1]); approve = "--approve" in sys.argv; draft = "--draft" in sys.argv
    work, frames = os.path.join(vid, "work"), os.path.join(vid, "frames")
    script, voice, sb = (os.path.join(vid, n) for n in ("script.txt", "voice.wav", "storyboard.json"))
    for p in (script, voice):
        if not os.path.exists(p): sys.exit(f"missing {p}")
    os.makedirs(work, exist_ok=True)
    words = os.path.join(work, "words.json")

    print("[1/8] timing")
    if not newer(words, script, voice):
        sh([PY, "pipeline/tools/timing.py", voice, script, work])
    if not os.path.exists(sb):
        sys.exit("[2/8] storyboard.json is missing: write it (the blender-shorts skill does this), then run again")

    print("[2/8] scene")
    scene = os.path.join(work, "scene.blend"); scene_id = scene_stamp(sb, words)
    id_file = os.path.join(work, "scene.id")
    if not (os.path.exists(id_file) and open(id_file).read() == scene_id and os.path.exists(scene)):
        blender("--factory-startup", "--python", "pipeline/blender/build.py", "--", vid)
        open(id_file, "w").write(scene_id)
    # frames from an older scene are stale: clear them (they are pipeline output, never source files)
    frame_id = os.path.join(frames, ".scene.id")
    if os.path.isdir(frames) and (not os.path.exists(frame_id) or open(frame_id).read() != scene_id):
        old = glob.glob(os.path.join(frames, "*.png"))
        if old: print(f"  scene changed: removing {len(old)} stale frames")
        for p in old: os.remove(p)
    os.makedirs(frames, exist_ok=True); open(frame_id, "w").write(scene_id)

    print("[3/8] preview stills")
    n = json.load(open(words))["frames"]
    cuts = json.load(open(os.path.join(work, "meta.json"))).get("shots", [0]) + [n]
    sys.path.insert(0, os.path.join(ROOT, "pipeline", "tools")); from storyboard_sheet import shot_frames
    picks = sorted({f for fs in shot_frames(cuts[:-1], n) for f in fs})        # start / middle / end of every shot
    prev = os.path.join(work, "previs"); sheet = os.path.join(work, "storyboard.jpg")
    approved = os.path.join(work, "approved.id")
    if not (os.path.exists(approved) and open(approved).read() == scene_id):
        if not newer(sheet, scene):
            for p in glob.glob(os.path.join(prev, "*.png")): os.remove(p)
            blender(scene, "--python", "pipeline/blender/render.py", "--", prev, ",".join(map(str, picks)), "--pct", "50")
            sh([PY, "pipeline/tools/storyboard_sheet.py", vid, prev])
        if draft:                            # whole video at half size, 8 samples: judge motion, cuts and captions first
            dfr = os.path.join(work, "draft"); dmp4 = os.path.join(vid, "out", os.path.basename(vid) + "_draft.mp4")
            did = os.path.join(dfr, ".scene.id")
            if not (os.path.exists(did) and open(did).read() == scene_id):
                for p in glob.glob(os.path.join(dfr, "*.png")): os.remove(p)
                os.makedirs(dfr, exist_ok=True); open(did, "w").write(scene_id)
            jobs = int(os.environ.get("RENDER_JOBS", "1"))   # 2 jobs on a 4 GB GPU overflow VRAM: explosion frames 100 s vs 15 s alone (2026-12-10)
            procs = [subprocess.Popen([BLENDER, "-b", scene, "--python", "pipeline/blender/render.py", "--", dfr, "--pct", "50", "--samples", "8", "--job", f"{k}/{jobs}"],
                                      cwd=ROOT, stdout=subprocess.DEVNULL if k else None) for k in range(jobs)]
            if any([p.wait() for p in procs]): sys.exit("draft render stopped early; run again to resume")
            captions_audio(vid, work, sb, words)
            sh([PY, "pipeline/tools/encode.py", vid, "--frames", dfr, "--out", dmp4])
            print("Draft ready:", os.path.relpath(dmp4, ROOT))
        if not approve:
            print(f"\nPreview ready: {os.path.relpath(sheet, ROOT)} (frames {picks}).\n"
                  f"Review it; edit storyboard.json and run again to change it, or approve:\n"
                  f"  python pipeline/run.py {os.path.relpath(vid, ROOT)} --approve")
            return
        open(approved, "w").write(scene_id)

    print("[4/8] render")
    if len(glob.glob(os.path.join(frames, "*.png"))) < n:
        # two Blender processes: one renders on the GPU while the other draws its ink lines on the CPU (~1.3x)
        jobs = int(os.environ.get("RENDER_JOBS", "1"))   # 2 jobs on a 4 GB GPU overflow VRAM: explosion frames 100 s vs 15 s alone (2026-12-10)
        procs = [subprocess.Popen([BLENDER, "-b", scene, "--python", "pipeline/blender/render.py", "--", frames, "--job", f"{k}/{jobs}"],
                                  cwd=ROOT, stdout=subprocess.DEVNULL if k else None) for k in range(jobs)]
        if any([p.wait() for p in procs]) or len(glob.glob(os.path.join(frames, "*.png"))) < n:
            sys.exit("render stopped early; run the same command again to resume (finished frames are kept)")
    ass, mix = captions_audio(vid, work, sb, words)
    print("[7/8] encode")
    mp4 = os.path.join(vid, "out", os.path.basename(vid) + ".mp4")
    last_frame = os.path.join(frames, f"{n - 1:04d}.png")
    if not newer(mp4, ass, mix, last_frame):
        sh([PY, "pipeline/tools/encode.py", vid])
    print("[8/8] qa")
    sh([PY, "pipeline/tools/qa.py", vid])
    print("\nDelivered:", os.path.relpath(mp4, ROOT))


if __name__ == "__main__":
    main()
