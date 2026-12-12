#!/usr/bin/env python
"""region_motion.py - is the render's motion as big as the reference's, region by region? ("too timid" / "too busy")

--compare measures cuts, tempo and overall motion energy; a remake can match those and still move its elements half as
far (a timid slide, a 3 % push where the reference pushes 15 %). This measures, per region of a 3x3 grid (or one ROI):
  travel   how far the content in the region moves (phase-correlation shifts per 1/12 s, summed, in % of the frame width)
  change   how much the region's picture changes (mean grey difference per step)
for the same window of the reference and of the render, and prints FIX rows where the render moves < 50 % or > 200 %.
Idea after nexu-io/openmotion scripts/measure_motion.py (Apache-2.0); written from scratch without OpenCV.

  python tools/region_motion.py ref.mp4 out/render.mp4 [--ref-start 2 --cand-start 1.5 --seconds 3] [--roi x,y,w,h]
"""
import argparse, json, subprocess, sys
import numpy as np

FPS, W, H = 12, 192, 108


def frames(path, start, seconds, roi=None):
    vf = (f"crop={roi[2]}:{roi[3]}:{roi[0]}:{roi[1]}," if roi else "") + f"fps={FPS},scale={W}:{H},format=gray"
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start}", "-i", path] + (["-t", f"{seconds}"] if seconds else []) + ["-vf", vf, "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (W * H)
    return np.frombuffer(raw[: n * W * H], np.uint8).reshape(n, H, W).astype(np.float32)


def shift(a, b):
    F = np.fft.fft2(a - a.mean()) * np.conj(np.fft.fft2(b - b.mean()))
    r = np.fft.ifft2(F / (np.abs(F) + 1e-6)).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    h, w = a.shape
    return (x - w if x > w // 2 else x), (y - h if y > h // 2 else y), float(r.max())


def measure(fr, grid=(3, 3)):
    """{region: {"travel_pct": .., "change": ..}}"""
    out = {}
    if len(fr) < 3: return out
    gh, gw = H // grid[1], W // grid[0]
    names = [f"{v}-{h}" for v in ("top", "middle", "bottom") for h in ("left", "centre", "right")] if grid == (3, 3) else ["roi"]
    for k in range(grid[0] * grid[1]):
        r, c = divmod(k, grid[0])
        R = fr[:, r * gh:(r + 1) * gh, c * gw:(c + 1) * gw]
        if R.std() < 2: out[names[k]] = {"travel_pct": 0.0, "change": 0.0, "flat": True}; continue
        travel = 0.0
        for i in range(len(R) - 1):
            dx, dy, conf = shift(R[i + 1], R[i])
            if conf > 0.15 and abs(dx) < gw / 3 and abs(dy) < gh / 3: travel += float(np.hypot(dx, dy))
        out[names[k]] = {"travel_pct": round(100 * travel / W, 1), "change": round(float(np.abs(np.diff(R, axis=0)).mean()), 2)}
    return out


def compare(ref, cand):
    rows = []
    for k, m in ref.items():
        c = cand.get(k)
        if not c or m.get("flat"): continue
        for key, floor in (("travel_pct", 2.0), ("change", 1.0)):
            if m[key] < floor: continue                                   # the reference barely moves here
            ratio = c[key] / m[key]
            if ratio < 0.5: rows.append(("FIX", k, key, m[key], c[key], f"too timid: {key} {c[key]} vs reference {m[key]} ({ratio:.0%}) - move further / push harder / animate more of it"))
            elif ratio > 2.0: rows.append(("FIX", k, key, m[key], c[key], f"too busy: {key} {c[key]} vs reference {m[key]} ({ratio:.0%}) - calm it down, shorter travel"))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ref"); ap.add_argument("cand"); ap.add_argument("--ref-start", type=float, default=0.0); ap.add_argument("--cand-start", type=float, default=0.0)
    ap.add_argument("--seconds", type=float, default=0.0, help="window length (default: the whole shorter clip)"); ap.add_argument("--roi"); ap.add_argument("--json")
    a = ap.parse_args()
    roi = [int(v) for v in a.roi.split(",")] if a.roi else None
    grid = (1, 1) if roi else (3, 3)
    fr, fc = frames(a.ref, a.ref_start, a.seconds, roi), frames(a.cand, a.cand_start, a.seconds, roi)
    n = min(len(fr), len(fc)); fr, fc = fr[:n], fc[:n]
    R, C = measure(fr, grid), measure(fc, grid)
    rows = compare(R, C)
    print(f"{'region':14s} {'ref travel%':>11s} {'yours':>7s} {'ref change':>11s} {'yours':>7s}")
    for k in R:
        print(f"{k:14s} {R[k]['travel_pct']:11.1f} {C.get(k, {}).get('travel_pct', 0):7.1f} {R[k]['change']:11.2f} {C.get(k, {}).get('change', 0):7.2f}")
    for r in rows: print(f"FIX  {r[1]}: {r[5]}")
    print(f"region motion: {len(rows)} FIX row(s) over {n / FPS:.1f} s")
    if a.json: json.dump({"ref": R, "cand": C, "fix": rows}, open(a.json, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
