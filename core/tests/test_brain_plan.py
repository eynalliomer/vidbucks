import unittest
from . import _path  # noqa: F401
import brain_plan as BP


def beat(layout="photo", d=2.0, **kw):
    dev = {"layout": layout, "entrance": kw.get("entrance", "fade"), "transition_in": kw.get("tr", "cut"), "camera": kw.get("camera", "static")}
    return {"lines": kw.get("lines", [1]), "meaning": kw.get("meaning", "statement"), "device": dev, "style": kw.get("style", "swiss-motion"), "duration_s": d}


class PlanFormat(unittest.TestCase):
    def test_valid_minimal(self):
        p = {"film": "x", "mode": "original", "beats": [beat()]}
        self.assertEqual(BP.validate(p), [])

    def test_missing_layout_names_beat(self):
        b = beat(); del b["device"]["layout"]
        errs = BP.validate({"film": "x", "mode": "original", "beats": [beat(), b]})
        self.assertTrue(any("beat 2" in e and "layout" in e for e in errs), errs)

    def test_reference_mode_needs_reference(self):
        errs = BP.validate({"film": "x", "mode": "reference", "beats": [beat()]})
        self.assertTrue(any("reference" in e for e in errs), errs)

    def test_events_are_cumulative(self):
        p = {"film": "x", "mode": "original", "beats": [beat(d=2), beat("number", 3), beat("map", 4)]}
        self.assertEqual([round(t, 2) for t, _ in BP.events(p)], [0.0, 2.0, 5.0])

    def test_signature_ignores_style(self):
        self.assertEqual(BP.signature(beat(style="a")), BP.signature(beat(style="b")))


class Periodicity(unittest.TestCase):
    def test_periodic_pattern_found(self):
        ev = [(i * 2.0, "ABC"[i % 3]) for i in range(30)]      # A B C repeats every 6 s
        r = BP.periodicity(ev, 60.0)
        self.assertGreaterEqual(r["peak"], 0.6)
        self.assertAlmostEqual(r["period_s"], 6.0, delta=1.0)

    def test_varied_sequence_no_peak(self):
        import random
        rnd = random.Random(3); t = 0.0; ev = []
        for i in range(30):
            ev.append((t, rnd.choice("ABCDEFGH"))); t += rnd.choice([1.5, 2.0, 2.5, 3.5, 4.0])
        self.assertLess(BP.periodicity(ev, t)["peak"], 0.6)


if __name__ == "__main__":
    unittest.main()
