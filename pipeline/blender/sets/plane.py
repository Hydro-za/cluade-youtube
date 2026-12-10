"""Shared airliner geometry (sky.py builds the whole plane, forest.py the wrecked section)."""
import math
import bpy
import lib
from lib import hexrgb


def mats():
    if "plane_skin" in bpy.data.materials: return [bpy.data.materials[n] for n in ("plane_skin", "plane_stripe", "plane_glass", "plane_dark")]
    return [lib.pbr("plane_skin", "metal_plate_02", scale=0.25, tint=hexrgb("#ffffff"), sat=0.1, bright=1.8, bump=0.4),
            lib.flat("plane_stripe", hexrgb("#2d52a8"), rough=0.4), lib.flat("plane_glass", hexrgb("#2a2f4a"), rough=0.2),
            lib.flat("plane_dark", hexrgb("#3a3440"), rough=0.6)]


def tube(name, y0, y1, r, parent, jagged=0.0, rnd=None, deco=True, mat=None):
    """Fuselage section along +y with the blue cheatline and a window row; jagged>0 tears the ends."""
    skin, stripe, glass, _ = mats(); n, rings = 32, max(2, int((y1 - y0) / 0.5) + 1)
    verts, faces = [], []
    for j in range(rings):
        y = y0 + (y1 - y0) * j / (rings - 1)
        for i in range(n):
            a = 2 * math.pi * i / n; yy = y
            if jagged and j in (0, rings - 1): yy += (1 if j == 0 else -1) * rnd.uniform(0, jagged)
            verts.append((r * math.cos(a), yy, r * math.sin(a)))
    for j in range(rings - 1):
        for i in range(n):
            faces.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); lib.coll("SET").objects.link(o); o.data.materials.append(mat or skin); o.parent = parent
    if not deco: return o
    if jagged:                                       # dark insulation lining shows through the torn ends
        tube(name + ".lining", y0 + 0.05, y1 - 0.05, r - 0.06, parent, jagged * 0.6, rnd, deco=False, mat=mats()[3])
    for sx in (-1, 1):
        lib.box(f"{name}.stripe{sx}", (0.02, y1 - y0 - 0.3, 0.22), (sx * (r + 0.005), (y0 + y1) / 2, 0.15), stripe, bevel=0).parent = parent
        for k in range(int((y1 - y0 - 0.6) / 0.55)):
            lib.box(f"{name}.win{sx}.{k}", (0.03, 0.2, 0.26), (sx * (r + 0.01), y0 + 0.5 + k * 0.55, 0.52), glass, bevel=0.04).parent = parent
    return o


def _mesh(name, verts, faces, mat, parent, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); lib.coll("SET").objects.link(o); o.data.materials.append(mat); o.parent = parent
    return o


def airfoil(name, root, tip, parent, mat, sx=1):
    """Tapered swept surface from root (x, y_le, z, chord, thick) to tip; an 8-point airfoil section, closed at both ends."""
    sec = [(0, 0), (0.03, 0.5), (0.25, 0.9), (0.6, 0.55), (1, 0), (0.6, -0.25), (0.25, -0.4), (0.03, -0.3)]
    verts = []
    for x, yle, z, ch, th in (root, tip):
        verts += [(sx * x, yle + u * ch, z + v * th) for u, v in sec]
    n = len(sec)
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    if sx < 0: faces = [f[::-1] for f in faces]
    return _mesh(name, verts, faces, mat, parent)


def nav_light(name, loc, rgb, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=loc); o = bpy.context.object; o.name = name
    o.data.materials.append(lib.flat(name, rgb, emit=8.0)); lib.link(o, "NOINK"); o.parent = parent


