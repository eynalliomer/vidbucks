#!/usr/bin/env python
"""motion_curve.py - the ease of one graphic move as numbers: overshoot, anticipation, duration and the closest named ease.

analyze_reference.py lists "easing feel, overshoot" as needs-a-human-eye; this measures it. Inside a region (ROI), on a
flat background, the element's box (centre x/y, width, height) and its ink are tracked frame by frame; every stretch of
change between holds is one move, fitted against the GSAP ease family (power, sine, expo, circ, back, elastic). The
result names the Remotion equivalent, and --compare pairs the reference's moves with the render's.
Ported from heygen-com/hyperframes packages/cli/src/measure/curve.ts (Apache-2.0, Copyright HeyGen); see NOTICE.

  python tools/motion_curve.py ref.mp4 --start 1.2 --seconds 1.5 --roi 100,200,600,300
  python tools/motion_curve.py ref.mp4 --start 1.2 --seconds 1.5 --roi 100,200,600,300 \\
         --compare out/render.mp4 --cstart 0.9 [--croi ...]          # same window on your render: ease, overshoot, timing
ROI = x,y,w,h in video pixels; pick it on a still (one element moving on a flat background reads best).
"""
import argparse, json, math, subprocess, sys
import numpy as np

W = 240
PROPS = ["x", "y", "w", "h", "ink"]


def _pw(k): return (f"power{k}.in", lambda u: u ** (k + 1))
def _pwo(k): return (f"power{k}.out", lambda u: 1 - (1 - u) ** (k + 1))
def _pwio(k): return (f"power{k}.inOut", lambda u: 2 ** k * u ** (k + 1) if u < 0.5 else 1 - (-2 * u + 2) ** (k + 1) / 2)
def _back(s): return (f"back.out({s:.1f})", lambda u: 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2)
def _elastic(p): return (f"elastic.out(1,{p})", lambda u: 0 if u <= 0 else 1 if u >= 1 else 2 ** (-10 * u) * math.sin((u - p / 4) * 2 * math.pi / p) + 1)


EASES = [("none", lambda u: u)] + [e for k in (1, 2, 3, 4) for e in (_pw(k), _pwo(k), _pwio(k))] + [
    ("sine.out", lambda u: math.sin(u * math.pi / 2)), ("sine.inOut", lambda u: -(math.cos(math.pi * u) - 1) / 2),
    ("expo.out", lambda u: 1 if u >= 1 else 1 - 2 ** (-10 * u)), ("circ.out", lambda u: math.sqrt(max(0.0, 1 - (u - 1) ** 2)))] + \
    [_back(0.5 + i * 0.1) for i in range(26)] + [_elastic(p) for p in (0.2, 0.25, 0.3, 0.4, 0.5)]


def remotion(ease):
    """the Remotion way to write a GSAP ease name"""
    if ease == "none": return "Easing.linear"
    if ease.startswith("power"):
        k = int(ease[5]) + 1; kind = ease.split(".")[1]
        poly = "Easing.quad" if k == 2 else "Easing.cubic" if k == 3 else f"Easing.poly({k})"
        return {"in": f"Easing.in({poly})", "out": f"Easing.out({poly})", "inOut": f"Easing.inOut({poly})"}[kind]
    if ease.startswith("back.out"): return f"Easing.out(Easing.back({ease[9:-1]}))  or spring({{damping: 12}})"
    if ease.startswith("elastic"): return "spring({damping: 6-9, stiffness: 120-200}) (elastic)"
    return {"sine.out": "Easing.out(Easing.sin)", "sine.inOut": "Easing.inOut(Easing.sin)", "expo.out": "Easing.out(Easing.exp)",
            "circ.out": "Easing.out(Easing.circle)"}.get(ease, ease)


