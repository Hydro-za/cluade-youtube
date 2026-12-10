#!/usr/bin/env python3
"""Word timing for a voiceover.

usage: python timing.py voice.wav script.txt out_dir [--fps 30] [--model base]

Writes out_dir/words.json:
  {"fps", "duration", "frames", "words": [{"text", "start", "end"}], "mouth": [0..1 per frame]}
Caption text always comes from script.txt (narration is never rewritten); faster-whisper only supplies the times.
Script words whisper heard differently ("1872" vs "eighteen seventy two") get times by interpolation
between their matched neighbours.
"""
import argparse, difflib, json, os, re, subprocess, sys
import numpy as np

SR = 16000


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def decode(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if p.returncode:
        sys.exit("ffmpeg could not decode " + path + ": " + p.stderr.decode()[-300:])
    return np.frombuffer(p.stdout, np.float32)


def align(script_words, heard):
    """Map each script word to (start, end) using difflib matches on normalised text."""
    a = [norm(w) for w in script_words]
    b = [norm(h["text"]) for h in heard]
    times = [None] * len(a)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            h = heard[blk.b + k]
            times[blk.a + k] = (h["start"], h["end"])
    # Unmatched runs: spread evenly between the neighbours' times.
    i = 0
    while i < len(times):
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        t0 = times[i - 1][1] if i > 0 else (heard[0]["start"] if heard else 0.0)
        t1 = times[j][0] if j < len(times) else (heard[-1]["end"] if heard else t0 + 0.3 * (j - i))
        step = max(t1 - t0, 0.05 * (j - i)) / (j - i)
        for k in range(i, j):
            times[k] = (t0 + step * (k - i), t0 + step * (k - i + 1))
        i = j
    return times


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voice"); ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=30); ap.add_argument("--model", default="base")
    a = ap.parse_args()
    from faster_whisper import WhisperModel

    audio = decode(a.voice)
    dur = len(audio) / SR
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, language="en", word_timestamps=True, beam_size=5)
    heard = [{"text": w.word.strip(), "start": float(w.start), "end": float(w.end)} for s in segs for w in s.words]
    script_words = open(a.script, encoding="utf-8").read().split()
    times = align(script_words, heard)
    words = [{"text": w, "start": round(t[0], 3), "end": round(t[1], 3)} for w, t in zip(script_words, times)]
    assert all(words[i]["start"] <= words[i + 1]["start"] for i in range(len(words) - 1)), "word times not monotonic"

    # Mouth openness per frame: speech RMS, normalised to the 95th percentile.
    frames = int(round(dur * a.fps))
    hop = SR / a.fps
    rms = np.array([np.sqrt(np.mean(audio[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12) for i in range(frames)])
    mouth = np.clip(rms / (np.percentile(rms, 95) + 1e-9), 0, 1)

    os.makedirs(a.out, exist_ok=True)
    out = {"fps": a.fps, "duration": round(dur, 4), "frames": frames, "words": words,
           "heard": " ".join(h["text"] for h in heard), "mouth": [round(float(m), 3) for m in mouth]}
    json.dump(out, open(os.path.join(a.out, "words.json"), "w"), indent=1)
    print(f"{len(words)} words, {frames} frames, {dur:.2f}s. whisper heard: {out['heard']}")


if __name__ == "__main__":
    main()