def airliner(at, rnd):
    """T-tail twin-jet in two halves, empties "plane_front" (nose, wings) and "plane_rear" (tail, engines). Nose points -y."""
    skin, stripe, glass, dark = mats()
    front = bpy.data.objects.new("plane_front", None); rear = bpy.data.objects.new("plane_rear", None)
    for e in (front, rear): bpy.context.scene.collection.objects.link(e); e.location = at
    tube("fus_whole", -12, 13, 1.7, front)          # intact until a "visible" action swaps in the torn halves
    tube("fus_front", -12, 1.6, 1.7, front, jagged=0.7, rnd=rnd); tube("fus_rear", 1.4, 13, 1.7, rear, jagged=0.7, rnd=rnd)
    for o in bpy.data.objects:
        if o.name.startswith(("fus_front", "fus_rear")): o.hide_render = o.hide_viewport = True
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.7, location=(0, -12, 0)); nose = bpy.context.object; nose.name = "nose"
    nose.scale = (1, 2.0, 0.95); nose.data.materials.append(skin); lib.link(nose, "SET"); nose.parent = front
    for k, x in enumerate((-0.62, -0.21, 0.21, 0.62)):   # four cockpit panes wrapping the nose
        lib.box(f"cockpit{k}", (0.36, 0.42, 0.26), (x, -14.25 + 0.25 * abs(x), 0.78), glass, bevel=0.05,
                rot=(math.radians(-38), 0, math.radians(-30 * x))).parent = front
    for k, y in enumerate((-11.6, 9.6)):                  # door outlines, port side
        lib.box(f"door{k}", (0.03, 0.85, 1.65), (-1.705, y, 0.25), dark, bevel=0).parent = front if y < 0 else rear
        lib.box(f"doorin{k}", (0.035, 0.75, 1.55), (-1.71, y, 0.25), skin, bevel=0.06).parent = front if y < 0 else rear
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0.8, -1.35)); bf = bpy.context.object; bf.name = "belly_fairing"
    bf.scale = (1.5, 4.2, 0.55); bf.data.materials.append(skin); lib.link(bf, "SET"); bf.parent = front
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.7, radius2=0.35, depth=5, location=(0, 15.5, 0.4), rotation=(math.radians(-90), 0, 0))
    tail = bpy.context.object; tail.name = "tailcone"; tail.data.materials.append(skin); lib.link(tail, "SET"); tail.parent = rear
    metal = lib.flat("nacelle_metal", hexrgb("#9aa0aa"), metal=0.8, rough=0.35)
    for sx in (-1, 1):   # tapered swept wings (24 deg), rear-mounted engines on pylons, T-tail (DC-9 layout)
        airfoil(f"wing{sx}", (1.2, -2.0, -1.25, 5.2, 0.55), (14.0, 3.6, -0.55, 1.6, 0.16), front, skin, sx)
        for k in range(3):                                # flap / aileron hinge lines and a wing fence
            lib.box(f"flap{sx}.{k}", (3.6, 0.04, 0.03), (sx * (3.6 + 3.7 * k), 2.3 + 1.0 * k, -1.02 + 0.2 * k), dark, bevel=0,
                    rot=(0, 0, sx * math.radians(-12))).parent = front
        lib.box(f"fence{sx}", (0.03, 1.6, 0.18), (sx * 6.5, 0.9, -0.85), skin, bevel=0).parent = front
        nav_light(f"navlight{sx}", (sx * 14.0, 4.2, -0.52), hexrgb("#ff3030" if sx < 0 else "#30ff60"), front)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.66, depth=3.6, location=(sx * 2.75, 11.4, 0.95), rotation=(math.radians(90), 0, 0))
        en = bpy.context.object; en.name = f"engine{sx}"; en.data.materials.append(skin); lib.link(en, "SET"); en.parent = rear
        bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.09, location=(sx * 2.75, 9.6, 0.95), rotation=(math.radians(90), 0, 0))
        lip = bpy.context.object; lip.name = f"intake_lip{sx}"; lip.data.materials.append(metal); lib.link(lip, "SET"); lip.parent = rear
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.52, depth=0.1, location=(sx * 2.75, 9.68, 0.95), rotation=(math.radians(90), 0, 0))
        fan = bpy.context.object; fan.name = f"fan{sx}"; fan.data.materials.append(dark); lib.link(fan, "SET"); fan.parent = rear
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.6, radius2=0.38, depth=1.0, location=(sx * 2.75, 13.7, 0.95), rotation=(math.radians(-90), 0, 0))
        ex = bpy.context.object; ex.name = f"exhaust{sx}"; ex.data.materials.append(metal); lib.link(ex, "SET"); ex.parent = rear
        lib.box(f"pylon{sx}", (1.0, 2.2, 0.22), (sx * 1.85, 11.6, 0.9), skin, bevel=0.08).parent = rear
        airfoil(f"stab{sx}", (0.1, 16.9, 6.15, 2.6, 0.22), (4.6, 18.9, 6.4, 1.0, 0.08), rear, skin, sx)
    fin = _mesh("fin", [(u * t, yy, z) for y0, z, c, t in ((13.2, 1.2, 5.0, 0.32), (16.9, 6.2, 2.6, 0.2)) for u, yy in ((0, y0), (1, y0 + c * 0.3), (0, y0 + c), (-1, y0 + c * 0.3))],
                [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)], skin, rear)
    lib.box("fin_stripe", (0.36, 3.2, 0.55), (0, 15.6, 3.2), stripe, bevel=0.02, rot=(math.radians(-36), 0, 0)).parent = rear
    nav_light("beacon", (0, 18.0, 6.5), hexrgb("#ff4020"), rear)
    return front, rear


