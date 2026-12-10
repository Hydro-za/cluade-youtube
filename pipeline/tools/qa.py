#!/usr/bin/env python3
"""QC for a delivered MP4: the CLAUDE.md per-video checklist. Every check is measured; exit 1 if any FAIL.

usage: python qa.py video_dir

Writes video_dir/qa/report.json and video_dir/qa/sheet.jpg (12 sample frames for visual review).
"""
import json, os, re, subprocess, sys
import numpy as np

R = []


def check(name, ok, detail, warn=False):
    tag = "PASS" if ok else ("WARN" if warn else "FAIL")
    R.append({"check": name, "result": tag, "detail": detail}); print(f"  [{tag}] {name}: {detail}")


def run(cmd, **kw): return subprocess.run(cmd, capture_output=True, **kw)


def pcm(path, sr, ch=1):
    p = run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"])
    return np.frombuffer(p.stdout, np.float32)


def gray_frames(path, w, h):
    p = run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"])
    a = np.frombuffer(p.stdout, np.uint8); return a[: len(a) // (w * h) * w * h].reshape(-1, h, w)


def rgb_frames(path, w, h):
    p = run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=area,format=rgb24", "-f", "rawvideo", "-"])
    a = np.frombuffer(p.stdout, np.uint8); return a[: len(a) // (w * h * 3) * w * h * 3].reshape(-1, h, w, 3)


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def main():
    vid = os.path.abspath(sys.argv[1]); slug = os.path.basename(vid)
    mp4 = os.path.join(vid, "out", f"{slug}.mp4"); work = os.path.join(vid, "work"); qa = os.path.join(vid, "qa"); os.makedirs(qa, exist_ok=True)
    T = json.load(open(os.path.join(work, "words.json"))); fps = T["fps"]
    print("QA", mp4)

    # 1. container / codec / size / fps
    info = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", mp4]).stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video"); au = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    check("container", "mp4" in info["format"]["format_name"], info["format"]["format_name"])
    check("video codec", v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p", f"{v['codec_name']} {v.get('profile')} {v.get('pix_fmt')}")
    check("size", (v["width"], v["height"]) == (1080, 1920), f"{v['width']}x{v['height']}")
    check("fps", v["r_frame_rate"] == f"{fps}/1" and v["avg_frame_rate"] == f"{fps}/1", f"r={v['r_frame_rate']} avg={v['avg_frame_rate']}")
    check("audio codec", au is not None and au["codec_name"] == "aac" and au["sample_rate"] == "48000", f"{au and au['codec_name']} {au and au['sample_rate']} Hz")

    # 2. frame count vs duration
    nb = int(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", mp4]).stdout.decode().strip())
    want = T["frames"]; dur = float(info["format"]["duration"])
    check("frame count", nb == want, f"{nb} decoded, {want} expected ({T['duration']:.3f}s voice)")
    check("duration vs voice", abs(dur - T["duration"]) <= 1.5 / fps, f"file {dur:.3f}s, voice {T['duration']:.3f}s")

    # 3. full decode
    p = run(["ffmpeg", "-v", "error", "-i", mp4, "-f", "null", "-"])
    errs = p.stderr.decode().strip()
    check("full decode", p.returncode == 0 and not errs, "clean" if not errs else errs[:200])

    # 4. black / frozen frames
    g = gray_frames(mp4, 270, 480).astype(np.int16)
    black = int((g.mean((1, 2)) < 12).sum())
    check("black frames", black == 0, f"{black} frames with mean luma < 12")
    diff = np.abs(np.diff(g, axis=0)).mean((1, 2)); run_, longest = 0, 0
    for d in diff:
        run_ = run_ + 1 if d < 0.15 else 0; longest = max(longest, run_)
    check("frozen frames", longest < fps, f"longest identical run {longest} frames", warn=True)

    # 5. loudness and peak (decoded at 48 kHz, the delivery rate)
    e = run(["ffmpeg", "-hide_banner", "-i", mp4, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr.decode()
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])
    check("loudness", abs(I + 14) <= 1.0, f"{I} LUFS integrated (target -14)")
    check("true peak", tp <= -1.0, f"{tp} dBTP (limit -2, fail above -1)")
    a48 = pcm(mp4, 48000, 2); sp = 20 * np.log10(np.abs(a48).max() + 1e-12); clip = int((np.abs(a48) >= 0.999).sum())
    check("AAC clipping @48k", clip == 0 and sp <= -1.0, f"sample peak {sp:.2f} dBFS, {clip} clipped samples")

    # 6. voice sync: cross-correlate the speech envelope of voice.wav and the final mix
    sr = 16000; hop = sr // 100
    def envl(x): n = len(x) // hop; return np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    ev, em = envl(pcm(os.path.join(vid, "voice.wav"), sr)), envl(pcm(mp4, sr))
    n = min(len(ev), len(em)); ev, em = ev[:n] - ev[:n].mean(), em[:n] - em[:n].mean()
    lags = range(-20, 21); cc = [np.dot(ev[max(0, -l):n - max(0, l)], em[max(0, l):n - max(0, -l)]) for l in lags]
    lag_ms = 10 * list(lags)[int(np.argmax(cc))]
    check("voice sync", abs(lag_ms) <= 1000 / fps, f"offset {lag_ms} ms")

    # 7. caption onset vs word timing: caption pixels = bright text with dark outline within 4 px
    rgb = rgb_frames(mp4, 540, 960).astype(np.int16)
    white = (rgb.min(3) > 225); yellow = (rgb[..., 0] > 220) & (rgb[..., 1] > 170) & (rgb[..., 2] < 110)
    dark = rgb.max(3) < 45
    masks = [((white[i] | yellow[i]) & dilate(dark[i], 4)) for i in range(len(rgb))]
    onsets = set()
    for i in range(1, len(masks)):
        a_, b_ = masks[i - 1], masks[i]; u = (a_ | b_).sum()
        if u > 150 and (a_ ^ b_).sum() / u > 0.35: onsets.add(i)
    hits, misses = 0, []
    cue_p = os.path.join(vid, "work", "caption_cues.json")   # phrase captions: their own onsets (fade-in may take 2 frames)
    cues = [(f"cue{i}", t) for i, t in enumerate(json.load(open(cue_p)))] if os.path.exists(cue_p) else [(w["text"], w["start"]) for w in T["words"]]
    tol = 3 if os.path.exists(cue_p) else 1
    for name, t in cues:
        f = int(round(t * fps))
        if any(-1 <= o - f <= tol for o in onsets) or f == 0: hits += 1
        else: misses.append(f"{name}@{f}")
    check("caption sync", hits / len(cues) >= 0.9, f"{hits}/{len(cues)} caption onsets show a caption change within {tol} frames" + (f"; missed {misses[:6]}" if misses else ""))

    # 8. contact sheet for visual review
    sheet = os.path.join(qa, "sheet.jpg")
    run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", f"select='not(mod(n\\,{max(1, nb // 12)}))',scale=270:480,tile=6x2", "-frames:v", "1", sheet])
    check("contact sheet", os.path.exists(sheet), sheet + " (review visually)")

    fails = [r for r in R if r["result"] == "FAIL"]
    json.dump({"video": mp4, "checks": R, "passed": not fails}, open(os.path.join(qa, "report.json"), "w"), indent=1)
    print("QA", "PASSED" if not fails else f"FAILED ({len(fails)})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
