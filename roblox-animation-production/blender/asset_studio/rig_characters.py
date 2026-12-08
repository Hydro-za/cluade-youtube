"""Convert generated character collections into editable Blender armatures.
Run after generate_asset_pack.py, from Blender's Text Editor or background mode.
Meshes remain separate rigid parts, bone-parented at sensible pivots; this gives
reliable stylised block-character posing without fragile automatic skin weights.
"""
import bpy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"output"

def _bone_for_object(obj_name):
    n=obj_name.lower()
    if "_torso" in n: return "spine", "TORSO"
    if any(k in n for k in ("_head","_hair","_eye","_pupil","_mouth","_brow","_smile","_cap","_headphone","_earcup")):
        return "head", "HEAD"
    if "_arm_l" in n: return "upper_arm.L", "ARM_L"
    if "_arm_r" in n: return "upper_arm.R", "ARM_R"
    if "_hand_l" in n: return "hand.L", "HAND_L"
    if "_hand_r" in n: return "hand.R", "HAND_R"
    if "_leg_l" in n: return "thigh.L", "LEG_L"
    if "_leg_r" in n: return "thigh.R", "LEG_R"
    if "_shoe_l" in n: return "foot.L", "FOOT_L"
    if "_shoe_r" in n: return "foot.R", "FOOT_R"
    if "_chain" in n or "_pendant" in n: return "spine", "TORSO"
    return "spine", "TORSO"

def rig_collection(collection):
    if not collection.name.startswith("CHAR_"):
        raise ValueError("Expected a CHAR_* collection")
    name=collection.name.replace("CHAR_","")
    # Infer character centre from torso, rather than relying on hard-coded positions.
    torso=next((o for o in collection.objects if o.name.endswith("_Torso")),None)
    if torso is None: raise ValueError("No torso found in "+collection.name)
    x=torso.location.x
    arm_data=bpy.data.armatures.new(name+"_RigData")
    arm=bpy.data.objects.new(name+"_Rig",arm_data)
    bpy.context.scene.collection.objects.link(arm)
    arm.location=(x,0,0)
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    specs={
      "root":((0,0,0),(0,0,.25),None),
      "spine":((0,0,.85),(0,0,1.78),"root"),
      "head":((0,0,1.78),(0,0,2.65),"spine"),
      "upper_arm.L":((-.60,0,2.08),(-.60,0,1.45),"spine"),
      "upper_arm.R":((.60,0,2.08),(.60,0,1.45),"spine"),
      "hand.L":((-.60,0,1.45),(-.60,0,1.20),"upper_arm.L"),
      "hand.R":((.60,0,1.45),(.60,0,1.20),"upper_arm.R"),
      "thigh.L":((-.24,0,1.18),(-.24,0,.42),"root"),
      "thigh.R":((.24,0,1.18),(.24,0,.42),"root"),
      "foot.L":((-.24,0,.42),(-.24,-.28,.12),"thigh.L"),
      "foot.R":((.24,0,.42),(.24,-.28,.12),"thigh.R")
    }
    bones={}
    for bn,(head,tail,parent) in specs.items():
        b=arm_data.edit_bones.new(bn); b.head=head; b.tail=tail
        if parent: b.parent=arm_data.edit_bones[parent]
        bones[bn]=b
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(collection.objects):
        bone,group=_bone_for_object(obj.name)
        world=obj.matrix_world.copy()
        # Move the object origin to the joint pivot while preserving its visible geometry.
        if group=="HEAD": pivot=(x,0,1.78)
        elif group=="ARM_L": pivot=(x-.60,0,2.08)
        elif group=="ARM_R": pivot=(x+.60,0,2.08)
        elif group=="HAND_L": pivot=(x-.60,0,1.45)
        elif group=="HAND_R": pivot=(x+.60,0,1.45)
        elif group=="LEG_L": pivot=(x-.24,0,1.18)
        elif group=="LEG_R": pivot=(x+.24,0,1.18)
        elif group=="FOOT_L": pivot=(x-.24,0,.42)
        elif group=="FOOT_R": pivot=(x+.24,0,.42)
        else: pivot=(x,0,.85)
        bpy.context.scene.cursor.location=pivot
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        obj.select_set(False)
        obj.parent=arm
        obj.parent_type="BONE"
        obj.parent_bone=bone
        obj.matrix_world=world
    # Link rig into the same collection so it travels with the character.
    for old in list(arm.users_collection): old.objects.unlink(arm)
    collection.objects.link(arm)
    arm.show_in_front=True
    arm_data.display_type="OCTAHEDRAL"
    return arm

def main():
    chars=[c for c in bpy.data.collections if c.name.startswith("CHAR_")]
    if not chars: raise SystemExit("No CHAR_* collections. Run generate_asset_pack.py first.")
    for c in chars:
        if bpy.data.objects.get(c.name.replace("CHAR_","")+"_Rig") is None:
            rig_collection(c)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"asset_pack_rigged.blend"))
    print("Rigged character asset pack saved:",OUT/"asset_pack_rigged.blend")

if __name__=="__main__": main()
