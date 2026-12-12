#!/usr/bin/env python
"""provenance.py - measured clues to HOW a video and each of its shots were made, before anyone looks.

File level (ffprobe tags): the generator, editor, renderer, camera or platform a file names about itself (Kling, Veo,
CapCut, Remotion, an iPhone make/model, a YouTube or TikTok transcode), an AIGC label, and whether the file was
re-encoded by a platform. Strong evidence when present; platforms strip most of it, so absence proves nothing.

Shot level (pixels): sensor noise (Immerkaer estimate on smooth areas), flat-colour share, palette size, duplicated
frames (a 24 fps source pulled down to 30) and whether the motion is a camera move over a still. From these a PRIOR for
shot_review's `method` (code_render, still_motion, live_action, ai_video ...) with its reasons; shot_review asks the
agent to look harder where the prior is unsure and warns when an answer contradicts a strong prior.
Idea and feature set after JuneYaooo/rea-video probe.py / features.py / classify.py (Apache-2.0); written from scratch.

  python tools/provenance.py <video>                 # file tags + a prior per shot (cuts measured here)
"""
import json, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

SIGNS = [  # (pattern, category, label): names tools write about themselves in container tags
    (r"kling|kuaishou", "generator", "Kling"), (r"dreamina|jimeng|seedance", "generator", "Seedance/Dreamina"),
    (r"hailuo|minimax", "generator", "MiniMax/Hailuo"), (r"\bveo\b|synthid|deepmind", "generator", "Google Veo"),
    (r"\bsora\b", "generator", "OpenAI Sora"), (r"runway", "generator", "Runway"), (r"pika ?(labs|art)", "generator", "Pika"),
    (r"pixverse", "generator", "PixVerse"), (r"luma|dream ?machine", "generator", "Luma"), (r"vidu", "generator", "Vidu"),
    (r"higgsfield", "generator", "Higgsfield"), (r"capcut|jianying", "editor", "CapCut"), (r"premiere|adobe", "editor", "Adobe"),
    (r"final ?cut|imovie", "editor", "Apple editor"), (r"davinci|resolve", "editor", "DaVinci Resolve"),
    (r"remotion", "renderer", "Remotion"), (r"blender", "renderer", "Blender"), (r"after ?effects", "renderer", "After Effects"),
    (r"hyperframes|puppeteer|playwright|headless ?chrom", "renderer", "Headless browser"),
    (r"obs ?studio", "screen", "OBS"), (r"screen ?record|quicktime player", "screen", "Screen recorder"),
    (r"ISO Media file produced by Google", "platform", "YouTube"), (r"\bvid:v[0-9a-z]{8,}|bytedance|douyin|tiktok", "platform", "TikTok/Douyin"),
    (r"instagram|facebook", "platform", "Instagram/Facebook")]
CAMERA_KEYS = ("com.apple.quicktime.make", "com.apple.quicktime.model", "make", "model", "com.android.manufacturer", "com.android.model")
TYPED = {"title", "description", "comment", "synopsis", "keywords", "artist", "album", "genre", "copyright"}


def file_tags(path):
    """{category: [labels]}, aigc, transcoded, the raw self-written tags"""
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout or "{}")
    tags = {f"format.{k}": str(v) for k, v in ((j.get("format") or {}).get("tags") or {}).items()}
    for i, s in enumerate(j.get("streams") or []):
        tags.update({f"stream{i}.{k}": str(v) for k, v in (s.get("tags") or {}).items()})
    found, aigc = {}, None
    for k, v in tags.items():
        short = k.split(".", 1)[1].lower()
        if short in CAMERA_KEYS: found.setdefault("camera", []).append(f"{short}={v}")
        if "aigc" in short or "ai_generated" in short or re.search(r'"label"\s*:\s*"?[123]', v, re.I): aigc = v[:200]
        if short in TYPED: continue                                     # typed text names a topic, not a tool
        for pat, cat, label in SIGNS:
            if re.search(pat, v, re.I) and label not in found.get(cat, []): found.setdefault(cat, []).append(label)
    enc = " ".join(v for k, v in tags.items() if k.endswith(("encoder", "handler_name")))
    transcoded = bool(found.get("platform"))           # a platform re-encode wipes sensor noise; plain ffmpeg muxing (Lavf) does not say that
    return {"found": found, "aigc": aigc, "transcoded": transcoded, "encoder": enc[:160]}


def noise_sigma(g):
    """Immerkaer fast noise estimate (std of additive noise) on the smoothest 60 % of a grey frame (float)"""
    if g.shape[0] < 8 or g.shape[1] < 8: return 0.0
    k = g[:-2, :-2] - 2 * g[:-2, 1:-1] + g[:-2, 2:] - 2 * g[1:-1, :-2] + 4 * g[1:-1, 1:-1] - 2 * g[1:-1, 2:] + g[2:, :-2] - 2 * g[2:, 1:-1] + g[2:, 2:]
    gx = np.abs(g[1:-1, 2:] - g[1:-1, :-2]); gy = np.abs(g[2:, 1:-1] - g[:-2, 1:-1]); mag = gx + gy
    m = mag < np.percentile(mag, 60)
    return float(np.sqrt(np.pi / 2) * np.abs(k[m]).mean() / 6) if m.sum() > 100 else 0.0


