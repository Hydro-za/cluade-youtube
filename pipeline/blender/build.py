"""Builds a video's Blender scene from videos/<slug>/storyboard.json. No per-video Python.

blender -b --factory-startup --python pipeline/blender/build.py -- videos/<slug>
Writes work/scene.blend and work/meta.json (character screen boxes for captions, SFX cues for audio.py).
Set NO_SAVE=1 to write meta.json only.

Frame references ("at", "start", "end", ...) are an int frame, "end" (last frame), or a word from the script with an
optional occurrence and offset in frames: "because", "it#1" (second "it"), "swore-4", "because+20".
Actions run in file order; the random seed is fixed, so the same storyboard always builds the same scene.
See docs/STORYBOARD.md for every field.
"""
import fnmatch, importlib, json, math, os, random, re, sys
import bpy
from mathutils import Vector, Quaternion, noise
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, os.path.dirname(__file__))
import lib
from lib import key

VID = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
SB = json.load(open(os.path.join(VID, "storyboard.json"), encoding="utf-8"))
W = json.load(open(os.path.join(VID, "work", "words.json")))
FPS, NF = W["fps"], W["frames"]
rnd = random.Random(SB.get("seed", 7))
mrnd = random.Random(SB.get("seed", 7) + 1000)      # character motion has its own stream, so sets stay as they were


def F(ref):
    """Frame reference -> frame number."""
    if isinstance(ref, (int, float)): return int(ref)
    if ref == "end": return NF - 1
    m = re.fullmatch(r"([A-Za-z0-9']+)(?:#(\d+))?([+-]\d+)?", ref.strip())
    if not m: raise ValueError(f"bad frame reference {ref!r}")
    word, nth, off = m.group(1).lower(), int(m.group(2) or 0), int(m.group(3) or 0)
    hits = [w for w in W["words"] if re.sub(r"[^\w']", "", w["text"]).lower() == word]
    if len(hits) <= nth: raise ValueError(f"word {word!r} (occurrence {nth}) is not in the script")
    return int(round(hits[nth]["start"] * FPS)) + off


assert F("end") == NF - 1 and F(12) == 12        # self-check of the reference parser

lib.reset(); lib.setup_render(fps=FPS)
scene = bpy.context.scene; scene.frame_start, scene.frame_end = 0, NF - 1
# one or more locations; each set is built around its own origin and moved to "at" (keep them 600 m apart)
for st in SB.get("sets") or [SB["set"]]:
    before = set(bpy.data.objects)
    importlib.import_module("sets." + st["type"]).build(rnd, st)
    if st.get("at"):
        root = bpy.data.objects.new("set_" + st["type"], None); scene.collection.objects.link(root); root.location = st["at"]
        for o in set(bpy.data.objects) - before - {root}:
            if o.parent is None and not o.get("unparented"): o.parent = root   # follow lights place themselves in world space

# camera + target (the target is also the focus point); keyed every frame below, no constraint
cam_data = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_data); scene.collection.objects.link(cam); scene.camera = cam
cam_data.sensor_fit = "VERTICAL"; cam_data.sensor_height = 36; cam_data.dof.use_dof = True; cam_data.clip_end = 2000   # the opening flies 230 m from the sky dome's centre
tgt = bpy.data.objects.new("cam_target", None); scene.collection.objects.link(tgt)
cam_data.dof.focus_object = tgt

# cast
CAST, RIG, HOLD, HEIGHT, EXPR, BLINK_AT, LOOK = {}, {}, {}, {}, {}, {}, {}
for c_ in SB["cast"]:
    rig = os.path.join(lib.ROOT, "assets", "characters", c_["rig"])
    ch = lib.Character(rig, c_["id"], c_.get("height", 1.72), camera=cam, hue_shift=c_.get("hue"))
    CAST[c_["id"]], RIG[c_["id"]], HOLD[c_["id"]], HEIGHT[c_["id"]] = ch, rig, set(), c_.get("height", 1.72)
    EXPR[c_["id"]], BLINK_AT[c_["id"]], LOOK[c_["id"]] = [(0, c_.get("expr", "neutral"))], [], [(0, 1)]
    for bone, part in c_.get("hold", {}).items():
        ch.prop(rig, part, parent=ch.bone[bone], at=ch.hand(bone), layer=5); HOLD[c_["id"]].add(bone)

# Additive motion layer: every procedural motion adds to the delta_* channels; they are keyed once per frame at the end,
# so a walk bob, breathing, a reaction and turbulence can overlap without overwriting each other.
ADD = {}


def add(o, prop, f, v):
    if 0 <= f < NF:
        arr = ADD.setdefault((o.name, prop), [[0.0, 0.0, 0.0] for _ in range(NF)])
        for i in range(3): arr[f][i] += v[i]


def ease(u): u = min(1.0, max(0.0, u)); return u * u * u * (u * (6 * u - 15) + 10)      # smootherstep


def env(f, f0, f1, ramp=6):
    """0 outside [f0, f1], eased up/down over `ramp` frames at each end."""
    if f < f0 or f > f1: return 0.0
    return ease(min((f - f0) / ramp, (f1 - f) / ramp, 1.0))


