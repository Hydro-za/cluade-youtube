"""Run the complete asset generation and rigging pipeline in one Blender session.
Usage: blender --background --python blender/asset_studio/run_asset_pipeline.py
Add --export to also write FBX and GLB character files.
"""
import sys, runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
def run_script(filename, function="main"):
    ns=runpy.run_path(str(HERE/filename))
    fn=ns.get(function)
    if not callable(fn): raise RuntimeError("No callable "+function+" in "+filename)
    fn()
def main():
    run_script("generate_asset_pack.py")
    run_script("rig_characters.py")
    if "--export" in sys.argv: run_script("export_asset_pack.py")
    print("Asset pipeline complete. Inspect output/asset_pack_rigged.blend before production use.")
if __name__=="__main__": main()
