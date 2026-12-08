"""Check local prerequisites and project structure before production."""
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def version(command):
    try:
        p=subprocess.run([command,"--version"],capture_output=True,text=True,timeout=10)
        return (p.stdout or p.stderr).splitlines()[0] if p.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired): return None
def main():
    blender=version("blender"); ffmpeg=version("ffmpeg")
    print("Blender:",blender or "NOT FOUND (run scripts in Blender UI or install Blender 4.2+)")
    print("FFmpeg:",ffmpeg or "NOT FOUND (required for MP4 assembly)")
    required=["claude/SKILL.md","blender/asset_studio/run_asset_pipeline.py","tools/assemble_video.py","tools/generate_audio.py","examples/demo_story.json"]
    missing=[p for p in required if not (ROOT/p).is_file()]
    for p in missing: print("MISSING:",p)
    if missing or not ffmpeg: raise SystemExit("Preflight incomplete.")
    print("Source preflight passed." if blender else "Source preflight passed; Blender must be launched manually.")
if __name__=="__main__": main()
