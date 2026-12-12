#!/usr/bin/env python
"""slide_check.py - does the render feel like a slideshow? Measured on the video itself, so it works for every kit.

visual_check.py judges the PLAN (visuals.json); this judges what came out. WARN rows, each with a fix:
  transitions   one transition kind at (almost) every cut that is not a plain cut (dissolve after dissolve ...)
  kenburns      the only motion in the shots is the camera (pan / zoom over a still): most moving shots are camera-only
  tiers         a frame stacks three or more text sizes (kicker + title + body): one size should lead
Ideas from bang-motion's anti-PPT bans (MIT) and openmotion's review ladder (Apache-2.0); measured from scratch here.

  python tools/slide_check.py out/video.mp4 [--fingerprint <ref_dir>/fingerprint.json] [--json out.json]
"""
import argparse, collections, json, os, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import analyze_reference as AR

SCALES = [1 + k * 0.004 for k in range(-12, 13)]   # zoom steps tried between two frames 0.4 s apart (+-5 %)


def _zoom(a, s):
    """scale a frame about its centre by s, bilinear"""
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x = np.clip((xx - w / 2) / s + w / 2, 0, w - 1.001); y = np.clip((yy - h / 2) / s + h / 2, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int); fx, fy = x - x0, y - y0
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)


def _shift(a, b):
    """integer shift (dy, dx) that moves a onto b (phase correlation)"""
    F = np.fft.fft2(a - a.mean()) * np.conj(np.fft.fft2(b - b.mean()))
    r = np.fft.ifft2(F / (np.abs(F) + 1e-6)).real
    dy, dx = np.unravel_index(np.argmax(r), r.shape)
    h, w = a.shape
    return (dy - h if dy > h // 2 else dy), (dx - w if dx > w // 2 else dx)


def textured(a):
    """share of the frame with picture detail: a photo is textured, a flat background with one element is not"""
    gy, gx = np.abs(np.diff(a, axis=0))[:, :-1], np.abs(np.diff(a, axis=1))[:-1, :]
    return float(((gx + gy) > 6).mean())


def camera_only(a, b):
    """True when b is a zoomed/panned copy of a (the camera moved over a still), False when something moved on its
    own, None when nothing moved or the frame has too little detail to tell"""
    m = 8
    raw = np.abs(a - b)[m:-m, m:-m].mean()
    if raw < 1.5 or textured(a) < 0.10: return None
    best = raw
    for s in SCALES:
        z = _zoom(a, s); dy, dx = _shift(b, z)
        for ey in (-1, 0, 1):
            for ex in (-1, 0, 1):
                best = min(best, np.abs(np.roll(z, (dy + ey, dx + ex), (0, 1)) - b)[m:-m, m:-m].mean())
    return bool(best < 0.55 * raw)


def kenburns(gf, fps, shots):
    """-> (camera_only_shots, moving_shots)"""
    cam, moving = 0, 0
    step = max(1, int(0.4 * fps))
    for s, e in shots:
        i0, i1 = int(s * fps) + 1, int(e * fps) - 1
        votes = [camera_only(gf[i], gf[i + step]) for i in range(i0, i1 - step, step)]
        votes = [v for v in votes if v is not None]
        if not votes: continue
        moving += 1
        if sum(votes) / len(votes) >= 0.6: cam += 1
    return cam, moving


def text_tiers(path, shots, fps):
    """the most text sizes stacked in one frame (tesseract word heights at each shot middle); None without tesseract"""
    tess = shutil.which("tesseract")
    if not tess: return None, []
    worst, rows = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        for k, (s, e) in enumerate(shots):
            png = os.path.join(tmp, f"s{k}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(s + e) / 2:.2f}", "-i", path, "-frames:v", "1", "-vf", "scale=1280:-2", png], capture_output=True)
            if not os.path.exists(png): continue
            tsv = subprocess.run([tess, png, "-", "--psm", "11", "tsv"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            lines = {}                               # one height per text line: its tallest confident word
            for ln in tsv.splitlines()[1:]:
                f = ln.split("\t")
                if len(f) >= 12 and f[0] == "5" and len(f[11].strip()) >= 2 and float(f[10] or -1) >= 60:
                    key = (f[2], f[3], f[4]); lines[key] = max(lines.get(key, 0), int(f[9]))
            hs = list(lines.values())
            if not hs: continue
            tiers = []                               # line heights more than 40 % apart are different tiers
            for h in sorted(hs):
                if not tiers or h > tiers[-1] * 1.4: tiers.append(h)
            if len(tiers) > worst: worst = len(tiers)
            if len(tiers) >= 3: rows.append((round(s, 1), len(tiers)))
    return worst, rows


def check(path, fp=None):
    rows = []
    fr, fps = AR.read_frames(path, fps=15)
    cuts, _, _ = AR.detect_cuts(fr, fps)
    dur = len(fr) / fps
    bounds = [0.0] + [c / fps for c in cuts] + [dur]
    shots = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1) if bounds[i + 1] - bounds[i] > 0.6]
    gf = fr.astype(np.float32).mean(3)                       # 192x108 grey
    # 1 transitions (the same classifier analyze_reference uses, so both tools name a transition the same way)
    trans = (fp or {}).get("transition_list")
    if trans is None:
        with tempfile.TemporaryDirectory() as tmp:
            _, f2, _ = AR.analyze_file(path, "", False, out=tmp)
            trans = json.load(open(os.path.join(tmp, "fingerprint.json"), encoding="utf-8")).get("transition_list", [])
    kinds = collections.Counter(t["kind"] for t in trans if not t["kind"].startswith("jump"))
    total = sum(kinds.values())
    if total >= 5:
        k, n = kinds.most_common(1)[0]
        if k != "hard cut" and n / total >= 0.85:
            rows.append(("WARN", "transitions", f"{n}/{total} scene changes are '{k}': one transition everywhere reads as slides", "cut most changes hard; keep the special transition for act changes and the one wow moment", None))
    # 2 Ken Burns only
    cam, moving = kenburns(gf, fps, shots)
    if moving >= 4 and cam / moving >= 0.6:
        rows.append(("WARN", "kenburns", f"{cam}/{moving} moving shots only pan/zoom over a still", "give shots their own motion (an element enters, builds, changes state); a camera move alone is a slideshow", None))
    # 3 text tiers
    worst, tier_rows = text_tiers(path, shots, fps)
    for t, n in tier_rows[:5]:
        rows.append(("WARN", "tiers", f"{n} text sizes stacked at {t:.1f} s", "one size leads; drop the kicker or the body line, or split them over time", t))
    return rows, {"shots": len(shots), "transitions": dict(kinds), "camera_only_shots": cam, "moving_shots": moving, "max_text_tiers": worst}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--fingerprint"); ap.add_argument("--json")
    a = ap.parse_args()
    fp = json.load(open(a.fingerprint, encoding="utf-8")) if a.fingerprint else None
    rows, stats = check(a.video, fp)
    for sev, chk, msg, fix, t in rows: print(f"{sev:5s} {chk:11s} {msg}\n      -> {fix}")
    print("slide check:", json.dumps(stats))
    if a.json: json.dump({"rows": rows, "stats": stats}, open(a.json, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
