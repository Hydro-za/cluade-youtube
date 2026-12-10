"""Set: 1970s airliner cabin (curved cream shell, 2+2 orange seat rows, blue carpet, overhead bins, bright windows
with cold light shafts, warm ceiling strips, food cart).

Storyboard "set" options (all optional):
  cart_y: y of the food cart in the aisle (default 6.3; null hides it)
  key:    [x, y, z] warm key light aimed at the cast (default [-0.6, 2.0, 2.2])
The aisle runs along +y from y=-1 to y=15, |x| < 0.42; floor z=0. Seat rows at y = 1.0 + 0.86*k (k=0..15);
left seats x=-0.68/-1.16, right seats x=0.68/1.16. A seated passenger stands at z=-0.45 behind a row (y + 0.30).
"""
import math
import bpy
from mathutils import Vector
import lib
from lib import hexrgb
from sets.mine import _mesh

ROWS, PITCH, Y0 = 16, 0.86, 1.0


def build(rnd, o):
    M_SHELL = lib.flat("shell", hexrgb("#efd9b4"), rough=0.55)              # moulded plastic wall/ceiling panels
    M_PANEL = lib.flat("panel_seam", hexrgb("#b89a74"), rough=0.6)
    M_PLASTIC = lib.flat("seat_plastic", hexrgb("#d9c7a8"), rough=0.45)
    M_METAL = lib.flat("seat_metal", hexrgb("#9aa0a8"), metal=0.8, rough=0.35)
    M_ARM = lib.flat("armrest", hexrgb("#3a2e2a"), rough=0.6)
    M_SHADE = lib.flat("shade", hexrgb("#e8dcc4"), rough=0.7)
    M_LAMP = lib.flat("reading_lamp", hexrgb("#fff1c8"), emit=4.0)
    M_VENT = lib.flat("vent", hexrgb("#6a6460"), metal=0.5, rough=0.4)
    M_SEAT = lib.pbr("seat", "fabric_pattern_07", scale=2.2, tint=hexrgb("#e24a2e"), sat=1.5, bright=1.2, bump=0.8)
    M_CARPET = lib.pbr("carpet", "dirty_carpet", scale=1.2, tint=hexrgb("#6f8fd8"), sat=1.1, bright=1.1, bump=0.8)
    M_CART = lib.flat("cart", hexrgb("#c9ced8"), metal=0.75, rough=0.3)        # brushed aluminium galley cart
    M_TRIM = lib.flat("trim", hexrgb("#7a4a36"), rough=0.5)
    M_HEAD = lib.flat("headrest", hexrgb("#f6f2ea"), rough=0.8)
    M_WIN = lib.flat("window", hexrgb("#cfe6ff"), emit=6.0)
    M_STRIP = lib.flat("strip", hexrgb("#ffd9a0"), emit=5.0)

    # shell: circular cross-section, radius 1.75 centred 0.9 m above the floor
    R, zc, n = 1.75, 0.9, 64
    a0 = -math.asin(zc / R)
    ang = [a0 + (math.pi - 2 * a0) * i / (n - 1) for i in range(n)]
    ys = [-1.6 + 0.4 * r for r in range(44)]
    verts = [(math.cos(a) * R * -1, y, zc + math.sin(a) * R) for y in ys for a in ang]
    faces = [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for r in range(len(ys) - 1) for i in range(n - 1)]
    _mesh("shell", verts, faces, M_SHELL)
    fx = math.sqrt(R * R - zc * zc)
    lib.box("carpet", (2 * fx, 17.4, 0.04), (0, 7.0, -0.02), M_CARPET, bevel=0)
    for y, nm in ((-1.5, "front"), (15.4, "back")):
        lib.box("bulk_" + nm, (3.6, 0.12, 2.8), (0, y, 1.3), M_SHELL, bevel=0.01)
    lib.box("curtain", (0.9, 0.06, 1.9), (0, 15.3, 0.95), lib.flat("curtain", hexrgb("#2d52a8"), rough=0.9), bevel=0.01)

    # one seat model, then linked copies (shared meshes keep the scene light)
    def seat_parts(X, y):
        P = []
        P.append(lib.box("s_cushion", (0.44, 0.48, 0.13), (X, y - 0.06, 0.45), M_SEAT, bevel=0.05))
        P.append(lib.box("s_front", (0.44, 0.08, 0.12), (X, y - 0.29, 0.40), M_SEAT, bevel=0.04))          # rolled front edge
        P.append(lib.box("s_back_low", (0.44, 0.13, 0.40), (X, y + 0.19, 0.70), M_SEAT, bevel=0.05, rot=(math.radians(-6), 0, 0)))
        P.append(lib.box("s_back_up", (0.42, 0.12, 0.36), (X, y + 0.235, 1.06), M_SEAT, bevel=0.05, rot=(math.radians(-10), 0, 0)))
        P.append(lib.box("s_headcover", (0.36, 0.135, 0.18), (X, y + 0.25, 1.17), M_HEAD, bevel=0.03, rot=(math.radians(-10), 0, 0)))
        P.append(lib.box("s_shell", (0.45, 0.03, 0.78), (X, y + 0.30, 0.86), M_PLASTIC, bevel=0.03, rot=(math.radians(-8), 0, 0)))   # plastic back
        P.append(lib.box("s_tray", (0.34, 0.02, 0.26), (X, y + 0.32, 0.92), M_PANEL, bevel=0.01, rot=(math.radians(-8), 0, 0)))
        P.append(lib.box("s_pocket", (0.34, 0.03, 0.14), (X, y + 0.31, 0.58), M_ARM, bevel=0.01, rot=(math.radians(-6), 0, 0)))
        return P
    tmpl = {}
    for side in (-1, 1):                       # a 2-seat unit with armrests and a frame, per side
        parts = seat_parts(side * 0.68, 0) + seat_parts(side * 1.16, 0)
        for ax in (0.44, 0.92, 1.40):
            parts.append(lib.box("s_arm", (0.05, 0.42, 0.05), (side * ax, -0.02, 0.66), M_ARM, bevel=0.02))
            parts.append(lib.box("s_armpost", (0.04, 0.05, 0.22), (side * ax, 0.14, 0.54), M_METAL, bevel=0.01))
        for lx in (0.66, 1.2):
            parts.append(lib.box("s_leg", (0.04, 0.04, 0.38), (side * lx, -0.1, 0.19), M_METAL, bevel=0))
            parts.append(lib.box("s_foot", (0.05, 0.5, 0.03), (side * lx, 0.0, 0.015), M_METAL, bevel=0))
        parts.append(lib.box("s_beam", (0.9, 0.05, 0.05), (side * 0.92, -0.05, 0.36), M_METAL, bevel=0))
        tmpl[side] = parts
    base = {id(o_): o_.location.copy() for parts in tmpl.values() for o_ in parts}   # row-0-relative positions
    for k in range(ROWS):
        y = Y0 + PITCH * k
        for side in (-1, 1):
            for j, src in enumerate(tmpl[side]):
                o_ = src if k == 0 else src.copy()
                if k: lib.coll("SET").objects.link(o_)
                o_.location = base[id(src)] + Vector((0, y, 0))
                o_.name = f"{src.name.split('.')[0]}{k}_{side}_{j}"
        # windows: an inset frame in a panelled sidewall, glass, and a half-drawn shade
        for sx in (-1, 1):
            a = math.radians(14); wx = sx * (R * math.cos(a) - 0.04); wz = zc + R * math.sin(a) + 0.1
            lib.box(f"win{k}_{sx}", (0.03, 0.24, 0.32), (wx, y + 0.3, wz), M_WIN, c="NOINK", bevel=0.07)
            lib.box(f"winframe{k}_{sx}", (0.03, 0.36, 0.46), (wx + sx * 0.012, y + 0.3, wz), M_PLASTIC, bevel=0.1)
            lib.box(f"shade{k}_{sx}", (0.025, 0.25, 0.12 + 0.1 * rnd.random()), (wx - sx * 0.01, y + 0.3, wz + 0.11), M_SHADE, bevel=0.01)
            lib.box(f"seam{k}_{sx}", (0.02, 0.012, 1.1), (sx * (R * math.cos(math.radians(20)) - 0.05), y - 0.13, 1.25), M_PANEL, bevel=0,
                    rot=(0, sx * math.radians(-12), 0))
        # passenger service unit under each bin: two reading lamps, an air vent, a call button
        for sx in (-1, 1):
            lib.box(f"psu{k}_{sx}", (0.42, 0.5, 0.04), (sx * 0.98, y + 0.05, 1.83), M_PLASTIC, bevel=0.015, rot=(0, sx * math.radians(18), 0))
            for i, dx in enumerate((0.84, 1.1)):
                bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.035, depth=0.02, location=(sx * dx, y - 0.05, 1.80 - (dx - 0.84) * 0.3 * 0.0))
                lp = bpy.context.object; lp.name = f"lamp{k}_{sx}_{i}"; lp.data.materials.append(M_LAMP if rnd.random() < 0.35 else M_VENT); lib.link(lp, "SET")
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(sx * 0.97, y + 0.17, 1.80)); vt = bpy.context.object; vt.name = f"vent{k}_{sx}"
            vt.data.materials.append(M_VENT); lib.link(vt, "SET")
    # overhead bins: rounded doors with a latch per row, bin lip, ceiling panels and cove lighting
    for sx in (-1, 1):
        lib.box(f"bins{sx}", (0.6, 15.5, 0.36), (sx * 1.02, 7.0, 2.05), M_SHELL, bevel=0.08, rot=(0, sx * math.radians(18), 0))
        lib.box(f"binlip{sx}", (0.05, 15.5, 0.07), (sx * 0.74, 7.0, 1.86), M_PLASTIC, bevel=0.02)
        lib.box(f"strip{sx}", (0.05, 15.5, 0.05), (sx * 0.62, 7.0, 2.3), M_STRIP, c="NOINK", bevel=0)
        for k in range(ROWS):
            y = Y0 + PITCH * k
            lib.box(f"bindoor_gap{k}_{sx}", (0.012, 0.012, 0.3), (sx * 0.735, y - 0.13, 2.02), M_PANEL, bevel=0, rot=(0, sx * math.radians(18), 0))
            lib.box(f"latch{k}_{sx}", (0.02, 0.1, 0.03), (sx * 0.735, y + 0.15, 1.95), M_METAL, bevel=0.005)
    for k in range(ROWS + 2):
        lib.box(f"ceilseam{k}", (1.0, 0.015, 0.01), (0, Y0 + PITCH * k - 0.6, 2.42), M_PANEL, bevel=0)
    lib.box("seat_track_L", (0.04, 15.0, 0.012), (-0.45, 7.0, 0.006), M_METAL, bevel=0)
    lib.box("seat_track_R", (0.04, 15.0, 0.012), (0.45, 7.0, 0.006), M_METAL, bevel=0)

    cart_y = o.get("cart_y", 6.3)
    if cart_y is not None:
        lib.box("cart", (0.34, 0.8, 0.98), (0, cart_y, 0.53), M_CART, bevel=0.03)
        lib.box("cart_top", (0.38, 0.84, 0.05), (0, cart_y, 1.04), M_TRIM, bevel=0.01)
        for i, z in enumerate((0.25, 0.5, 0.75)):                 # drawer fronts with handles on the aisle face
            lib.box(f"cart_drawer{i}", (0.355, 0.7, 0.012), (0, cart_y, z), M_PANEL, bevel=0)
            lib.box(f"cart_handle{i}", (0.37, 0.12, 0.025), (0, cart_y - 0.25, z + 0.1), M_METAL, bevel=0.005)
        for dy in (-0.32, 0.32):
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.04, depth=0.03, location=(0.12, cart_y + dy, 0.04), rotation=(0, math.radians(90), 0))
            w_ = bpy.context.object; w_.name = f"cart_wheel{dy}"; w_.data.materials.append(M_ARM); lib.link(w_, "SET")

    # light: warm ceiling lights, cold window shafts, violet fill, warm key
    for i, y in enumerate(range(0, 16, 3)):
        L = bpy.data.lights.new(f"ceil{i}", "AREA"); L.energy = 160; L.color = (1.0, 0.75, 0.48); L.size = 1.2
        lo = bpy.data.objects.new(L.name, L); lo.location = (0, y, 2.4); lib.coll("NOINK").objects.link(lo)
    for i, k in enumerate((2, 6, 10)):
        y = Y0 + PITCH * k + 0.3
        sp = bpy.data.lights.new(f"winshaft{i}", "SPOT"); sp.energy = 700; sp.color = (0.6, 0.78, 1.0)
        sp.spot_size = math.radians(26); sp.spot_blend = 0.5
        so = bpy.data.objects.new(sp.name, sp); so.location = (1.55, y, 1.35); lib.coll("NOINK").objects.link(so)
        so.rotation_euler = (0, math.radians(-62), 0)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.6, radius2=0.12, depth=1.9, location=(0.75, y, 0.9))
        cn = bpy.context.object; cn.name = f"wincone{i}"; cn.rotation_euler = (0, math.radians(-62), 0)
        cn.data.materials.append(lib.volume(cn.name, 0.09, hexrgb("#d6e6ff"), aniso=0.6)); lib.link(cn, "NOINK")
    fill = bpy.data.lights.new("fill", "AREA"); fill.energy = 220; fill.color = (0.55, 0.5, 1.0); fill.size = 2.5
    fo = bpy.data.objects.new("fill", fill); fo.location = (0, -1.2, 1.6); fo.rotation_euler = (math.radians(90), 0, 0)
    lib.coll("NOINK").objects.link(fo)
    kl = bpy.data.lights.new("key", "AREA"); kl.energy = 260; kl.color = (1.0, 0.64, 0.36); kl.size = 0.8
    ko = bpy.data.objects.new("key", kl); ko.location = o.get("key", (-0.6, 2.0, 2.2)); lib.coll("NOINK").objects.link(ko)
    ko.rotation_euler = (math.radians(50), 0, math.radians(-160))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 7, 1.2)); fog = bpy.context.object; fog.name = "cabin_fog"
    fog.scale = (3.4, 17, 2.6); fog.data.materials.append(lib.volume("cabin_fog", 0.015, hexrgb("#f4e2d0"))); lib.link(fog, "NOINK")
    bpy.context.scene.view_settings.exposure = 0.0
