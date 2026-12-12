#!/usr/bin/env python
"""motion_check.py - two motion faults the global "life" number cannot see. Used by quality_gate.py; runs alone too.

  settle   (motion / layers / board films) every designed shot gives the eye a beat: once things land, the picture
           holds still for a moment before the next change. A shot whose longest still stretch is under 0.5 s never
           lets the viewer read it. Do not fix this by adding a float to pass the life check: hold the landed frame.
           (Idea: the settle-hold rule of anything2explainer; written from scratch.)
  freeze   one part of the frame stops dead (pixel-identical) for >= 1 s while the rest keeps moving: an AI clip whose
           subject freezes, a stuck overlay, a still pasted over live footage. (Idea: agent-video-toolkit qc.py.)

  python tools/motion_check.py out/video.mp4 [--profile motion]
"""
import argparse, sys
import numpy as np

GRID = (4, 3)                    # columns x rows
MOVE = 0.8                       # mean abs grey change (0..255, 96x54) per 1/15 s: a region counts as moving above this
PIX = 12                         # a pixel changed by more than this (0..255) between steps has moved
PIX_N = 4                        # a step with at least this many moved pixels (of 96x54) has motion: small elements count
SETTLE_MIN = 0.5                 # seconds: the shortest acceptable landed hold in a designed shot
DEAD = 0.15                      # a region whose change stays under this is pixel-frozen
FREEZE_MIN = 1.0                 # seconds
REGION_NAMES = [[f"{v}-{h}" for h in ("left", "centre-left", "centre-right", "right")] for v in ("top", "middle", "bottom")]


def runs(mask):
    """[(start, end)] index runs where mask is True"""
    out, s = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and s is None: s = i
        if not m and s is not None: out.append((s, i)); s = None
    return out


def settle(gf, fps, shots):
    """gf: grey frames (n, h, w) float; shots: [(start_s, end_s)]. -> [(start_s, end_s, longest_hold_s)]"""
    bad = []
    for s, e in shots:
        i0, i1 = int(s * fps) + 1, int(e * fps) - 1          # leave the cut frames out
        seg = gf[i0:i1]
        if e - s < 1.2 or len(seg) < 4: continue
        moved = (np.abs(np.diff(seg, axis=0)) > PIX).sum((1, 2)) >= PIX_N
        if not moved.any(): continue                         # a still shot is the life check's business
        hold = max((b - a for a, b in runs(~moved)), default=0) / fps
        if hold < SETTLE_MIN: bad.append((s, e, round(hold, 2)))
    return bad


def freeze(gf, fps, shots):
    """-> [(t_start, t_end, region_name)] for regions frozen while >= 3 others move"""
    n, h, w = gf.shape
    if n < 3: return []
    cw, ch = w // GRID[0], h // GRID[1]
    d = np.abs(np.diff(gf, axis=0))                          # (n-1, h, w)
    reg = np.stack([d[:, r * ch:(r + 1) * ch, c * cw:(c + 1) * cw].mean((1, 2)) for r in range(GRID[1]) for c in range(GRID[0])], 1)
    out, need = [], max(2, int(FREEZE_MIN * fps))
    for s, e in shots:
        i0, i1 = int(s * fps) + 1, int(e * fps) - 1
        if i1 - i0 < need + 2: continue
        R = reg[i0:i1]
        for k in range(R.shape[1]):
            for a, b in runs(R[:, k] < DEAD):
                if b - a < need: continue
                others = np.delete(R[a:b], k, axis=1)
                moving_others = int(((others > MOVE).mean(0) > 0.6).sum())
                was_alive = R[max(0, a - int(0.5 * fps)):a, k].mean() > MOVE if a > 0 else False
                if moving_others >= 3 and (was_alive or a > 0):
                    out.append((round(s + (a + 1) / fps, 2), round(s + (b + 1) / fps, 2), REGION_NAMES[k // GRID[0]][k % GRID[0]]))
    # merge the same region over touching windows
    out.sort(key=lambda x: (x[2], x[0])); merged = []
    for t0, t1, r in out:
        if merged and merged[-1][2] == r and t0 <= merged[-1][1] + 0.2: merged[-1] = (merged[-1][0], max(t1, merged[-1][1]), r)
        else: merged.append((t0, t1, r))
    return sorted(merged)


def findings(gf, fps, shots, profile):
    """(severity, check, message, fix, t) rows for quality_gate"""
    rows = []
    if profile in ("motion", "layers", "board"):
        for s, e, hold in settle(gf, fps, shots):
            rows.append(("WARN", "settle", f"shot {s:.1f}-{e:.1f} s never settles (longest hold {hold:.2f} s < {SETTLE_MIN} s)",
                         "let the last element land, then hold the frame 15-25 frames before the next change; do not add a float to pass", s))
    for t0, t1, r in freeze(gf, fps, shots):
        rows.append(("WARN", "freeze", f"{r} of the frame is frozen {t0:.1f}-{t1:.1f} s while the rest moves",
                     "a stuck overlay or an AI clip whose subject froze: regenerate the clip or animate that part", t0))
    return rows


def main():
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import analyze_reference as AR
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--profile", default="motion")
    a = ap.parse_args()
    fr, fps = AR.read_frames(a.video, fps=15)
    cuts, _, _ = AR.detect_cuts(fr, fps)
    dur = len(fr) / fps
    bounds = [0.0] + [c / fps for c in cuts] + [dur]
    shots = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1) if bounds[i + 1] - bounds[i] > 0.2]
    gf = fr[:, ::2, ::2].astype(np.float32).mean(3)
    rows = findings(gf, fps, shots, a.profile)
    for sev, chk, msg, fix, t in rows: print(f"{sev:5s} {chk:7s} {msg}\n        -> {fix}")
    print(f"motion check: {len(shots)} shot(s), {len(rows)} finding(s)")


if __name__ == "__main__":
    main()
