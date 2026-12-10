#!/usr/bin/env python3
"""Synthesise music + SFX stems from story.json. Writes ONLY stems (never touches the voice):
   work/music.wav, work/sfx.wav (48 kHz stereo float32, length = voice length), work/audio_cues.json
usage: audio.py [--story story.json] [--phrases work/phrases.json] [--out work]
Cues come from shots[].sfx = [{"f":frame,"name":"thunk","gain":1,"pan":0}] plus automatic whooshes on big camera moves.
Music: story.meta.music = {"style":"march|whimsy|drone","bpm":112,"seed":3,"stopAt":frame|null}. Levels are set later by mix.py.
Re-run after ANY timing change."""
import argparse, os
import numpy as np
from scipy.signal import lfilter, butter, sosfilt
from common import load_json, save_json, write_wav, die, FPS

SR = 48000
rng = np.random.default_rng(11)


def t_(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.normal(0, 1, int(d * SR))
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)
def lp(x, f): return sosfilt(butter(2, f, btype="low", fs=SR, output="sos"), x)
def hp(x, f): return sosfilt(butter(2, f, btype="high", fs=SR, output="sos"), x)
def exp_env(d, k): return np.exp(-t_(d) * k)
def bell_env(d): t = t_(d) / d; return np.sin(np.pi * np.clip(t, 0, 1)) ** 2
def sweep(d, f0, f1): t = t_(d); f = f0 * (f1 / f0) ** (t / d); return np.sin(2 * np.pi * np.cumsum(f) / SR)


def whoosh(d=0.55): n = noise(d); lo = np.linspace(300, 2500, len(n)); y = bp(n, 400, 3500) * bell_env(d); return y * 0.9
def thunk(): d = 0.3; return (sweep(d, 140, 45) * exp_env(d, 14) + hp(noise(d), 800) * exp_env(d, 90) * 0.4) * 1.0
def ting(): d = 0.9; t = t_(d); return (np.sin(2 * np.pi * 1760 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t)) * exp_env(d, 5) * 0.5
def bell(): d = 2.2; t = t_(d); return sum(a * np.sin(2 * np.pi * 330 * m * t) * np.exp(-t * k) for m, a, k in [(1, 1, 1.6), (2.76, .6, 2.2), (5.4, .35, 3), (8.9, .2, 4.2)]) * 0.5
def creak(): d = 0.8; t = t_(d); f = 260 + 140 * np.sin(2 * np.pi * 3.2 * t) * np.exp(-t * 1.5); y = (np.mod(np.cumsum(f) / SR, 1) * 2 - 1); return bp(y + noise(d) * 0.3, 300, 1800) * bell_env(d) * 0.7
def crash(): d = 1.6; return (lp(noise(d), 3500) * exp_env(d, 3.2) + lp(noise(d), 160) * exp_env(d, 1.6) * 1.4) * 0.9
def rumble(): d = 1.8; return lp(noise(d), 110) * bell_env(d) * 2.0
def sting(): d = 1.4; t = t_(d); y = sum(np.mod(f * t, 1) * 2 - 1 for f in (82.4, 123.5, 164.8)); return lp(y, 900) * exp_env(d, 2.2) * 0.5 + thunk()[: int(d * SR)].tolist().__len__() * 0 if False else lp(y, 900) * exp_env(d, 2.2) * 0.5
def pop(): d = 0.12; return sweep(d, 700, 180) * exp_env(d, 30)
def boing(): d = 0.6; t = t_(d); f = 220 + 160 * np.sin(2 * np.pi * 7 * t) * np.exp(-t * 5); return np.sin(2 * np.pi * np.cumsum(f) / SR) * exp_env(d, 5) * 0.8
def chirp(): d = 0.4; out = np.zeros(int(d * SR)); 
def snap(): d = 0.08; return hp(noise(d), 1500) * exp_env(d, 70)
def scrape(): d = 0.7; t = t_(d); return bp(noise(d), 800, 4500) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t)) * bell_env(d) * 0.6
def splash(): d = 0.7; return lp(noise(d), 4000) * exp_env(d, 6) * 0.8
def tick(): d = 0.05; return hp(noise(d), 2500) * exp_env(d, 120) * 0.8
def ratchet(): d = 1.6; y = np.zeros(int(d * SR)); step = int(SR / 11); t = tick()
    # noqa
