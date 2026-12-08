#!/usr/bin/env python3
"""Assemble a numbered PNG sequence and optional audio into a vertical MP4."""
import argparse, shutil, subprocess
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--frames", default="output/frames")
    p.add_argument("--output", default="output/final_short.mp4")
    p.add_argument("--audio")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--crf", type=int, default=20)
    a = p.parse_args()
    if not shutil.which("ffmpeg"):
        raise SystemExit("FFmpeg not found. Install it and ensure it is on PATH.")
    frame_dir = Path(a.frames)
    if not frame_dir.exists() or not list(frame_dir.glob("frame_*.png")):
        raise SystemExit(f"No frame_*.png sequence found in {frame_dir}")
    out = Path(a.output); out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-framerate", str(a.fps), "-i", str(frame_dir / "frame_%04d.png")]
    if a.audio:
        if not Path(a.audio).exists(): raise SystemExit(f"Audio file not found: {a.audio}")
        cmd += ["-i", a.audio, "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p"]
    if a.audio: cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd += ["-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    print("Created:", out.resolve())

if __name__ == "__main__": main()
