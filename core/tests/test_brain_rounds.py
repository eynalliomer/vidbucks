import os, tempfile, unittest
from . import _path  # noqa: F401
from .test_brain_memory import card


class Rounds(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); os.environ["VIDBUCKS_MEMORY"] = self.tmp.name
        import importlib, brain_memory; self.M = importlib.reload(brain_memory)
        self.M.save_film(card("a"))

    def tearDown(self):
        os.environ.pop("VIDBUCKS_MEMORY", None); self.tmp.cleanup()

    def outcomes(self):
        return [r["outcome"] for r in self.M.load_film("a")["rounds"]]

    def test_add_round_numbers(self):
        self.M.add_round("a", {"gates": {"fail": 1}}); r = self.M.add_round("a", {"gates": {"fail": 0}})
        self.assertEqual(r["round"], 2); self.assertEqual(self.outcomes(), ["pending", "pending"])

    def test_revise_then_approve(self):
        self.M.add_round("a", {"gates": {"fail": 1}})
        self.M.revise("a", "hold the landed frames longer", outcome="approved")
        self.M.add_round("a", {"gates": {"fail": 0}})
        self.M.approve("a", by="omer")
        self.assertEqual(self.outcomes(), ["revised", "approved"])

    def test_approve_without_revision_supersedes_unkept(self):
        self.M.add_round("a", {"kept": False}); self.M.add_round("a", {"kept": True})
        self.M.approve("a", by="omer")
        self.assertEqual(self.outcomes(), ["superseded", "approved"])

    def test_drop(self):
        self.M.add_round("a", {})
        self.M.drop("a", why="topic cancelled")
        f = self.M.load_film("a")
        self.assertEqual(f["status"], "dropped"); self.assertEqual(self.outcomes(), ["dropped"])

    def test_publish(self):
        self.M.add_round("a", {}); self.M.approve("a", by="omer"); self.M.publish("a")
        self.assertEqual(self.M.load_film("a")["status"], "published"); self.assertEqual(self.outcomes(), ["published"])


if __name__ == "__main__":
    unittest.main()
