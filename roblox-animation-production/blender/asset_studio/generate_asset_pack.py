"""Generate an original Roblox-inspired asset pack in Blender.
Run from Blender's Text Editor or:
blender --background --python blender/asset_studio/generate_asset_pack.py
Outputs reusable collections and an asset_pack.blend file in the repo's output folder.
Designed for Blender 4.2+; stylised original assets, not official Roblox assets.
"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

def material(name, color, rough=0.72, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    if p:
        p.inputs["Base Color"].default_value = (*color, 1)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metallic
    return m

def bevel_cube(name, loc, dims, mat, bevel=0.07):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat: o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Soft manufactured edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        o.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return o

def sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o

def collection(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def move_to(o, c):
    for old in list(o.users_collection): old.objects.unlink(o)
    c.objects.link(o)

def make_character(name, x, outfit_rgb, skin_rgb, hair_rgb, face="smile", accessory="cap"):
    before = set(bpy.data.objects)
    c = collection("CHAR_" + name)
    cloth=material(name+"_Fabric",outfit_rgb); skin=material(name+"_Skin",skin_rgb)
    hair=material(name+"_Hair",hair_rgb); dark=material(name+"_FaceInk",(0.035,0.025,0.03))
    white=material(name+"_EyeWhite",(0.98,0.98,0.94)); shoe=material(name+"_Sneaker",(0.025,0.03,0.045))
    metal=material(name+"_Accessory",(0.82,0.58,0.18),0.35,0.55)
    parts={}
    parts["torso"]=bevel_cube(name+"_Torso",(x,0,1.68),(.92,.48,.92),cloth,.10)
    parts["head"]=bevel_cube(name+"_Head",(x,-.015,2.47),(.70,.62,.68),skin,.09)
    parts["hair"]=bevel_cube(name+"_Hair",(x,.005,2.82),(.74,.65,.22),hair,.08)
    # Face is on the front (-Y) plane; layered eyes and mouth remain readable in close-ups.
    for dx in (-.16,.16):
        sphere(name+"_EyeWhite",(x+dx,-.333,2.53),(.075,.025,.095),white)
        sphere(name+"_Pupil",(x+dx,-.358,2.53),(.032,.018,.052),dark)
    if face == "surprised":
        sphere(name+"_Mouth",(x,-.337,2.34),(.075,.025,.105),dark)
        for dx in (-.22,.22):
            bevel_cube(name+"_Brow",(x+dx,-.35,2.67),(.14,.035,.035),dark,.015)
    elif face == "angry":
        for dx,rz in ((-.16,-.18),(.16,.18)):
            o=bevel_cube(name+"_Brow",(x+dx,-.35,2.68),(.18,.035,.035),dark,.012); o.rotation_euler.y=rz
        bevel_cube(name+"_Mouth",(x,-.35,2.34),(.19,.025,.035),dark,.012)
    else:
        # Smile curve
        cu=bpy.data.curves.new(name+"_SmileCurve","CURVE"); cu.dimensions="3D"; cu.bevel_depth=.018; cu.bevel_resolution=3
        sp=cu.splines.new("POLY"); sp.points.add(7)
        for i,p in enumerate(sp.points):
            t=i/7; p.co=(x-.12+.24*t,-.35,2.39-.045*math.sin(math.pi*t),1)
        ob=bpy.data.objects.new(name+"_Smile",cu); c.objects.link(ob); ob.data.materials.append(dark)
    # Arms, hands, legs and shoes are separate objects for later rigging/posing.
    for side,dx in (("L",-.60),("R",.60)):
        parts["arm_"+side]=bevel_cube(name+"_Arm_"+side,(x+dx,0,1.70),(.27,.40,.82),cloth,.07)
        parts["hand_"+side]=sphere(name+"_Hand_"+side,(x+dx,0,1.22),(.15,.17,.15),skin)
    for side,dx in (("L",-.24),("R",.24)):
        parts["leg_"+side]=bevel_cube(name+"_Leg_"+side,(x+dx,0,.77),(.31,.40,.78),cloth,.06)
        parts["shoe_"+side]=bevel_cube(name+"_Shoe_"+side,(x+dx,-.09,.24),(.38,.58,.22),shoe,.07)
    if accessory=="cap":
        bevel_cube(name+"_CapCrown",(x,.01,2.99),(.76,.65,.18),cloth,.07)
        bevel_cube(name+"_CapBrim",(x,-.32,2.94),(.78,.34,.055),cloth,.025)
    elif accessory=="headphones":
        bpy.ops.mesh.primitive_torus_add(major_radius=.37,minor_radius=.045,major_segments=32,minor_segments=8,location=(x,.01,2.58),rotation=(math.pi/2,0,0))
        move_to(bpy.context.object,c); bpy.context.object.name=name+"_HeadphoneBand"; bpy.context.object.data.materials.append(dark)
        for dx in (-.36,.36): bevel_cube(name+"_EarCup",(x+dx,-.01,2.55),(.14,.22,.25),dark,.04)
    elif accessory=="chain":
        sphere(name+"_ChainPendant",(x,-.27,1.43),(.10,.035,.13),metal)
    # Every object created for this character belongs to its collection (including face details and accessories).
    for o in (set(bpy.data.objects) - before):
        move_to(o, c)
    return c

def make_environment(name, style, x_offset):
    c=collection("ENV_"+name)
    palettes={
      "school":((.16,.22,.31),(.82,.84,.87),(.12,.42,.66)),
      "city":((.055,.075,.12),(.24,.29,.38),(.95,.42,.12)),
      "park":((.08,.22,.13),(.32,.52,.24),(.35,.65,.82)),
      "studio":((.07,.08,.12),(.20,.23,.31),(.34,.60,.95))}
    ground,wall,accent=palettes[style]
    g=material(name+"_Ground",ground); w=material(name+"_Structure",wall); a=material(name+"_Accent",accent)
    def add(o): move_to(o,c); return o
    add(bevel_cube(name+"_Floor",(x_offset,1,-.16),(16,12,.3),g,.04))
    add(bevel_cube(name+"_BackWall",(x_offset,4,3),(16,.35,6),w,.06))
    if style=="school":
        for i in range(6):
            xx=x_offset-5+i*2
            add(bevel_cube(name+"_Window",(xx,3.79,3.25),(1.25,.08,1.55),a,.025))
            add(bevel_cube(name+"_WindowDivider",(xx,3.72,3.25),(.045,.06,1.5),w,.01))
        add(bevel_cube(name+"_Door",(x_offset+6,3.72,1.25),(1.2,.12,2.5),a,.04))
    elif style=="city":
        for i in range(5):
            xx=x_offset-6+i*3
            add(bevel_cube(name+"_Tower",(xx,4.5,2.4+i%2),(2,.8,4.8+(i%2)*2),w,.04))
            for z in (1.2,2.1,3.0,3.9):
                add(bevel_cube(name+"_NeonWindow",(xx,4.05,z),(1.0,.04,.18),a,.015))
    elif style=="park":
        for i in range(5):
            xx=x_offset-5+i*2.5
            add(bevel_cube(name+"_TreeTrunk",(xx,1,1),(.35,.35,2),w,.04))
            add(sphere(name+"_TreeCanopy",(xx,1,2.35),(.9,.9,1.0),a))
        add(bevel_cube(name+"_BenchSeat",(x_offset,0,.65),(2,.55,.16),w,.05))
    else:
        add(bevel_cube(name+"_Platform",(x_offset,0,.05),(7,5,.3),a,.12))
        for xx in (-6,6): add(bevel_cube(name+"_LightPanel",(x_offset+xx,1,3),(.15,3,5),a,.03))
    return c

def make_props():
    c=collection("PROPS")
    wood=material("Prop_Wood",(.34,.18,.09)); red=material("Prop_Red",(.72,.08,.07)); gold=material("Prop_Gold",(.9,.62,.12),.35,.4)
    for name,loc,dims,ma in [
      ("Crate",(-3,-1,.55),(1.1,1.1,1.1),wood),
      ("MysteryBox",(0,-1,.55),(1.0,1.0,1.0),red),
      ("Trophy",(3,-1,.8),(.45,.45,1.6),gold),
      ("Phone",(4,0,.22),(.38,.12,.7),gold)]:
        o=bevel_cube("PROP_"+name,loc,dims,ma,.07); move_to(o,c)
    return c

def add_camera_and_lights():
    bpy.ops.object.camera_add(location=(0,-13,4.1))
    cam=bpy.context.object; cam.name="AssetPreviewCamera"; cam.data.lens=48
    cam.rotation_euler=(Vector((0,0,1.5))-cam.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.scene.camera=cam
    for name,loc,power,size in [("Key",(0,-6,8),1700,6),("Fill",(-5,-3,4),850,5),("Rim",(4,3,6),1400,4)]:
        bpy.ops.object.light_add(type="AREA",location=loc)
        l=bpy.context.object; l.name=name; l.data.energy=power; l.data.shape="DISK"; l.data.size=size
        l.rotation_euler=(Vector((0,0,1.5))-l.location).to_track_quat("-Z","Y").to_euler()

def main():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    for c in list(bpy.data.collections):
        if c.name != bpy.context.scene.collection.name: bpy.data.collections.remove(c)
    scene=bpy.context.scene
    try: scene.render.engine="BLENDER_EEVEE_NEXT"
    except Exception: pass
    scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100; scene.render.fps=24
    make_character("Kai",-2.1,(.035,.12,.42),(.72,.48,.32),(.035,.018,.012),"smile","cap")
    make_character("Mira",0,(.55,.08,.24),(.48,.29,.18),(.12,.045,.018),"surprised","headphones")
    make_character("Rex",2.1,(.12,.38,.20),(.86,.62,.43),(.08,.045,.025),"angry","chain")
    make_environment("School","school",0)
    make_environment("NeonCity","city",22)
    make_environment("Park","park",44)
    make_environment("Studio","studio",66)
    make_props(); add_camera_and_lights()
    scene.render.image_settings.file_format="PNG"
    scene.render.filepath=str(OUT/"asset_preview.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"asset_pack.blend"))
    print("Asset pack saved:",OUT/"asset_pack.blend")

if __name__=="__main__": main()
