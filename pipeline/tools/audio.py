#!/usr/bin/env python3
"""Sound effects, music bed and final mix.

usage: python audio.py video_dir [--music-db -20] [--sfx-db -12]

Reads video_dir/voice.wav and work/meta.json cues ({"t", "sfx"}); writes work/mix.wav (48 kHz stereo):
voice + synthesized SFX + a sneaky pizzicato bed, loudness-normalised with ffmpeg two-pass loudnorm to
-14 LUFS integrated and -2 dBTP true peak (CLAUDE.md mix target). A real music file can replace the bed later.
"""
import argparse, json, os, subprocess, sys
import numpy as np

SR = 48000
rng = np.random.default_rng(5)


def t_(d): return np.arange(int(d * SR)) / SR


def onepole(x, fc, high=False):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x):            # short buffers only (SFX), so a Python loop is fine
        s = (1 - a) * v + a * s; y[i] = s
    return x - y if high else y


def env(d, k): return np.exp(-t_(d) * k)


def step():
    d = 0.16; n = rng.normal(0, 1, int(d * SR))
    return (onepole(onepole(n, 1800), 120, high=True) * env(d, 30) + np.sin(2 * np.pi * 70 * t_(d)) * env(d, 45) * 0.6) * 0.8


def ping(f=2400):
    d = 0.7; t = t_(d)
    return (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t)) * env(d, 7) * 0.32


def shimmer():
    d = 1.4; y = np.zeros(int(d * SR))
    for k, f in enumerate((1760, 2217, 2637, 3136, 3520, 4186)):
        i = int(k * 0.07 * SR); p = ping(f)[: len(y) - i]; y[i:i + len(p)] += p * 0.7
    return y


def whoosh():
    d = 0.45; n = rng.normal(0, 1, int(d * SR)); b = np.sin(np.pi * t_(d) / d) ** 2
    return onepole(onepole(n, 3000), 400, high=True) * b * 0.7


def bed(dur, bpm=112):
    """Sneaky minor pizzicato: plucked bass + staccato motif, light shaker; quiet under the voice."""
    y = np.zeros(int(dur * SR) + SR); beat = 60 / bpm
    A, C, D, E, G = 220.0, 261.63, 293.66, 329.63, 392.0

    def pluck(f, d=0.35, amp=0.5):
        t = t_(d); return amp * np.sin(2 * np.pi * f * t) * env(d, 9) * (1 + 0.3 * np.sin(2 * np.pi * 2 * f * t))

    bass = [A / 2, A / 2, E / 2, A / 2, D / 2, D / 2, E / 2, E / 2]
    motif = [A, None, C, None, E, D, C, None, A, None, G / 2, None, A, None, None, None]
    n_beats = int(dur / beat) + 2
    for b in range(n_beats):
        i = int(b * beat * SR); p = pluck(bass[b % len(bass)], 0.45, 0.6); y[i:i + len(p)] += p[: len(y) - i]
        for h in (0, 1):
            note = motif[(2 * b + h) % len(motif)]
            if note:
                j = int((b + h / 2) * beat * SR); q = pluck(note * 2, 0.2, 0.32); y[j:j + len(q)] += q[: len(y) - j]
        k = int((b + 0.5) * beat * SR); s = rng.normal(0, 1, int(0.05 * SR)) * env(0.05, 80) * 0.08; y[k:k + len(s)] += s[: len(y) - k]
    return y[: int(dur * SR)]


def boom():
    """Explosion: a short crack, then a low rumble with a falling sub thump."""
    d = 2.2; t = t_(d); n = rng.normal(0, 1, len(t))
    crack = onepole(n, 900, high=True) * env(d, 40) * 0.6
    rumble = onepole(onepole(n, 260), 30, high=True) * env(d, 2.2) * 2.4
    thump = np.sin(2 * np.pi * (62 * t - 9 * t * t)) * env(d, 3.5)
    return (crack + rumble + thump) * 0.8


def crash():
    """Heavy impact: thud, crunch of metal and snow, a dull clang ringing out."""
    d = 1.6; t = t_(d); n = rng.normal(0, 1, len(t))
    thud = np.sin(2 * np.pi * 52 * t) * env(d, 6) * 1.1
    crunch = onepole(onepole(n, 2600), 150, high=True) * env(d, 7) * 1.3
    clang = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((410, 0.3), (683, 0.22), (1127, 0.15))) * env(d, 4)
    return (thud + crunch + clang) * 0.75


def wind():
    """Rushing air for a fall: swelling filtered noise."""
    d = 3.5; t = t_(d); n = rng.normal(0, 1, len(t))
    return onepole(onepole(n, 700), 90, high=True) * np.sin(np.pi * t / d) ** 1.5 * (1 + 0.3 * np.sin(2 * np.pi * 0.9 * t)) * 1.6


SFX = {"boom": boom, "crash": crash, "wind": wind, "step": step, "sparkle": lambda: ping(rng.choice([2637, 3136, 3520])), "shimmer": shimmer, "whoosh": whoosh, "tink": lambda: ping(3100) * 1.2}


def db(x): return 10 ** (x / 20)


def read_wav(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if p.returncode: sys.exit(p.stderr.decode())
    return np.frombuffer(p.stdout, np.float32).astype(np.float64)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("vid"); ap.add_argument("--music-db", type=float, default=-21)
    ap.add_argument("--sfx-db", type=float, default=-10); a = ap.parse_args()
    work = os.path.join(a.vid, "work")
    voice = read_wav(os.path.join(a.vid, "voice.wav")); n = len(voice); dur = n / SR
    cues = json.load(open(os.path.join(work, "meta.json")))["cues"]
    vpk = np.percentile(np.abs(voice), 99.5) or 1.0
    fx = np.zeros(n)
    for c in cues:
        s = SFX[c["sfx"]](); i = int(c["t"] * SR)
        if c["sfx"] == "step" and c.get("who") == "B": s = s * 0.7
        fx[i:i + len(s)] += s[: max(0, n - i)]
    music = bed(dur)
    L = voice / vpk * 0.8 + fx * db(a.sfx_db) + music * db(a.music_db)
    stereo = np.stack([L, L], 1)
    stereo[:, 0] += music * db(a.music_db) * 0.15; stereo[:, 1] -= music * db(a.music_db) * 0.15     # slight width on the bed
    raw = os.path.join(work, "mix_raw.wav"); out = os.path.join(work, "mix.wav")
    pcm = np.clip(stereo, -1, 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", raw], input=pcm.astype("<f8").tobytes(), check=True)
    # loudnorm pass 1 (measure) -> pass 2 (linear), target -14 LUFS / -2 dBTP; limiter as a safety net
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-14:TP=-2:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-2:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample={SR},alimiter=limit={db(-2.3):.4f}:level=false")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ar", str(SR), "-c:a", "pcm_s24le", out], check=True)
    print("mix ->", out, "| pass-1 input", j["input_i"], "LUFS")


if __name__ == "__main__":
    main()
