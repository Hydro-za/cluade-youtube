#!/usr/bin/env python3
"""Draws a cast of characters from short specs, in the same style and rig format as draw_prospector.py.

usage: python draw_cast.py <name> [<name> ...]      (names from SPECS below; writes assets/characters/<name>/)

Same build rules as the prospector (reports/characters.md): 3.5 head heights, bean torso, stroke limbs with dot hands,
thick-thin plum ink, white faces, no blush. Each spec sets clothes, headwear/hair and expressions.
"""
import json, math, os, sys
from PIL import Image, ImageDraw
import draw_prospector as dp
from draw_prospector import Part, blob, thick, shaded, mix, mul, INK, U, HH, CX, CY, CHIN, TORSO_TOP, TORSO_BOT, K, DOWN

SKIN = (0xfb, 0xf8, 0xf4)
SH_WHITE = (0.92, 0.90, 0.96)
SH_CLOTH = (0.64, 0.66, 0.74)
MOUTH = (0x5a, 0x1e, 0x28)

SPECS = {
    # 1970s flight attendant: navy uniform, white collar, red scarf, small cap, dark bun
    "vesna": dict(body=(0x2d, 0x52, 0xa8), legs=(0xe9, 0xcf, 0xb8), shoes=(0x1d, 0x22, 0x3a), hair=(0x4a, 0x2e, 0x22),
                  head="cap_bun", cap=(0x1f, 0x36, 0x6e), torso="uniform", skirt=True,
                  exprs=("neutral", "smile", "shock", "pained", "blink", "talk")),
    "passenger_m": dict(body=(0x8a, 0x5c, 0x3c), legs=(0x4a, 0x40, 0x3a), shoes=INK, hair=(0x3a, 0x2a, 0x22),
                        head="side_part", torso="suit", tie=(0xc0, 0x40, 0x3a), exprs=("neutral", "smile", "blink", "shock")),
    "passenger_f": dict(body=(0x3f, 0x9a, 0x7a), legs=(0xe9, 0xcf, 0xb8), shoes=(0x6a, 0x3a, 0x2a), hair=(0xc8, 0x8a, 0x3a),
                        head="bob", torso="dress", skirt=True, exprs=("neutral", "smile", "blink", "shock")),
    "villager": dict(body=(0x7a, 0x52, 0x34), legs=(0x3e, 0x3a, 0x40), shoes=INK, hair=(0x8a, 0x86, 0x80),
                     head="fur_hat", hat=(0x5a, 0x3e, 0x2a), torso="coat", scarf=(0xb8, 0x3a, 0x34), beard=True,
                     exprs=("neutral", "shock", "talk", "blink")),
}


BLINKABLE = ("neutral", "shock", "talk")     # smile/pained eyes are already shut; these get _half and _shut heads


