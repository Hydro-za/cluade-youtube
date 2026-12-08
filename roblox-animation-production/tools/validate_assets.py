"""Validate expected generated asset pack files and export folders."""
from pathlib import Path
import argparse

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",default=".")
    a=p.parse_args()
    root=Path(a.root)
    required=[
      "blender/asset_studio/generate_asset_pack.py",
      "blender/asset_studio/rig_characters.py",
      "blender/asset_studio/rig_action_library.py",
      "tools/generate_audio.py",
      "docs/original_asset_pack.md",
      "docs/rigging_and_animation.md"
    ]
    missing=[x for x in required if not (root/x).is_file()]
    if missing:
        print("Missing source files:")
        for x in missing: print(" -",x)
        raise SystemExit(1)
    out=root/"output"
    expected=["asset_pack.blend","asset_pack_rigged.blend"]
    present=[x for x in expected if (out/x).is_file()]
    print("Source pack: OK")
    print("Generated Blender files:",", ".join(present) if present else "not generated yet")
    audio=out/"audio"
    print("Generated audio:",len(list(audio.glob("*.wav"))) if audio.exists() else 0,"WAV files")
    exports=out/"exports"
    print("Character exports:",len(list(exports.glob("*.fbx")))+len(list(exports.glob("*.glb"))) if exports.exists() else 0)
    if not present: print("Next: run generate_asset_pack.py and rig_characters.py inside Blender.")

if __name__=="__main__": main()
