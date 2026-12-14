import json, os, pathlib, tempfile, unittest
from . import _path  # noqa: F401


class Backfill(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.tmp.name)
        os.environ["VIDBUCKS_MEMORY"] = str(self.d / "mem")
        import importlib, brain_memory, brain_backfill
        importlib.reload(brain_memory); self.B = importlib.reload(brain_backfill)

    def tearDown(self):
        os.environ.pop("VIDBUCKS_MEMORY", None); self.tmp.cleanup()

    def film(self):
        f = self.d / "films" / "demo"; f.mkdir(parents=True)
        (f / "script.txt").write_text("Kahve 1555'te geldi.\n\nFincan başına yüzde kırk daha az şeker.\n\nAma köpük her şeydir.\n", encoding="utf-8")
        (f / "timing.json").write_text(json.dumps({"duration": 9.0, "lines": [{"id": 1, "start": 0.4, "end": 3.0}, {"id": 2, "start": 3.2, "end": 6.0}, {"id": 3, "start": 6.2, "end": 8.8}]}), encoding="utf-8")
        (f / "visuals.json").write_text(json.dumps({"acts": [
            {"id": "A1", "lines": [1, 2], "style": "chalkboard", "direction": {"camera": "handheld", "enter": "develop"}},
            {"id": "A2", "lines": [3], "style": "risograph", "direction": {"camera": "static", "enter": "slide"}}],
            "lines": [{"line": 1, "shot": "photo"}, {"line": 2, "shot": "number"}, {"line": 3, "shot": "title"}]}), encoding="utf-8")
        (f / "gate.json").write_text(json.dumps({"checks": [{"severity": "WARN"}, {"severity": "FAIL"}]}), encoding="utf-8")
        return f

    def test_from_visuals(self):
        c = self.B.from_visuals(self.film())
        beats = c["plan"]["beats"]
        self.assertEqual([b["device"]["layout"] for b in beats], ["photo", "number", "title"])
        self.assertEqual(beats[2]["device"]["transition_in"], "act-change")
        self.assertEqual(beats[1]["device"]["transition_in"], "cut")
        self.assertEqual([l["meaning"] for l in c["lines"]], ["time", "number", "turn"])
        self.assertEqual(c["gates"], {"fail": 1, "warn": 1})
        self.assertEqual(c["status"], "draft")
        self.assertAlmostEqual(sum(b["duration_s"] for b in beats), 9.0, delta=0.5)

    def test_dna_from_fingerprint(self):
        fp = {"duration_s": 60, "cuts_per_min": 24.0, "shot_len_median_s": 2.1, "shot_len_p10_s": 0.8, "shot_len_p90_s": 4.5,
              "transitions": {"mix": {"hard cut": 20, "dissolve": 4}}, "brightness_mean": 0.41, "motion_mean": 0.05}
        p = self.d / "fingerprint.json"; p.write_text(json.dumps(fp), encoding="utf-8")
        dna = self.B.dna_from_fingerprint(p, slug="ref1")
        self.assertEqual(dna["pace"]["cuts_per_min"], 24.0)
        self.assertAlmostEqual(dna["transitions"]["hard cut"], 20 / 24, places=3)

    def test_backfill_walks_and_reports(self):
        self.film()
        rep = self.B.backfill(self.d)
        self.assertIn("demo", rep["added"])


if __name__ == "__main__":
    unittest.main()
