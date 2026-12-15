import os, tempfile, unittest
from . import _path  # noqa: F401
from .test_brain_memory import card
import brain_fix as BF


def rnd(fail=0, warn=0, checks=(), mism=0, plan=None, rb=()):
    r = {"gates": {"fail": fail, "warn": warn, "checks": list(checks)}, "readback": {"summary": {"mismatch": mism}, "beats": list(rb)}}
    if plan is not None: r["plan_score"] = {"total": plan}
    return r


class Fixes(unittest.TestCase):
    def costs(self, r):
        return {f["finding"]: f["cost"] for f in BF.plan_fixes(r)}

    def test_cost_classes(self):
        c = self.costs(rnd(checks=("audio", "settle", "script")))
        self.assertEqual(c["gate audio"], "free"); self.assertEqual(c["gate settle"], "one-render"); self.assertEqual(c["gate script"], "paid")

    def test_cheapest_first_and_readback_targets(self):
        fx = BF.plan_fixes(rnd(checks=("script", "audio"), rb=[{"beat": 2, "status": "mismatch", "meaning": "number", "why": ["screen 73, voice 70"], "start": 2, "end": 4},
                                                              {"beat": 3, "status": "ok"}]))
        self.assertEqual([f["cost"] for f in fx], ["free", "one-render", "paid"])
        rb = next(f for f in fx if f["finding"].startswith("readback"))
        self.assertEqual(rb["target"]["beat"], 2); self.assertIn("spoken number", rb["action"])

    def test_unknown_check_still_listed(self):
        self.assertEqual(self.costs(rnd(checks=("newcheck",)))["gate newcheck"], "one-render")


class Better(unittest.TestCase):
    def test_keeps_round_two_only_when_not_worse(self):
        self.assertTrue(BF.better(rnd(fail=1, warn=2, plan=0.8), rnd(fail=0, warn=2, plan=0.8)))
        self.assertFalse(BF.better(rnd(fail=0, warn=1), rnd(fail=0, warn=2)))          # traded a fix for a new warning
        self.assertFalse(BF.better(rnd(mism=0), rnd(mism=1)))
        self.assertFalse(BF.better(rnd(plan=0.82), rnd(plan=0.75)))
        self.assertTrue(BF.better(rnd(plan=0.8), rnd()))                                # no plan score in round 2: not judged on it

    def test_keep_marks_the_loser(self):
        tmp = tempfile.TemporaryDirectory(); os.environ["VIDBUCKS_MEMORY"] = tmp.name
        try:
            import importlib, brain_memory; M = importlib.reload(brain_memory)
            M.save_film(card("a")); M.add_round("a", rnd(fail=0, warn=1)); M.add_round("a", rnd(fail=1))
            self.assertEqual(BF.keep("a", 1, 2), 1)
            self.assertEqual([r["kept"] for r in M.load_film("a")["rounds"]], [True, False])
            M.approve("a", by="omer")
            self.assertEqual([r["outcome"] for r in M.load_film("a")["rounds"]], ["approved", "superseded"])
        finally:
            os.environ.pop("VIDBUCKS_MEMORY", None); tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