def section(name, at, rot, rnd, length=4.0):
    """A torn fuselage piece (empty `name`): skin with jagged ends, ring frames and stringers showing at the tears,
    skin flaps peeled outward, insulation, dangling cables, a bin, seat rows (some toppled) and the food cart."""
    skin, stripe, glass, dark = mats(); e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.location = at; e.rotation_euler = [math.radians(d) for d in rot]
    tube(name + ".skin", -length / 2, length / 2, 1.7, e, jagged=0.6, rnd=rnd)
    frame = lib.flat("frame_metal", hexrgb("#8f949c"), metal=0.7, rough=0.4)
    insul = lib.flat("insulation", hexrgb("#d9c27a"), rough=1.0)
    cable = lib.flat("cable", hexrgb("#1d1a20"), rough=0.6)
    for k in range(int(length / 0.5) + 1):                     # ring frames every 0.5 m, just inside the skin
        y = -length / 2 + 0.25 + 0.5 * k
        if abs(y) > length / 2 - 0.1: continue
        bpy.ops.mesh.primitive_torus_add(major_radius=1.62, minor_radius=0.045, major_segments=40, minor_segments=6, location=(0, y, 0), rotation=(math.radians(90), 0, 0))
        r_ = bpy.context.object; r_.name = f"{name}.frame{k}"; r_.scale = (1, 1, 1.6); r_.data.materials.append(frame); lib.link(r_, "SET"); r_.parent = e
    for i in range(14):                                         # stringers along the length, sticking out past the torn ends
        a = 2 * math.pi * i / 14; ext = rnd.uniform(0.1, 0.5)
        lib.box(f"{name}.stringer{i}", (0.03, length + ext, 0.05), (1.6 * math.cos(a), rnd.uniform(-0.1, 0.1), 1.6 * math.sin(a)), frame, bevel=0,
                rot=(0, -a, 0)).parent = e
    for i in range(7):                                          # torn skin flaps peeled outward at both ends
        a = rnd.uniform(0, 2 * math.pi); end = rnd.choice((-1, 1))
        f_ = lib.box(f"{name}.flap{i}", (0.5, 0.6, 0.02), (1.75 * math.cos(a), end * (length / 2 + 0.2), 1.75 * math.sin(a)), skin, bevel=0,
                     rot=(rnd.uniform(-0.4, 0.4) + end * 0.7, -a + math.pi / 2, rnd.uniform(-0.3, 0.3)))
        f_.parent = e
    for i in range(6):                                          # insulation tufts poking out of the tears
        a = rnd.uniform(0, 2 * math.pi); end = rnd.choice((-1, 1))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(0.12, 0.22), location=(1.55 * math.cos(a), end * (length / 2 - 0.05), 1.55 * math.sin(a)))
        t_ = bpy.context.object; t_.name = f"{name}.insul{i}"; t_.scale = (1, 1.6, 0.8); t_.data.materials.append(insul); lib.link(t_, "SET"); t_.parent = e
    for i in range(5):                                          # cables hanging out of the ceiling
        x = rnd.uniform(-0.8, 0.8); L_ = rnd.uniform(0.5, 1.2); end = rnd.choice((-1, 1))
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.015, depth=L_, location=(x, end * (length / 2 + 0.05), 1.4 - L_ / 2),
                                            rotation=(end * rnd.uniform(0.2, 0.6), rnd.uniform(-0.3, 0.3), 0))
        c_ = bpy.context.object; c_.name = f"{name}.cable{i}"; c_.data.materials.append(cable); lib.link(c_, "SET"); c_.parent = e
    lib.box(f"{name}.bin", (0.6, length * 0.7, 0.36), (-1.0, 0.2, 1.0), lib.flat("bin_cream", hexrgb("#efd9b4"), rough=0.55), bevel=0.06,
            rot=(0, math.radians(-18), 0)).parent = e
    red = lib.flat("seat_red", hexrgb("#e2683a"))
    for k in range(4):
        tilt = rnd.uniform(-0.5, 0.5) if k % 2 else 0.0
        for x in (-0.6, -1.08):
            lib.box(f"{name}.seat{k}{x}", (0.44, 0.46, 0.14), (x, -1.4 + k * 0.86, -0.55), red, bevel=0.05, rot=(tilt, 0, 0)).parent = e
            lib.box(f"{name}.back{k}{x}", (0.44, 0.12, 0.7), (x, -1.15 + k * 0.86, -0.2), red, bevel=0.05, rot=(tilt - 0.15, 0, 0)).parent = e
            lib.box(f"{name}.head{k}{x}", (0.36, 0.13, 0.16), (x, -1.1 + k * 0.86, 0.1), lib.flat("headrest", hexrgb("#f6f2ea"), rough=0.8), bevel=0.03, rot=(tilt - 0.15, 0, 0)).parent = e
    lib.box(f"{name}.cart", (0.34, 0.8, 0.98), (0.3, 0.2, -0.75), lib.flat("cart_grey", hexrgb("#c8ccd6"), metal=0.6, rough=0.4), bevel=0.03).parent = e
    lib.box(f"{name}.cart_top", (0.38, 0.84, 0.05), (0.3, 0.2, -0.24), lib.flat("trim", hexrgb("#7a4a36"), rough=0.5), bevel=0.01).parent = e
    return e
