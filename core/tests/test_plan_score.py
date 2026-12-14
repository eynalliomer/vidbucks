import os, tempfile, unittest
from . import _path  # noqa: F401
import plan_score as PS

LAYOUTS = ["photo", "number", "map", "quote", "timeline", "split", "detail", "list", "compare", "title"]


def plan(layouts, trans=None, durs=None, style="swiss-motion", meanings=None, camera="static", entrance="slide", **extra):
    n = len(layouts); trans = trans or ["cut"] * n; durs = durs or [2.0 + (i % 4) * 0.9 for i in range(n)]
    meanings = meanings or ["statement"] * n
    beats = [{"lines": [i + 1], "meaning": meanings[i], "style": style, "duration_s": durs[i],
              "device": {"layout": layouts[i], "transition_in": trans[i], "camera": camera if isinstance(camera, str) else camera[i],
                         "entrance": entrance}} for i in range(n)]
    p = {"film": "cand", "channel": "ch", "mode": "original", "beats": beats}; p.update(extra); return p


VOCAB = {"vocab": {"layout": LAYOUTS + ["stamp", "ratio", "gauge"], "transition_in": ["cut", "start", "dissolve", "whip", "act-change"],
                   "entrance": ["slide", "fade", "develop"], "camera": ["static", "handheld", "push", "kenburns"], "style": ["swiss-motion", "art-deco"]}}


def ctx(**kw):
    c = {"lines": [f"line {i}" for i in range(12)], "channel_films": [], "identity": None, "rules": [], "inventory": VOCAB, "reference": None}
    c.update(kw); return c


class Flow(unittest.TestCase):
    def test_periodic_template_found(self):
        p = plan(["photo", "number", "map"] * 5, durs=[2.0] * 15)
        f = PS.flow(p)
        self.assertTrue(any("periodic" in x for x in f["findings"]), f)
        self.assertLess(f["score"], 0.7)

    def test_varied_plan_clean(self):
        lay = ["photo", "number", "map", "quote", "timeline", "split", "detail", "list", "compare", "title", "stamp", "ratio"]
        f = PS.flow(plan(lay, durs=[2.1, 3.4, 2.6, 4.2, 1.8, 3.0, 2.2, 4.8, 2.9, 3.6, 2.4, 3.1]))
        self.assertEqual(f["findings"], []); self.assertGreaterEqual(f["score"], 0.9)


class Slop(unittest.TestCase):
    def test_one_transition_everywhere(self):
        s = PS.slop(plan(LAYOUTS, trans=["dissolve"] * 10))
        self.assertTrue(any("one transition" in x for x in s["findings"]), s)

    def test_kenburns_only(self):
        s = PS.slop(plan(LAYOUTS, camera="kenburns"))
        self.assertTrue(any("Ken Burns" in x for x in s["findings"]), s)

    def test_same_layout_back_to_back(self):
        s = PS.slop(plan(["photo", "photo", "map", "quote"]))
        self.assertTrue(any("back to back" in x for x in s["findings"]), s)


class TextFit(unittest.TestCase):
    def test_number_as_photo_is_a_miss(self):
        t = PS.text_fit(plan(["photo", "number"], meanings=["number", "number"]))
        self.assertAlmostEqual(t["score"], 0.5)


class Band(unittest.TestCase):
    def test_near_copy_with_different_content_is_template(self):
        prev = plan(LAYOUTS)
        film = {"film": "old", "channel": "ch", "status": "approved", "plan": prev,
                "lines": [{"text": t} for t in ["Kahve Osmanlı'ya geldi.", "Fincan başına kahve.", "Köpük önemlidir."]]}
        b = PS.band(plan(LAYOUTS), ["Kuantum bilgisayarlar kübit kullanır.", "Hata oranı yüksek.", "Soğutma şart."], [film], "ch")
        self.assertTrue(any("template" in x for x in b["findings"]), b)

    def test_unrelated_style_in_same_channel_is_identity_break(self):
        prev = plan(LAYOUTS)
        film = {"film": "old", "channel": "ch", "status": "approved", "plan": prev, "lines": [{"text": "Kahve Osmanlı'ya 1555'te geldi."}, {"text": "Fincan başına bir kaşık kahve."}]}
        other = plan(["title", "stamp", "gauge", "ratio"], trans=["whip"] * 4, durs=[0.6, 0.7, 0.8, 0.6], style="art-deco", camera="handheld", entrance="fade")
        b = PS.band(other, ["Kahve Osmanlı'ya 1555'te geldi.", "Fincan başına bir kaşık kahve."], [film], "ch")
        self.assertTrue(any("identity" in x for x in b["findings"]), b)