def walk(a):
    """Walk toward/away from the camera, as in the reference: legs swing forward and back IN DEPTH (about the card's
    horizontal axis) so the front foot lands lower/closer and the back foot higher; the swing leg bends at the knee
    (shin folds back) and straightens for the heel strike; bob is lowest at contact; arms swing against the legs.
    2 steps/s; stride eases in/out over 6 frames; a footstep cue at every heel strike.
    shortcut: knees always fold away from the camera, so a walk away from it bends them the wrong way; add a side
    (profile) gait and a direction check when a storyboard needs those."""
    who = a["who"]; ch = CAST[who]; h = HEIGHT[who]; f0, f1 = F(a.get("start", 0)), F(a["end"]); x, y_from, y_to = a["x"], a["from"], a["to"]
    phase = a.get("phase", 0.0)
    free = tuple(b for b in ("arm_L", "arm_R") if b not in HOLD[who])
    legs = ("leg_L", "leg_R", "shin_L", "shin_R")
    scene.frame_set(max(0, f0 - 1))          # hold the limbs still until the walk starts (no drift from earlier poses)
    for b in legs + free:
        key(ch.bone[b], max(0, f0 - 1), rotation_euler=ch.bone[b].rotation_euler.copy())
    was = {1: 0.0, -1: 0.0}
    for f in range(f0, f1 + 1):
        t = (f - f0) / max(1, f1 - f0); r = env(f, f0, f1)
        ph = math.pi * (f - f0) / FPS * 2 + phase; s_ = math.sin(ph)
        key(ch.root, f, location=(x, y_from + (y_to - y_from) * (0.2 * t + 0.8 * ease(t)), 0))
        for sd, nm in ((1, "L"), (-1, "R")):
            p_ = ph if sd > 0 else ph + math.pi
            thigh = -math.radians(26) * math.sin(p_) * r                     # negative = toward the camera
            knee = math.radians(55) * max(0.0, math.cos(p_)) ** 1.5 * r      # bends while the leg swings forward
            key(ch.bone["leg_" + nm], f, rotation_euler=(thigh, 0, 0))
            key(ch.bone["shin_" + nm], f, rotation_euler=(knee, 0, 0))
            c = math.cos(p_)
            if was[sd] > 0 >= c and r > 0.3: CUES.append({"t": f / FPS, "sfx": "step", "who": who})   # heel strike
            was[sd] = c
            arm = "arm_" + nm
            if arm in free: key(ch.bone[arm], f, rotation_euler=(math.radians(20) * math.sin(p_) * r, 0, sd * math.radians(4) * r))
        add(ch.root, "delta_location", f, (0.008 * h * s_ * r, 0, 0.04 * h * (1 - abs(s_)) * r))   # lowest at contact
        add(ch.bone["hips"], "delta_rotation_euler", f, (0, -math.radians(2.5) * s_ * r, 0))
        add(ch.bone["neck"], "delta_rotation_euler", f, (0, math.radians(1.5) * s_ * r, 0))


def lie(a):
    """Lying on the ground (pinned, unconscious): the body rolls 90 deg in the picture plane and drops to the floor."""
    who = a["who"]; ch = CAST[who]; f0 = F(a["at"]); f1 = F(a.get("end", "end")); sd = a.get("side", 1)
    P = ch.P; drop = (ch.sole[1] - P["torso"]["pivot"][1] - 95) / ch.upm
    for b, ang in (("hips", 90), ("leg_L", 90), ("leg_R", 90), ("arm_L", 12), ("arm_R", -8)):
        for g, v in ((f0 - 1, 0), (f0, ang), (f1, ang), (f1 + 1, 0)):
            key(ch.bone[b], max(0, g), rotation_euler=(0, sd * math.radians(v), 0))
        lib.constant_interp(ch.bone[b])
    for g in range(f0, min(f1 + 1, NF)): add(ch.root, "delta_location", g, (0, 0, -drop))
    if a.get("expr"): EXPR[who].append((f0, a["expr"]))


def squat(a):
    """Crouch down (knees out, shins folded) over 6 frames, hold, stand up after `end`."""
    who = a["who"]; ch = CAST[who]; h = HEIGHT[who]; f0, f1 = F(a["at"]), F(a.get("end", "end")); d_ = a.get("depth", 0.16)
    for g in range(f0, min(f1 + 8, NF)):
        u = ease((g - f0) / 6) * (1 - ease((g - f1) / 8))
        for sd, nm in ((1, "L"), (-1, "R")):
            add(ch.bone["leg_" + nm], "delta_rotation_euler", g, (0, sd * math.radians(38) * u, 0))
            add(ch.bone["shin_" + nm], "delta_rotation_euler", g, (0, -sd * math.radians(72) * u, 0))
        add(ch.root, "delta_location", g, (0, 0, -d_ * h * u))