def face(P, s, expr, lid=0.0):
    ex, ey, by, my, mx = 13 * U, CY, CY - 18 * U, CY + 21 * U, CX + 4 * U
    for side in (-1, 1):
        x = CX + 4 * U + side * ex
        if lid >= 1 or expr == "blink":
            P.line([(x - 7 * U, ey), (x + 7 * U, ey)], 3.8 * U, INK)
        elif lid > 0:                   # half-closed in-between: lower half of the eye under a lid line
            r = 9 * U if expr == "shock" else 6 * U
            P.d.pieslice([P.p(x - r, ey - r), P.p(x + r, ey + r)], 0, 180, fill=INK)
            P.line([(x - r - 2 * U, ey), (x + r + 2 * U, ey)], 3.8 * U, INK)
        elif expr == "blink":
            P.line([(x - 7 * U, ey), (x + 7 * U, ey)], 3.8 * U, INK)
        elif expr == "shock":           # white circles almost touching, small pupils
            x = CX + 4 * U + side * 12 * U
            P.ell(x, ey, 12 * U, 12 * U, INK); P.ell(x, ey, 10 * U, 10 * U, (255, 255, 255)); P.ell(x, ey, 3 * U, 3 * U, INK)
        elif expr == "pained":          # squeezed > <
            P.line([(x - side * 7 * U, ey - 5 * U), (x + side * 5 * U, ey), (x - side * 7 * U, ey + 5 * U)], 3.8 * U, INK)
        elif expr == "smile":           # happy arcs
            P.arc(x, ey + 3 * U, 8 * U, 6 * U, 200, 340, 3.8 * U, INK)
        else:                           # neutral / talk: dot ovals (lidded for the deadpan villager)
            if s.get("beard"):
                P.d.pieslice([P.p(x - 7 * U, ey - 6 * U), P.p(x + 7 * U, ey + 6 * U)], 0, 180, fill=INK)
                P.line([(x - 9 * U, ey), (x + 9 * U, ey - 0.6 * U)], 3.8 * U, INK)
            else:
                P.ell(x, ey, 3.8 * U, 5.5 * U, INK)
        if s.get("lashes") and expr not in ("shock", "pained") and not lid:
            P.line([(x + side * 6 * U, ey - 3 * U), (x + side * 10 * U, ey - 7 * U)], 2.5 * U, INK)
        bo = {"shock": -8 * U, "pained": 3 * U}.get(expr, 0)
        tilt = {"pained": (-3, 2), "shock": (0, 0)}.get(expr, (0, -1))
        P.taper((x - side * 8 * U, by + bo + tilt[0] * U), (x + side * 9 * U, by + bo + tilt[1] * U), 5 * U, 2.5 * U, INK)
    if s.get("beard"):                  # thick grey moustache (two tapered commas)
        for side in (-1, 1):
            P.taper((mx + side * 1.5 * U, my - 8 * U), (mx + side * 16 * U, my - 3 * U), 7 * U, 2.5 * U, mix(s["hair"], INK, 0.25))
    if expr == "talk":
        P.d.chord([P.p(mx - 11 * U, my - 5 * U), P.p(mx + 11 * U, my + 7 * U)], 0, 180, fill=MOUTH)
        P.line([(mx - 11 * U, my + 1 * U), (mx + 11 * U, my + 1 * U)], 3 * U, INK)
    elif expr == "shock":
        P.ell(mx, my + 4 * U, 9 * U, 11 * U, INK); P.ell(mx, my + 4 * U, 7 * U, 9 * U, MOUTH)
    elif expr == "pained":
        P.poly([(mx - 12 * U, my - 3 * U), (mx + 12 * U, my - 3 * U), (mx + 12 * U, my + 5 * U), (mx - 12 * U, my + 5 * U)], INK)
        P.poly([(mx - 10.5 * U, my - 1.5 * U), (mx + 10.5 * U, my - 1.5 * U), (mx + 10.5 * U, my + 3.5 * U), (mx - 10.5 * U, my + 3.5 * U)], (255, 255, 255))
        for k in (-5, 0, 5): P.line([(mx + k * U, my - 1.5 * U), (mx + k * U, my + 3.5 * U)], 1.2 * U, INK)
    elif expr == "smile":
        P.arc(mx, my - 3 * U, 10 * U, 5 * U, 20, 160, 4 * U, INK)
    else:
        P.line([(mx - 5.5 * U, my + 0.4 * U), (mx + 5.5 * U, my - 0.4 * U)], 4 * U, INK)


def head(s, expr, lid=0.0):
    P = Part(CX - 160, CY - 190, CX + 160, CY + 160)
    args = dict(cx=CX, cy=CY, a=118, b=111, n_top=1.75, n_bot=2.3, egg=-0.12, asym=0.04, rot=math.radians(-3))
    kind = s["head"]
    if kind == "cap_bun":               # bun behind the head
        P.ell(CX + 70, CY - 95, 48, 44, INK); P.ell(CX + 70, CY - 95, 41, 37, s["hair"])
    if kind == "bob":                   # hair mass behind the face, down to the jaw
        P.poly(blob(CX, CY + 5, 132, 122, 1.9, 2.4, -0.05, 0, 0, grow=thick(5 * U)), INK)
        P.poly(blob(CX, CY + 5, 132, 122, 1.9, 2.4, -0.05, 0, 0), s["hair"])
    P.poly(blob(**args, grow=thick(5 * U)), INK)
    shaded(P, blob(**args), SKIN, SH_WHITE, 115, 0.30, 0.09)
    top = CY - 111
    if kind in ("cap_bun", "side_part", "bob"):     # hair cap over the crown, fringe line
        cap = [(CX + 118 * math.cos(t), CY - 8 + 106 * math.sin(t)) for t in [math.pi + i * math.pi / 30 for i in range(31)]]
        fringe = [(CX + 100, CY - 52), (CX + 40, CY - 70), (CX - 20, CY - 58), (CX - 100, CY - 50)]
        P.poly(cap + fringe, INK)
        P.poly([(x * 0.96 + CX * 0.04, y * 0.96 + CY * 0.04 + 3) for x, y in cap + fringe], s["hair"])
    if kind == "cap_bun":               # small pillbox cap tilted on top
        P.poly([(CX - 62, top + 18), (CX - 56, top - 28), (CX + 40, top - 34), (CX + 52, top + 10)], INK)
        P.poly([(CX - 54, top + 12), (CX - 50, top - 21), (CX + 36, top - 27), (CX + 45, top + 5)], s["cap"])
        P.line([(CX - 52, top + 2), (CX + 46, top - 6)], 5, (0xd2, 0x3a, 0x3a))
    if kind == "fur_hat":               # ushanka: fur crown and ear flaps
        for side in (-1, 1):
            P.ell(CX + side * 112, CY - 10, 34, 58, INK); P.ell(CX + side * 112, CY - 10, 28, 52, s["hat"])
        P.ell(CX, top + 10, 140, 70, INK); P.ell(CX, top + 8, 133, 63, s["hat"])
        P.ell(CX, top + 52, 142, 26, INK); P.ell(CX, top + 50, 136, 20, mix(s["hat"], (255, 255, 255), 0.25))
    face(P, s, expr, lid)
    return P


