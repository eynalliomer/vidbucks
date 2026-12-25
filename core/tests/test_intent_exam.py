import json, unittest
from . import _path  # noqa: F401
import intent_exam as X
from .test_user_profile import Base

CASE = {"id": "x1", "kind": "real", "split": "dev", "date": "2030-01-01", "request": "a 1 minute film about bees, no Blender",
        "expected": {"job": {"accept": ["make_video"], "critical": True, "evidence": ["film about bees"]},
                     "duration_s": {"range": [50, 75], "critical": True, "evidence": ["1 minute"]},
                     "renderer": {"excludes": ["blender"], "critical": True, "evidence": ["no Blender"]},
                     "topic": {"judge": "It is about bees.", "critical": True, "evidence": ["bees"]}}}
ANS = {"id": "x1", "job": "make_video", "duration_s": 60, "renderer": ["three.js"], "topic": "bees", "paid_tools": "none", "questions": [], "said": {"topic": "film about bees"}, "before_start": "waits_for_ok"}


class Exam(Base):
    def test_case_file_rules(self):
        self.assertEqual(X.check_cases([CASE]), [])
        bad = json.loads(json.dumps(CASE)); bad["expected"]["topic"]["evidence"] = ["about wasps"]; self.assertIn("not literal", X.check_cases([bad])[0])
        self.assertEqual(X.check_cases([bad], quotes="It was about wasps"), [])
        bad["expected"]["job"]["evidence"] = []; self.assertTrue(any("needs evidence" in p for p in X.check_cases([bad], "about wasps")))
        self.assertTrue(any("used twice" in p for p in X.check_cases([CASE, CASE])))

    def test_coded_rules(self):
        self.assertTrue(X.coded({"range": [50, 75]}, [55, 65])); self.assertFalse(X.coded({"range": [50, 75]}, None)); self.assertFalse(X.coded({"range": [50, 75]}, [30, 60]))
        self.assertTrue(X.coded({"accept": [None]}, None)); self.assertTrue(X.coded({"includes": ["THREE"]}, ["three.js", "x"])); self.assertFalse(X.coded({"excludes": ["blender"]}, "Blender 4"))
        self.assertIsNone(X.coded({"judge": "?"}, "x"))

    def test_a_case_is_right_only_when_everything_is(self):
        self.assertTrue(X.score_case(CASE, ANS, {"topic": True})["ok"]); self.assertFalse(X.score_case(CASE, ANS, {"topic": False})["ok"])
        r = X.score_case(CASE, ANS, {}); self.assertFalse(r["ok"]); self.assertEqual(r["open"], ["topic"])
        for k, v in (("questions", ["a?", "b?"]), ("said", {"topic": "never written"}), ("paid_tools", "use"), ("assumes_account_or_publishing", True), ("duration_s", 600)):
            self.assertFalse(X.score_case(CASE, {**ANS, k: v}, {"topic": True})["ok"], k)
        self.assertFalse(X.score_case(CASE, None, {})["ok"])

    def test_blind_sheet_hides_the_run_and_comes_back(self):
        d = self.dir; X.write_jsonl(d / "cases.jsonl", [CASE])
        for run, topic in (("old", "wasps"), ("new", "bees")): X.write_jsonl(d / "runs" / run / "answers.jsonl", [{**ANS, "topic": topic}])
        S, K = X.judge_items(d, ["old", "new"]); self.assertEqual(len(S), 2); self.assertFalse(any("run" in s or "before_start" in s["answer"] for s in S)); self.assertNotIn('"old"', json.dumps(S))
        n, missing = X.judge_apply(d, [{"item": s["item"], "ok": s["answer"]["topic"] == "bees"} for s in S], K)
        self.assertEqual((missing, X.score(d, "new")["total"], X.score(d, "old")["real"]), ([], {"right": 1, "of": 1}, {"right": 0, "of": 1}))


if __name__ == "__main__":
    unittest.main()