def probe_fps(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    n, d = (r or "30/1").split("/")[:2]
    return float(n) / float(d or 1)


def read(path, start, seconds, roi):
    x, y, w, h = roi
    ww = min(W, w); hh = max(2, int(round(h * ww / w / 2)) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start}", "-i", path, "-t", f"{seconds}", "-vf", f"crop={w}:{h}:{x}:{y},scale={ww}:{hh}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (ww * hh * 3)
    return np.frombuffer(raw[: n * ww * hh * 3], np.uint8).reshape(n, hh, ww, 3).astype(np.int16), ww, hh


def track(path, start, seconds, roi, bg=None, thr=24):
    fps = probe_fps(path)
    fs, ww, hh = read(path, start, seconds, roi)
    if not len(fs): sys.exit(f"no frames between {start}s and {start + seconds}s: pick a window inside the video")
    k = roi[2] / ww
    if bg is None:
        f0 = fs[0]; border = np.concatenate([f0[:2].reshape(-1, 3), f0[-2:].reshape(-1, 3), f0[:, :2].reshape(-1, 3), f0[:, -2:].reshape(-1, 3)])
        bg = np.median(border, 0)
    rows = []
    for i, f in enumerate(fs):
        d = np.abs(f - bg).max(-1); ink = float(d.mean()); t = round(start + i / fps, 3)
        ys, xs = np.nonzero(d > thr)
        if len(xs) < 4: rows.append({"t": t, "x": None, "y": None, "w": 0.0, "h": 0.0, "ink": round(ink, 2)}); continue
        x0, x1 = np.quantile(xs, [0.01, 0.99]); y0, y1 = np.quantile(ys, [0.01, 0.99])
        rows.append({"t": t, "x": round(roi[0] + (x0 + x1 + 1) / 2 * k, 1), "y": round(roi[1] + (y0 + y1 + 1) / 2 * k, 1),
                     "w": round((x1 - x0 + 1) * k, 1), "h": round((y1 - y0 + 1) * k, 1), "ink": round(ink, 2)})
    return fps, bg, rows


def fit(rows, idx, v, prop, fps, a, b):
    v0, v1 = v[a], v[b]; span = v1 - v0
    p = [(x - v0) / span for x in v[a:b + 1]]
    u = [i / max(1, len(p) - 1) for i in range(len(p))]
    fits = sorted(((math.sqrt(sum((x - f(u[i])) ** 2 for i, x in enumerate(p)) / len(p)), name) for name, f in EASES))
    return {"prop": prop, "from": round(v0, 1), "to": round(v1, 1), "start_s": rows[idx[a]]["t"], "duration_s": round((idx[b] - idx[a]) / fps, 3),
            "frames": idx[b] - idx[a], "overshoot_pct": round(max(0, max(p) - 1) * 100, 1), "anticipation_pct": round(max(0, -min(p)) * 100, 1),
            "ease": fits[0][1], "rmse": round(fits[0][0], 3), "remotion": remotion(fits[0][1]), "next": [f"{n} {r:.3f}" for r, n in fits[1:3]],
            "curve": [round(p[round(i / 20 * (len(p) - 1))], 3) for i in range(21)]}


def fit_moves(rows, prop, fps, min_change, quant):
    """stretches of change separated by holds of >= 0.15 s (shorter stills are the turn at an overshoot's peak);
    a stretch that returns to where it began is a pulse (peak and length, no ease)"""
    idx = [i for i, r in enumerate(rows) if r[prop] is not None]; v = [rows[i][prop] for i in idx]; out = []; i = 0
    hold = max(3, round(0.15 * fps))
    while i < len(v) - 1:
        if abs(v[i + 1] - v[i]) <= quant: i += 1; continue
        b, still = i + 1, 0
        j = i + 1
        while j < len(v) - 1 and still < hold:
            if abs(v[j + 1] - v[j]) <= quant: still += 1
            else: still, b = 0, j + 1
            j += 1
        span = v[b] - v[i]
        peak = max(v[i:b + 1], key=lambda x: abs(x - v[i]))
        a = i
        while a < b - 2 and abs(v[a + 1] - v[a]) < 0.03 * abs(span): a += 1     # compression creep before the move
        if abs(span) >= min_change: out.append(fit(rows, idx, v, prop, fps, a, b))
        elif abs(peak - v[i]) >= min_change:
            out.append({"prop": prop, "pulse": True, "from": round(v[i], 1), "peak": round(peak, 1), "start_s": rows[idx[i]]["t"],
                        "duration_s": round((idx[b] - idx[i]) / fps, 3), "frames": idx[b] - idx[i]})
        i = b
    return out


def curves(path, start, seconds, roi, bg=None, thr=24):
    fps, bg, rows = track(path, start, seconds, roi, bg, thr)
    min_px = 0.02 * max(roi[2], roi[3]); step = roi[2] / min(W, roi[2])
    moves = sorted((m for k in PROPS for m in (fit_moves(rows, k, fps, 2, 0.5) if k == "ink" else fit_moves(rows, k, fps, min_px, step))), key=lambda m: m["start_s"])
    return {"start": start, "seconds": seconds, "roi": roi, "fps": round(fps, 2), "bg": [float(c) for c in bg], "moves": moves}


def compare(ref, yours):
    family = lambda s: __import__("re").sub(r"\(.*\)|\d", "", s)
    out = []
    for m in ref["moves"]:
        rel = m["start_s"] - ref["start"]
        cand = sorted((x for x in yours["moves"] if x["prop"] == m["prop"] and bool(x.get("pulse")) == bool(m.get("pulse"))),
                      key=lambda x: abs(x["start_s"] - yours["start"] - rel))
        head = {"prop": m["prop"], "at_s": round(rel, 2)}
        if not cand: out.append({**head, "yours": "no matching move"}); continue
        d = cand[0]
        row = {**head, "start_offset_s": round(d["start_s"] - yours["start"] - rel, 3), "duration_frames": f"{m['frames']} -> {d['frames']}"}
        if m.get("pulse") or d.get("pulse"):
            row.update(pulse=True, peak=f"{m.get('peak', m.get('to'))} -> {d.get('peak', d.get('to'))}")
        else:
            row.update(ease=f"{m['ease']} -> {d['ease']}", same_family=family(m["ease"]) == family(d["ease"]),
                       overshoot_pct=f"{m['overshoot_pct']} -> {d['overshoot_pct']}", use=m["remotion"],
                       curve_rmse=round(math.sqrt(sum((x - y) ** 2 for x, y in zip(m["curve"], d["curve"])) / 21), 3))
        out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--seconds", type=float, default=2.0)
    ap.add_argument("--roi", required=True, help="x,y,w,h in video pixels"); ap.add_argument("--thr", type=int, default=24)
    ap.add_argument("--compare"); ap.add_argument("--cstart", type=float); ap.add_argument("--croi"); ap.add_argument("--json")
    a = ap.parse_args()
    roi = [int(v) for v in a.roi.split(",")]
    R = curves(a.video, a.start, a.seconds, roi, thr=a.thr)
    res = {"reference": {**R, "moves": [{k: v for k, v in m.items() if k != "curve"} for m in R["moves"]]}}
    for m in R["moves"]:
        if m.get("pulse"): print(f"{m['prop']:4s} pulse at {m['start_s']:.2f}s {m['frames']}f  {m['from']} -> peak {m['peak']}")
        else: print(f"{m['prop']:4s} {m['start_s']:.2f}s {m['frames']:3d}f  {m['from']} -> {m['to']}  ease {m['ease']} (rmse {m['rmse']})  overshoot {m['overshoot_pct']}%  anticipation {m['anticipation_pct']}%   Remotion: {m['remotion']}")
    if a.compare:
        Y = curves(a.compare, a.cstart if a.cstart is not None else a.start, a.seconds, [int(v) for v in (a.croi or a.roi).split(",")], thr=a.thr)
        res["compare"] = compare(R, Y)
        print("\ncompare (reference -> yours):")
        for r in res["compare"]: print("  " + json.dumps(r, ensure_ascii=False))
    if a.json: json.dump(res, open(a.json, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
