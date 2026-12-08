import bpy, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BLENDER_DIR))
from common import clear_scene, set_profile, mat, cube, camera, area_light
from character_builder import build_character
from animation_library import walk, idle

def build():
    clear_scene()
    set_profile(720, 1280, 24)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 144
    ground = mat("Ground", (0.12, 0.16, 0.21))
    wall = mat("SchoolWall", (0.34, 0.40, 0.49))
    glass = mat("WindowGlass", (0.08, 0.28, 0.42), 0.25)
    cube("Ground", (0, 0, -0.12), (18, 14, 0.2), ground)
    cube("SchoolBuilding", (0, 3, 2.5), (12, 0.5, 5), wall)
    for x in (-4, -2, 0, 2, 4):
        cube("Window", (x, 2.72, 2.8), (1.3, 0.08, 1.6), glass)
    kai = build_character("Kai", -1.2, 0, (0.025, 0.025, 0.04))
    bully = build_character("Bully", 1.2, 0, (0.35, 0.04, 0.035))
    walk(kai["torso"], 1, 72, 1.0)
    idle(bully["torso"], 1, 144)
    area_light("KeyLight", (0, -5, 8), (0, 0, 1.5), 1500, 7)
    area_light("RimLight", (4, 3, 6), (0, 0, 1.5), 1100, 5)
    camera("Camera_Main", (4, -11, 4), (0, 0, 1.7), 48)
    scene.frame_set(1)
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "roblox_story_demo.blend"))
    print("Created sample scene:", out / "roblox_story_demo.blend")

if __name__ == "__main__":
    build()
