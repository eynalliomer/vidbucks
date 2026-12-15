#!/usr/bin/env python
"""readback.py - reads a render back against its edit plan: does each beat SHOW what it SAYS?

Per beat window (cumulative duration_s of edit_plan.json beats):
  number beat   no number on screen -> weak (voice-only is allowed, so not a mismatch);
                a number on screen that the spoken words of the window do not contain -> mismatch
  turn beat     visible change (max frame difference in the window vs its first frame) below the film's
                20th percentile -> weak
  map / chart   the layout promises a flat graphic; a photo-textured frame (flat < 0.3 and palette > 150) -> mismatch
Spoken words come from timing.json words [{w, s, e}]; without timing the beat's own "text"/"line" field is used.
OCR uses quality_gate.burned_text (Apple Vision or tesseract); without OCR the number rules are skipped, not failed.

  python tools/readback.py <render.mp4> <edit_plan.json> [--timing timing.json]
"""
import json, os, subprocess, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import facts_check as FC          # noqa: E402

GRAPHIC_LAYOUTS = {"map", "chart", "bars", "diagram", "route"}


def windows(plan):
    t, out = 0.0, []
    for b in plan.get("beats") or []:
        d = float(b.get("duration_s") or 0)
        out.append((t, t + d)); t += d
    return out


def spoken(timing, s, e, beat):
    if timing and timing.get("words"):
        return " ".join(w.get("w", "") for w in timing["words"] if s - 0.25 <= float(w.get("s", 0)) < e)
    return str(beat.get("text") or beat.get("line") or "")


def _gray(path, t, w=160, h=90):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", path, "-frames:v", "1",
                        "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(r[: w * h], np.uint8).reshape(h, w).astype(np.float32) if len(r) >= w * h else None


def change_energy(path, s, e, n=5):
    """max mean abs difference of frames in [s, e) against the window's first frame (0..255)"""
    a = _gray(path, s + 0.05)
    if a is None: return None
    best = 0.0
    for k in range(1, n + 1):
        b = _gray(path, s + (e - s) * k / (n + 1))
        if b is not None: best = max(best, float(np.abs(b - a).mean()))
    return round(best, 2)


def look(path, s, e):
    from provenance import grab, frame_feats
    t = (s + e) / 2
    rgb = grab(path, t)
    if rgb is None:                                           # smaller than 640x360: read the whole frame at its own size
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
        try: w, h = int(r[0]), int(r[1])
        except (ValueError, IndexError): return None
        rgb = grab(path, t, w, h)
    return frame_feats(rgb) if rgb is not None else None


def ocr_spans(path, dur):
    try:
        from quality_gate import burned_text
        spans, how = burned_text(path, dur, every=0.5)
        return spans, how
    except Exception as ex:                                   # noqa: BLE001
        return None, f"not checked ({ex})"


def screen_numbers(spans, s, e):
    out = []
    for sp in spans or []:
        if sp["end"] >= s and sp["start"] < e:
            out += [v for v, marked in FC.digit_numbers(sp["text"]) if marked or not (float(v).is_integer() and 0 <= v <= 10)]
    return out


def judge(beats, wins, said, nums, energy, looks, ocr_ok):
    """pure rules -> per-beat findings (kept apart from video reading so it is testable)"""
    turns = [energy[i] for i, b in enumerate(beats) if energy[i] is not None]
    p20 = float(np.percentile(turns, 20)) if len(turns) >= 3 else None
    res = []
    for i, b in enumerate(beats):
        m = b.get("meaning"); lay = (b.get("device") or {}).get("layout")
        st, why = "ok", []
        if m == "number" and ocr_ok:
            pool = FC.values(said[i])
            if not nums[i]:
                st = "weak"; why.append("no number on screen")
            else:
                bad = [v for v in nums[i] if not FC.known(v, pool)]
                if bad and pool:
                    st = "mismatch"; why.append(f"screen shows {bad[0]:g}, voice says {sorted(pool)[0]:g}")
                elif bad:
                    st = "weak"; why.append(f"screen shows {bad[0]:g}, no number in the voice")
        if m == "turn" and energy[i] is not None and p20 is not None and energy[i] <= p20 and st == "ok":
            st = "weak"; why.append(f"little visible change on a turn ({energy[i]} <= p20 {p20:.2f})")
        L = looks[i]
        if lay in GRAPHIC_LAYOUTS and L and L["flat"] < 0.3 and L["palette"] > 150:
            st = "mismatch"; why.append(f"{lay} promised, photo-textured frame (flat {L['flat']}, palette {L['palette']})")
        res.append({"beat": i + 1, "start": round(wins[i][0], 2), "end": round(wins[i][1], 2), "meaning": m, "layout": lay,
                    "status": st, "why": why})
    return res


def check(render, plan, timing=None, spans=None):
    beats = plan.get("beats") or []
    wins = windows(plan); dur = wins[-1][1] if wins else 0.0
    ocr_how = "given"
    if spans is None and any(b.get("meaning") == "number" for b in beats):
        spans, ocr_how = ocr_spans(render, dur)
    ocr_ok = spans is not None
    said = [spoken(timing, s, e, b) for b, (s, e) in zip(beats, wins)]
    nums = [screen_numbers(spans, s, e) for s, e in wins]
    energy = [change_energy(render, s, e) if e - s > 0.2 else None for s, e in wins]
    looks = [look(render, s, e) if (b.get("device") or {}).get("layout") in GRAPHIC_LAYOUTS else None for b, (s, e) in zip(beats, wins)]
    beats_out = judge(beats, wins, said, nums, energy, looks, ocr_ok)
    summ = {k: sum(1 for r in beats_out if r["status"] == k) for k in ("ok", "weak", "mismatch")}
    summ["ocr"] = ocr_how if ocr_ok else f"skipped: {ocr_how}"
    return {"beats": beats_out, "summary": summ}


def main():
    a = sys.argv[1:]
    if len(a) < 2: print(__doc__); sys.exit(2)
    timing = json.load(open(a[a.index("--timing") + 1], encoding="utf-8")) if "--timing" in a else None
    r = check(a[0], json.load(open(a[1], encoding="utf-8")), timing)
    for b in r["beats"]:
        if b["status"] != "ok": print(f"beat {b['beat']} [{b['start']}-{b['end']}s] {b['status']}: {'; '.join(b['why'])}")
    print("readback:", r["summary"])


if __name__ == "__main__":
    main()
