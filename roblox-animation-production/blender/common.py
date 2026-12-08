import bpy
from mathutils import Vector

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

def set_profile(x=720, y=1280, fps=24):
    s=bpy.context.scene
    try: s.render.engine='BLENDER_EEVEE_NEXT'
    except Exception:
        try: s.render.engine='BLENDER_EEVEE'
        except Exception: pass
    s.render.resolution_x=x; s.render.resolution_y=y; s.render.resolution_percentage=100; s.render.fps=fps
    s.render.image_settings.file_format='PNG'; s.render.filepath='//renders/frame_'

def mat(name, color, roughness=.75):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    if bs: bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Roughness'].default_value=roughness
    return m

def cube(name, loc, dims, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material: o.data.materials.append(material)
    return o

def camera(name, loc, target, lens=50):
    bpy.ops.object.camera_add(location=loc); c=bpy.context.object; c.name=name; c.data.lens=lens
    c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=c
    return c

def area_light(name, loc, target, power=1200, size=5):
    bpy.ops.object.light_add(type='AREA', location=loc); l=bpy.context.object; l.name=name; l.data.energy=power; l.data.shape='DISK'; l.data.size=size
    l.rotation_euler=(Vector(target)-l.location).to_track_quat('-Z','Y').to_euler(); return l
