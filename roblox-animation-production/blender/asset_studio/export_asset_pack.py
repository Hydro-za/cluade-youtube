"""Export rigged character collections to FBX and GLB for reuse.
Run after rig_characters.py from Blender's Text Editor.
"""
import bpy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"output"/"exports"
OUT.mkdir(parents=True,exist_ok=True)

def export_characters():
    chars=[c for c in bpy.data.collections if c.name.startswith("CHAR_")]
    if not chars: raise SystemExit("No character collections found.")
    for coll in chars:
        bpy.ops.object.select_all(action="DESELECT")
        objects=list(coll.objects)
        for obj in objects: obj.select_set(True)
        bpy.context.view_layer.objects.active=next((o for o in objects if o.type=="ARMATURE"),objects[0])
        stem=coll.name.replace("CHAR_","").lower()
        fbx=OUT/(stem+".fbx")
        bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,add_leaf_bones=False,
            bake_anim=True,apply_scale_options="FBX_SCALE_ALL",path_mode="COPY",embed_textures=True)
        glb=OUT/(stem+".glb")
        bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True,
            export_animations=True,export_skins=True,export_materials="EXPORT")
        print("Exported",fbx,"and",glb)
    bpy.ops.object.select_all(action="DESELECT")

if __name__=="__main__": export_characters()