def _chirp():
    d = 0.5; y = np.zeros(int(d * SR))
    for i, st in enumerate((0.0, 0.14, 0.28)):
        dd = 0.1; t = t_(dd); f = 3200 + 900 * np.sin(2 * np.pi * 14 * t) + i * 300; seg = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / dd) * 0.5; a = int(st * SR); y[a:a + len(seg)] += seg
    return y
def _ratchet():
    d = 1.6; y = np.zeros(int(d * SR)); tk = tick(); 
    for k in range(int(d * 11)):
        a = int(k * SR / 11); y[a:a + len(tk)] += tk[: len(y) - a]
    return y * bell_env(d) ** 0.3
def _sting():
    d = 1.4; t = t_(d); y = sum(np.mod(f * t, 1) * 2 - 1 for f in (82.4, 123.5, 164.8)); return lp(y, 900) * exp_env(d, 2.2) * 0.5
def _creak_open(): return creak()

SFX = {"whoosh": whoosh, "thunk": thunk, "ting": ting, "bell": bell, "chime": bell, "creak": creak, "crash": crash, "rumble": rumble, "sting": _sting, "pop": pop, "boing": boing,
       "chirp": _chirp, "snap": snap, "scrape": scrape, "splash": splash, "tick": tick, "ratchet": _ratchet}


def pluck(f, d, dec=7):
    t = t_(d); return sum(np.sin(2 * np.pi * f * k * t) / k ** 1.4 for k in range(1, 6)) * np.exp(-t * dec)
def pad(f, d):
    t = t_(d); y = sum(np.mod((f * (1 + dt)) * t, 1) * 2 - 1 for dt in (-0.004, 0, 0.004)); return lp(y, 1200) * np.minimum(1, np.minimum(t / 0.08, (d - t) / 0.12))
def kick(): d = 0.22; return sweep(d, 120, 42) * exp_env(d, 16)
def snare(): d = 0.18; return bp(noise(d), 1500, 6000) * exp_env(d, 24) * 0.7


def mix_in(buf, y, at, gain=1.0, pan=0.0):
    a = int(at * SR)
    if a >= len(buf) or a < 0: return
    seg = y[: len(buf) - a] * gain; l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    buf[a:a + len(seg), 0] += seg * l * 1.4142; buf[a:a + len(seg), 1] += seg * r * 1.4142


