#!/usr/bin/env python
"""prosody.py - how alive a voice line sounds, in numbers: pitch spread (semitones) and pace (words per minute).

A narration take can say every word right and still sound flat. Guide values for narration: pitch sd under ~2 st sounds
flat, 3-4 st is normal, over ~5 st is theatrical. make_narration.py --takes N generates N takes per paragraph and keeps
the one this scores best (pitch spread minus one point per 10 wpm outside the pace band); a line that is right but flat
loses to a lively one. Scoring after Digital Samba agent-video-toolkit pick_takes.py / voice_prosody.py (MIT); pitch is
measured here with a numpy YIN-style estimator, no Praat needed.

  python tools/prosody.py measure videos/x/takes/*.wav [--text "the line"]      # sd, range, wpm per file
"""
import argparse, glob, json, subprocess, sys
import numpy as np


def load(path, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32), sr


def f0_track(y, sr, fmin=60.0, fmax=400.0, hop=0.01, win=0.04, thr=0.15):
    """F0 in Hz every `hop` s (0 = unvoiced): cumulative-mean-normalised difference function (YIN), first dip under thr"""
    n, h = int(win * sr), int(hop * sr)
    lo, hi = int(sr / fmax), int(sr / fmin)
    if len(y) < n + hi: return np.zeros(0)
    level = np.sqrt(np.convolve(y ** 2, np.ones(n) / n, "same") + 1e-12)
    gate = 0.1 * np.percentile(level, 95)
    out = []
    for s in range(0, len(y) - n - hi, h):
        x = y[s:s + n + hi]
        if level[s + n // 2] < gate: out.append(0.0); continue
        d = np.array([np.sum((x[:n] - x[t:t + n]) ** 2) for t in range(hi + 1)])
        cm = d[1:] * np.arange(1, hi + 1) / (np.cumsum(d[1:]) + 1e-12)
        cand = np.where(cm[lo - 1:] < thr)[0]
        if not len(cand): out.append(0.0); continue
        t = cand[0] + lo
        while t + 1 < hi and cm[t] < cm[t - 1]: t += 1                 # walk to the bottom of the dip
        out.append(sr / t)
    return np.array(out)


def spoken_seconds(y, sr, floor_db=-42.0, step=0.02):
    """first sound to last: a long tail of silence must not make a rushed take read as calm"""
    h = int(step * sr)
    db = np.array([20 * np.log10(np.sqrt((y[i:i + h] ** 2).mean()) + 1e-9) for i in range(0, max(1, len(y) - h), h)])
    loud = np.where(db > floor_db)[0]
    return (loud[-1] - loud[0] + 1) * step if len(loud) else 0.0


def measure(y, sr, text=None):
    f0 = f0_track(y, sr); f0 = f0[f0 > 0]
    r = {"voiced_s": round(len(f0) * 0.01, 2)}
    if len(f0) >= 20:
        st = 12 * np.log2(f0 / np.median(f0))
        r.update(median_hz=round(float(np.median(f0)), 1), sd_st=round(float(st.std()), 2), range_st=round(float(np.percentile(st, 95) - np.percentile(st, 5)), 2))
    else:
        r.update(median_hz=None, sd_st=None, range_st=None)
    said = spoken_seconds(y, sr); r["spoken_s"] = round(said, 2)
    if text:
        words = len(text.split()); r["wpm"] = round(words / said * 60) if said else None
    return r


def score(y, sr, text, pace=(140, 175)):
    """higher is better: pitch spread in semitones minus a point per 10 wpm outside the pace band"""
    m = measure(y, sr, text)
    sd = m["sd_st"] or 0.0
    wpm = m.get("wpm") or 0
    pen = max(0, wpm - pace[1], pace[0] - wpm) / 10 if wpm else 0
    m["score"] = round(sd - pen, 2)
    return m["score"], m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["measure"]); ap.add_argument("files", nargs="+"); ap.add_argument("--text")
    a = ap.parse_args()
    for f in sorted(x for p in a.files for x in glob.glob(p)):
        y, sr = load(f); print(f, json.dumps(measure(y, sr, a.text)))


if __name__ == "__main__":
    main()
