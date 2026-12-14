import os, tempfile, unittest
from . import _path  # noqa: F401


def card(name, channel="ch", status="draft", style="swiss-motion", layouts=("photo", "number")):
    beats = [{"lines": [i + 1], "meaning": "statement", "device": {"layout": l, "entrance": "fade", "transition_in": "cut", "camera": "static"},
              "style": style, "duration_s": 3.0} for i, l in enumerate(layouts)]
    return {"film": name, "channel": channel, "input": {"topic": name, "reference": None, "mode": "original"},
            "lines": [{"id": i + 1, "text": f"line {i}", "meaning": "statement"} for i in range(len(layouts))],
            "plan": {"film": name, "mode": "original", "beats": beats}, "kits": ["ShotFilm"], "status": status}


class Memory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); os.environ["VIDBUCKS_MEMORY"] = self.tmp.name
        import importlib, brain_memory; self.M = importlib.reload(brain_memory)

    def tearDown(self):
        os.environ.pop("VIDBUCKS_MEMORY", None); self.tmp.cleanup()

    def test_roundtrip(self):
        self.M.save_film(card("a"))
        self.assertEqual(self.M.load_film("a")["channel"], "ch")

    def test_approve_writes_case_and_identity(self):
        self.M.save_film(card("a", style="art-deco"))
        self.M.approve("a", by="omer")
        self.assertEqual(self.M.load_film("a")["status"], "approved")
        self.assertTrue((self.M.root() / "cases" / "a.json").exists())
        ident = self.M.channel_identity("ch")
        self.assertIn("art-deco", ident["styles"])

    def test_revise_twice_becomes_hard(self):
        self.M.save_film(card("a")); self.M.save_film(card("b"))
        self.M.revise("a", "Every transition is the same; vary them", outcome="approved", channel="ch")
        r = self.M.revise("b", "Every transition is the same; vary them", outcome="approved", channel="ch")
        self.assertEqual(r["strength"], "hard")
        self.assertEqual(len(self.M.rules()), 1)

    def test_rejected_revision_is_avoid(self):
        self.M.save_film(card("a"))
        r = self.M.revise("a", "make it all slow motion", outcome="rejected")
        self.assertEqual(r["strength"], "avoid")

    def test_pending_revision_is_not_a_rule(self):
        self.M.save_film(card("a"))
        self.assertIsNone(self.M.revise("a", "try a red title", outcome="pending"))
        self.assertEqual(self.M.rules(), [])

    def test_query_returns_approved_same_channel_first(self):
        self.M.save_film(card("a", channel="x", status="approved")); self.M.save_film(card("b", channel="ch", status="approved"))
        self.M.save_film(card("c", channel="ch", status="draft"))
        got = [c["film"] for c in self.M.query(channel="ch", k=5)]
        self.assertEqual(got[0], "b"); self.assertNotIn("c", got)


if __name__ == "__main__":
    unittest.main()