def torso(s):
    a, b = 98, (TORSO_BOT - TORSO_TOP) / 2; cy = TORSO_TOP + b
    P = Part(CX - 140, TORSO_TOP - 30, CX + 140, TORSO_BOT + 40)
    args = dict(cx=CX, cy=cy, a=a, b=b, n_top=2.2, n_bot=2.6, egg=0.18 if s.get("skirt") else 0.12)
    P.poly(blob(**args, grow=thick(5 * U)), INK)
    shaded(P, blob(**args), s["body"], SH_CLOTH, a, 0.55, 0.18)
    mask = Image.new("L", P.im.size, 0); ImageDraw.Draw(mask).polygon([P.p(*q) for q in blob(**args, grow=-3)], fill=255)
    over = Image.new("RGBA", P.im.size, (0, 0, 0, 0)); O = Part(CX - 140, TORSO_TOP - 30, CX + 140, TORSO_BOT + 40); O.im = over; O.d = ImageDraw.Draw(over)
    TT = CHIN - 5                      # details start below the chin (the head covers the bean's top)
    t = s["torso"]
    if t == "uniform":                  # white collar V, red scarf knot, belt, two buttons
        O.poly([(CX - 52, TT + 10), (CX, TT + 70), (CX + 52, TT + 10)], (250, 250, 246))
        O.poly([(CX - 18, TT + 24), (CX + 18, TT + 24), (CX + 6, TT + 60), (CX - 6, TT + 60)], (0xd2, 0x3a, 0x3a))
        O.line([(CX - 100, cy + 50), (CX + 100, cy + 50)], 3 * U, mix(s["body"], INK, 0.5))
        for i in range(2): O.ell(CX + 3, TT + 110 + i * 40, 2.4 * U, 2.4 * U, (0xe8, 0xc4, 0x5a))
    elif t == "suit":                   # lapels, shirt and tie
        O.poly([(CX - 40, TT + 5), (CX, TT + 120), (CX + 40, TT + 5)], (245, 243, 236))
        O.poly([(CX - 8, TT + 20), (CX + 8, TT + 20), (CX + 12, TT + 110), (CX, TT + 125), (CX - 12, TT + 110)], s["tie"])
        for side in (-1, 1): O.line([(CX + side * 40, TT + 5), (CX + side * 6, TT + 135)], 2 * U, mix(s["body"], INK, 0.55))
    elif t == "dress":                  # neckline and a belt
        O.ell(CX, TT + 10, 40, 22, SKIN)
        O.line([(CX - 100, cy + 10), (CX + 100, cy + 10)], 4 * U, mix(s["body"], (255, 255, 255), 0.5))
    elif t == "coat":                   # toggles and a thick scarf
        O.poly([(CX - 80, TT + 5), (CX + 80, TT + 5), (CX + 70, TT + 45), (CX - 70, TT + 45)], s["scarf"])
        O.poly([(CX + 30, TT + 40), (CX + 58, TT + 40), (CX + 52, TT + 130), (CX + 32, TT + 130)], s["scarf"])
        for i in range(3): O.line([(CX - 14, TT + 90 + i * 50), (CX + 14, TT + 90 + i * 50)], 3.5 * U, (0xe8, 0xd8, 0xb0))
    P.im.paste(Image.alpha_composite(P.im, over), (0, 0), mask)
    return P


