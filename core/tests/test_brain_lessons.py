import os, tempfile, unittest
from . import _path  # noqa: F401
from .test_brain_memory import card


def film(M, name, layouts, outcome, checks=(), kits=("ShotFilm",)):
    c = card(name, layouts=layouts); c["kits"] = list(kits)
    c["plan"]["beats"][0]["meaning"] = "number"                    # the first beat says a number; layouts[0] shows it
    M.save_film(c)
    M.add_round(name, {"gates": {"fail": len(checks), "warn": 0, "checks": list(checks)}})
    if outcome == "approved": M.approve(name, by="omer")
    elif outcome == "revised": M.revise(name, "the number needs its own card")
    elif outcome == "dropped": M.drop(name, "weak")


class Lessons(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); os.environ["VIDBUCKS_MEMORY"] = self.tmp.name
        import importlib, brain_memory, brain_inventory, brain_lessons
        self.M = importlib.reload(brain_memory); importlib.reload(brain_inventory); self.L = importlib.reload(brain_lessons)

    def tearDown(self):
        os.environ.pop("VIDBUCKS_MEMORY", None); self.tmp.cleanup()

    def test_shared_negative_pattern_becomes_avoid(self):
        for i in range(4): film(self.M, f"neg{i}", ("photo", "title"), "revised" if i % 2 else "dropped")
        film(self.M, "pos", ("number", "title"), "approved")
        ls = self.L.build()
        av = [l for l in ls if l["kind"] == "avoid" and l["value"] == "number->photo"]
        self.assertEqual(len(av), 1, ls); self.assertEqual(av[0]["support"], 4); self.assertEqual(av[0]["share"], 1.0)
        self.assertFalse([l for l in ls if l["feature"] == "style"], ls)     # every film used it: no lesson

    def test_two_films_teach_nothing(self):
        for i in range(2): film(self.M, f"neg{i}", ("photo", "title"), "revised")
        self.assertFalse([l for l in self.L.build() if l["value"] == "number->photo"])

    def test_pending_rounds_are_not_used(self):
        for i in range(4): film(self.M, f"p{i}", ("photo", "title"), "pending")
        self.assertEqual(self.L.build(), [])

    def test_kit_weakness_becomes_one_gap(self):
        for i in range(3): film(self.M, f"k{i}", ("photo", "title"), "approved", checks=("settle",), kits=("SwissKit",))
        ls = self.L.build(write=True)
        kw = [l for l in ls if l["kind"] == "kit_weakness"]
        self.assertEqual([(l["value"], l["check"]) for l in kw], [("SwissKit", "settle")])
        self.L.build(write=True)                                           # second run: no duplicate gap
        import brain_inventory as BI
        self.assertEqual(len([g for g in BI.gaps() if g["meaning"] == "kit:SwissKit"]), 1)
        self.assertTrue((self.M.root() / "lessons.json").exists())


class History(unittest.TestCase):
    def plan(self):
        return {"film": "x", "channel": "ch", "mode": "original", "kits": ["ShotFilm"],
                "beats": [{"meaning": "number", "device": {"layout": "photo"}, "duration_s": 3}]}

    def test_avoid_lesson_costs(self):
        import plan_score as PS
        les = [{"kind": "avoid", "feature": "pair", "value": "number->photo", "support": 4, "share": 1.0, "films": [], "scope": {"channel": None}}]
        h = PS.history(self.plan(), les)
        self.assertEqual(h["score"], 0.95); self.assertTrue(h["findings"])

    def test_no_lessons_no_cost_and_other_channel_ignored(self):
        import plan_score as PS
        self.assertEqual(PS.history(self.plan(), [])["score"], 1.0)
        les = [{"kind": "avoid", "feature": "pair", "value": "number->photo", "support": 4, "share": 1.0, "films": [], "scope": {"channel": "other"}}]
        self.assertEqual(PS.history(self.plan(), les)["score"], 1.0)

    def test_score_adds_history_part_only_with_lessons(self):
        import plan_score as PS
        les = [{"kind": "avoid", "feature": "pair", "value": "number->photo", "support": 4, "share": 1.0, "films": [], "scope": {}}]
        self.assertNotIn("history", PS.score(self.plan(), {})["parts"])
        self.assertEqual(PS.score(self.plan(), {"lessons": les})["parts"]["history"], 0.95)


if __name__ == "__main__":
    unittest.main()
