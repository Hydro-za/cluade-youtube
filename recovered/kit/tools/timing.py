#!/usr/bin/env python3
"""Voiceover timing. Produces work/phrases.json (word + phrase times, frames) and work/envelope.json
(per-frame speech loudness, used for lip flap).

usage: timing.py voice.mp3 script.txt --out work [--fps 30]

Method (no speech recognition needed; Claude cannot hear audio):
  1. Detect speech runs and pauses from the energy envelope (adaptive threshold).
  2. Place script words on a *speech-time axis* (cumulative active speech, pauses removed), in
     syllable proportion, so no word can land inside a pause.
  3. Snap the script's punctuation boundaries to real detected pauses with a monotonic DP
     (cost = distance from expected position, bonus for long pauses, penalties for skipping).
  4. Warp syllable position -> speech time piecewise-linearly between the snapped anchors.
If `faster_whisper` is installed and --asr is given, real word timestamps are used instead (untested path).
"""
import argparse, os, sys
import numpy as np
from common import decode_audio, tokenize, save_json, die, FPS

HOP = 0.01


def envelope(a, sr):
    h = int(sr * HOP); n = len(a) // h
    x = a[: n * h].reshape(n, h)
    return np.sqrt((x ** 2).mean(1) + 1e-12)


def speech_mask(rms):
    db = 20 * np.log10(rms + 1e-9)
    valid = db[db > -75]
    if len(valid) < 10:
        die("The audio looks silent (no energy above -75 dBFS).")
    # Otsu on dB histogram between noise floor and speech
    hist, edges = np.histogram(valid, bins=64); c = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist); w1 = w0[-1] - w0; m0 = np.cumsum(hist * c) / np.maximum(w0, 1); m1 = (np.sum(hist * c) - np.cumsum(hist * c)) / np.maximum(w1, 1)
    thr = c[np.argmax(w0 * w1 * (m0 - m1) ** 2)]
    peak = np.percentile(db, 98)
    thr = min(max(thr, peak - 42), peak - 14)
    m = db > thr
    # fill very short dropouts (<60ms) and drop very short blips (<50ms)
    def runs(mask, val):
        idx = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]) != 0); return list(zip(idx[0::2], idx[1::2]))
    for s, e in runs(~m, 1):
        if 0 < s and e < len(m) and (e - s) * HOP < 0.06: m[s:e] = True
    for s, e in runs(m, 1):
        if (e - s) * HOP < 0.05: m[s:e] = False
    return m, thr


