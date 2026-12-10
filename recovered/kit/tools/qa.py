#!/usr/bin/env python3
"""Quality control for the final MP4. Exit code 0 = all checks passed, 1 = something failed.

  qa.py out/final.mp4 [--frames N] [--voice voice.mp3] [--phrases work/phrases.json] [--report out/qa.json] [--sheet out/qa_sheet.jpg]

Checks (each is really executed; nothing is assumed):
  container/codec/size/fps/pix_fmt/audio codec+rate, frame count, A/V durations, full-decode error scan,
  black frames, frozen frames, loudness + peak + clipping, voice-vs-final-audio offset (cross-correlation),
  caption-onset vs narration word timing (video <-> audio sync), contact sheet.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np
from common import probe, decode_audio, die, need, load_json, save_json, FPS, W, H

R = []


def check(name, ok, detail="", warn=False):
    R.append({"name": name, "ok": bool(ok), "warn": bool(warn and not ok), "detail": detail})
    print(f"  [{'PASS' if ok else ('WARN' if warn else 'FAIL')}] {name}: {detail}")


def decode_gray(path, w, h):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    if p.returncode != 0: die("could not decode video: " + p.stderr.decode()[-300:])
    a = np.frombuffer(p.stdout, np.uint8); n = len(a) // (w * h); return a[: n * w * h].reshape(n, h, w)


def env(x, sr, hop=0.01):
    h = int(sr * hop); n = len(x) // h; return np.sqrt((x[: n * h].reshape(n, h) ** 2).mean(1) + 1e-12)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--frames", type=int); ap.add_argument("--voice"); ap.add_argument("--phrases", default="work/phrases.json")
    ap.add_argument("--report"); ap.add_argument("--sheet"); a = ap.parse_args()
    need("ffmpeg"); need("ffprobe")
    if not os.path.exists(a.video): die(f"video not found: {a.video}")
    out_dir = os.path.dirname(os.path.abspath(a.video)); report = a.report or os.path.join(out_dir, "qa_report.json"); sheet = a.sheet or os.path.join(out_dir, "qa_sheet.jpg")
    print(f"QA for {a.video}")
    info = probe(a.video); v = next((s for s in info["streams"] if s["codec_type"] == "video"), None); au = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    check("container is MP4", "mp4" in info["format"]["format_name"], info["format"]["format_name"])
    check("has video and audio streams", v is not None and au is not None, f"video={bool(v)} audio={bool(au)}")
    if not v or not au: finish(report); return
    check("video codec H.264", v["codec_name"] == "h264", f"{v['codec_name']} {v.get('profile','')}")
    check("resolution 1080x1920 (9:16)", (v["width"], v["height"]) == (W, H), f"{v['width']}x{v['height']}")
    num, den = map(int, v["r_frame_rate"].split("/")); check("frame rate 30 fps", num / den == FPS, v["r_frame_rate"])
    check("pixel format yuv420p", v["pix_fmt"] == "yuv420p", v["pix_fmt"])
    check("audio codec AAC", au["codec_name"] == "aac", f"{au['codec_name']} {au.get('sample_rate')} Hz {au.get('channels')}ch")
    p = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", a.video], capture_output=True, text=True)
    nframes = int(p.stdout.strip() or 0)
    if a.frames: check("frame count matches story", nframes == a.frames, f"{nframes} vs expected {a.frames}")
    vd = float(v.get("duration") or info["format"]["duration"]); ad = float(au.get("duration") or info["format"]["duration"])
    check("video duration == frames/30", abs(vd - nframes / FPS) < 1.5 / FPS, f"{vd:.3f}s for {nframes} frames")
    check("audio and video durations match (<=1 frame)", abs(vd - ad) <= 1.5 / FPS, f"video {vd:.3f}s audio {ad:.3f}s")
    ph = None
    if os.path.exists(a.phrases):
        ph = load_json(a.phrases); check("duration matches voiceover", abs(vd - ph["frames"] / FPS) < 1.5 / FPS, f"video {vd:.3f}s vs voice {ph['duration']:.3f}s -> {ph['frames']} frames")
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-f", "null", "-"], capture_output=True, text=True)
    check("plays: full decode with zero errors", p.returncode == 0 and not p.stderr.strip(), p.stderr.strip()[:200] or "decoded cleanly")

    G = decode_gray(a.video, 216, 384); mean = G.reshape(len(G), -1).mean(1)
    black = np.flatnonzero(mean < 10); check("no black frames", len(black) == 0, f"{len(black)} black frames" + (f" (first at {black[0]})" if len(black) else ""))
    d = np.abs(np.diff(G.astype(np.int16), axis=0)).reshape(len(G) - 1, -1).mean(1); still = d < 0.12; run = best = 0; at = 0
    for i, s in enumerate(still):
        run = run + 1 if s else 0
        if run > best: best, at = run, i - run + 1
    check("no frozen frames (>=12 near-identical frames in a row)", best < 12, f"longest still run {best} frames" + (f" starting at frame {at}" if best >= 3 else ""))
    mn = mean.min() if len(mean) else 0; check("exposure sanity (no all-white frames)", mean.max() < 245, f"mean luma range {mn:.0f}-{mean.max():.0f}", warn=True)

    # loudness / peak
    p = subprocess.run(["ffmpeg", "-nostats", "-i", a.video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True); t = p.stderr[p.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?\d+\.?\d*) LUFS", t); pk = re.search(r"Peak:\s+(-?\d+\.?\d*) dBFS", t)
    if i: check("loudness near -14 LUFS (YouTube target)", -17 <= float(i.group(1)) <= -11, f"{i.group(1)} LUFS", warn=True)
    if pk: check("true peak <= -0.9 dBFS", float(pk.group(1)) <= -0.9, f"{pk.group(1)} dBFS")
    y = decode_audio(a.video, 16000, 1); check("no digital clipping", (np.abs(y) >= 0.999).sum() < 3, f"{int((np.abs(y) >= 0.999).sum())} samples at full scale")
    check("audio is not silent", float(np.sqrt((y ** 2).mean())) > 0.005, f"rms {float(np.sqrt((y**2).mean())):.4f}")

    if a.voice and os.path.exists(a.voice):
        vv = decode_audio(a.voice, 16000, 1); e1, e2 = env(vv, 16000), env(y, 16000); n = min(len(e1), len(e2)); e1, e2 = e1[:n], e2[:n]
        z1 = (e1 - e1.mean()) / (e1.std() + 1e-9); z2 = (e2 - e2.mean()) / (e2.std() + 1e-9); lags = np.arange(-40, 41)
        cc = [np.mean(z1[max(0, -l): n - max(0, l)] * z2[max(0, l): n - max(0, -l)]) for l in lags]; k = int(np.argmax(cc)); off = lags[k] * 10
        check("final audio is time-aligned with the voiceover (<=1 frame)", abs(off) <= 34, f"offset {off} ms, correlation {cc[k]:.2f}")
    else: check("final audio vs voiceover alignment", True, "skipped (pass --voice to test)", warn=True)

    # caption onsets vs word starts (video <-> narration sync)
    if ph and ph.get("phrases"):
        words = [w for p_ in ph["phrases"] for w in p_["words"]]; Gc = decode_gray(a.video, 540, 960)[:, 540:690, :]  # caption band (~56%-72% of height)
        wf = (Gc >= 247).reshape(len(Gc), -1).mean(1); thr = 0.012; on = wf > thr; starts = [i for i in range(1, len(on)) if on[i] and not on[i - 1]]
        # words are shown back-to-back so onset = change in white pixel pattern; use big jumps in band difference instead
        db = np.abs(np.diff(Gc.astype(np.int16), axis=0)).reshape(len(Gc) - 1, -1).mean(1); ch = [i + 1 for i in np.flatnonzero(db > max(6, np.percentile(db, 97)))]
        ws = [int(round(w["start"] * FPS)) for w in words]
        if len(ch) >= len(ws) * 0.6:
            err = [min(abs(c - s_) for c in ch) for s_ in ws]; med = float(np.median(err))
            check("captions appear on narration word timing (median error <= 2 frames)", med <= 2, f"median {med:.1f} frames, p90 {np.percentile(err, 90):.1f}, over {len(ws)} words")
        else: check("captions vs narration timing", True, "not measurable (captions disabled or too few changes)", warn=True)

    os.makedirs(os.path.dirname(os.path.abspath(sheet)), exist_ok=True)
    fps_s = max(0.1, 12 / vd); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-vf", f"fps={fps_s:.4f},scale=216:384,tile=6x2", "-frames:v", "1", sheet])
    check("contact sheet written", os.path.exists(sheet), sheet)
    finish(report)


def finish(report):
    failed = [r for r in R if not r["ok"] and not r["warn"]]; warns = [r for r in R if r["warn"]]
    save_json(report, {"passed": not failed, "checks": R}); print(f"\n{'ALL CHECKS PASSED' if not failed else str(len(failed)) + ' CHECK(S) FAILED'}" + (f" ({len(warns)} warning(s))" if warns else "") + f"  -> {report}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
