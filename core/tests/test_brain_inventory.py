import os, tempfile, unittest
from . import _path  # noqa: F401


class Inventory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); os.environ["VIDBUCKS_MEMORY"] = self.tmp.name
        import importlib, brain_memory, brain_inventory
        importlib.reload(brain_memory); self.I = importlib.reload(brain_inventory)
        self.inv = self.I.build()

    def tearDown(self):
        os.environ.pop("VIDBUCKS_MEMORY", None); self.tmp.cleanup()

    def test_sources_present(self):
        kinds = {}
        for it in self.inv["items"]: kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
        self.assertGreaterEqual(kinds.get("tool", 0), 20)
        self.assertEqual(kinds.get("shot_card", 0), 20)
        self.assertEqual(kinds.get("style", 0), 98)
        self.assertGreaterEqual(kinds.get("composition", 0), 10)

    def test_vocabulary(self):
        self.assertTrue(self.I.has(self.inv, "transition_in", "whip"))
        self.assertTrue(self.I.has(self.inv, "layout", "timeline"))
        self.assertFalse(self.I.has(self.inv, "layout", "hologram-zoom-x"))

    def test_gap_is_logged(self):
        self.I.gap("film-a", "place", "animated 3D globe flyover", "no globe kit")
        self.assertEqual(len(self.I.gaps()), 1)


if __name__ == "__main__":
    unittest.main()