def align(tokens, mask):
    """Return per-token (start_s, end_s)."""
    A = np.concatenate([[0], np.cumsum(mask * HOP)])  # A[i] = active speech seconds before hop i
    Atot = A[-1]
    if Atot < 0.2: die("Almost no speech detected in the audio.")
    on = np.flatnonzero(mask); first, last = on[0], on[-1] + 1
    # internal gaps
    gaps = []; i = first
    while i < last:
        if not mask[i]:
            j = i
            while j < last and not mask[j]: j += 1
            gaps.append({"s": i * HOP, "e": j * HOP, "dur": (j - i) * HOP, "A": A[i]}); i = j
        else: i += 1
    gaps = [g for g in gaps if g["dur"] >= 0.15]
    syl = np.array([t["syl"] for t in tokens], float); cum = np.concatenate([[0], np.cumsum(syl)]); S = cum[-1]
    bounds = [(k, cum[k + 1], t["after"]) for k, t in enumerate(tokens[:-1]) if t["after"]]  # (token idx, syllable pos, kind)
    nb, ng = len(bounds), len(gaps)
    INF = 1e9; dp = np.full((nb + 1, ng + 1), INF); bk = {}
    dp[0, 0] = 0
    skipB = lambda b: 1.3 if b[2] == "." else 0.45
    skipG = lambda g: 0.9 if g["dur"] >= 0.4 else 0.04
    def mcost(b, g):
        E = b[1] / S * Atot; d = (g["A"] - E) / 0.55
        bonus = (0.9 if b[2] == "." else 0.35) * min(1, g["dur"] / 0.4)
        return 0.5 * d * d - bonus
    for i in range(nb + 1):
        for j in range(ng + 1):
            c = dp[i, j]
            if c >= INF: continue
            if i < nb and c + skipB(bounds[i]) < dp[i + 1, j]: dp[i + 1, j] = c + skipB(bounds[i]); bk[(i + 1, j)] = (i, j, 0)
            if j < ng and c + skipG(gaps[j]) < dp[i, j + 1]: dp[i, j + 1] = c + skipG(gaps[j]); bk[(i, j + 1)] = (i, j, 1)
            if i < nb and j < ng:
                cc = c + mcost(bounds[i], gaps[j])
                if cc < dp[i + 1, j + 1]: dp[i + 1, j + 1] = cc; bk[(i + 1, j + 1)] = (i, j, 2)
    i, j = nb, ng; matches = []
    while (i, j) != (0, 0):
        pi, pj, mv = bk[(i, j)]
        if mv == 2: matches.append((pi, pj))
        i, j = pi, pj
    matches.reverse()
    # anchors in (syllable pos, active-time) ; reject matches that break monotonicity
    anchors = [(0.0, 0.0)]
    for bi, gj in matches:
        sp, at = bounds[bi][1], gaps[gj]["A"]
        if sp > anchors[-1][0] and at > anchors[-1][1]: anchors.append((sp, at))
    anchors.append((S, Atot))
    ax = np.array([p[0] for p in anchors]); ay = np.array([p[1] for p in anchors])
    def inv(a, right):  # active-time -> real time
        idx = np.searchsorted(A, a, side="right" if right else "left")
        return max(0, idx - 1 if right else idx) * HOP if not right else (np.searchsorted(A, a, side="right") - 1) * HOP
    out = []
    for k, t in enumerate(tokens):
        a0 = float(np.interp(cum[k], ax, ay)); a1 = float(np.interp(cum[k] + syl[k] * 0.93, ax, ay))
        # start: time where active speech reaches a0 (resume time after any gap); end: time active speech reaches a1
        ts = (np.searchsorted(A, a0 + 1e-6, side="left") - 1) * HOP; te = np.searchsorted(A, a1 - 1e-6, side="left") * HOP
        out.append((max(0.0, ts), max(ts + 0.05, te)))
    info = {"anchors": len(anchors) - 2, "boundaries": nb, "gaps": ng, "sentence_boundaries_matched": sum(1 for bi, _ in matches if bounds[bi][2] == ".")}
    return out, info


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("voice"); ap.add_argument("script", nargs="?"); ap.add_argument("--out", default="work"); ap.add_argument("--fps", type=int, default=FPS); ap.add_argument("--asr", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    y = decode_audio(a.voice, 16000, 1); sr = 16000; dur = len(y) / sr; frames = int(round(dur * a.fps))
    rms = envelope(y, sr); mask, thr = speech_mask(rms)
    # per-frame envelope for lip flap: max rms in frame window, normalised to the 95th percentile
    per = int(round(1 / a.fps / HOP)); n = frames
    padded = np.pad(rms, (0, max(0, n * per - len(rms)))); env = padded[: n * per].reshape(n, per).max(1)
    env = np.clip(env / (np.percentile(env[env > 0], 95) + 1e-9), 0, 1) ** 0.8
    env = np.convolve(env, [0.25, 0.5, 0.25], mode="same")
    save_json(os.path.join(a.out, "envelope.json"), {"fps": a.fps, "level": [round(float(v), 3) for v in env]})
    result = {"voice": os.path.basename(a.voice), "duration": round(dur, 4), "fps": a.fps, "frames": frames, "method": None, "speech_start": None, "speech_end": None}
    on = np.flatnonzero(mask); result["speech_start"] = round(on[0] * HOP, 3); result["speech_end"] = round((on[-1] + 1) * HOP, 3)
    if not a.script:
        runs = []; idx = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]) != 0)
        for s, e in zip(idx[0::2], idx[1::2]): runs.append({"start": round(s * HOP, 3), "end": round(e * HOP, 3)})
        result.update(method="energy-segments-only", segments=runs)
        save_json(os.path.join(a.out, "phrases.json"), result)
        print(f"No script given: only {len(runs)} speech segments found (no words). Provide script.txt for word timing. Claude cannot hear audio.")
        return
    script = open(a.script).read(); toks = tokenize(script)
    if not toks: die("script is empty")
    times = None
    if a.asr:
        try:
            from faster_whisper import WhisperModel  # untested optional path
            m = WhisperModel("base", compute_type="int8"); segs, _ = m.transcribe(a.voice, word_timestamps=True)
            ws = [(w.start, w.end) for s in segs for w in s.words]
            if len(ws) == len(toks): times = ws; result["method"] = "faster-whisper"
            else: print(f"WARNING: ASR found {len(ws)} words, script has {len(toks)}; falling back to script alignment")
        except ImportError:
            print("WARNING: faster_whisper not installed; using script alignment")
    if times is None:
        times, info = align(toks, mask); result["method"] = "script-alignment"; result["alignment"] = info
    words = [{"w": t["w"], "start": round(s, 3), "end": round(e, 3), "after": t["after"]} for t, (s, e) in zip(toks, times)]
    # phrases: split at punctuation boundaries
    phrases, cur = [], []
    for w in words:
        cur.append(w)
        if w["after"]:
            phrases.append(cur); cur = []
    if cur: phrases.append(cur)
    out = []
    for i, p in enumerate(phrases):
        nxt = phrases[i + 1][0]["start"] if i + 1 < len(phrases) else dur
        out.append({"i": i, "text": " ".join(w["w"] for w in p) + (p[-1]["after"] or ""), "kind": "sentence_end" if p[-1]["after"] == "." else "clause", "start": p[0]["start"], "end": p[-1]["end"],
                    "f0": int(round(p[0]["start"] * a.fps)), "f1": int(round(p[-1]["end"] * a.fps)), "pause_after": round(max(0, nxt - p[-1]["end"]), 3), "words": p})
    result["phrases"] = out
    save_json(os.path.join(a.out, "phrases.json"), result)
    print(f"voice {dur:.2f}s -> {frames} frames @ {a.fps} fps | method={result['method']} | {len(toks)} words, {len(out)} phrases")
    if "alignment" in result:
        al = result["alignment"]; print(f"alignment: {al['anchors']}/{al['boundaries']} punctuation boundaries snapped to real pauses ({al['sentence_boundaries_matched']} sentence ends)")
    for p in out:
        flag = "" if (p["kind"] != "sentence_end" or p["pause_after"] >= 0.2 or p is out[-1]) else "   <-- WARNING: no pause found after this sentence end; check script matches the recording"
        print(f"  [{p['f0']:4d}-{p['f1']:4d}] pause {p['pause_after']:.2f}s  {p['text']}{flag}")


if __name__ == "__main__":
    main()
