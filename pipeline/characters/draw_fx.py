#!/usr/bin/env python3
"""Flat 2D effect cards (reference: effects are flat cartoon sprites composited into the 3D scene).

usage: python draw_fx.py            writes assets/fx/<name>.png + assets/fx/fx.json (card heights in metres)
"""
import json, math, os, random
from PIL import Image, ImageDraw, ImageFont

INK = (0x24, 0x17, 0x26, 255)
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fx")
S = 4            # supersampling


def canvas(w, h): im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def save(im, name): im.resize((im.width // S, im.height // S), Image.LANCZOS).save(os.path.join(OUT, name + ".png"))


def star(cx, cy, r0, r1, n, rnd, jitter=0.25, rot=0.0):
    pts = []
    for i in range(2 * n):
        r = (r1 if i % 2 == 0 else r0) * (1 + rnd.uniform(-jitter, jitter))
        a = rot + math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def explosion():
    im, d = canvas(600, 600); rnd = random.Random(3); c = 300 * S
    for r0, r1, col, grow in ((150, 290, INK, 0), (140, 270, (0xe8, 0x4a, 0x2a, 255), 0), (95, 190, (0xff, 0x9a, 0x2e, 255), 0), (55, 110, (0xff, 0xe0, 0x6a, 255), 0)):
        d.polygon(star(c, c, r0 * S, r1 * S, 11, random.Random(5), 0.22, 0.1), fill=col)
    d.ellipse([c - 40 * S, c - 40 * S, c + 40 * S, c + 40 * S], fill=(255, 252, 235, 255))
    save(im, "explosion")


def puff(name, body, shade, n=7, seed=1):
    im, d = canvas(500, 400); rnd = random.Random(seed)
    blobs = [(250 + rnd.uniform(-130, 130), 220 + rnd.uniform(-70, 60), rnd.uniform(70, 115)) for _ in range(n)]
    for x, y, r in blobs: d.ellipse([(x - r - 9) * S, (y - r - 9) * S, (x + r + 9) * S, (y + r + 9) * S], fill=INK)
    for x, y, r in blobs: d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=shade)
    for x, y, r in blobs: d.ellipse([(x - r * 0.85 - 6) * S, (y - r * 0.9 - 10) * S, (x + r * 0.75) * S, (y + r * 0.6) * S], fill=body)
    save(im, name)


def fire():
    """Three teardrop tongues (round base, curling tip), ink outline, red/orange/yellow layers."""
    im, d = canvas(400, 560)

    def tongue(cx, base, w, h, lean):
        def half(u):   # half-width at height fraction u (0 = bottom, 1 = tip)
            return w * math.sqrt(max(0.0, 1 - ((u - 0.22) / 0.22) ** 2)) if u < 0.22 else w * ((1 - u) / 0.78) ** 1.4
        us = [i / 60 for i in range(61)]
        right = [(cx + half(u) + lean * u * u * w, base - u * h) for u in us]
        left = [(cx - half(u) + lean * u * u * w, base - u * h) for u in reversed(us)]
        return right + left

    for k, (col, sc) in enumerate(((INK, 1.0), ((0xe8, 0x4a, 0x2a, 255), 0.9), ((0xff, 0x9a, 0x2e, 255), 0.62), ((0xff, 0xe0, 0x6a, 255), 0.36))):
        for cx, h, lean in ((200, 500, 0.3), (115, 330, -0.9), (290, 380, 0.8)):
            if k >= 2 and cx != 200: continue
            pts = tongue(cx, 540 - (1 - sc) * 60, 95 * sc if cx == 200 else 70 * sc, h * sc, lean)
            d.polygon([(x * S, y * S) for x, y in pts], fill=col)
    save(im, "fire")


def badge():
    im, d = canvas(520, 640); c = 260 * S
    for dx in (-1, 1):   # ribbons
        d.polygon([((260 + dx * 40) * S, 330 * S), ((260 + dx * 120) * S, 620 * S), ((260 + dx * 70) * S, 580 * S), ((260 + dx * 30) * S, 630 * S), ((260 + dx * -10) * S, 340 * S)], fill=INK)
        d.polygon([((260 + dx * 40) * S, 340 * S), ((260 + dx * 110) * S, 600 * S), ((260 + dx * 70) * S, 565 * S), ((260 + dx * 32) * S, 610 * S), ((260 + dx * 0) * S, 345 * S)], fill=(0xd2, 0x3a, 0x3a, 255))
    d.polygon(star(c, 250 * S, 205 * S, 240 * S, 24, random.Random(1), 0.0), fill=INK)
    d.polygon(star(c, 250 * S, 195 * S, 228 * S, 24, random.Random(1), 0.0), fill=(0xf2, 0xc2, 0x3a, 255))
    d.ellipse([c - 165 * S, 85 * S, c + 165 * S, 415 * S], fill=INK); d.ellipse([c - 155 * S, 95 * S, c + 155 * S, 405 * S], fill=(0xff, 0xe0, 0x7a, 255))
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", 52 * S)
    except OSError:
        f = ImageFont.load_default()
    for txt, y in (("WORLD", 205), ("RECORD", 290)):
        w = d.textlength(txt, font=f); d.text((c - w / 2, y * S - 31 * S), txt, font=f, fill=INK)
    save(im, "badge")


def main():
    os.makedirs(OUT, exist_ok=True)
    explosion()
    puff("smoke", (0x8e, 0x86, 0x96, 255), (0x5e, 0x56, 0x6a, 255), seed=1)
    puff("smoke_dark", (0x4a, 0x42, 0x50, 255), (0x2e, 0x28, 0x34, 255), n=8, seed=2)
    puff("snowburst", (0xff, 0xff, 0xff, 255), (0xc8, 0xd2, 0xf0, 255), n=9, seed=4)
    badge()
    fire()
    # height in metres each card gets when placed at scale 1
    json.dump({"explosion": 6.0, "smoke": 5.0, "snowburst": 4.0, "badge": 1.0, "fire": 1.6, "smoke_dark": 5.0}, open(os.path.join(OUT, "fx.json"), "w"), indent=1)
    print("fx ->", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