def react(a):
    """Startle (reference: 2-3 frame crouch, then the hit on the word): crouch, hop, arms fly up, settle to a guarded pose."""
    who = a["who"]; ch = CAST[who]; h = HEIGHT[who]; f = F(a["at"]); hold_ = a.get("hold", 40)
    EXPR[who].append((f, a.get("expr", "shock")))
    for d in range(-3, 0): add(ch.root, "delta_location", f + d, (0, 0, -0.025 * h * (d + 4) / 3))
    for d, z in ((0, -0.01), (1, 0.03), (2, 0.05), (3, 0.045), (4, 0.03), (5, 0.015), (6, 0.005)):
        add(ch.root, "delta_location", f + d, (0, 0, z * h))
    up, guard = a.get("arms", 105), 38
    for g in range(f, f + hold_ + 26):
        d = g - f
        v = up * ease(d / 2) if d < 12 else up + (guard - up) * ease((d - 12) / 10) if d < hold_ else guard * (1 - ease((d - hold_) / 12))
        if "arm_L" not in HOLD[who]: add(ch.bone["arm_L"], "delta_rotation_euler", g, (0, math.radians(v), 0))
        if "arm_R" not in HOLD[who]: add(ch.bone["arm_R"], "delta_rotation_euler", g, (0, -math.radians(v), 0))
        add(ch.bone["neck"], "delta_rotation_euler", g, (0, math.radians(-5) * (1 - ease((d - 8) / 10)) if d < 18 else 0, 0))


def turbulence(a):
    """Buffeting: the body jolts (new target every 2-3 frames) while the hands grip forward."""
    who = a["who"]; ch = CAST[who]; h = HEIGHT[who]; f0, f1 = F(a["start"]), F(a["end"]); amp = a.get("amp", 0.012) * h
    f, pts = f0, []
    while f <= f1 + 3: pts.append((f, mrnd.uniform(-1, 1), mrnd.uniform(-1, 1))); f += mrnd.choice((2, 3))
    for (fa, xa, za), (fb, xb, zb) in zip(pts, pts[1:]):
        for g in range(fa, fb):
            u = (g - fa) / (fb - fa); r = env(g, f0, f1, 5)
            add(ch.root, "delta_location", g, ((xa + (xb - xa) * u) * amp * r, 0, (za + (zb - za) * u) * amp * 0.6 * r))
    if a.get("grip", True):
        for g in range(f0, f1 + 1):
            r = env(g, f0, f1, 6)
            if "arm_L" not in HOLD[who]: add(ch.bone["arm_L"], "delta_rotation_euler", g, (0, math.radians(62) * r, 0))
            if "arm_R" not in HOLD[who]: add(ch.bone["arm_R"], "delta_rotation_euler", g, (0, -math.radians(62) * r, 0))


def struggle(a):
    """Trapped: the torso twists against something, arms push in alternation, head strains."""
    who = a["who"]; ch = CAST[who]; f0, f1 = F(a["start"]), F(a["end"])
    for g in range(f0, f1 + 1):
        r = env(g, f0, f1, 8); t = (g - f0) / FPS; k = 0.65 + 0.35 * math.sin(2 * math.pi * 0.7 * t)
        add(ch.bone["hips"], "delta_rotation_euler", g, (0, math.radians(5) * math.sin(2 * math.pi * 1.9 * t) * k * r, 0))
        add(ch.bone["neck"], "delta_rotation_euler", g, (0, math.radians(4) * math.sin(2 * math.pi * 1.3 * t + 1) * r, 0))
        for b, sg, ph in (("arm_L", 1, 0.0), ("arm_R", -1, math.pi)):
            if b not in HOLD[who]:
                add(ch.bone[b], "delta_rotation_euler", g, (0, sg * math.radians(35 + 22 * math.sin(2 * math.pi * 1.9 * t + ph)) * r, 0))


def idle(who):
    """Subtle life in holds: slow breathing and an occasional small head tilt that holds, then returns."""
    ch = CAST[who]; h = HEIGHT[who]; ph = mrnd.uniform(0, 6.3)
    for f in range(NF):
        add(ch.bone["hips"], "delta_location", f, (0, 0, 0.004 * h * math.sin(2 * math.pi * 0.28 * f / FPS + ph)))
    f = mrnd.randint(20, 90)
    while f < NF:
        ang, dur = math.radians(mrnd.choice((-1, 1)) * mrnd.uniform(3, 6)), mrnd.randint(20, 45)
        for g in range(f, f + dur + 14):
            d = g - f; add(ch.bone["neck"], "delta_rotation_euler", g, (0, ang * (ease(d / 7) if d < dur else 1 - ease((d - dur) / 7)), 0))
        f += dur + 14 + mrnd.randint(40, 120)