class ChannelBand(unittest.TestCase):
    def series(self):
        base = ["photo", "number", "map", "quote", "timeline", "split", "detail", "list"]
        out = []
        for i in range(4):
            lay = base[i:] + base[:i]
            out.append({"film": f"ep{i}", "channel": "kin", "status": "approved", "plan": plan(lay),
                        "lines": [{"text": t} for t in [f"Bölüm {i} samuray yolculuğu", "Kılıç ustası ormanda", "Turnalar gölün üstünde"]]})
        return out

    def test_band_learned_from_channel(self):
        b = PS.channel_band(self.series())
        self.assertIsNotNone(b); self.assertGreater(b["center_at"](0.5), 0.3)

    def test_far_plan_is_identity_break_with_learned_band(self):
        far = plan(["title", "stamp", "gauge", "ratio"], trans=["whip"] * 4, durs=[0.6, 0.7, 0.8, 0.6], style="art-deco", camera="handheld", entrance="fade")
        far["channel"] = "kin"
        r = PS.band(far, ["Bölüm 9 samuray yolculuğu", "Kılıç ustası ormanda"], self.series(), "kin")
        self.assertTrue(any("identity" in x for x in r["findings"]), r)

    def test_series_like_plan_in_band(self):
        ok = plan(["split", "photo", "number", "map", "quote", "timeline", "detail", "list"]); ok["channel"] = "kin"
        r = PS.band(ok, ["Bölüm 9 samuray yolculuğu", "Kılıç ustası ormanda", "Turnalar gölün üstünde"], self.series(), "kin")
        self.assertEqual(r["findings"], [], r)


class RulesAndFeasibility(unittest.TestCase):
    def test_missing_hard_rule_eliminates(self):
        r = [{"id": "vary-joins", "text": "vary transitions", "strength": "hard", "scope": "all"}]
        s = PS.score(plan(LAYOUTS), ctx(rules=r))
        self.assertTrue(s["eliminated"])

    def test_applied_hard_rule_passes(self):
        r = [{"id": "vary-joins", "text": "vary transitions", "strength": "hard", "scope": "all"}]
        s = PS.score(plan(LAYOUTS, rules_applied={"vary-joins": "whip only at the act change"}), ctx(rules=r))
        self.assertFalse(s["eliminated"])

    def test_unknown_device_flagged(self):
        f = PS.feasible(plan(["photo", "hologram-zoom-x"]), VOCAB)
        self.assertLess(f["score"], 1.0); self.assertTrue(any("hologram-zoom-x" in x for x in f["findings"]))

    def test_declared_new_device_allowed(self):
        f = PS.feasible(plan(["photo", "hologram-zoom-x"], new_devices=["hologram-zoom-x"]), VOCAB)
        self.assertEqual(f["score"], 1.0)


class Pick(unittest.TestCase):
    def test_pick_best_valid(self):
        bad = plan(["photo", "number", "map"] * 4, durs=[2.0] * 12); bad["film"] = "bad"
        good = plan(["photo", "number", "map", "quote", "timeline", "split", "detail", "list", "compare", "title", "stamp", "ratio"],
                    durs=[2.1, 3.4, 2.6, 4.2, 1.8, 3.0, 2.2, 4.8, 2.9, 3.6, 2.4, 3.1]); good["film"] = "good"
        r = PS.pick([bad, good], ctx())
        self.assertEqual(r["winner"]["film"], "good")


if __name__ == "__main__":
    unittest.main()
