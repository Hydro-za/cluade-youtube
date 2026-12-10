#!/usr/bin/env python3
"""Phrase captions as an ASS subtitle file, burned in by ffmpeg at encode time.

usage: python captions.py work_dir [--emphasis word1,word2] [--font "Arial Black"] [--words]

Reads work/words.json (timing.py) and work/meta.json (per-frame character screen boxes from the scene script).
- Short readable phrases (owner's choice, 2026-12-09): split at punctuation, at most 4 words / 22 letters, no
  one-word orphans; each phrase appears on its first word's frame and fades in/out (90 ms).
- White bold text, dark outline. Numbers, words of 7+ letters and --emphasis words are yellow.
- Placement: the first of the bands (70 %, 28 %, 50 % of frame height) that no character box overlaps while the
  phrase is up, so captions stay off faces. --words gives the old one-word-at-a-time style.
Also writes work/caption_cues.json (phrase onsets in seconds), which qa.py checks against the picture.
"""
import argparse, json, os, re

W, H = 1080, 1920
BANDS = (0.70, 0.28, 0.50)
HALF = 0.045          # half the height of one caption line, as a fraction of H


def ts(t):
    cs = int(round(t * 100)); return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def free_band(boxes_by_frame, f0, f1, half):
    for y in BANDS:
        if all(not (b[1] < y + half and b[3] > y - half and b[0] < 0.85 and b[2] > 0.15)
               for f in range(f0, f1 + 1) for b in boxes_by_frame[min(f, len(boxes_by_frame) - 1)]):
            return y
    return BANDS[0]


def phrases(words, max_words=4, max_chars=22):
    """Groups of word indices: break after , . ? ! ; or when the phrase is full; merge a lone trailing word back."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        text = " ".join(words[j]["text"] for j in cur)
        if re.search(r"[,.?!;:]$", w["text"]) or len(cur) >= max_words or len(text) >= max_chars:
            out.append(cur); cur = []
    if cur: out.append(cur)
    merged = []
    for g in out:
        if merged and len(g) == 1 and not re.search(r"[,.?!;:]$", words[merged[-1][-1]]["text"]) and \
                len(" ".join(words[j]["text"] for j in merged[-1] + g)) <= max_chars + 6:
            merged[-1] += g
        else:
            merged.append(g)
    assert [j for g in merged for j in g] == list(range(len(words)))   # self-check: every word once, in order
    return merged


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--emphasis", default="")
    ap.add_argument("--font", default="Arial Black"); ap.add_argument("--words", action="store_true")
    ap.add_argument("--storyboard", help="storyboard.json: its \"counters\" become on-screen number graphics"); a = ap.parse_args()
    T = json.load(open(os.path.join(a.work, "words.json"), encoding="utf-8")); fps = T["fps"]; words = T["words"]
    meta_p = os.path.join(a.work, "meta.json")
    boxes = json.load(open(meta_p))["boxes"] if os.path.exists(meta_p) else [[]] * T["frames"]
    emph = {e.strip().lower() for e in a.emphasis.split(",") if e.strip()}
    groups = [[i] for i in range(len(words))] if a.words else phrases(words)
    lines, cues = [], []
    for k, g in enumerate(groups):
        start = words[g[0]]["start"]; last = words[g[-1]]
        nxt = words[groups[k + 1][0]]["start"] if k + 1 < len(groups) else T["duration"]
        end = min(nxt if nxt - last["end"] <= 0.35 else last["end"] + 0.3, T["duration"])
        f0, f1 = int(round(start * fps)), int(round(end * fps))
        start, end = f0 / fps, max(f0 + 2, f1) / fps          # onsets on the word's frame
        parts, n_chars = [], 0
        for j in g:
            t = words[j]["text"]; bare = re.sub(r"[^\w']", "", t).lower(); n_chars += len(t) + 1
            hi = bool(re.search(r"\d", bare)) or len(bare) >= 7 or bare in emph
            parts.append(r"{\c&H3FD2FF&}" + t.upper() + r"{\c&HFFFFFF&}" if hi else t)
        two = n_chars > 16 and not a.words
        y = free_band(boxes, f0, f1, HALF * (2 if two else 1))
        fade = r"{\fad(90,90)\fscx94\fscy94\t(0,120,\fscx100\fscy100)}" if not a.words else ""
        lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{{\\pos({W // 2},{int(y * H)})}}{fade}{' '.join(parts)}")
        cues.append(round(start, 3))
    for c in (json.load(open(a.storyboard, encoding="utf-8")).get("counters", []) if a.storyboard else []):
        # a number graphic counting from..to (accelerating), e.g. an altimeter; resolved word refs come from meta.json
        f0, f1 = c["start_frame"], c["end_frame"]; y = int(c.get("y", 0.12) * H)
        lines.append(f"Dialogue: 1,{ts(f0 / fps)},{ts(f1 / fps)},Label,,0,0,0,,{{\pos({W // 2},{y - 70})\fad(150,150)}}{c.get('label', '')}")
        for f in range(f0, f1, 2):
            u = ((f - f0) / max(1, f1 - f0 - 2)) ** 1.6; v = round(c["from"] + (c["to"] - c["from"]) * min(1, u))
            lines.append(f"Dialogue: 1,{ts(f / fps)},{ts(min(f + 2, f1) / fps)},Counter,,0,0,0,,{{\pos({W // 2},{y + 40})}}{v:,}{c.get('suffix', '')}")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{a.font},{92 if a.words else 82},&H00FFFFFF,&H00FFFFFF,&H00140B0B,&H64000000,0,0,0,0,100,100,1,0,1,9,4,5,90,90,0,1
Style: Counter,{a.font},150,&H003FD2FF,&H003FD2FF,&H00140B0B,&H64000000,0,0,0,0,100,100,2,0,1,9,4,5,90,90,0,1
Style: Label,{a.font},54,&H00FFFFFF,&H00FFFFFF,&H00140B0B,&H64000000,0,0,0,0,100,100,6,0,1,5,2,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    out = os.path.join(a.work, "captions.ass")
    open(out, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")
    json.dump(cues, open(os.path.join(a.work, "caption_cues.json"), "w"))
    print(f"{len(lines)} captions -> {out}")


if __name__ == "__main__":
    main()
