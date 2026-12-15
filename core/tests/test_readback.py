import pathlib, shutil, subprocess, tempfile, unittest
from . import _path  # noqa: F401
import readback as RB


def make(path, segs):
    """segs: [(kind, seconds)] kind = moving | static | noise, concatenated with hard cuts"""
    inputs, parts = [], []
    for i, (kind, d) in enumerate(segs):
        inputs += ["-f", "lavfi", "-i", f"color=c=navy:s=320x180:r=25:d={d}", "-f", "lavfi", "-i", f"color=c=white:s=60x60:r=25:d={d}"]
        if kind == "noise":
            parts.append(f"[{2 * i}]noise=alls=90:allf=t+u,hue=s=3[v{i}];[{2 * i + 1}]nullsink")
        else:
            x = "'10+t*90'" if kind == "moving" else "130"
            parts.append(f"[{2 * i}][{2 * i + 1}]overlay=x={x}:y=60[v{i}]")
    fc = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[o]", "-pix_fmt", "yuv420p", str(path)], check=True)


def beat(meaning, layout, d=2.0, text=""):
    return {"meaning": meaning, "device": {"layout": layout}, "duration_s": d, "text": text}


class Readback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); d = pathlib.Path(cls.tmp.name)
        cls.vid = d / "r.mp4"
        make(cls.vid, [("moving", 2), ("moving", 2), ("static", 2), ("moving", 2), ("noise", 2), ("static", 2)])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def plan(self):
        return {"beats": [beat("number", "number", text="it fell by seventy percent"),
                          beat("emotion", "photo"), beat("turn", "title"), beat("number", "stat", text="seventy three percent"),
                          beat("place", "map"), beat("list", "map")]}

    def spans(self):
        return [{"text": "73%", "start": 0.5, "end": 1.5}, {"text": "73%", "start": 6.5, "end": 7.5}]

    def test_number_on_screen_differs_from_voice(self):
        r = RB.check(str(self.vid), self.plan(), spans=self.spans())
        b1, b4 = r["beats"][0], r["beats"][3]
        self.assertEqual(b1["status"], "mismatch", b1)
        self.assertEqual(b4["status"], "ok", b4)

    def test_static_turn_is_weak(self):
        r = RB.check(str(self.vid), self.plan(), spans=self.spans())
        self.assertEqual(r["beats"][2]["status"], "weak", r["beats"][2])
        self.assertEqual(r["beats"][1]["status"], "ok")

    def test_photo_textured_map_is_mismatch(self):
        r = RB.check(str(self.vid), self.plan(), spans=self.spans())
        self.assertEqual(r["beats"][4]["status"], "mismatch", r["beats"][4])
        self.assertEqual(r["beats"][5]["status"], "ok", r["beats"][5])     # a flat graphic keeps its promise
        self.assertEqual(r["summary"]["mismatch"], 2)

    def test_no_number_on_screen_is_weak_and_no_ocr_skips(self):
        p = {"beats": [beat("number", "number", text="seventy")]}
        self.assertEqual(RB.check(str(self.vid), p, spans=[])["beats"][0]["status"], "weak")
        out = RB.judge(p["beats"], [(0, 2)], ["seventy"], [[]], [None], [None], ocr_ok=False)
        self.assertEqual(out[0]["status"], "ok")

    def test_timing_words_are_the_voice(self):
        p = {"beats": [beat("number", "number")]}
        timing = {"words": [{"w": "seventy", "s": 0.3, "e": 0.6}, {"w": "three", "s": 0.6, "e": 0.9}, {"w": "percent", "s": 0.9, "e": 1.2}]}
        r = RB.check(str(self.vid), p, timing, spans=[{"text": "73%", "start": 0.5, "end": 1.5}])
        self.assertEqual(r["beats"][0]["status"], "ok", r["beats"][0])

    @unittest.skipUnless(shutil.which("tesseract"), "no tesseract")
    def test_ocr_reads_a_burned_card(self):
        d = pathlib.Path(self.tmp.name) / "card.mp4"
        try:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=640x360:r=25:d=2",
                            "-vf", "drawtext=expansion=none:text='73%':fontsize=120:fontcolor=black:x=(w-tw)/2:y=(h-th)/2",
                            "-pix_fmt", "yuv420p", str(d)], check=True, capture_output=True)
        except subprocess.CalledProcessError:
            self.skipTest("ffmpeg without drawtext")
        r = RB.check(str(d), {"beats": [beat("number", "number", text="seventy percent")]})
        self.assertEqual(r["beats"][0]["status"], "mismatch", r)


if __name__ == "__main__":
    unittest.main()
