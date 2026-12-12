#!/usr/bin/env python
"""color_match.py - give a render the reference's overall colour: brightness, warm/cool cast, contrast, saturation.

When --compare flags palette or brightness rows, this measures LAB mean and spread over sampled frames of the reference
and of the render, builds ONE affine transform per LAB channel (Reinhard transfer), blends it with --strength and bakes
it into a 3D LUT that ffmpeg applies to every frame. One fixed transform = no flicker, and relative colours (a red coat
against a blue sky) keep their relation. Audio is copied. Images work too.
Method after JuneYaooo/capsule-cinema remake_color_match.py (Apache-2.0); reimplemented with numpy + an ffmpeg LUT.

  python tools/color_match.py --ref ref.mp4 --in out/render.mp4 --out out/render-graded.mp4 [--strength 0.8]
  python tools/color_match.py --ref ref.mp4 --image frame.png --out frame-graded.png
  python tools/color_match.py --ref ref.mp4 --in out/render.mp4 --cube out/match.cube     # only write the LUT
Prints LAB before / after so the change is measured, not guessed.
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np

N_LUT = 33
_M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
_WHITE = np.array([0.95047, 1.0, 1.08883])


def rgb2lab(rgb):
    """rgb in 0..1 (..., 3) -> CIE LAB (D65)"""
    c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    xyz = c @ _M.T / _WHITE
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab2rgb(lab):
    fy = (lab[..., 0] + 16) / 116; fx = fy + lab[..., 1] / 500; fz = fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f ** 3 > 216 / 24389, f ** 3, (116 * f - 16) / (24389 / 27)) * _WHITE
    c = xyz @ np.linalg.inv(_M).T
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055).clip(0, 1)


def frames(path, n=16, w=192, h=108):
    """n frames spread over a video (or the one image), rgb 0..1"""
    if path.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        vf, extra = f"scale={w}:{h}", []
    else:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout or 1)
        vf, extra = f"fps={max(0.05, n / max(d, 0.1)):.4f},scale={w}:{h}", []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    k = len(raw) // (w * h * 3)
    return np.frombuffer(raw[: k * w * h * 3], np.uint8).reshape(k, h, w, 3).astype(np.float32) / 255


def stats(rgb):
    lab = rgb2lab(rgb.reshape(-1, 3))
    return lab.mean(0), lab.std(0) + 1e-6


def describe(rgb):
    m, s = stats(rgb)
    sat = float((rgb.max(-1) - rgb.min(-1)).mean())
    return f"L {m[0]:.0f} (spread {s[0]:.0f})  a {m[1]:+.1f}  b(warm) {m[2]:+.1f}  sat {sat:.2f}"


def make_transform(ref, cand, strength):
    rm, rs = stats(ref); cm, cs = stats(cand)
    scale = 1 + strength * (rs / cs - 1)
    target = cm + strength * (rm - cm)
    return lambda lab: (lab - cm) * scale + target


def write_cube(fn, path):
    g = np.linspace(0, 1, N_LUT)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")            # .cube order: red changes fastest
    rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
    out = lab2rgb(fn(rgb2lab(rgb)))
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"TITLE \"vidbucks color_match\"\nLUT_3D_SIZE {N_LUT}\n")
        f.writelines(f"{x:.6f} {y:.6f} {z:.6f}\n" for x, y, z in out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", required=True, help="reference video or image (the look to reach)")
    ap.add_argument("--in", dest="inp", help="the render to grade"); ap.add_argument("--image", help="an image to grade instead")
    ap.add_argument("--out"); ap.add_argument("--cube", help="write the LUT here (keep it to grade other renders the same way)")
    ap.add_argument("--strength", type=float, default=0.8, help="0 = unchanged, 1 = full match (0.6-0.8 keeps your own look)")
    a = ap.parse_args()
    src = a.image or a.inp
    if not src: sys.exit("give --in <video> or --image <file>")
    ref, cand = frames(a.ref), frames(src)
    if not len(ref) or not len(cand): sys.exit("could not read frames")
    fn = make_transform(ref, cand, a.strength)
    cube = a.cube or os.path.join(tempfile.mkdtemp(), "match.cube")
    write_cube(fn, cube)
    print("ref    ", describe(ref)); print("before ", describe(cand))
    if not a.out:
        print(f"LUT -> {cube}"); return
    esc = cube.replace("\\", "/").replace(":", "\\:")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"lut3d=file='{esc}':interp=tetrahedral"]
    if a.image: cmd += ["-frames:v", "1", a.out]
    else: cmd += ["-map", "0:v", "-map", "0:a?", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", a.out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-800:])
    print("after  ", describe(frames(a.out)))
    print(f"-> {a.out}  (LUT {cube}; re-run analyze_reference --compare to confirm the palette rows)")


if __name__ == "__main__":
    main()
