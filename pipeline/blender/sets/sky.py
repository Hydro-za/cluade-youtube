"""Set: open sky above the clouds (gradient dome, layered cartoon cloud cards, cloud sea), with the airliner and a
torn fuselage section ready to animate.

Storyboard "set" options (all optional):
  plane: [x, y, z] airliner position (default [0, 40, 0]); empties "plane_front" and "plane_rear" can be moved
  piece: [x, y, z] torn section, empty "piece" (default [0, 60, -400], i.e. out of sight until moved)
Falling lane for the cast: around x=0, y=0, z from 0 down to -60 (no clouds within 6 m of it).
"""
import math, os
import bpy
import lib
from lib import hexrgb
from sets import plane


def build(rnd, o):
    # gradient dome: pale horizon, deep blue zenith, white below (light off the cloud sea)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=300, segments=48, ring_count=24); dome = bpy.context.object; dome.name = "sky_dome"
    m = bpy.data.materials.new("sky"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"]); tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -150; mr.inputs["From Max"].default_value = 300
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, hexrgb("#e8f4ff")
    cr.elements[1].position, cr.elements[1].color = 1.0, hexrgb("#1c4fd6")
    e = cr.elements.new(0.36); e.color = hexrgb("#7fbaff")
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    L.new(tc.outputs["Object"], sep.inputs[0]); L.new(sep.outputs["Z"], mr.inputs["Value"]); L.new(mr.outputs[0], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], em.inputs["Color"]); L.new(em.outputs[0], N["Material Output"].inputs["Surface"])
    dome.data.materials.append(m); lib.link(dome, "NOINK")

    # cloud sea far below + cartoon cloud cards in layers (none in the falling lane)
    bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 0, -160)); sea = bpy.context.object; sea.name = "cloud_sea"
    sea.data.materials.append(lib.flat("cloud_sea", hexrgb("#eef4ff"), emit=0.9)); lib.link(sea, "NOINK")
    puff = os.path.join(lib.ROOT, "assets", "fx", "snowburst.png")
    k = 0
    while k < 70:
        x, y, z = rnd.uniform(-90, 90), rnd.uniform(-10, 150), rnd.uniform(-130, 25)
        if abs(x) < 6 and abs(y) < 14: continue          # keep the falling lane clear
        if -75 < x < 16 and -12 < z < 40 and y > 20: continue   # and the flight path plus the chase camera on its left
        lib.billboard(f"cloud{k}", puff, rnd.uniform(6, 18) * (1 + y / 150), (x, y, z), floor=1.15, c="NOINK"); k += 1
    k2 = 0                                               # a second field along the flight path (y up to 260), clear of the plane
    while k2 < 60:
        x, y, z = rnd.uniform(-110, 110), rnd.uniform(150, 280), rnd.uniform(-90, 30)
        if -75 < x < 16 and -12 < z < 40: continue
        lib.billboard(f"cloudB{k2}", puff, rnd.uniform(8, 20), (x, y, z), floor=1.15, c="NOINK"); k2 += 1

    plane.airliner(o.get("plane", (0, 40, 0)), rnd)
    plane.section("piece", o.get("piece", (0, 60, -400)), (0, 0, 0), rnd)

    # light: warm high sun (a big area light, so it does not reach the other sets), cool bounce from the clouds below
    sun = bpy.data.lights.new("sky_sun", "AREA"); sun.energy = 400000; sun.size = 25; sun.color = (1.0, 0.86, 0.7)
    so = bpy.data.objects.new(sun.name, sun); so.location = (-40, -10, 70); lib.coll("NOINK").objects.link(so)
    so.rotation_euler = (math.radians(30), math.radians(-30), 0)
    bn = bpy.data.lights.new("sky_bounce", "AREA"); bn.energy = 150000; bn.size = 40; bn.color = (0.6, 0.7, 1.0)
    bo = bpy.data.objects.new(bn.name, bn); bo.location = (0, 20, -60); lib.coll("NOINK").objects.link(bo)
    bo.rotation_euler = (math.radians(180), 0, 0)
    # the plane and the falling section travel far from these lights: a key that follows each keeps them lit (area light
    # falloff), copying only location so the light keeps its aim
    for name, target, off in (("sky_sun", "plane_front", (-40, -50, 70)), ("sky_key_piece", "piece", (-35, -25, 45)), ("sky_key_rear", "plane_rear", (-35, -25, 45))):
        if name not in bpy.data.objects:
            L = bpy.data.lights.new(name, "AREA"); L.energy = 400000; L.size = 25; L.color = (1.0, 0.86, 0.7)
            ob = bpy.data.objects.new(name, L); lib.coll("NOINK").objects.link(ob); ob.rotation_euler = (math.radians(30), math.radians(-30), 0)
        ob = bpy.data.objects[name]; ob.location = off; ob["unparented"] = 1
        c = ob.constraints.new("COPY_LOCATION"); c.target = bpy.data.objects[target]; c.use_offset = True
