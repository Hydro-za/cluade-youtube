"""Shared Blender helpers: PBR materials, ink lines, look/render settings, 2D character rigs.
Imported by per-video scene scripts run as:  blender -b --factory-startup --python <scene.py> -- <args>
"""
import json, math, os, random
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "assets", "textures")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in ("SET", "CHARS", "FX", "NOINK", "SCAN"):
        bpy.context.scene.collection.children.link(bpy.data.collections.new(c))


def coll(name): return bpy.data.collections[name]


def link(obj, c):
    for old in list(obj.users_collection): old.objects.unlink(obj)
    coll(c).objects.link(obj)
    return obj


def hexrgb(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


# ---------------------------------------------------------------- materials
def pbr(name, tex, scale=1.0, tint=(1, 1, 1, 1), sat=1.0, bright=1.0, bump=1.0):
    """Box-projected PBR material from assets/textures/<tex>_{diff,nor,rough}.jpg.
    tint/sat/bright push the photo texture toward the painted, saturated reference palette."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L.new(tc.outputs["Object"], mp.inputs["Vector"])

    def img(kind, noncolor):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, f"{tex}_{kind}.jpg"), check_existing=True)
        if noncolor: t.image.colorspace_settings.name = "Non-Color"
        t.projection = "BOX"; t.projection_blend = 0.25; L.new(mp.outputs["Vector"], t.inputs["Vector"]); return t

    d = img("diff", False)
    hsv = N.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = sat; hsv.inputs["Value"].default_value = bright
    L.new(d.outputs["Color"], hsv.inputs["Color"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
    L.new(hsv.outputs["Color"], mix.inputs["A"]); mix.inputs["B"].default_value = tint
    L.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    r = img("rough", True); L.new(r.outputs["Color"], bsdf.inputs["Roughness"])
    n = img("nor", True); nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
    L.new(n.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def flat(name, color, emit=0.0, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = color; b.inputs["Emission Strength"].default_value = emit
    return m


def volume(name, density, color=(1, 1, 1, 1), aniso=0.45):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes
    N.remove(N["Principled BSDF"]); v = N.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = density; v.inputs["Anisotropy"].default_value = aniso; v.inputs["Color"].default_value = color
    m.node_tree.links.new(v.outputs[0], N["Material Output"].inputs["Volume"]); return m


# ---------------------------------------------------------------- geometry
def box(name, size, loc, mat, c="SET", bevel=0.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = 2
    o.data.materials.append(mat); return link(o, c)


# ---------------------------------------------------------------- look
def setup_render(res=(1080, 1920), fps=30, samples=16):   # 16 vs 48: 1.9x faster, 45+ dB PSNR (benchmarked 2026-12-09)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    s.render.fps = fps
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGB"
    e = s.eevee
    e.taa_render_samples = samples
    e.volumetric_tile_size = "4"; e.volumetric_samples = 64; e.use_volumetric_shadows = True
    e.volumetric_start, e.volumetric_end = 0.1, 60
    e.use_shadows = True
    for vt, look in (("AgX", "AgX - Punchy"), ("AgX", "Punchy"), ("Standard", "None")):
        try:
            s.view_settings.view_transform = vt; s.view_settings.look = look; break
        except TypeError:
            continue


def ink(width_px=2.6, color="#0b0a0c", crease_deg=128):
    """Comic ink outlines on the SET collection only (characters carry their own drawn outline).
    Freestyle builds its view map from every polygon in its view layer, and scanned models (SCAN, millions of
    polygons) exhaust memory, so the lines come from a second view layer "ink" without SCAN, rendered at 1 sample as a
    Freestyle pass and laid over the main layer in the compositor. Returns the ink view layer.
    shortcut: scanned models do not occlude ink lines behind them; keep scans behind the inked set or accept it."""
    s = bpy.context.scene; s.render.use_freestyle = True
    s.render.line_thickness_mode = "ABSOLUTE"; s.render.line_thickness = 1.0
    main = s.view_layers[0]; main.use_freestyle = False
    vl = s.view_layers.get("ink") or s.view_layers.new("ink")
    vl.use_freestyle = True; vl.freestyle_settings.as_render_pass = True; vl.samples = 1
    for lc in vl.layer_collection.children:
        if lc.collection.name == "SCAN": lc.exclude = True
    ng = bpy.data.node_groups.new("ink_comp", "CompositorNodeTree"); s.compositing_node_group = ng
    out = ng.nodes.new("NodeGroupOutput"); ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    r_main = ng.nodes.new("CompositorNodeRLayers"); r_main.layer = main.name
    r_ink = ng.nodes.new("CompositorNodeRLayers"); r_ink.layer = "ink"
    over = ng.nodes.new("CompositorNodeAlphaOver")
    ng.links.new(r_main.outputs["Image"], over.inputs["Background"])
    ng.links.new(r_ink.outputs["Freestyle"], over.inputs["Foreground"])
    ng.links.new(over.outputs["Image"], out.inputs[0])
    s.render.use_compositing = True
    fs = vl.freestyle_settings; fs.crease_angle = math.radians(crease_deg)
    for ls in list(fs.linesets): fs.linesets.remove(ls)
    ls = fs.linesets.new("ink")
    ls.select_by_collection = True; ls.collection = coll("SET")
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.select_external_contour = True
    ls.linestyle.color = hexrgb(color)[:3]; ls.linestyle.thickness = width_px
    ls.linestyle.thickness_position = "INSIDE"
    ls.linestyle.alpha = 0.9
    # thin lines with distance, like the reference (3.4 px near -> 2.2 px far)
    m = ls.linestyle.thickness_modifiers.new("dist", "DISTANCE_FROM_CAMERA")
    m.range_min, m.range_max = 2, 25; m.value_min, m.value_max = 1.0, 0.45; m.blend = "MULTIPLY"; m.mapping = "LINEAR"
    a = ls.linestyle.alpha_modifiers.new("fade", "DISTANCE_FROM_CAMERA")
    a.range_min, a.range_max = 6, 30; a.mapping = "LINEAR"; a.invert = True


# ---------------------------------------------------------------- 2D characters
def _part_plane(name, png, box, pivot, upm, layer, mat_opts):
    """A plane carrying one character part; its origin sits on the part's pivot."""
    x0, y0, x1, y1 = box; px, py = pivot
    X = lambda x: (x - px) / upm
    Z = lambda y: -(y - py) / upm
    dy = -0.004 * layer                                   # draw order: higher layers nearer the camera
    verts = [(X(x0), dy, Z(y1)), (X(x1), dy, Z(y1)), (X(x1), dy, Z(y0)), (X(x0), dy, Z(y0))]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    o = bpy.data.objects.new(name, me); coll("CHARS").objects.link(o)
    o.data.materials.append(card_material(name, png, **mat_opts))
    o.visible_shadow = True
    return o


def card_material(name, png, floor=0.62, hue_shift=None, emissive=0.0):
    """Lit card: diffuse response to scene light plus a brightness floor so white faces stay white
    (reports/lighting.md: characters receive light, faces land at luma >= 0.85)."""
    m = bpy.data.materials.new("card_" + name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    N.remove(N["Principled BSDF"]); out = N["Material Output"]
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(png, check_existing=True); t.interpolation = "Cubic"
    t.extension = "CLIP"
    col = t.outputs["Color"]
    if hue_shift is not None:
        h = N.new("ShaderNodeHueSaturation"); h.inputs["Hue"].default_value = hue_shift; L.new(col, h.inputs["Color"]); col = h.outputs["Color"]
    dif = N.new("ShaderNodeBsdfDiffuse"); L.new(col, dif.inputs["Color"])
    em = N.new("ShaderNodeEmission"); L.new(col, em.inputs["Color"]); em.inputs["Strength"].default_value = floor + emissive
    add = N.new("ShaderNodeAddShader"); L.new(dif.outputs[0], add.inputs[0]); L.new(em.outputs[0], add.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); mix = N.new("ShaderNodeMixShader")
    L.new(t.outputs["Alpha"], mix.inputs["Fac"]); L.new(tr.outputs[0], mix.inputs[1]); L.new(add.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "DITHERED"; m.use_transparent_shadow = True
    return m


def billboard(name, png, h, loc=(0, 0, 0), floor=1.0, c="FX"):
    """Flat cut-out card (centred quad h metres tall) that build.py turns to face the camera."""
    im = bpy.data.images.load(png, check_existing=True); w = h * im.size[0] / im.size[1]
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c_) for i, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    o = bpy.data.objects.new(name, me); coll(c).objects.link(o); o.location = loc
    o.data.materials.append(card_material(name, png, floor=floor)); o.visible_shadow = False; o["billboard"] = 1
    return o


class Character:
    """Cut-out character from a rig.json (pipeline/characters/*). Parts hang on a pivot hierarchy:
    root (feet, faces camera) -> hips -> torso -> head/arms; legs hang from the hips."""

    def __init__(self, rig_dir, name, height_m=1.75, camera=None, hue_shift=None, floor=0.62):
        rig = json.load(open(os.path.join(rig_dir, "rig.json")))
        P = rig["parts"]; sole = rig["sole"]
        top = min(e["box"][1] for e in P.values() if not e.get("prop"))
        upm = (sole[1] - top) / height_m
        self.upm, self.name, self.P, self.sole = upm, name, P, sole
        self.root = bpy.data.objects.new(name, None); coll("CHARS").objects.link(self.root)
        if camera:
            c = self.root.constraints.new("LOCKED_TRACK"); c.target = camera; c.track_axis = "TRACK_NEGATIVE_Y"; c.lock_axis = "LOCK_Z"
        self.bone = {}

        def pivot_empty(nm, parent, at, from_):
            e = bpy.data.objects.new(f"{name}.{nm}", None); coll("CHARS").objects.link(e); e.parent = parent
            e.location = ((at[0] - from_[0]) / upm, 0, -(at[1] - from_[1]) / upm); self.bone[nm] = e; return e

        hip = P["torso"]["pivot"]
        hips = pivot_empty("hips", self.root, hip, sole)
        torso_card = None
        for pn, e in P.items():
            opts = dict(floor=floor, hue_shift=hue_shift if pn.startswith(("torso", "arm")) else None, emissive=2.5 if e.get("emissive") else 0.0)
            if e.get("prop"):
                continue
            if pn == "torso":
                parent = hips
            elif pn.startswith("head_"):
                parent = self.bone.get("neck") or pivot_empty("neck", hips, e["pivot"], hip)
            elif pn.startswith("arm_"):
                parent = pivot_empty(pn, hips, e["pivot"], hip)
            elif pn.startswith("leg_"):
                parent = pivot_empty(pn, self.root, e["pivot"], sole)
            elif pn.startswith("shin_"):                     # hangs from the thigh at the knee (drawn after it)
                thigh = "leg_" + pn[5:]
                parent = pivot_empty(pn, self.bone[thigh], e["pivot"], P[thigh]["pivot"])
            card = _part_plane(f"{name}.{pn}.card", os.path.join(rig_dir, e["file"]), e["box"], e["pivot"], upm, e["z"], opts)
            card.parent = parent
            self.bone.setdefault(pn + ".card", card)
        self.heads = {pn[5:]: self.bone[pn + ".card"] for pn in P if pn.startswith("head_")}

    def prop(self, rig_dir, pn, parent=None, at=(0, 0, 0), scale=1.0, layer=None):
        e = self.P[pn]
        card = _part_plane(f"{self.name}.{pn}.{len(self.bone)}", os.path.join(rig_dir, e["file"]), e["box"], e["pivot"], self.upm,
                           e["z"] if layer is None else layer, dict(floor=0.62, emissive=2.5 if e.get("emissive") else 0.0))
        card.parent = parent; card.location = at; card.scale = (scale,) * 3
        return card

    def hand(self, arm):
        """World offset of an arm's hand from its pivot, in the arm empty's local space."""
        e = self.P[arm]; h, p = e["hand"], e["pivot"]
        return ((h[0] - p[0]) / self.upm, -0.03, -(h[1] - p[1]) / self.upm)

    def expression(self, frame, expr):
        for k, card in self.heads.items():
            card.hide_render = k != expr; card.hide_viewport = k != expr
            card.keyframe_insert("hide_render", frame=frame); card.keyframe_insert("hide_viewport", frame=frame)


def key(obj, frame, **props):
    for p, v in props.items():
        setattr(obj, p, v); obj.keyframe_insert(p, frame=frame)


def constant_interp(obj):
    if obj.animation_data and obj.animation_data.action:
        for fc in _fcurves(obj):
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"


def _fcurves(obj):
    a = obj.animation_data.action
    if hasattr(a, "fcurves") and len(getattr(a, "fcurves", [])):
        return list(a.fcurves)
    out = []   # Blender 4.4+ layered actions
    for layer in getattr(a, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags: out += list(bag.fcurves)
    return out


def fcurves(obj): return _fcurves(obj) if obj.animation_data and obj.animation_data.action else []


# ---------------------------------------------------------------- downloaded models (assets/models, CC0 Poly Haven)
def asset(name, lod=0, part=None, res="1k"):
    """Load assets/models/<name>/<name>_<res>.blend once; returns a collection of its mesh objects, not linked to the
    scene, for collection instancing (one copy in memory however many trees are placed). No ink: it is not in SET.
    Poly Haven files hold every level of detail stacked in place (<part>, <part>_LOD1, _LOD2...): keep one per part,
    the requested `lod` or the nearest coarser one available (a scanned fir is ~1M polygons at LOD0).
    Some files are kits (fir_tree_01: whole trees _a/_b/_c plus loose trunks, twigs and needles in a row): `part`
    keeps only that one, moved to the origin."""
    cname = f"ASSET_{name}_{lod}_{part}"
    if cname in bpy.data.collections: return bpy.data.collections[cname]
    path = os.path.join(ROOT, "assets", "models", name, f"{name}_{res}.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    import re
    parts = {}
    for o in dst.objects:
        if o is None or o.type != "MESH": continue
        m = re.match(r"(.*?)_LOD(\d+)$", o.name); base, l_ = (m.group(1), int(m.group(2))) if m else (o.name, 0)
        if part and base != part: bpy.data.objects.remove(o); continue
        parts.setdefault(base, {})[l_] = o
    col = bpy.data.collections.new(cname)
    for base, by in parts.items():
        pick = max((l_ for l_ in by if l_ <= lod), default=min(by))
        col.objects.link(by[pick]); by[pick]["unparented"] = True     # build.py must not move it into a set
        if part: by[pick].location = (0, 0, 0)
        for l_, o in by.items():
            if l_ != pick: bpy.data.objects.remove(o)
    return col


def instance(col, name, loc, rot_z=0.0, scale=1.0, c="SCAN", tilt=(0.0, 0.0)):
    e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = col
    coll(c).objects.link(e); e.location = loc; e.rotation_euler = (tilt[0], tilt[1], rot_z); e.scale = (scale,) * 3
    return e


def snowify(col, cover=0.55, tint=(0.93, 0.95, 1.0, 1.0)):
    """Snow on every upward-facing surface of an asset: mixes white into Base Color by the world normal's Z."""
    done = set()
    for o in col.objects:
        for m in o.data.materials:
            if not m or m.name in done or not m.use_nodes: continue
            done.add(m.name); N, L = m.node_tree.nodes, m.node_tree.links
            bsdf = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf: continue
            geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
            mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 1 - cover; mr.inputs["From Max"].default_value = 1 - cover + 0.25
            L.new(sep.outputs["Z"], mr.inputs["Value"])
            mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["B"].default_value = tint
            base = bsdf.inputs["Base Color"]
            if base.is_linked: L.new(base.links[0].from_socket, mix.inputs["A"])
            else: mix.inputs["A"].default_value = base.default_value
            L.new(mr.outputs[0], mix.inputs["Factor"]); L.new(mix.outputs["Result"], base)
