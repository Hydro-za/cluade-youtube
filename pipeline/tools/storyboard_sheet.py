#!/usr/bin/env python3
"""Storyboard sheet: every shot as one row of start / middle / end frames, labelled with its time and narration.

usage: python storyboard_sheet.py <vid> <frames_dir>      (frames_dir holds ####.png for frames from shot_frames())
writes <vid>/work/storyboard.jpg (graded like the final) and <vid>/work/shotlist.md
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

TW, TH, PAD, TXT = 240, 427, 8, 360


def shot_frames(cuts, n):
    """Three frames per shot (just after the cut, middle, just before the next cut)."""
    ends = cuts[1:] + [n]
    return [sorted({min(a + 3, b - 1), (a + b) // 2, max(a, b - 4)}) for a, b in zip(cuts, ends)]


def main():
    vid, fr = sys.argv[1], sys.argv[2]; work = os.path.join(vid, "work")
    T = json.load(open(os.path.join(work, "words.json"), encoding="utf-8")); n, fps = T["frames"], T["fps"]
    cuts = json.load(open(os.path.join(work, "meta.json")))["shots"]
    shots = shot_frames(cuts, n); ends = cuts[1:] + [n]
    try: font = ImageFont.truetype("arialbd.ttf", 22); small = ImageFont.truetype("arial.ttf", 19)
    except OSError: font = small = ImageFont.load_default()
    cols = 2; rows = (len(shots) + cols - 1) // cols; cw = 3 * (TW + PAD) + TXT
    sheet = Image.new("RGB", (cols * cw + PAD, rows * (TH + PAD) + PAD), (24, 22, 28)); d = ImageDraw.Draw(sheet)
    md = ["| # | time | narration | frames |", "|---|---|---|---|"]
    for k, (fs, a, b) in enumerate(zip(shots, cuts, ends)):
        x0, y0 = PAD + (k % cols) * cw, PAD + (k // cols) * (TH + PAD)
        for j, f in enumerate(fs):
            p = os.path.join(fr, f"{f:04d}.png")
            im = Image.open(p).convert("RGB") if os.path.exists(p) else Image.new("RGB", (TW, TH), (80, 0, 0))
            im = ImageEnhance.Color(ImageOps.fit(im, (TW, TH))).enhance(1.15)     # rough stand-in for the final grade
            sheet.paste(im, (x0 + j * (TW + PAD), y0))
        said = " ".join(w["text"] for w in T["words"] if a <= round(w["start"] * fps) < b)
        tx = x0 + 3 * (TW + PAD); d.text((tx, y0 + 4), f"SHOT {k + 1}   {a / fps:4.1f}-{b / fps:4.1f}s", fill=(255, 210, 63), font=font)
        line, yy = "", y0 + 40
        for w in said.split():                                                  # wrap the narration
            if d.textlength(line + " " + w, font=small) > TXT - 16: d.text((tx, yy), line, fill="white", font=small); yy += 24; line = w
            else: line = (line + " " + w).strip()
        d.text((tx, yy), line, fill="white", font=small)
        md.append(f"| {k + 1} | {a / fps:.1f}-{b / fps:.1f}s | {said} | {', '.join(map(str, fs))} |")
    sheet.save(os.path.join(work, "storyboard.jpg"), quality=88)
    open(os.path.join(work, "shotlist.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(shots)} shots -> {os.path.join(work, 'storyboard.jpg')}")


if __name__ == "__main__":
    main()