def head_track(who):
    """One visible head per frame. Expression swaps are covered by a blink (half, shut, shut, half) and blinks come
    every 0.6-2.5 s (reference: 3-4 frame blinks with a half-lid in-between, typical gaps 0.5-1.5 s)."""
    ch = CAST[who]; H_ = ch.heads
    ev = sorted(EXPR[who], key=lambda e: e[0]); base = []
    for f in range(NF):
        while len(ev) > 1 and ev[1][0] <= f: ev.pop(0)
        base.append(ev[0][1])
    def var(e, kind):
        if f"{e}_{kind}" in H_: return f"{e}_{kind}"
        return "blink" if kind == "shut" and "blink" in H_ and e not in ("smile", "pained") else None
    state = list(base); busy = set()
    def blink(f, old, new):
        seq = ((f - 1, var(old, "half")), (f, var(old, "shut") or var(new, "shut")), (f + 1, var(new, "shut") or var(old, "shut")), (f + 2, var(new, "half")))
        if not (var(old, "shut") or var(new, "shut")): return
        for g, hd in seq:
            if 0 <= g < NF and hd and g not in busy: state[g] = hd; busy.add(g)
    for f in range(1, NF):
        if base[f] != base[f - 1]: blink(f, base[f - 1], base[f])
    for f in BLINK_AT[who]: blink(f, base[f], base[f])
    f = mrnd.randint(10, 40)
    while f < NF - 3:
        if all(base[g] == base[f] for g in range(f - 1, f + 3)) and not busy & set(range(f - 6, f + 8)): blink(f, base[f], base[f])
        f += mrnd.randint(18, 75)
    for nm, card in H_.items():
        vis = [state[f] == nm for f in range(NF)]
        for f in range(NF):
            if f == 0 or vis[f] != vis[f - 1]:
                card.hide_render = card.hide_viewport = not vis[f]
                card.keyframe_insert("hide_render", frame=f); card.keyframe_insert("hide_viewport", frame=f)


def look_track(who):
    """Head turns: the head card mirrors through a 2-frame squeeze (reference turns take 1-4 frames)."""
    ch = CAST[who]; ev = sorted(LOOK[who]); cur = 1.0
    vals = [1.0] * NF
    for i, (f, d) in enumerate(ev):
        nxt = ev[i + 1][0] if i + 1 < len(ev) else NF
        for g in range(f, nxt):
            k = g - f; vals[g] = d if k >= 2 or d == cur else (cur * 0.35 if k == 0 else d * 0.35)
        cur = d
    for f, v in enumerate(vals):
        if v != 1.0: add(ch.bone["neck"], "delta_scale", f, (v - 1.0, 0, 0))


def obj_of(who):
    """A cast member's root, or any scene object by name (set pieces such as "plane_rear")."""
    return CAST[who].root if who in CAST else bpy.data.objects[who]


def local(o, p):
    """Storyboard positions are world positions; set pieces hang under their set's origin."""
    if not o.parent: return Vector(p)
    bpy.context.view_layer.update(); return o.parent.matrix_world.inverted() @ Vector(p)


def hold(o, f):
    """Key the current transform at f-1 so a jump at f is a clean cut (all motion is keyed per frame or held)."""
    scene.frame_set(max(0, f - 1)); key(o, max(0, f - 1), location=o.location.copy(), rotation_euler=o.rotation_euler.copy())


FX = json.load(open(os.path.join(lib.ROOT, "assets", "fx", "fx.json")))


def fx_card(name, card, size, cam):
    return lib.billboard(name, os.path.join(lib.ROOT, "assets", "fx", card + ".png"), FX[card] * size)


