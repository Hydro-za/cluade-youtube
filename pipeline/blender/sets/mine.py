"""Set: lantern-lit mine tunnel (arched displaced rock, timber sets, rails, ore cart, light shafts, fog, dust).

Storyboard "set" options (all optional):
  key:    [x, y, z] warm area key light, aimed at where the cast stands (default [-1.4, 3.6, 2.3])
  shafts: [[x, y], ...] cold light shafts from the ceiling, each with a fog cone (default [[-0.2, 7.0], [0.6, 13.0]])
  cart_y: y of the ore cart on the rails (default 9.4)
The tunnel runs along +y from y=-6 to y=42; floor at z=0; rails at x=0.6/1.2; free walking lane x=-1.5..0.3.
"""
import math
import bpy
from mathutils import Vector, noise
import lib
from lib import hexrgb


def build(rnd, o):
    scene = bpy.context.scene
    M_ROCK = lib.pbr("rock", "rock_wall_08", scale=0.45, tint=hexrgb("#c98a5a"), sat=1.25, bright=1.15, bump=1.4)
    M_FLOOR = lib.pbr("floor", "dry_ground_rocks", scale=0.5, tint=hexrgb("#d9a273"), sat=1.2, bright=1.1)
    M_WOOD = lib.pbr("wood", "wood_planks_dirt", scale=0.9, tint=hexrgb("#f0b77a"), sat=1.3, bright=1.25)
    M_IRON = lib.pbr("iron", "rusty_metal_02", scale=1.5, tint=hexrgb("#d08a60"), sat=1.2, bright=1.1)
    M_GLASS = lib.flat("lamp_glow", hexrgb("#ffb347"), emit=14.0)
    M_DARK = lib.flat("lamp_iron", hexrgb("#3a2f3a"), rough=0.5, metal=0.6)

    # arched rock shell + floor, displaced in Python (deterministic noise)
    length, y0, R, zc, na, dy = 48.0, -6.0, 2.4, 0.9, 110, 0.22
    a0 = -math.asin(min(1.0, (zc + 0.15) / R))           # start just below the floor line
    angles = [a0 + (math.pi - 2 * a0) * i / (na - 1) for i in range(na)]
    rows = int(length / dy) + 1
    verts, faces = [], []
    for r in range(rows):
        y = y0 + r * dy
        for a in angles:
            nx, nz = -math.cos(a), -math.sin(a)          # inward normal
            p = Vector((math.cos(a) * R, y, zc + math.sin(a) * R))
            d = 0.38 * noise.fractal(p * 0.55, 0.9, 2.0, 4) + 0.10 * noise.noise(p * 2.6)
            verts.append((p.x + nx * d, y, p.z + nz * d))
    for r in range(rows - 1):
        for i in range(na - 1):
            k = r * na + i; faces.append((k, k + 1, k + na + 1, k + na))
    _mesh("tunnel", verts, faces, M_ROCK)
    fx = math.sqrt(R * R - zc * zc) + 0.1
    nxv = 40; fv, ff = [], []
    for r in range(rows):
        y = y0 + r * dy
        for i in range(nxv):
            x = -fx + 2 * fx * i / (nxv - 1)
            rut = -0.035 * math.exp(-((abs(x - 0.9) - 0.3) / 0.12) ** 2)       # worn track bed
            fv.append((x, y, 0.05 * noise.fractal(Vector((x, y, 0)) * 0.9, 0.8, 2.0, 3) + rut))
    for r in range(rows - 1):
        for i in range(nxv - 1):
            k = r * nxv + i; ff.append((k, k + 1, k + nxv + 1, k + nxv))
    _mesh("floor", fv, ff, M_FLOOR)

    # timber sets every 4 m, with a lantern on alternating sides
    for i, y in enumerate(range(-2, 40, 4)):
        lean = rnd.uniform(-0.03, 0.03)
        for sx in (-1, 1):
            lib.box(f"post{i}{sx}", (0.22, 0.22, 2.5), (sx * 1.75, y, 1.2), M_WOOD, rot=(0, sx * 0.04 + lean, 0))
        lib.box(f"cap{i}", (3.9, 0.26, 0.26), (0, y, 2.5), M_WOOD, rot=(0, lean, 0))
        for sx in (-1, 1):
            lib.box(f"brace{i}{sx}", (0.7, 0.14, 0.14), (sx * 1.45, y, 2.18), M_WOOD, rot=(0, sx * 0.75, 0))
        if i % 2 == 0 or y == 6:
            sx = -1 if i % 4 == 0 else 1
            lx, lz = sx * 1.5, 1.9
            lib.box(f"lamp_cage{i}", (0.16, 0.16, 0.22), (lx, y - 0.2, lz), M_DARK, bevel=0.01)
            lib.box(f"lamp_glass{i}", (0.11, 0.11, 0.16), (lx, y - 0.2, lz), M_GLASS, c="NOINK", bevel=0.01)
            L = bpy.data.lights.new(f"lamp{i}", "POINT"); L.energy = 260 if y != 6 else 520; L.color = (1.0, 0.58, 0.25)
            L.shadow_soft_size = 0.12
            lo = bpy.data.objects.new(f"lamp{i}", L); lo.location = (lx, y - 0.45, lz); lib.coll("NOINK").objects.link(lo)

    # rails + sleepers on the right side, and an ore cart further back
    for x in (0.6, 1.2):
        lib.box(f"rail{x}", (0.05, 46, 0.07), (x, 17, 0.06), M_IRON, bevel=0.008)
    for k in range(66):
        y = -5 + k * 0.7
        lib.box(f"sleeper{k}", (0.95, 0.16, 0.07), (0.9 + rnd.uniform(-0.03, 0.03), y, 0.0), M_WOOD, rot=(0, 0, rnd.uniform(-0.06, 0.06)), bevel=0.01)
    cart_y = o.get("cart_y", 9.4)
    lib.box("cart_body", (0.95, 1.3, 0.6), (0.9, cart_y, 0.62), M_IRON, bevel=0.03)
    lib.box("cart_rim", (1.05, 1.4, 0.08), (0.9, cart_y, 0.94), M_IRON, bevel=0.02)
    for dx in (-1, 1):
        for dy_ in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.08, location=(0.9 + dx * 0.32, cart_y + dy_ * 0.42, 0.2), rotation=(0, math.pi / 2, 0))
            w = bpy.context.object; w.data.materials.append(M_DARK); lib.link(w, "SET")

    # light: cold shafts from above, violet fill, warm key on the cast, violet world
    shafts = o.get("shafts", [[-0.2, 7.0], [0.6, 13.0]])
    for k, (x, y) in enumerate(shafts):
        nm = "shaft" if k == 0 else f"shaft{k + 1}"
        sh = bpy.data.lights.new(nm, "SPOT"); sh.energy = 1800 if k == 0 else 1200; sh.color = (0.55, 0.72, 1.0)
        sh.spot_size = math.radians(22); sh.spot_blend = 0.4
        if k == 0: sh.shadow_soft_size = 0.3
        so = bpy.data.objects.new(nm, sh); so.location = (x, y, 3.15)
        if k == 0: so.rotation_euler = (math.radians(8), 0, 0)
        lib.coll("NOINK").objects.link(so)
    fill = bpy.data.lights.new("fill", "AREA"); fill.energy = 600; fill.color = (0.5, 0.45, 1.0); fill.size = 3
    fo = bpy.data.objects.new("fill", fill); fo.location = (0, -3, 2.6); fo.rotation_euler = (math.radians(80), 0, 0)
    lib.coll("NOINK").objects.link(fo)
    key_l = bpy.data.lights.new("key", "AREA"); key_l.energy = 900; key_l.color = (1.0, 0.62, 0.32); key_l.size = 1.2
    ko = bpy.data.objects.new("key", key_l); ko.location = o.get("key", (-1.4, 3.6, 2.3))
    ko.rotation_euler = (math.radians(60), 0, math.radians(-125)); lib.coll("NOINK").objects.link(ko)
    scene.view_settings.exposure = 0.25
    world = bpy.data.worlds.new("world"); scene.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = hexrgb("#2a2350")
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 17, 1.8)); fog = bpy.context.object; fog.name = "fog"
    fog.scale = (6, 50, 4.2); fog.data.materials.append(lib.volume("fog", 0.012, hexrgb("#f4e2d0"))); lib.link(fog, "NOINK")
    # visible shafts: dense volume only inside each spot's cone (global fog stays thin)
    for k, (x, y) in enumerate(shafts):
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.25, radius2=0.12, depth=3.2, location=(x, y, 1.55))
        cn = bpy.context.object; cn.name = f"cone{k + 1}"
        cn.data.materials.append(lib.volume(cn.name, 0.11, hexrgb("#cfe0ff"), aniso=0.6)); lib.link(cn, "NOINK")

    # dust motes: three clouds of tiny glowing specks drifting on noise F-curves (a pure function of the frame)
    M_DUST = lib.flat("dust", hexrgb("#ffd9a0"), emit=2.5)
    for g in range(3):
        verts, faces = [], []
        for k in range(22):
            c = Vector((rnd.uniform(-1.6, 1.6), rnd.uniform(1.0, 9.0), rnd.uniform(0.2, 2.4))); s = rnd.uniform(0.002, 0.004)
            b = len(verts); verts += [c + Vector(v) * s for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
            faces += [(b + i, b + j, b + k2) for i, j, k2 in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
        me = bpy.data.meshes.new(f"dust{g}"); me.from_pydata(verts, [], faces); d = bpy.data.objects.new(f"dust{g}", me)
        lib.coll("NOINK").objects.link(d); d.data.materials.append(M_DUST)
        d.keyframe_insert("location", frame=0)
        for fc in lib.fcurves(d):
            n = fc.modifiers.new("NOISE"); n.scale = 60 + 20 * g; n.strength = 0.35; n.phase = 11 * g + fc.array_index * 3


def _mesh(name, verts, faces, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); lib.link(ob, "SET")
    ob.data.materials.append(mat)
