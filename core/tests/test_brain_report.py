import json, os, pathlib, tempfile, unittest
from . import _path  # noqa: F401
from .test_brain_memory import card


class Report(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); d = pathlib.Path(self.tmp.name)
        os.environ["VIDBUCKS_MEMORY"] = str(d / "mem")
        import importlib, brain_memory, brain_report
        self.M = importlib.reload(brain_memory); self.R = importlib.reload(brain_report)
        self.film = d / "videos" / "a"; self.film.mkdir(parents=True)
        self.render = d / "out" / "a.mp4"; (d / "out" / "a.qa").mkdir(parents=True)
        (d / "out" / "a.qa" / "report.json").write_text(json.dumps({"checks": [
            {"severity": "FAIL", "check": "facts"}, {"severity": "WARN", "check": "settle"}, {"severity": "WARN", "check": "settle"},
            {"severity": "INFO", "check": "text"}], "rhythm": {"gap_cv": 0.4, "findings": []}}), encoding="utf-8")
        (self.film / "jury.json").write_text(json.dumps({"score": 7, "notes": [{"p": "P1", "t": 4.2, "note": "weak hook"}]}), encoding="utf-8")
        self.M.save_film(card("a"))

    def tearDown(self):
        os.environ.pop("VIDBUCKS_MEMORY", None); self.tmp.cleanup()

    def test_collect_reads_gate_and_jury(self):
        r = self.R.collect(self.film, self.render, tools=("gate", "jury"))
        self.assertEqual(r["gates"]["fail"], 1); self.assertEqual(r["gates"]["warn"], 2)
        self.assertEqual(sorted(r["gates"]["checks"]), ["facts", "settle"])
        self.assertEqual(r["jury"]["score"], 7); self.assertEqual(r["rhythm"]["gap_cv"], 0.4)

    def test_failed_tool_is_partial(self):
        r = self.R.collect(self.film, self.render, tools=("gate", "slide"))
        self.assertIn("error", r["slide"]); self.assertEqual(r["gates"]["fail"], 1)

    def test_record_adds_round(self):
        rnd = self.R.record("a", self.R.collect(self.film, self.render, tools=("gate",)))
        self.assertEqual(rnd["round"], 1)
        self.assertEqual(self.M.load_film("a")["rounds"][0]["gates"]["fail"], 1)


if __name__ == "__main__":
    unittest.main()
