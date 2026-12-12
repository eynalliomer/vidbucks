#!/usr/bin/env python
"""separate.py - split a soundtrack into voice and music (Demucs), so each is measured on its own.

Music under a voice blurs both measurements: Whisper mishears words under a loud bed, and the tempo/beat finder hears
syllables as beats. With --stems, analyze_reference.py measures the beat on the MUSIC stem and transcribes the VOICE
stem. The stems are also useful on their own (a clean voice for re-timing, the bed alone to study a reference's mix).
Uses Demucs (MIT, Meta) - install once: pip install demucs (models download on first use, ~80 MB; a GPU is optional).
Idea from Huanshere/VideoLingo (Apache-2.0), which separates before ASR.

  python tools/separate.py <video-or-audio> [--out dir] [--model htdemucs]     # -> dir/vocals.wav + dir/music.wav
"""
import argparse, glob, os, shutil, subprocess, sys, tempfile


def available():
    try:
        import demucs  # noqa: F401
        return True
    except ImportError:
        return False


def stems(path, out, model="htdemucs"):
    """-> (vocals.wav, music.wav) in `out`, or None when Demucs is not installed or fails"""
    if not available(): return None
    os.makedirs(out, exist_ok=True)
    voc, mus = os.path.join(out, "vocals.wav"), os.path.join(out, "music.wav")
    if os.path.exists(voc) and os.path.exists(mus) and os.path.getmtime(voc) >= os.path.getmtime(path): return voc, mus
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "in.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "2", "-ar", "44100", wav], check=True)
        r = subprocess.run([sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", model, "-o", tmp, wav], capture_output=True, text=True)
        if r.returncode: print(r.stderr[-600:], file=sys.stderr); return None
        v = glob.glob(os.path.join(tmp, model, "*", "vocals.wav")); m = glob.glob(os.path.join(tmp, model, "*", "no_vocals.wav"))
        if not v or not m: return None
        shutil.move(v[0], voc); shutil.move(m[0], mus)
    return voc, mus


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("--out"); ap.add_argument("--model", default="htdemucs")
    a = ap.parse_args()
    if not available(): sys.exit("Demucs is not installed: pip install demucs")
    out = a.out or os.path.splitext(a.src)[0] + "_stems"
    r = stems(a.src, out, a.model)
    if not r: sys.exit("separation failed")
    print(f"voice -> {r[0]}\nmusic -> {r[1]}")


if __name__ == "__main__":
    main()