SCALES = {"march": [0, 2, 4, 5, 7, 9, 11], "whimsy": [0, 2, 4, 7, 9], "drone": [0, 3, 7]}
def music(style, dur, bpm=None, seed=3, stop_s=None):
    r = np.random.default_rng(seed); buf = np.zeros((int(dur * SR), 2)); bpm = bpm or {"march": 112, "whimsy": 100, "drone": 60}.get(style, 100); beat = 60 / bpm; root = 130.81  # C3
    end = stop_s if stop_s is not None else dur
    sc = SCALES.get(style, SCALES["march"]); nbeats = int(end / beat) + 1; prog = [0, 5, 3, 4]
    note = lambda semis, oct_=0: root * 2 ** ((semis + 12 * oct_) / 12)
    for b in range(nbeats):
        t0 = b * beat; bar = b // 4; deg = prog[bar % 4]; ch = sc[deg % len(sc)]
        if style == "march":
            if b % 2 == 0: mix_in(buf, kick(), t0, 0.9)
            else: mix_in(buf, snare(), t0, 0.7)
            mix_in(buf, pluck(note(ch, -1), beat * 0.9, 5), t0, 0.8 if b % 2 == 0 else 0.5); mix_in(buf, pluck(note(ch, -1) * 1.5, beat * 0.45, 8), t0 + beat * 0.5, 0.4)
            if b % 4 == 0: mix_in(buf, pad(note(ch, 0), beat * 4), t0, 0.35); mix_in(buf, pad(note(ch + 4, 0), beat * 4), t0, 0.25)
            if b % 4 in (0, 2): mix_in(buf, pluck(note(sc[int(r.integers(len(sc)))], 1), beat * 0.9, 4), t0 + (beat * 0.5 if r.random() > 0.6 else 0), 0.35)
        elif style == "whimsy":
            mix_in(buf, pluck(note(ch, -1), beat * 0.8, 6), t0, 0.7 if b % 3 == 0 else 0.0)
            if b % 3 != 0: mix_in(buf, pluck(note(ch + 7, 0), beat * 0.4, 12), t0, 0.35)
            if r.random() > 0.35: mix_in(buf, pluck(note(sc[int(r.integers(len(sc)))], 1), beat * 0.6, 7), t0 + (beat / 2 if r.random() > 0.5 else 0), 0.45)
            if b % 8 == 0: mix_in(buf, pad(note(ch, 0), beat * 8), t0, 0.22)
        else:  # drone
            if b % 4 == 0: mix_in(buf, pad(note(0, -1), beat * 4.5), t0, 0.6)
            if b % 2 == 0: mix_in(buf, kick() * 0.6, t0, 0.5)
    if stop_s is not None:  # hard stop at the twist (6-frame fade), then a low drone continues
        n0 = int(stop_s * SR); fade = int(6 / FPS * SR); buf[n0:] = 0; buf[n0 - fade:n0] *= np.linspace(1, 0, fade)[:, None]
        t = t_(dur - stop_s); d = lp(np.mod(65.4 * t, 1) * 2 - 1, 200) * np.minimum(1, t / 0.4) * 0.5; buf[n0:n0 + len(d), :] += d[:, None] * 0.6
    f_in = int(0.25 * SR); buf[:f_in] *= np.linspace(0, 1, f_in)[:, None]
    f_out = int(0.6 * SR); buf[-f_out:] *= np.linspace(1, 0, f_out)[:, None]
    return buf


def auto_whooshes(story):
    cues = []
    if not story.get("meta", {}).get("autoWhoosh", True): return cues
    for s in story["shots"]:
        K = s["camera"]["keys"]; prev = None
        for k in K:
            if "pos" in k:
                if prev is not None and k["f"] - prev["f"] <= 28 and np.linalg.norm(np.array(k["pos"]) - np.array(prev["pos"])) > 2.5: cues.append({"f": max(0, prev["f"] + 2), "name": "whoosh", "gain": 0.8, "auto": True})
                prev = k
    return cues


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--story", default="story.json"); ap.add_argument("--phrases", default="work/phrases.json"); ap.add_argument("--out", default="work"); a = ap.parse_args()
    story = load_json(a.story, "story.json"); ph = load_json(a.phrases, "phrases.json (run timing.py first)"); dur = ph["duration"]
    os.makedirs(a.out, exist_ok=True)
    cues = auto_whooshes(story)
    for s in story["shots"]:
        for c in s.get("sfx", []):
            if c["name"] not in SFX: die(f"shot {s['id']}: unknown sfx '{c['name']}'. Available: {', '.join(sorted(SFX))}")
            cues.append(c)
    sfx = np.zeros((int(dur * SR), 2))
    for c in sorted(cues, key=lambda c: c["f"]): mix_in(sfx, SFX[c["name"]](), c["f"] / FPS, c.get("gain", 1.0), c.get("pan", 0.0))
    m = story.get("meta", {}).get("music", {"style": "march"})
    stop = m.get("stopAt"); mus = music(m.get("style", "march"), dur, m.get("bpm"), m.get("seed", 3), None if stop is None else stop / FPS)
    write_wav(os.path.join(a.out, "music.wav"), mus.astype(np.float32), SR); write_wav(os.path.join(a.out, "sfx.wav"), sfx.astype(np.float32), SR)
    save_json(os.path.join(a.out, "audio_cues.json"), {"cues": sorted(cues, key=lambda c: c["f"]), "music": m, "duration": dur})
    print(f"music '{m.get('style','march')}'{' stops at frame %d' % stop if stop is not None else ''}; {len(cues)} sfx cues ({sum(1 for c in cues if c.get('auto'))} automatic whooshes); stems written to {a.out}/ (levels are set by mix.py)")


if __name__ == "__main__":
    main()
