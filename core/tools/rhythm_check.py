#!/usr/bin/env python
"""rhythm_check.py - does the RENDER feel templated? The plan scorer judges the plan; this checks what came out.

Edit events are read from the video: hard cuts and gradual transitions (the analyze_reference detectors). Each change
gets a signature: its kind, the length class of the shot that follows (short < 1.5 s, medium, long > 4 s) and that shot's
motion level (still / moving / busy). Two findings, each a WARN in quality_gate:
  metronome  the gaps between changes are near-constant (CV < 0.2 over >= 6 changes): cuts on a timer, not on meaning
  periodic   the same signature pattern returns every 4-16 s (brain_plan.periodicity >= 0.6)

  python tools/rhythm_check.py out/video.mp4 [--json out.json]
"""
import argparse, json, statistics, sys
import numpy as np

import analyze_reference as AR
import brain_plan as BP


def _len_class(d): return "short" if d < 1.5 else "long" if d > 4.0 else "medium"


def events_from_frames(fr, fps, cuts=None):
    """[(t, signature)] for every change, from frames already read (quality_gate passes its own)"""
    if cuts is None: cuts, _, _ = AR.detect_cuts(fr, fps)
    grad = AR.detect_gradual(fr, fps, cuts)
    ch = sorted([(c / fps, "cut") for c in cuts] + [(g["t"], g["kind"].split()[0]) for g in grad])
    dur = len(fr) / fps
    g = fr.astype(np.float32).mean(3)
    d = np.abs(np.diff(g, axis=0)).mean((1, 2)) if len(g) > 1 else np.zeros(1)
    out = []
    for i, (t, kind) in enumerate(ch):
        t1 = ch[i + 1][0] if i + 1 < len(ch) else dur
        i0, i1 = int(t * fps) + 2, max(int(t * fps) + 3, int(t1 * fps) - 2)
        m = float(np.median(d[i0:i1])) if i1 <= len(d) and i1 > i0 else 0.0
        lvl = "still" if m < 0.4 else "busy" if m > 4 else "moving"
        out.append((round(t, 3), f"{kind}|{_len_class(t1 - t)}|{lvl}"))
    return out, dur


def findings(ev, dur):
    f = []; res = {"changes": len(ev)}
    if len(ev) >= 6:
        gaps = [b[0] - a[0] for a, b in zip(ev, ev[1:])]
        cv = statistics.pstdev(gaps) / statistics.mean(gaps) if statistics.mean(gaps) else 0
        res["gap_cv"] = round(cv, 3)
        if cv < 0.2: f.append(f"metronome: changes every ~{statistics.mean(gaps):.1f} s with almost no variation (CV {cv:.2f}); cut on meaning and breathe")
    per = BP.periodicity(ev, dur); res["periodicity"] = per
    if per["peak"] >= 0.6: f.append(f"periodic: the same edit pattern returns every ~{per['period_s']} s ({per['peak']:.0%})")
    res["findings"] = f
    return res


def check(path):
    fr, fps = AR.read_frames(path, fps=15)
    ev, dur = events_from_frames(fr, fps)
    return findings(ev, dur)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--json")
    a = ap.parse_args()
    r = check(a.video)
    for x in r["findings"]: print("WARN", x)
    print(f"rhythm: {r['changes']} changes, gap CV {r.get('gap_cv')}, periodicity {r['periodicity']['peak']}")
    if a.json: json.dump(r, open(a.json, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
