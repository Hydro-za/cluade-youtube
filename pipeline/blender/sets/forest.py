"""Set: snowy forested mountainside crash site (displaced snow slope, snow-laden pines, wrecked fuselage section,
falling snow, cold daylight with a light shaft, fog).

Storyboard "set" options (all optional):
  wreck: [x, y, z, rx, ry, rz] torn fuselage section, empty "wreck" (default [1.8, 7.5, 0.7, 12, 0, 65])
The clearing is x=-5..5, y=-3..14 with the ground near z=0; the slope rises behind y=14. Trees stay outside it.
"""
import math
import bpy
from mathutils import Vector, noise
import lib
from lib import hexrgb
from sets.mine import _mesh
from sets import plane


def ground_z(x, y):
    return 0.12 * noise.fractal(Vector((x, y, 0)) * 0.15, 0.8, 2.0, 3) + 0.28 * max(0.0, y - 12) + 0.02 * max(0.0, abs(x) - 6) ** 1.5


def build(rnd, o):
    M_SNOW = lib.pbr("snow", "snow_02", scale=0.35, tint=hexrgb("#eef3ff"), sat=0.6, bright=1.3, bump=1.2)
    M_BARK = lib.pbr("bark", "pine_bark", scale=1.2, tint=hexrgb("#b07850"), sat=1.2, bright=1.1)
    M_NEEDLE = lib.flat("needles", hexrgb("#2c5c4a"), rough=0.9)
    M_CAP = lib.flat("snowcap", hexrgb("#f4f8ff"), rough=0.7)

    n, size = 110, 220.0                                          # wide enough that the aerial shot never sees its edge
    verts = [(-size / 2 + size * i / (n - 1), -90 + size * j / (n - 1), 0) for j in range(n) for i in range(n)]
    verts = [(x, y, ground_z(x, y)) for x, y, _ in verts]
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    _mesh("snow_ground", verts, faces, M_SNOW)

    def pine(name, x, y, h, lean=0.0):
        z = ground_z(x, y) - 0.3
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.05 * h ** 0.8, depth=h * 0.5, location=(x, y, z + h * 0.25))
        t = bpy.context.object; t.name = name + ".trunk"; t.data.materials.append(M_BARK); lib.link(t, "SET"); t.rotation_euler.y = lean
        for k in range(4):
            r, d = h * (0.34 - 0.065 * k), h * 0.36
            zc = z + h * (0.3 + 0.17 * k)
            bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=r, radius2=0, depth=d, location=(x, y, zc), rotation=(0, lean, rnd.uniform(0, 6)))
            c = bpy.context.object; c.name = f"{name}.tier{k}"; c.data.materials.append(M_NEEDLE); lib.link(c, "SET")
            bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=r * 0.82, radius2=0, depth=d * 0.55, location=(x, y, zc + d * 0.24), rotation=(0, lean, rnd.uniform(0, 6)))
            c = bpy.context.object; c.name = f"{name}.cap{k}"; c.data.materials.append(M_CAP); lib.link(c, "SET")

    # scanned CC0 firs (Poly Haven), snow on every upward face; one mesh in memory, instanced
    def height(col):
        return max((o.matrix_world @ Vector(c)).z for o in col.objects for c in o.bound_box) or 1.0
    FIRS = [lib.asset("fir_tree_01", lod=2, part="fir_tree_01_" + v) for v in "abc"]
    SAPS = [lib.asset("fir_sapling_medium", lod=1, part="fir_sapling_medium_" + v) for v in "abc"]
    FIR, SAP = FIRS[0], SAPS[0]
    LOG, BOULDER, ROCK, MOUNT = lib.asset("dead_tree_trunk"), lib.asset("boulder_01", lod=1), lib.asset("rock_07", lod=1), lib.asset("mountainside", lod=2)
    for col in FIRS + SAPS + [LOG, BOULDER, ROCK, MOUNT]: lib.snowify(col, cover=0.75 if col in FIRS + SAPS + [MOUNT] else 0.5)
    hF, hS = height(FIR), height(SAP)
    k = 0
    while k < 70:
        x, y = rnd.uniform(-40, 40), rnd.uniform(-6, 70)
        if abs(x) < 5.5 and y < 15: continue                      # the clearing
        if abs(x) < 9 and y < 2: continue                         # the camera's side
        h = rnd.uniform(8, 15); lib.instance(rnd.choice(FIRS), f"fir{k}", (x, y, ground_z(x, y) - 0.2), rnd.uniform(0, 6.3), h / hF); k += 1
    k = 0
    while k < 45:                                                 # a dense wall of firs right around the clearing, in the key light
        x, y = rnd.uniform(-16, 16), rnd.uniform(2, 26)          # none under the aerial camera at y -15
        if abs(x) < 6 and y < 16: continue
        if abs(x) < 9 and y < 2: continue
        h = rnd.uniform(9, 16); lib.instance(rnd.choice(FIRS), f"firnear{k}", (x, y, ground_z(x, y) - 0.2), rnd.uniform(0, 6.3), h / hF); k += 1
    for k in range(26):                                           # young trees filling the gaps, nearer the clearing
        x, y = rnd.uniform(-14, 14), rnd.uniform(-2, 30)
        if abs(x) < 4.5 and y < 13: continue
        h = rnd.uniform(1.2, 3.0); lib.instance(rnd.choice(SAPS), f"sapling{k}", (x, y, ground_z(x, y) - 0.05), rnd.uniform(0, 6.3), h / hS)
    for i, (x, y, rz) in enumerate(((-3.5, 11, 0.4), (4.2, 12.5, 2.2), (-6.5, 6, 1.3))):   # trees the wreck snapped, lying in the snow
        lib.instance(LOG, f"log{i}", (x, y, ground_z(x, y) - 0.1), rz, 1.3, tilt=(0, math.radians(88), 0))
    for i in range(10):                                           # boulders and rocks breaking the snow
        x, y = rnd.uniform(-12, 12), rnd.uniform(-3, 24)
        if abs(x) < 3.5 and y < 10: continue                       # nothing between the close cameras and Vesna
        big = i % 3 == 0                                          # boulder scan is 1.3 m, rock scan 0.2 m
        lib.instance(BOULDER if big else ROCK, f"rock{i}", (x, y, ground_z(x, y) - 0.15), rnd.uniform(0, 6.3), rnd.uniform(0.6, 1.3) if big else rnd.uniform(2.5, 5))

    w = o.get("wreck", (1.8, 7.5, 0.7, 12, 0, 65))
    plane.section("wreck", w[:3], w[3:], rnd)
    for i in range(7):                                           # snow piled against the wreck
        a = rnd.uniform(0, 2 * math.pi); bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(w[0] + 2.2 * math.cos(a), w[1] + 2.2 * math.sin(a), 0.0))
        s = bpy.context.object; s.name = f"drift{i}"; s.scale = (rnd.uniform(0.8, 1.6), rnd.uniform(0.8, 1.6), rnd.uniform(0.3, 0.6))
        s.data.materials.append(M_SNOW); lib.link(s, "SET")

    # debris field: the tail with its fin stuck in the snow, an engine, torn panels, seats, luggage
    skin, stripe, glass, dark = plane.mats()
    tail = bpy.data.objects.new("wreck_tail", None); bpy.context.scene.collection.objects.link(tail)
    tail.location = (w[0] + 7.5, w[1] + 9.0, -0.4); tail.rotation_euler = (math.radians(-14), math.radians(22), math.radians(-35))
    plane.tube("wreck_tail.skin", 0, 4.5, 1.7, tail, jagged=0.6, rnd=rnd)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.7, radius2=0.35, depth=4, location=(0, 6.5, 0.4), rotation=(math.radians(-90), 0, 0))
    tc = bpy.context.object; tc.name = "wreck_tail.cone"; tc.data.materials.append(skin); lib.link(tc, "SET"); tc.parent = tail
    lib.box("wreck_tail.fin", (0.24, 3.2, 4.6), (0, 6.6, 3.4), skin, bevel=0.05, rot=(math.radians(-30), 0, 0)).parent = tail
    lib.box("wreck_tail.stripe", (0.26, 2.8, 0.5), (0, 6.3, 2.5), stripe, bevel=0.02, rot=(math.radians(-30), 0, 0)).parent = tail
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.66, depth=3.4, location=(w[0] - 4.2, w[1] + 4.0, 0.35), rotation=(math.radians(90), 0, math.radians(50)))
    en = bpy.context.object; en.name = "wreck_engine"; en.data.materials.append(skin); lib.link(en, "SET")
    for i in range(26):
        a_ = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(2.5, 14); x, y = w[0] + d * math.cos(a_), w[1] + 2 + d * math.sin(a_) * 1.3
        if abs(x + 1.3) < 1.0 and y < 13: continue                 # keep the villager's path clear
        if x < 2 and y < 5: continue                               # and the close-up cameras' foreground (they sit at x -5..0, y -3..3)
        kind = rnd.random(); z = ground_z(x, y)
        if kind < 0.55:
            o_ = lib.box(f"debris_panel{i}", (rnd.uniform(0.4, 1.6), rnd.uniform(0.3, 1.0), 0.04), (x, y, z + 0.05), skin if rnd.random() < 0.8 else stripe, bevel=0,
                         rot=(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 6)))
        elif kind < 0.8:
            o_ = lib.box(f"debris_seat{i}", (0.5, 0.5, 0.8), (x, y, z + 0.2), lib.flat("seat_red", hexrgb("#e2683a")), bevel=0.05,
                         rot=(rnd.uniform(-1.4, 1.4), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6)))
        else:
            o_ = lib.box(f"debris_case{i}", (0.55, 0.22, 0.4), (x, y, z + 0.12), lib.flat(f"case{i}", hexrgb(rnd.choice(("#7a4a2e", "#2f3f6b", "#6b2f3a")))), bevel=0.04,
                         rot=(0, rnd.uniform(-0.3, 1.5), rnd.uniform(0, 6)))
    # the villager's footprints toward the wreck
    for i in range(20):
        y = 13.0 - i * 0.33; x = -1.3 + (0.1 if i % 2 else -0.1)
        lib.box(f"footprint{i}", (0.11, 0.24, 0.01), (x, y, ground_z(x, y) + 0.004), lib.flat("footprint", hexrgb("#aab6d2"), rough=1.0), bevel=0)
    # mountains behind the forest, for scale
    for i, (x, y, sc, rz) in enumerate(((-90, 260, 14, 0.3), (70, 300, 17, 2.6))):   # scanned mountainside (10 m), far and snow-capped
        lib.instance(MOUNT, f"mountain{i}", (x, y, -6), rz, sc)

    # overcast dome
    # golden-hour sky (reference: saturated warm horizon, deep blue zenith) instead of a flat grey overcast
    bpy.ops.mesh.primitive_uv_sphere_add(radius=250, segments=32, ring_count=16, location=(0, 20, 0)); dome = bpy.context.object; dome.name = "forest_dome"
    m = bpy.data.materials.new("forest_sky"); m.use_nodes = True; N, L_ = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"]); tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -10; mr.inputs["From Max"].default_value = 160
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, hexrgb("#ffb36b")
    cr.elements[1].position, cr.elements[1].color = 1.0, hexrgb("#3550b8")
    e = cr.elements.new(0.3); e.color = hexrgb("#f08aa0")
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.1
    L_.new(tc.outputs["Object"], sep.inputs[0]); L_.new(sep.outputs["Z"], mr.inputs["Value"]); L_.new(mr.outputs[0], ramp.inputs["Fac"])
    L_.new(ramp.outputs["Color"], em.inputs["Color"]); L_.new(em.outputs[0], N["Material Output"].inputs["Surface"])
    dome.data.materials.append(m); lib.link(dome, "NOINK")

    # falling snow: flakes repeat every 4 m in z, so a 4 m drop cycled every 2 s loops without a seam
    M_FLAKE = lib.flat("flake", hexrgb("#ffffff"), emit=1.5)
    for g in range(3):
        verts, faces = [], []
        base = [Vector((rnd.uniform(-9, 9), rnd.uniform(-3, 16), rnd.uniform(0, 4))) for _ in range(60)]
        for rep in range(3):
            for c in base:
                c = c + Vector((0, 0, 4 * rep)); s = rnd.uniform(0.012, 0.025); b = len(verts)
                verts += [c + Vector(v) * s for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
                faces += [(b + i, b + j, b + k2) for i, j, k2 in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
        me = bpy.data.meshes.new(f"snowfall{g}"); me.from_pydata(verts, [], faces); fl = bpy.data.objects.new(me.name, me)
        lib.coll("NOINK").objects.link(fl); fl.data.materials.append(M_FLAKE)
        period = 60 + 12 * g
        fl.location = (0, 0, 0); fl.keyframe_insert("location", frame=0); fl.location = (0, 0, -4); fl.keyframe_insert("location", frame=period)
        for fc in lib.fcurves(fl):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            fc.modifiers.new("CYCLES")
            if fc.array_index == 0:
                nz = fc.modifiers.new("NOISE"); nz.scale = 40; nz.strength = 0.25; nz.phase = 5 * g

    # light: cold key from the upper left, warm low rim, violet fill, one shaft through the trees onto the wreck
    mo = bpy.data.lights.new("forest_sky", "AREA"); mo.energy = 120000; mo.size = 120; mo.color = (0.62, 0.7, 1.0)   # cool sky bounce over the whole valley
    mob = bpy.data.objects.new(mo.name, mo); mob.location = (0, 10, 70); lib.coll("NOINK").objects.link(mob)
    kl = bpy.data.lights.new("forest_key", "SPOT"); kl.energy = 190000; kl.spot_size = math.radians(110); kl.spot_blend = 0.5
    kl.shadow_soft_size = 1.5; kl.color = (1.0, 0.68, 0.42)
    ko = bpy.data.objects.new(kl.name, kl); ko.location = (-22, -10, 9); lib.coll("NOINK").objects.link(ko)
    ko.rotation_euler = (math.radians(70), 0, math.radians(-60))
    rl = bpy.data.lights.new("forest_rim", "AREA"); rl.energy = 4000; rl.size = 4; rl.color = (1.0, 0.55, 0.3)
    ro = bpy.data.objects.new(rl.name, rl); ro.location = (8, 16, 4); lib.coll("NOINK").objects.link(ro)
    ro.rotation_euler = (math.radians(-70), math.radians(20), 0)
    fl_ = bpy.data.lights.new("forest_fill", "AREA"); fl_.energy = 4000; fl_.size = 8; fl_.color = (0.5, 0.55, 1.0)
    fo = bpy.data.objects.new(fl_.name, fl_); fo.location = (0, -8, 3); lib.coll("NOINK").objects.link(fo)
    fo.rotation_euler = (math.radians(85), 0, 0)
    sp = bpy.data.lights.new("forest_shaft", "SPOT"); sp.energy = 6000; sp.color = (1.0, 0.8, 0.6); sp.spot_size = math.radians(18); sp.spot_blend = 0.4
    so = bpy.data.objects.new(sp.name, sp); so.location = (w[0] - 1.5, w[1] + 1, 12); lib.coll("NOINK").objects.link(so)
    so.rotation_euler = (math.radians(-6), math.radians(8), 0)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=2.2, radius2=0.3, depth=11, location=(w[0] - 0.8, w[1] + 0.5, 6.3), rotation=(math.radians(-6), math.radians(8), 0))
    cn = bpy.context.object; cn.name = "forest_cone"; cn.data.materials.append(lib.volume(cn.name, 0.05, hexrgb("#ffe2c4"), aniso=0.6)); lib.link(cn, "NOINK")
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 20, 10)); fog = bpy.context.object; fog.name = "forest_fog"
    fog.scale = (220, 220, 40); fog.data.materials.append(lib.volume("forest_fog", 0.016, hexrgb("#ffd9c4"))); lib.link(fog, "NOINK")