GROUPS, CUES = {}, []
for i_a, a in enumerate(SB.get("actions", [])):
    t = a["type"]; ch = CAST.get(a.get("who"))
    if t == "lie": lie(a)
    elif t == "squat": squat(a)
    elif t == "walk":
        walk(a)
    elif t == "react":
        react(a)
    elif t == "turbulence":
        turbulence(a)
    elif t == "struggle":
        struggle(a)
    elif t == "look":                    # dir: "left" (mirror the head) or "right"/"front" (as drawn)
        LOOK[a["who"]].append((F(a["at"]), -1.0 if a["dir"] == "left" else 1.0))
    elif t == "light":                   # dim / brighten / flicker set lights: names are globs ("ceil*"); keys [[at, multiplier], ...]
        lights = [l for l in bpy.data.lights if any(fnmatch.fnmatch(l.name, n) for n in a["names"])]
        keys = sorted((F(at), m) for at, m in a.get("keys", [[a.get("start", 0), 1.0]]))
        fl = a.get("flicker"); fl = (F(fl[0]), F(fl[1]), fl[2]) if fl else None
        lo_, hi_ = min([keys[0][0]] + ([fl[0]] if fl else [])), max([keys[-1][0]] + ([fl[1]] if fl else []))
        for L in lights:
            base_e = L.get("base_energy", L.energy); L["base_energy"] = base_e; jit = 1.0
            for f in range(lo_, hi_ + 1):
                m = keys[0][1] if f <= keys[0][0] else keys[-1][1]
                for (fa, ma), (fb, mb) in zip(keys, keys[1:]):
                    if fa <= f <= fb: m = ma + (mb - ma) * ease((f - fa) / max(1, fb - fa))
                if fl and fl[0] <= f <= fl[1]:
                    if f % 2 == 0: jit = 1.0 - fl[2] * mrnd.random() ** 0.5
                    m *= jit
                L.energy = base_e * m; L.keyframe_insert("energy", frame=f)
    elif t == "place":                   # jump a character or object to a spot (a cut to another location)
        o = obj_of(a["who"]); f = F(a["at"]); hold(o, f)
        key(o, f, location=local(o, a["loc"]), rotation_euler=[math.radians(d) for d in a.get("rot", (0, 0, 0))])
    elif t == "move":                    # straight move between two spots, keyed every frame ("ease": smooth/linear/in)
        o = obj_of(a["who"]); f0, f1 = F(a["start"]), F(a["end"]); hold(o, f0)
        A, B = local(o, a["from"]), local(o, a["to"]); ra = Vector(a.get("rot_from", (0, 0, 0))); rb = Vector(a.get("rot_to", a.get("rot_from", (0, 0, 0))))
        for f in range(f0, f1 + 1):
            u = (f - f0) / max(1, f1 - f0); u = {"linear": u, "in": u * u}.get(a.get("ease"), u * u * (3 - 2 * u))
            key(o, f, location=A.lerp(B, u), rotation_euler=[math.radians(d) for d in ra.lerp(rb, u)])
    elif t == "blast":                   # 3D explosion: volumetric fireball that burns into smoke, flung debris, sparks, flash
        f0 = F(a["at"]); P0 = Vector(a["loc"]); R = a.get("size", 1.0); par = bpy.data.objects[a["parent"]] if a.get("parent") else None
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=P0); fb = bpy.context.object; fb.name = f"blast{i_a}"
        lib.link(fb, "NOINK"); fb.parent = par
        if par: fb.location = P0
        m = bpy.data.materials.new(fb.name); m.use_nodes = True; N, L_ = m.node_tree.nodes, m.node_tree.links; N.remove(N["Principled BSDF"])
        v = N.new("ShaderNodeVolumePrincipled"); tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.65
        L_.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.72   # billowy, broken edge
        L_.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        dens = N.new("ShaderNodeMath"); dens.operation = "MULTIPLY"; L_.new(ramp.outputs["Color"], dens.inputs[0]); dens.inputs[1].default_value = 0.0
        L_.new(dens.outputs[0], v.inputs["Density"])
        v.inputs["Color"].default_value = (0.22, 0.2, 0.21, 1); v.inputs["Emission Color"].default_value = (1.0, 0.42, 0.08, 1)
        L_.new(v.outputs[0], N["Material Output"].inputs["Volume"]); fb.data.materials.append(m)
        for g in range(f0 - 1, f0 + 70):     # grow fast, burn out (emission) while the smoke thickens, then thin away
            d = g - f0
            sc = 0.0 if d < 0 else R * (0.25 + 0.95 * ease(d / 10) + 0.012 * max(0, d - 10))
            fb.scale = (sc,) * 3; fb.keyframe_insert("scale", frame=g)
            dens.inputs[1].default_value = 0.0 if d < 0 else 6.0 * (1 - ease((d - 30) / 40)) / max(R, 0.5) ** 0.5
            dens.inputs[1].keyframe_insert("default_value", frame=g)
            v.inputs["Emission Strength"].default_value = 0.0 if d < 0 else 60.0 * (1 - ease(d / 22)) ** 2
            v.inputs["Emission Strength"].keyframe_insert("default_value", frame=g)
        for g, hid in ((0, True), (f0 - 1, True), (f0, False), (f0 + 70, True)):   # off outside its life (no cost in other shots)
            fb.hide_render = hid; fb.keyframe_insert("hide_render", frame=g)
        if a.get("flash"):
            Lf = bpy.data.lights.new(fb.name + ".flash", "POINT"); Lf.color = (1.0, 0.55, 0.25); Lf.shadow_soft_size = R
            lo = bpy.data.objects.new(Lf.name, Lf); lib.coll("NOINK").objects.link(lo); lo.location = P0; lo.parent = par
            for g, e in ((f0 - 1, 0.0), (f0 + 1, a["flash"]), (f0 + 5, a["flash"] * 0.6), (f0 + 24, 0.0)):
                Lf.energy = e; Lf.keyframe_insert("energy", frame=g)
        skin = bpy.data.materials.get("plane_skin") or lib.flat("debris", lib.hexrgb("#d8d4cc"))
        hot = lib.flat("spark", lib.hexrgb("#ffb347"), emit=12.0)
        scene.frame_set(f0); W0 = (par.matrix_world @ P0) if par else P0
        for k in range(a.get("debris", 14) + a.get("sparks", 18)):   # ballistic pieces (half gravity: they read better)
            spark = k >= a.get("debris", 14)
            dv = Vector((mrnd.gauss(0, 1), mrnd.gauss(0, 1), abs(mrnd.gauss(0.4, 1)))).normalized() * R * mrnd.uniform(5, 11) * (1.6 if spark else 1)
            sz = (R * 0.03,) * 3 if spark else (R * mrnd.uniform(0.15, 0.5), R * mrnd.uniform(0.05, 0.25), 0.03 * R)
            o = lib.box(f"debris{i_a}.{k}", sz, W0, hot if spark else skin, c="NOINK" if spark else "SET", bevel=0)
            spin = Vector([mrnd.uniform(-0.5, 0.5) for _ in range(3)]); life = mrnd.randint(10, 18) if spark else mrnd.randint(40, 70)
            for g in range(f0 - 1, f0 + life + 1):
                tt = max(0, g - f0) / FPS
                key(o, g, location=W0 + dv * tt + Vector((0, 0, -4.9 * tt * tt)), rotation_euler=spin * (g - f0),
                    scale=(0, 0, 0) if g < f0 or g == f0 + life else (1, 1, 1))
            lib.constant_interp(o)
    elif t == "visible":                 # show/hide objects by name glob at a frame (e.g. swap the intact fuselage for torn halves)
        f = F(a["at"])
        for o in bpy.data.objects:
            if any(fnmatch.fnmatch(o.name, n) for n in a["names"]):
                for g, hid in ((f - 1, o.hide_render), (f, not a["show"])):
                    o.hide_render = o.hide_viewport = hid; o.keyframe_insert("hide_render", frame=g); o.keyframe_insert("hide_viewport", frame=g)
    elif t == "trail":                   # smoke puffs left behind a moving object: one every `every` frames, each grows and shrinks away
        src = bpy.data.objects[a["parent"]]; f0, f1 = F(a["start"]), F(a["end"]); life = a.get("life", 30)
        for k, f in enumerate(range(f0, f1 + 1, a.get("every", 4))):
            scene.frame_set(f); p = src.matrix_world @ Vector(a.get("offset", (0, 0, 0)))
            o = fx_card(f"trail{i_a}.{k}", a.get("card", "smoke"), a.get("size", 1.0) * mrnd.uniform(0.8, 1.2), cam); o.location = p
            if a.get("fire_first", 0) > 0 and k < a["fire_first"]:   # the first puffs glow (burning)
                for nd in o.active_material.node_tree.nodes:
                    if nd.type == "EMISSION": nd.inputs["Strength"].default_value = 2.5
            for g, sc in ((f - 1, 0.0), (f + 3, 0.7), (f + life * 2 // 3, a.get("grow", 2.2)), (f + life, 0.0)):
                key(o, g, scale=(sc,) * 3)
            if a.get("rise"):            # drifting up (smoke from a fire)
                key(o, f, location=p); key(o, f + life, location=p + Vector((mrnd.uniform(-0.4, 0.4), 0, a["rise"])))
    elif t == "fx":                      # flat effect card: pops in at "at", grows to `grow`, pops out at "end"
        o = fx_card(f"fx{i_a}.{a['card']}", a["card"], a.get("size", 1.0), cam); o.location = a["loc"]
        if a.get("parent"): o.parent = bpy.data.objects[a["parent"]]
        f0, f1 = F(a["at"]), F(a.get("end", a["at"] + "+20")); g = a.get("grow", 1.15)
        if a.get("flicker"):             # fire: the card wavers every 2 frames and a warm light flickers with it
            sx = sz = 1.0
            for f in range(f0, f1 + 1):
                if f % 2 == 0: sx, sz = mrnd.uniform(0.9, 1.08), mrnd.uniform(0.88, 1.12)
                r = min(1.0, (f - f0 + 1) / 4)
                key(o, f, scale=(sx * r, 1, sz * r))
            key(o, f0 - 1, scale=(0, 0, 0)); key(o, f1 + 4, scale=(0, 0, 0))
        else:
            for f, sc in ((f0 - 1, 0.0), (f0 + 3, 1.15), (f0 + 6, 1.0), (f1, g), (f1 + 4, 0.0)):
                key(o, f, scale=(sc,) * 3)
        if a.get("glow"):
            L = bpy.data.lights.new(o.name + ".glow", "POINT"); L.color = (1.0, 0.5, 0.2); L.shadow_soft_size = 0.5
            lo = bpy.data.objects.new(L.name, L); lib.coll("NOINK").objects.link(lo); lo.location = Vector(a["loc"]) + Vector((0, 0, 0.5)); lo.parent = o.parent
            for f in range(f0 - 1, f1 + 5):
                L.energy = 0.0 if f < f0 or f > f1 else a["glow"] * mrnd.uniform(0.7, 1.0); L.keyframe_insert("energy", frame=f)
        if a.get("flash"):
            L = bpy.data.lights.new(o.name + ".flash", "POINT"); L.color = (1.0, 0.6, 0.3); L.shadow_soft_size = 1.0
            lo = bpy.data.objects.new(L.name, L); lib.coll("NOINK").objects.link(lo); lo.location = a["loc"]; lo.parent = o.parent
            for f, e in ((f0 - 1, 0.0), (f0 + 1, a["flash"]), (f0 + 14, 0.0)):
                L.energy = e; L.keyframe_insert("energy", frame=f)
    elif t == "pose":                    # one bone to an angle (degrees) at a frame; repeated poses make keyframed motion
        for at, deg in a["keys"]:
            key(ch.bone[a["bone"]], F(at), rotation_euler=(0, math.radians(deg), 0))
    elif t == "expression":
        EXPR[a["who"]].append((F(a["at"]), a["expr"]))
    elif t == "blinks":                  # extra blinks on top of the automatic ones
        BLINK_AT[a["who"]] += [F(b) for b in a["at"]]
    elif t == "scatter":                 # props lying around (upright cards resting on their tip)
        rig = RIG[a["rig_of"]]; part = a["part"]; GROUPS[a["name"]] = []
        for _ in range(a["count"]):
            gx, gy = rnd.uniform(*a["x"]), rnd.uniform(*a["y"]); sc = rnd.uniform(*a["scale"])
            g = CAST[a["rig_of"]].prop(rig, part, at=(gx, gy, a.get("lift", 0.038) * sc), scale=sc, layer=0)
            g.parent = None; g.rotation_euler = (0, rnd.uniform(-0.25, 0.25), rnd.uniform(-0.3, 0.3))
            GROUPS[a["name"]].append(g)
    elif t == "sparkles":                # star pops on the first `count` items of a scatter group, each at a random cue
        rig = RIG[a["rig_of"]]; cues = [F(c_) for c_ in a["cues"]]
        for g in GROUPS[a["on"]][: a["count"]]:
            s = CAST[a["rig_of"]].prop(rig, "sparkle", at=g.location + Vector((0.02, -0.03, 0.05)), scale=0.0, layer=7); s.parent = None
            f0 = rnd.choice(cues) + rnd.randint(0, a.get("jitter", 6))
            for f, sc in ((f0 - 1, 0.0), (f0 + 3, a.get("size", 0.7) * g.scale.x), (f0 + 10, 0.0)):
                key(s, f, scale=(sc,) * 3)
            key(s, f0 - 1, rotation_euler=(0, 0, 0)); key(s, f0 + 10, rotation_euler=(0, math.radians(70), 0))
    elif t == "toss":                    # a prop follows the hand until release, then arcs to `land`
        p_ = ch.prop(RIG[a["who"]], a["part"], at=(0, 0, 0), layer=6); p_.parent = None
        f_show, f_rel, f_land = F(a["start"]), F(a["release"]), F(a["land_at"]); land = Vector(a["land"]); arm = ch.bone[a["bone"]]
        scene.frame_set(f_rel); hand0 = arm.matrix_world @ Vector(ch.hand(a["bone"]))
        for f in range(f_show, NF):
            if f <= f_rel:
                scene.frame_set(f); p = arm.matrix_world @ Vector(ch.hand(a["bone"]))
            else:
                u = min(1.0, (f - f_rel) / (f_land - f_rel)); p = hand0.lerp(land, u); p.z += a.get("arc", 0.5) * math.sin(math.pi * u) * (1 - u * 0.3)
            key(p_, f, location=p)
        key(p_, f_show - 1, scale=(0, 0, 0)); key(p_, f_show, scale=(1, 1, 1))
        lib.constant_interp(p_)
    elif t == "sfx":
        CUES.append({"t": F(a["at"]) / FPS, "sfx": a["sfx"]})
    else:
        raise ValueError(f"unknown action type {t!r}")

for o in bpy.data.objects:               # flat cards (effects, set clouds) always face the camera
    if o.get("billboard"):
        c = o.constraints.new("TRACK_TO"); c.target = cam; c.track_axis = "TRACK_NEGATIVE_Y"; c.up_axis = "UP_Z"
for who in CAST:                         # automatic life, head (blink/expression) and look tracks
    if SB.get("idle", True): idle(who)
    head_track(who); look_track(who)
for (nm, prop), arr in ADD.items():      # write the additive layer: one key per frame
    o = bpy.data.objects[nm]; one = 1.0 if prop == "delta_scale" else 0.0
    for f, v in enumerate(arr):
        setattr(o, prop, (one + v[0], one + v[1], one + v[2])); o.keyframe_insert(prop, frame=f)
for ch in CAST.values():                 # character roots only ever jump or are keyed per frame: no curve overshoot
    lib.constant_interp(ch.root)

# camera, keyed every frame: eased glide from each key to the next, or a hard cut when the next key has "cut": true.
# Optional per key: roll (deg), exposure (held until changed), ink_far (m). "shake": [{start, end, amp}] adds a decaying jitter.
lib.ink(width_px=SB.get("ink_px", 2.8), crease_deg=112)
scene.view_layers["ink"].freestyle_settings.use_culling = True
fade = scene.view_layers["ink"].freestyle_settings.linesets["ink"].linestyle
CK = sorted(({**k, "f": F(k["at"])} for k in SB["camera"]), key=lambda k: k["f"])
expo = scene.view_settings.exposure
for k in CK: expo = k["exposure"] = k.get("exposure", expo)
SHAKE = [(F(s["start"]), F(s.get("end", s["start"] + "+8")), s["amp"], s.get("kind", "impact")) for s in SB.get("shake", [])]
# keys with "follow": loc/look are offsets from that object's world position on every frame (tracking shots)
FOLLOW = {k["follow"] for k in CK if k.get("follow")}
POS = {n: [] for n in FOLLOW}
for f in range(NF if FOLLOW else 0):
    scene.frame_set(f)
    for n in FOLLOW: POS[n].append((CAST[n].root if n in CAST else bpy.data.objects[n]).matrix_world.translation.copy())
CUTS = [k for k in CK if k.get("cut")]


def cam_at(f):
    i = max([j for j, k in enumerate(CK) if k["f"] <= f] or [0]); a = CK[i]; b = CK[min(i + 1, len(CK) - 1)]
    if b is a or b.get("cut") or f < a["f"]: return a, a, 0.0
    u = (f - a["f"]) / (b["f"] - a["f"]); return a, b, ease(u)


def at_f(k, n, f): return Vector(k[n]) + (POS[k["follow"]][f] if k.get("follow") else Vector())
def mixv(a, b, u, n, f): return at_f(a, n, f).lerp(at_f(b, n, f), u)
def mixf(a, b, u, n, d): return a.get(n, d) + (b.get(n, d) - a.get(n, d)) * u


assert cam_at(CK[0]["f"])[0] is CK[0]   # self-check: the first key is used at its own frame
prev_e = None
for f in range(NF):
    a, b, u = cam_at(f)
    loc, look = mixv(a, b, u, "loc", f), mixv(a, b, u, "look", f)
    roll = mixf(a, b, u, "roll", 0.0)
    for f0, f1, amp, kind in SHAKE:
        if f0 <= f <= f1:
            d = amp * (1 - (f - f0) / max(1, f1 - f0)) ** (1.5 if kind == "impact" else 0.3)
            if kind == "impact":         # reference: the offset flips sign every frame and dies in 6-8 frames
                sg = 1 if (f - f0) % 2 == 0 else -1; side = (look - loc).cross(Vector((0, 0, 1))).normalized()
                loc += side * sg * d + Vector((0, 0, -sg * d * 0.6)); roll += sg * d * 6
            else:                        # rumble: a smooth wobble for turbulence
                loc += Vector([d * noise.noise(Vector((f * 0.35, 7.3 * i, 1.1))) for i in range(3)]); roll += d * 8 * noise.noise(Vector((f * 0.3, 3.3, 9.1)))
    q = (look - loc).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
    e = q.to_euler("XYZ", prev_e) if prev_e else q.to_euler("XYZ"); prev_e = e
    key(cam, f, location=loc, rotation_euler=e); key(tgt, f, location=look)
    cam_data.lens = mixf(a, b, u, "lens", 35); cam_data.keyframe_insert("lens", frame=f)
    cam_data.dof.aperture_fstop = mixf(a, b, u, "fstop", 2.8); cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
    far = mixf(a, b, u, "ink_far", 30)
    fade.alpha_modifiers["fade"].range_max = far; fade.alpha_modifiers["fade"].range_min = min(6, far * 0.5)
    fade.keyframe_insert('alpha_modifiers["fade"].range_max', frame=f); fade.keyframe_insert('alpha_modifiers["fade"].range_min', frame=f)
    ex = a["exposure"]
    for k in CUTS:                       # dip transitions: the picture fades to white/black into a cut and back out of it
        dp = k.get("dip")
        if dp and abs(f - (k["f"] - 0.5)) < dp["frames"]:
            w = 1 - abs(f - (k["f"] - 0.5)) / dp["frames"]; ex += ease(w) * (5.0 if dp.get("color", "white") == "white" else -9.0)
    scene.view_settings.exposure = ex; scene.view_settings.keyframe_insert("exposure", frame=f)


# metadata for captions (character screen boxes) and sound (footsteps, sparkles, explicit cues)
def char_boxes():
    boxes = []
    for ch in CAST.values():
        pts = []
        for o in ch.bone.values():
            if o.type != "MESH" or o.hide_render: continue
            for v in o.data.vertices:
                p = world_to_camera_view(scene, cam, o.matrix_world @ v.co)
                if 0 < p.z < 60: pts.append((p.x, 1 - p.y))   # ignore cast standing in another location
        if pts:
            x0, y0 = max(0, min(p[0] for p in pts)), max(0, min(p[1] for p in pts))
            x1, y1 = min(1, max(p[0] for p in pts)), min(1, max(p[1] for p in pts))
            if x1 > x0 and y1 > y0: boxes.append([round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)])
    return boxes


meta = {"boxes": [], "cues": [], "shots": [0] + [k["f"] for k in CK if k.get("cut")]}; prev = {}
for f in range(NF):
    scene.frame_set(f); meta["boxes"].append(char_boxes())
for o in bpy.data.objects:
    if ".sparkle." in o.name:
        fr = sorted({int(k.co.x) for fc in lib.fcurves(o) for k in fc.keyframe_points})
        meta["cues"].append({"t": (fr[0] + 2) / FPS, "sfx": "sparkle"})
meta["cues"] += CUES
os.makedirs(os.path.join(VID, "work"), exist_ok=True)
json.dump(meta, open(os.path.join(VID, "work", "meta.json"), "w"))
json.dump({"counters": [dict(c, start_frame=F(c["start"]), end_frame=F(c["end"])) for c in SB.get("counters", [])]},
          open(os.path.join(VID, "work", "counters.json"), "w"))
if os.environ.get("NO_SAVE"):
    print("META ONLY"); sys.exit(0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(VID, "work", os.environ.get("SCENE_NAME", "scene.blend")))
print("SCENE OK", NF, "frames")
