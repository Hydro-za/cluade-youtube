#!/usr/bin/env python3
"""Draws the test character "prospector" as separate PNG parts + rig.json for the Blender rig.

usage: python draw_prospector.py out_dir

Follows refs/.../reports/characters.md: 600x1000 design units, soles at y=975, adult build 3.5 head heights,
bean torso, single-stroke limbs with dot hands, thick-thin plum ink #241726, lidded deadpan face, no blush,
soft crescent shading. An owner-supplied character replaces this script with the same part names and rig.json.
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFilter

K = 6            # pixels per design unit while drawing (supersampled)
DOWN = 3         # downsample factor -> 2 px per design unit in the saved PNGs
INK = (0x24, 0x17, 0x26)
U = 2.36         # 1 % of head width
W, HH = 236, 222
CX, CY = 300, 309                      # head centre
CHIN = CY + 111
TORSO_TOP, TORSO_BOT = CHIN - 0.25 * HH, CHIN + 1.10 * HH
SKIN = (0xfb, 0xf8, 0xf4)              # pale "townsfolk white" head (CLAUDE.md: white faces)
SH_WHITE = (0.92, 0.90, 0.96)
SHIRT = (0xc8, 0x4a, 0x3c)             # red flannel
SH_CLOTH = (0.64, 0.66, 0.74)
PANTS = (0x3b, 0x5b, 0x9a)
HAT = (0x8a, 0x5c, 0x36)
SACK = (0xd2, 0xb0, 0x74)
LIGHT = math.radians(135)              # key light from upper left (canvas angle, y down)


def mix(a, b, t): return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))
def mul(c, m): return tuple(int(round(x * y)) for x, y in zip(c, m))


class Part:
    """A transparent canvas covering design-space box (x0, y0, x1, y1)."""
    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0 = x0, y0
        self.im = Image.new("RGBA", (int((x1 - x0) * K), int((y1 - y0) * K)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y): return ((x - self.x0) * K, (y - self.y0) * K)

    def poly(self, pts, fill): self.d.polygon([self.p(*q) for q in pts], fill=fill)

    def ell(self, x, y, rx, ry, fill):
        a, b = self.p(x - rx, y - ry), self.p(x + rx, y + ry); self.d.ellipse([a, b], fill=fill)

    def line(self, pts, w, fill):
        self.d.line([self.p(*q) for q in pts], fill=fill, width=max(1, int(w * K)), joint="curve")
        for q in (pts[0], pts[-1]): self.ell(*q, w / 2, w / 2, fill)

    def taper(self, a, b, w0, w1, fill, n=12):
        """Tapered stroke from a (width w0) to b (width w1)."""
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
        left = [(a[0] + dx * t + nx * (w0 + (w1 - w0) * t) / 2, a[1] + dy * t + ny * (w0 + (w1 - w0) * t) / 2) for t in [i / n for i in range(n + 1)]]
        right = [(a[0] + dx * t - nx * (w0 + (w1 - w0) * t) / 2, a[1] + dy * t - ny * (w0 + (w1 - w0) * t) / 2) for t in [i / n for i in range(n + 1)]]
        self.poly(left + right[::-1], fill); self.ell(*a, w0 / 2, w0 / 2, fill); self.ell(*b, w1 / 2, w1 / 2, fill)

    def arc(self, cx, cy, rx, ry, a0, a1, w, fill, n=24):
        pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.line(pts, w, fill)

    def save(self, path):
        im = self.im.resize((self.im.width // DOWN, self.im.height // DOWN), Image.LANCZOS)
        im.save(path)


def blob(cx, cy, a, b, n_top, n_bot, egg=0.0, asym=0.0, rot=0.0, grow=0.0, steps=180):
    """Superellipse bean (reports/characters.md 2.2). grow(theta) adds outline width outward."""
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        n = n_top if s < 0 else n_bot
        x = a * math.copysign(abs(c) ** (2 / n), c)
        y = b * math.copysign(abs(s) ** (2 / n), s)
        x *= 1 + egg * (y / b) + asym * (x / a > 0) * 0.5
        r = math.hypot(x, y); g = grow(t) if callable(grow) else grow
        if r: x, y = x * (r + g) / r, y * (r + g) / r
        cr, sr = math.cos(rot), math.sin(rot)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def thick(w0):
    """Thick-thin outline: thick side away from the light, toward the ground."""
    th = math.atan2(-math.sin(LIGHT) + 0.8, -math.cos(LIGHT))
    return lambda t: w0 * (1 + 0.45 * math.cos(t - th))


def shaded(part, shape_pts, base, sh_mul, R, shift, blur):
    """Fill with a soft crescent shadow on the side away from the light (reports/characters.md 2.8)."""
    mask = Image.new("L", part.im.size, 0); ImageDraw.Draw(mask).polygon([part.p(*q) for q in shape_pts], fill=255)
    layer = Image.new("RGBA", part.im.size, mul(base, sh_mul) + (255,))
    lit = Image.new("L", part.im.size, 0)
    dx, dy = math.cos(LIGHT) * shift * R * K, -math.sin(LIGHT) * shift * R * K
    ImageDraw.Draw(lit).polygon([(x + dx, y + dy) for x, y in [part.p(*q) for q in shape_pts]], fill=255)
    lit = lit.filter(ImageFilter.GaussianBlur(blur * R * K))
    layer.paste(Image.new("RGBA", part.im.size, base + (255,)), (0, 0), lit)
    part.im.paste(layer, (0, 0), mask)


def head(expr):
    P = Part(CX - 150, CY - 175, CX + 150, CY + 150)
    args = dict(cx=CX, cy=CY, a=118, b=111, n_top=1.75, n_bot=2.3, egg=-0.12, asym=0.04, rot=math.radians(-3))
    P.poly(blob(**args, grow=thick(5 * U)), INK)
    shaded(P, blob(**args), SKIN, SH_WHITE, 115, 0.30, 0.09)
    # slouch hat: crown + brim, drawn over the head; brows drop under a brim
    hy = CY - 0.42 * HH
    crown = [(CX - 70, hy + 6), (CX - 62, hy - 62), (CX - 20, hy - 78), (CX + 25, hy - 74), (CX + 64, hy - 58), (CX + 72, hy + 6)]
    P.poly(crown, INK); P.poly([(x * 0.93 + CX * 0.07, y * 0.93 + hy * 0.07 + 2) for x, y in crown], HAT)
    P.ell(CX - 6, hy + 4, 140, 22, INK); P.ell(CX - 6, hy + 2, 132, 15, mul(HAT, (0.9, 0.9, 0.9)))
    P.line([(CX - 66, hy - 10), (CX + 68, hy - 10)], 7, mul(HAT, (0.55, 0.5, 0.5)))      # band
    ex, ey, by, my = 13 * U, CY, CY - 17 * U, CY + 20 * U
    for side in (-1, 1):
        x = CX + 4 * U + side * ex
        if expr == "blink":
            P.line([(x - 7 * U, ey), (x + 7 * U, ey)], 3.8 * U, INK)
        else:   # lidded half-disc under a lid line
            P.d.pieslice([P.p(x - 7 * U, ey - 6 * U), P.p(x + 7 * U, ey + 6 * U)], 0, 180, fill=INK)
            P.line([(x - 9 * U, ey), (x + 9 * U, ey - 0.6 * U)], 3.8 * U, INK)
        raise_ = -4 * U if (expr == "smirk" and side == 1) else 0
        inner, outer = (x - side * 8 * U, by + raise_), (x + side * 9 * U, by - 1 * U + raise_)
        P.taper(inner, outer, 5 * U, 2.5 * U, INK)
    # moustache: two tapered commas
    for side in (-1, 1):
        P.taper((CX + 4 * U + side * 1.5 * U, my - 8 * U), (CX + 4 * U + side * 14 * U, my - 5 * U), 4.5 * U, 1.5 * U, (0x5a, 0x3b, 0x2a))
    mx = CX + 4 * U
    if expr == "talk":
        P.d.chord([P.p(mx - 11 * U, my - 5 * U), P.p(mx + 11 * U, my + 7 * U)], 0, 180, fill=(0x5a, 0x1e, 0x28))
        P.arc(mx, my + 1 * U, 11 * U, 6 * U, 0, 180, 3 * U, INK)
        P.line([(mx - 11 * U, my + 1 * U), (mx + 11 * U, my + 1 * U)], 3 * U, INK)
    elif expr == "smirk":
        P.arc(mx + 3 * U, my - 4 * U, 9 * U, 5 * U, 20, 150, 4 * U, INK)
    else:
        P.line([(mx - 5.5 * U, my + 0.4 * U), (mx + 5.5 * U, my - 0.4 * U)], 4 * U, INK)
    return P


def torso():
    a, b = 98, (TORSO_BOT - TORSO_TOP) / 2; cy = TORSO_TOP + b
    P = Part(CX - 135, TORSO_TOP - 30, CX + 135, TORSO_BOT + 30)
    args = dict(cx=CX, cy=cy, a=a, b=b, n_top=2.2, n_bot=2.6, egg=0.12)
    P.poly(blob(**args, grow=thick(5 * U)), INK)
    shaded(P, blob(**args), SHIRT, SH_CLOTH, a, 0.55, 0.18)
    # flannel check: soft dark bands, clipped to the bean
    mask = Image.new("L", P.im.size, 0); ImageDraw.Draw(mask).polygon([P.p(*q) for q in blob(**args, grow=-3)], fill=255)
    check = Image.new("RGBA", P.im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(check)
    for k in range(-6, 7):
        x = CX + k * 26; cd.line([P.p(x, TORSO_TOP - 30), P.p(x, TORSO_BOT + 30)], fill=(70, 10, 20, 70), width=int(5 * K))
        y = cy + k * 26; cd.line([P.p(CX - 135, y), P.p(CX + 135, y)], fill=(70, 10, 20, 55), width=int(5 * K))
    P.im.paste(Image.alpha_composite(P.im, check), (0, 0), mask)
    for side in (-1, 1):   # suspenders
        P.line([(CX + side * 48, TORSO_TOP + 18), (CX + side * 40, TORSO_BOT - 22)], 5.5 * U, (0x4a, 0x34, 0x26))
    for i in range(3):    # buttons
        P.ell(CX + 3, TORSO_TOP + 70 + i * 44, 2.4 * U, 2.4 * U, INK)
    return P


def limb(kind, side):
    """Single stroke with a dot hand / short foot. Drawn hanging from its pivot at (0, 0)."""
    if kind == "arm":
        sx, sy = CX + side * 0.85 * 98, CHIN + 0.12 * HH
        pts = [(sx, sy), (CX + side * (1.12 * 98 + 4 * U), CHIN + 0.6 * HH), (CX + side * (1.12 * 98 + 7 * U), CHIN + 1.04 * HH)]
        P = Part(sx - 70, sy - 20, sx + 70, CHIN + 1.04 * HH + 40)
        P.line(pts, 5.2 * U, mix(SHIRT, INK, 0.5)); P.ell(*pts[-1], 5.5 * U, 5.5 * U, INK)
        return P, (sx, sy), pts[-1]
    hx, hy = CX + side * 15 * U, TORSO_BOT - 0.12 * HH
    fx = CX + side * 22 * U
    P = Part(hx - 70, hy - 20, hx + 70, 1000)
    P.line([(hx, hy), (fx, 975 - 4 * U)], 5.8 * U, mix(PANTS, INK, 0.55))
    P.line([(fx, 975 - 4 * U), (fx + side * 16 * U, 975 - 3 * U)], 7.5 * U, INK)
    return P, (hx, hy), (fx, 975)


def sack():
    P = Part(0, 0, 170, 190)
    pts = [(85, 40), (40, 60), (18, 120), (30, 170), (85, 182), (140, 170), (152, 120), (130, 60)]
    P.poly([(x + (x - 85) * 0.06, y + (y - 115) * 0.05) for x, y in pts], INK)
    P.poly(pts, SACK)
    P.poly([(85, 40), (70, 20), (100, 20)], INK); P.line([(60, 52), (110, 52)], 6, INK)   # tie
    P.line([(55, 110), (75, 150)], 3, mix(SACK, INK, 0.4)); P.line([(115, 100), (105, 140)], 3, mix(SACK, INK, 0.4))
    return P, (85, 22)


def gem():
    P = Part(0, 0, 40, 40)
    P.poly([(20, 2), (38, 16), (20, 38), (2, 16)], INK)
    P.poly([(20, 6), (34, 16), (20, 33), (6, 16)], (0x9f, 0xe6, 0xff))
    P.poly([(20, 6), (34, 16), (20, 16)], (0xe8, 0xfa, 0xff))
    return P, (20, 20)


def sparkle():
    P = Part(0, 0, 60, 60)
    P.poly([(30, 0), (35, 25), (60, 30), (35, 35), (30, 60), (25, 35), (0, 30), (25, 25)], (255, 250, 220))
    return P, (30, 30)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "assets/characters/prospector"
    os.makedirs(out, exist_ok=True)
    rig = {"name": "prospector", "units_per_m": 600.0, "px_per_unit": K / DOWN, "sole": [CX, 975], "parts": {}}

    def add(name, P, pivot, z, parent=None, extra=None):
        P.save(os.path.join(out, name + ".png"))
        e = {"file": name + ".png", "box": [P.x0, P.y0, P.x0 + P.im.width / K, P.y0 + P.im.height / K], "pivot": list(pivot), "z": z}
        if parent: e["parent"] = parent
        if extra: e.update(extra)
        rig["parts"][name] = e

    for side, nm in ((-1, "R"), (1, "L")):        # character's right is screen left
        P, piv, end = limb("leg", side); add("leg_" + nm, P, piv, 0)
        P, piv, end = limb("arm", side); add("arm_" + nm, P, piv, 1 if side < 0 else 4, extra={"hand": list(end)})
    add("torso", torso(), (CX, TORSO_BOT - 0.12 * HH), 2)
    for expr in ("neutral", "talk", "smirk", "blink"):
        add("head_" + expr, head(expr), (CX, CHIN), 3)
    P, piv = sack(); add("sack", P, piv, 5, extra={"prop": True})
    P, piv = gem(); add("gem", P, piv, 6, extra={"prop": True})
    P, piv = sparkle(); add("sparkle", P, piv, 7, extra={"prop": True, "emissive": True})
    json.dump(rig, open(os.path.join(out, "rig.json"), "w"), indent=1)

    # preview: all body parts composited at rest, for review
    prev = Image.new("RGBA", (600 * 2, 1000 * 2), (200, 190, 210, 255))
    for name, e in sorted(rig["parts"].items(), key=lambda kv: kv[1]["z"]):
        if e.get("prop") or (name.startswith("head_") and name != "head_neutral"): continue
        im = Image.open(os.path.join(out, e["file"])); prev.alpha_composite(im, (int(e["box"][0] * 2), int(e["box"][1] * 2)))
    prev.convert("RGB").save(os.path.join(out, "preview.png"))
    print("wrote", len(rig["parts"]), "parts to", out)


if __name__ == "__main__":
    main()
