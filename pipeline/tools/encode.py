#!/usr/bin/env python3
"""Final encode: rendered PNG frames + grade + burned-in captions + mix -> deliverable MP4.

usage: python encode.py video_dir [--grade warm]

Output contract (CLAUDE.md): 1080x1920, 30 fps, H.264 (yuv420p, High), AAC 48 kHz, duration = voiceover.
Refuses to run while frames are missing, so a half-rendered sequence is never encoded.
"""
import argparse, json, os, subprocess, sys

GRADES = {  # applied after the Blender render: violet shadows, warm highlights, saturation, soft vignette
    "warm": "colorbalance=rs=-0.06:gs=-0.02:bs=0.10:rm=0.02:bm=-0.02:rh=0.05:bh=-0.04,eq=contrast=1.08:saturation=1.3:gamma=1.06,vignette=angle=0.4",
    "none": "null",
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("vid"); ap.add_argument("--grade", default="warm")
    ap.add_argument("--frames", help="frame folder (default <vid>/frames); smaller frames are scaled up to 1080x1920")
    ap.add_argument("--out", help="output MP4 (default <vid>/out/<slug>.mp4)"); a = ap.parse_args()
    vid = os.path.abspath(a.vid); work = os.path.join(vid, "work"); frames = os.path.abspath(a.frames) if a.frames else os.path.join(vid, "frames")
    T = json.load(open(os.path.join(work, "words.json"))); n = T["frames"]; fps = T["fps"]
    missing = [f for f in range(n) if not os.path.exists(os.path.join(frames, f"{f:04d}.png"))]
    if missing:
        sys.exit(f"{len(missing)} frames missing (first {missing[0]}); finish the render first")
    slug = os.path.basename(vid); out_dir = os.path.join(vid, "out"); os.makedirs(out_dir, exist_ok=True)
    out = os.path.abspath(a.out) if a.out else os.path.join(out_dir, f"{slug}.mp4")
    # ffmpeg's subtitles filter wants a filter-escaped path; run from work/ and pass a relative name instead.
    vf = f"scale=1080:1920:flags=bicubic,{GRADES[a.grade]},subtitles=captions.ass,format=yuv420p"
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-start_number", "0", "-i", os.path.join(frames, "%04d.png"),
           "-i", os.path.join(work, "mix.wav"), "-vf", vf, "-frames:v", str(n),
           "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(fps),
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{T['duration']:.3f}",
           "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True, cwd=work)
    print("encoded ->", out)


if __name__ == "__main__":
    main()
