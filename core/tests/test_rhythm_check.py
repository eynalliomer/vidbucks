import pathlib, subprocess, tempfile, unittest
from . import _path  # noqa: F401
import rhythm_check as RC


def make(path, segs):
    """segs: [(color, seconds, moving)] concatenated with hard cuts"""
    parts, inputs = [], []
    for i, (c, d, mov) in enumerate(segs):
        inputs += ["-f", "lavfi", "-i", f"color=c={c}:s=320x180:r=25:d={d}", "-f", "lavfi", "-i", f"color=c=white:s=40x40:r=25:d={d}"]
        x = "'10+t*120'" if mov else "140"
        parts.append(f"[{2 * i}][{2 * i + 1}]overlay=x={x}:y=70[v{i}]")
    fc = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[o]", "-pix_fmt", "yuv420p", str(path)], check=True)


class Rhythm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); d = pathlib.Path(cls.tmp.name)
        cls.periodic = d / "p.mp4"; cls.varied = d / "v.mp4"
        make(cls.periodic, [(c, 2, m) for _ in range(5) for c, m in (("red", True), ("blue", False), ("green", True))])
        make(cls.varied, [("red", 1.2, True), ("blue", 3.6, False), ("green", 2.1, True), ("navy", 4.8, False), ("olive", 1.6, True),
                          ("purple", 3.0, True), ("teal", 2.6, False), ("maroon", 5.2, True), ("gray", 1.4, False), ("orange", 3.3, True)])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_metronome_cuts_found(self):
        r = RC.check(str(self.periodic))
        self.assertTrue(any("metronome" in f or "periodic" in f for f in r["findings"]), r)

    def test_varied_edit_clean(self):
        r = RC.check(str(self.varied))
        self.assertEqual(r["findings"], [], r)


if __name__ == "__main__":
    unittest.main()