def frame_feats(rgb):
    """flat-colour share, palette size (5-bit colours covering 95 % of pixels), noise"""
    g = rgb.astype(np.float32).mean(2)
    gx = np.abs(np.diff(g, axis=1))[:-1, :]; gy = np.abs(np.diff(g, axis=0))[:, :-1]
    flat = float(((gx + gy) < 1.0).mean())
    q = (rgb >> 3).astype(np.int32); codes = q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]
    cnt = np.sort(np.bincount(codes.ravel()))[::-1]; pal = int(np.searchsorted(np.cumsum(cnt), 0.95 * cnt.sum()) + 1)
    return {"flat": round(flat, 3), "palette": pal, "noise": round(noise_sigma(g), 2)}


def grab(path, t, w=640, h=360):
    """the centre w x h of a frame at FULL resolution: scaling would average the sensor noise away"""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", f"crop='min(iw,{w})':'min(ih,{h})'", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(r) < w * h * 3: return None
    return np.frombuffer(r[: w * h * 3], np.uint8).reshape(h, w, 3)


def dup_ratio(path, s, e):
    """share of frames identical to the previous one at the file's own rate (pulldown, held animation, stutter)"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-i", path, "-t", f"{min(2.0, max(0.3, e - s)):.3f}", "-vf", "scale=96:54,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (96 * 54)
    if n < 6: return None
    f = np.frombuffer(raw[: n * 96 * 54], np.uint8).reshape(n, 54, 96).astype(np.int16)
    d = np.abs(np.diff(f, axis=0)).mean((1, 2))
    moving = d > 0.6
    if moving.mean() < 0.2: return None                                      # a still shot says nothing about cadence
    return round(float((d < 0.15).mean()), 2)


def shot_prior(path, s, e, gf=None, fps=None, transcoded=False):
    """{"method": guess, "sure": 0..1, "reasons": [...], "features": {...}}"""
    mid = grab(path, (s + e) / 2)
    if mid is None: return None
    F = frame_feats(mid); F["dup"] = dup_ratio(path, s, e)
    cam = None
    if gf is not None and fps:
        import slide_check as SC
        step = max(1, int(0.4 * fps)); i0, i1 = int(s * fps) + 1, int(e * fps) - 1
        votes = [SC.camera_only(gf[i], gf[i + step]) for i in range(i0, i1 - step, step)]
        votes = [v for v in votes if v is not None]
        cam = round(sum(votes) / len(votes), 2) if votes else None
    F["camera_only"] = cam
    R = []
    if cam is not None and cam >= 0.7:
        g, sure = "still_motion", 0.75; R.append(f"{cam:.0%} of the motion is a zoom/pan of one picture (Ken Burns)")
    elif F["flat"] >= 0.55 and F["palette"] <= 40 and F["noise"] < 1.0:
        g, sure = "code_render", 0.8; R.append(f"{F['flat']:.0%} flat colour, {F['palette']} colours, no sensor noise: drawn or coded graphics")
    elif F["noise"] >= 1.6 and not transcoded:
        g, sure = "live_action", 0.6; R.append(f"sensor noise {F['noise']} on smooth areas: a camera recorded it")
    elif F["noise"] >= 1.6:
        g, sure = "live_action", 0.45; R.append(f"noise {F['noise']} survives a platform re-encode: probably filmed")
    elif F["noise"] >= 1.0 and F["flat"] < 0.4:
        g, sure = "live_action", 0.4; R.append(f"some grain ({F['noise']}) on a rich picture: likely filmed, then compressed")
    elif F["noise"] < 0.6 and F["flat"] < 0.4:
        g, sure = "ai_video", 0.35; R.append(f"rich picture with almost no noise ({F['noise']}): generated or heavily denoised (a re-encode also wipes noise)")
    else:
        g, sure = "unknown", 0.2; R.append("no clear signal")
    if F["dup"] and 0.12 <= F["dup"] <= 0.3: R.append(f"{F['dup']:.0%} repeated frames: a 24 fps source shown at 30 (pulldown) or held animation")
    if transcoded: R.append("platform re-encode: noise evidence is weak")
    return {"method": g, "sure": sure, "reasons": R, "features": F}


def main():
    import analyze_reference as AR
    if len(sys.argv) < 2: sys.exit(__doc__)
    path = sys.argv[1]
    P = file_tags(path); print("file:", json.dumps(P, ensure_ascii=False))
    fr, fps = AR.read_frames(path, fps=15)
    cuts, _, _ = AR.detect_cuts(fr, fps); dur = len(fr) / fps
    b = [0.0] + [c / fps for c in cuts] + [dur]
    gf = fr.astype(np.float32).mean(3)
    for i in range(len(b) - 1):
        if b[i + 1] - b[i] < 0.4: continue
        p = shot_prior(path, b[i], b[i + 1], gf, fps, P["transcoded"])
        if p: print(f"{b[i]:6.1f}-{b[i + 1]:6.1f}s  {p['method']:12s} sure {p['sure']:.2f}  " + "; ".join(p["reasons"]))


if __name__ == "__main__":
    main()