def limb(s, kind, side):
    if kind == "arm":
        sx, sy = CX + side * 0.85 * 98, CHIN + 0.12 * HH
        pts = [(sx, sy), (CX + side * (1.12 * 98 + 4 * U), CHIN + 0.6 * HH), (CX + side * (1.12 * 98 + 7 * U), CHIN + 1.04 * HH)]
        P = Part(sx - 70, sy - 20, sx + 70, CHIN + 1.04 * HH + 40)
        P.line(pts, 5.2 * U, INK); P.ell(*pts[-1], 5.5 * U, 5.5 * U, INK)
        return P, (sx, sy), pts[-1]
    # leg = thigh (hip -> knee) + shin (knee -> foot): two parts so the knee can bend
    hx, hy = CX + side * 15 * U, TORSO_BOT - 0.12 * HH
    fx = CX + side * 22 * U; kx, ky = (hx + fx) / 2, (hy + 975) / 2
    T = Part(hx - 70, hy - 20, hx + 70, ky + 30)
    T.line([(hx, hy), (kx, ky)], 5.8 * U, INK); T.ell(kx, ky, 2.9 * U, 2.9 * U, INK)
    S = Part(kx - 70, ky - 20, kx + 90, 1000)
    S.line([(kx, ky), (fx, 975 - 4 * U)], 5.8 * U, INK); S.ell(kx, ky, 2.9 * U, 2.9 * U, INK)
    S.line([(fx, 975 - 4 * U), (fx + side * 14 * U, 975 - 3 * U)], 7.5 * U, s["shoes"])
    return (T, S), (hx, hy), (kx, ky)


def draw(name):
    s = SPECS[name]; out = os.path.join(dp_root(), "assets", "characters", name); os.makedirs(out, exist_ok=True)
    rig = {"name": name, "units_per_m": 600.0, "px_per_unit": K / DOWN, "sole": [CX, 975], "parts": {}}

    def add(pn, P, pivot, z, extra=None):
        P.save(os.path.join(out, pn + ".png"))
        e = {"file": pn + ".png", "box": [P.x0, P.y0, P.x0 + P.im.width / K, P.y0 + P.im.height / K], "pivot": list(pivot), "z": z}
        if extra: e.update(extra)
        rig["parts"][pn] = e

    for side, nm in ((-1, "R"), (1, "L")):
        (T, S_), piv, knee = limb(s, "leg", side); add("leg_" + nm, T, piv, 0); add("shin_" + nm, S_, knee, 0)
        P, piv, end = limb(s, "arm", side); add("arm_" + nm, P, piv, 1 if side < 0 else 4, {"hand": list(end)})
    add("torso", torso(s), (CX, TORSO_BOT - 0.12 * HH), 2)
    for e in s["exprs"]:
        add("head_" + e, head(s, e), (CX, CHIN), 3)
        if e in BLINKABLE:
            add(f"head_{e}_half", head(s, e, 0.5), (CX, CHIN), 3); add(f"head_{e}_shut", head(s, e, 1.0), (CX, CHIN), 3)
    json.dump(rig, open(os.path.join(out, "rig.json"), "w"), indent=1)
    sheet = Image.new("RGBA", (600 * 2 * (1 + len(s["exprs"])) // 2, 1000 * 2 // 1), (200, 190, 210, 255))
    for pn, e in sorted(rig["parts"].items(), key=lambda kv: kv[1]["z"]):
        if pn.startswith("head_") and pn != "head_neutral": continue
        sheet.alpha_composite(Image.open(os.path.join(out, e["file"])), (int(e["box"][0] * 2), int(e["box"][1] * 2)))
    for i, ex in enumerate(s["exprs"][1:]):
        e = rig["parts"]["head_" + ex]; im = Image.open(os.path.join(out, e["file"]))
        sheet.alpha_composite(im, (1200 + (i % 2) * im.width, 60 + (i // 2) * (im.height + 20)))
    sheet.convert("RGB").save(os.path.join(out, "preview.png"))
    print("drew", name, "->", out)


def dp_root(): return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


if __name__ == "__main__":
    for n in sys.argv[1:] or SPECS: draw(n)
